"""Metrics and contracts for separated historical flood validation."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import numpy as np
from pyproj import CRS
from scipy.ndimage import uniform_filter
from scipy.special import expit, logit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

from .registry import checked_output

SEED = 427


def require_equal_area(crs):
    operation = CRS.from_user_input(crs).coordinate_operation
    if operation is None or "equal area" not in operation.method_name.lower().replace("-", " "):
        raise ValueError("Area statistics require an equal-area projection")


def approved_artifact(directory: Path, filename: str, outputs: dict, limit=128 * 1024**2):
    if Path(filename).name != filename or filename not in outputs:
        raise ValueError("Artifact is outside the approved manifest")
    return checked_output(directory / filename, outputs[filename], limit)


def validate_event_split(train_events, external_events, cutoff, observed_at):
    if not train_events or not external_events or set(train_events) & set(external_events):
        raise ValueError("Independent evaluation cannot share a flood episode with development")
    if any(date.fromisoformat(day) <= date.fromisoformat(cutoff) for day in observed_at):
        raise ValueError("Observation predates the frozen predictor cutoff")


def block_indices(groups):
    groups = np.asarray(groups)
    return [np.flatnonzero(groups == group) for group in np.unique(groups)]


def paired_ap(y, a, b, groups, draws=999):
    """Use the same spatial blocks and rows for both scores on every draw."""
    y, a, b, groups = (np.asarray(values) for values in (y, a, b, groups))
    if len({len(y), len(a), len(b), len(groups)}) != 1:
        raise ValueError("Unpaired comparison arrays")
    if len(y) == 0 or not np.isin(y, [0, 1]).all() or not np.isfinite([a, b]).all():
        raise ValueError("Invalid labels or scores")
    blocks = block_indices(groups)
    support = [sum(bool(np.any(y[idx] == label)) for idx in blocks) for label in (0, 1)]
    if min(support) == 0:
        return {
            "status": "Insufficient evidence",
            "reason": "A label class is absent",
            "blocks": len(blocks),
        }
    point = average_precision_score(y, a) - average_precision_score(y, b)
    result = {"delta": float(point), "blocks": len(blocks), "blocks_by_class": support}
    if len(blocks) < 5 or min(support) < 3:
        return result | {
            "status": "Insufficient evidence",
            "reason": "Too few class-bearing blocks",
        }
    rng = np.random.default_rng(SEED)
    differences = []
    for draw in rng.integers(len(blocks), size=(draws, len(blocks))):
        idx = np.concatenate([blocks[i] for i in draw])
        if np.any(y[idx] == 0) and np.any(y[idx] == 1):
            differences.append(
                average_precision_score(y[idx], a[idx]) - average_precision_score(y[idx], b[idx])
            )
    if len(differences) < 0.8 * draws:
        return result | {"status": "Insufficient evidence", "reason": "Too many one-class draws"}
    lower, upper = np.quantile(differences, [0.025, 0.975]).tolist()
    return result | {
        "status": "Supported",
        "interval": [lower, upper],
        "valid_draws": len(differences),
    }


def block_brier_skill(labels, scores, groups, prevalence, draws=999):
    y, p = np.asarray(labels), np.asarray(scores)
    if len(y) != len(p) or len(y) != len(groups) or not np.isfinite(p).all():
        raise ValueError("Invalid spatial calibration scores")
    blocks = block_indices(groups)
    if len(blocks) < 5 or min(sum(bool(np.any(y[i] == c)) for i in blocks) for c in (0, 1)) < 3:
        return {"status": "Insufficient evidence", "reason": "Too few class-bearing spatial blocks"}
    rng = np.random.default_rng(SEED)
    errors = [((y[i] - p[i]) ** 2).sum() for i in blocks]
    reference = [((y[i] - prevalence) ** 2).sum() for i in blocks]
    values = []
    for draw in rng.integers(len(blocks), size=(draws, len(blocks))):
        denom = sum(reference[i] for i in draw)
        if denom > 0:
            values.append(1 - sum(errors[i] for i in draw) / denom)
    return {
        "status": "Supported",
        "interval": np.quantile(values, [0.025, 0.975]).tolist(),
        "valid_draws": len(values),
    }


def relative_elevation(values, width=9):
    values = np.asarray(values, dtype=np.float64)
    if width < 3 or width % 2 == 0:
        raise ValueError("Require an odd terrain neighbourhood of at least three cells")
    valid = np.isfinite(values)
    fraction = uniform_filter(valid.astype(float), size=width, mode="constant")
    mean = uniform_filter(np.where(valid, values, 0), size=width, mode="constant")
    return np.where(fraction >= 1 - 1e-10, values - mean, np.nan).astype(np.float32)


def probability_logits(values):
    return logit(np.clip(values, 1e-5, 1 - 1e-5)).reshape(-1, 1)


def fit_sigmoid(scores, labels):
    return LogisticRegression(C=10, max_iter=400).fit(probability_logits(scores), labels)


def calibration_diagnostic(labels, scores):
    """Estimate held-out intercept/slope. This model never produces downstream predictions."""
    logits = probability_logits(scores)
    if np.unique(labels).size != 2 or np.ptp(logits) < 1e-8:
        return {"status": "Insufficient evidence"}
    fit = LogisticRegression(C=1e5, max_iter=400).fit(logits, labels)
    return {
        "status": "Exploratory",
        "intercept": float(fit.intercept_[0]),
        "slope": float(fit.coef_[0, 0]),
    }


def feature_distance(x, center, scale):
    return np.max(np.abs((x - center) / scale), axis=1)


def risk_coverage(labels, scores, distance, calibration_distance, threshold):
    """Compare retention policies derived entirely on the calibration partition."""
    valid = np.array([np.isfinite(labels), np.isfinite(scores), np.isfinite(distance)]).all(axis=0)
    y, score, dist = labels[valid], scores[valid], distance[valid]
    output = []
    if len(y) == 0 or len(calibration_distance) == 0:
        return output
    for target in (1.0, 0.9, 0.75, 0.5):
        limit = None if target == 1.0 else float(np.quantile(calibration_distance, target))
        mask = np.ones(len(y), dtype=bool) if limit is None else dist <= limit
        subset, values = y[mask], score[mask]
        error = (values >= threshold) != subset
        by_class = [
            float(error[subset == c].mean()) if np.any(subset == c) else None for c in (0, 1)
        ]
        output.append(
            {
                "calibration_target": target,
                "distance_limit": limit,
                "retained": int(mask.sum()),
                "coverage": float(mask.mean()),
                "flood_retention": float(mask[y == 1].mean()) if np.any(y == 1) else None,
                "brier": float(np.mean((values - subset) ** 2)) if len(values) else None,
                "balanced_error": sum(by_class) / 2 if None not in by_class else None,
            }
        )
    return output


def additive_explanation(model, row, columns):
    scaled = model[0].transform(np.asarray(row).reshape(1, -1))[0]
    fitted = model[1]
    contributions = scaled * fitted.coef_[0]
    bias = float(fitted.intercept_[0])
    return {
        "intercept": bias,
        "log_odds": float(bias + contributions.sum()),
        "model_score": float(expit(bias + contributions.sum())),
        "contributions": dict(zip(columns, map(float, contributions), strict=True)),
    }
