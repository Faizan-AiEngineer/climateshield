"""Prespecified spatial experiments for reference-label ranking."""

from __future__ import annotations

import hashlib
import importlib.metadata as metadata
import time
from pathlib import Path

import numpy as np
import pandas as pd
import psutil
from scipy.special import logit
from sklearn.calibration import calibration_curve
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupKFold, StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .features import RAIN, TERRAIN
from .observations import DRY, FLOOD
from .processing import read_json
from .registry import checked_output, sha256, write_json

SEED = 427
BASELINES = ("Prevalence", "Terrain heuristic", "Logistic regression")
SEARCH = {
    "Prevalence": ({},),
    "Terrain heuristic": ({},),
    "Logistic regression": ({"C": 0.1}, {"C": 1.0}),
    "Random Forest": ({"max_depth": 8}, {"max_depth": 14}),
    "Histogram Gradient Boosting": ({"max_leaf_nodes": 15}, {"max_leaf_nodes": 31}),
}


def blocks(frame, size):
    return (
        np.floor(frame.x / size).astype(int).astype(str)
        + ":"
        + np.floor(frame.y / size).astype(int).astype(str)
    ).to_numpy()


def select_holdout(frame, eligible, minimum_class=200, minimum_blocks=4):
    group = blocks(frame, 20_000)
    y = frame.target.to_numpy()
    designs = [
        ("north", frame.y, True),
        ("west", frame.x, False),
        ("east", frame.x, True),
        ("south", frame.y, False),
    ]
    # The snapped analysis grid is centred at zero. Holdout edges start at 30 km.
    for edge, axis, high in designs:
        coordinate = axis.to_numpy()
        holdout = coordinate >= 30_000 if high else coordinate <= -30_000
        development = coordinate < 25_000 if high else coordinate > -25_000
        dev, test = np.flatnonzero(development & eligible), np.flatnonzero(holdout & eligible)
        if len(set(group[test])) < minimum_blocks:
            continue
        if (
            min(*np.bincount(y[dev], minlength=2), *np.bincount(y[test], minlength=2))
            < minimum_class
        ):
            continue
        # Remove complete blocks touched by the holdout from development, if any.
        dev = dev[~np.isin(group[dev], group[test])]
        if min(np.bincount(y[dev], minlength=2)) >= minimum_class:
            return edge, dev, test
    return None


def score_metric(y, scores, prevalence):
    threshold = scores >= 0.5
    tn, fp, fn, tp = confusion_matrix(y, threshold, labels=[0, 1]).ravel()
    brier = brier_score_loss(y, scores)
    reference = brier_score_loss(y, np.full(len(y), prevalence))
    return {
        "average_precision": float(average_precision_score(y, scores)),
        "roc_auc": float(roc_auc_score(y, scores)),
        "precision": float(precision_score(y, threshold, zero_division=0)),
        "recall": float(recall_score(y, threshold, zero_division=0)),
        "f1": float(f1_score(y, threshold, zero_division=0)),
        "balanced_accuracy": float(balanced_accuracy_score(y, threshold)),
        "brier": float(brier),
        "brier_skill": float(1 - brier / reference),
        "iou": float(tp / (tp + fp + fn)) if tp + fp + fn else None,
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
    }


def sigmoid_input(scores):
    return logit(np.clip(scores, 1e-5, 1 - 1e-5)).reshape(-1, 1)


def train(name, options, X, y):
    if name == "Prevalence":
        return {"mean": float(y.mean())}
    if name == "Terrain heuristic":
        return {"terrain_reference": np.sort(X[:, :2], axis=0)}
    if name == "Logistic regression":
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=350, **options))
    elif name == "Random Forest":
        model = RandomForestClassifier(
            n_estimators=45, min_samples_leaf=8, n_jobs=1, random_state=SEED, **options
        )
    else:
        model = HistGradientBoostingClassifier(
            max_iter=85, learning_rate=0.08, early_stopping=False, random_state=SEED, **options
        )
    return model.fit(X, y)


def predict(name, model, X):
    if name == "Prevalence":
        return np.full(len(X), model["mean"])
    if name == "Terrain heuristic":
        info = model["terrain_reference"]
        ranks = np.column_stack(
            [np.searchsorted(info[:, col], X[:, col], side="left") / len(info) for col in (0, 1)]
        )
        return 1 - ranks.mean(axis=1)
    return model.predict_proba(X)[:, 1]


def make_folds(X, y, groups, mode):
    if mode == "random":
        cv = StratifiedKFold(n_splits=4, shuffle=True, random_state=SEED)
        split = list(cv.split(X, y))
    else:
        if len(set(groups)) < 4:
            raise ValueError("Fewer than four development blocks")
        cv = GroupKFold(n_splits=4, shuffle=True, random_state=SEED)
        split = list(cv.split(X, y, groups=groups))
    if any(len(np.unique(y[side])) < 2 for fold in split for side in fold):
        raise ValueError("At least one split contains a single class")
    if mode != "random" and any(set(groups[a]).intersection(groups[b]) for a, b in split):
        raise ValueError("Spatial group leakage")
    return split


def crossfit(name, options, X, y, folds):
    out = np.full(len(y), np.nan)
    for fit, validate in folds:
        estimator = train(name, options, X[fit], y[fit])
        out[validate] = predict(name, estimator, X[validate])
    if not np.isfinite(out).all():
        raise ValueError("Incomplete out-of-fold scores")
    return out


def paired_intervals(y, predictions, groups, prevalence, count=199):
    unique = np.unique(groups)
    by_group = [np.flatnonzero(groups == group) for group in unique]
    if len(unique) < 5 or min(sum(np.any(y[idx] == k) for idx in by_group) for k in (0, 1)) < 3:
        return {"supported": False, "reason": "Insufficient populated spatial blocks per class"}
    generator = np.random.default_rng(SEED)
    output = {name: [] for name in predictions}
    for _ in range(count):
        indices = np.concatenate(
            [by_group[j] for j in generator.integers(len(unique), size=len(unique))]
        )
        labels = y[indices]
        if len(np.unique(labels)) < 2:
            continue
        reference = ((labels - prevalence) ** 2).mean()
        for name, values in predictions.items():
            score = values[indices]
            output[name].append(
                [
                    average_precision_score(labels, score) - labels.mean(),
                    1 - np.mean((labels - score) ** 2) / reference,
                ]
            )
    if min(map(len, output.values())) < int(count * 0.8):
        return {"supported": False, "reason": "Too many single-class resampled blocks"}
    return {
        "supported": True,
        "blocks": len(unique),
        "resamples": len(next(iter(output.values()))),
        "models": {
            name: {
                "ap_gain_over_prevalence": np.quantile(series, [0.025, 0.975], axis=0)[
                    :, 0
                ].tolist(),
                "brier_skill": np.quantile(series, [0.025, 0.975], axis=0)[:, 1].tolist(),
            }
            for name, series in output.items()
        },
    }


def scored_support(matrix, low, high):
    known = np.isfinite(matrix).all(axis=1)
    in_sample = ((matrix >= low) & (matrix <= high)).all(axis=1)
    return np.where(
        ~known,
        "Missing critical feature",
        np.where(~in_sample, "Outside development feature range", "Supported"),
    )


def benchmark(root: Path):
    output = root / "artifacts"
    output.mkdir(exist_ok=True)
    source = root / "data" / "processed"
    quality = read_json(source / "quality.json")
    protocol_hash = sha256(root / "docs" / "PROTOCOL.md")
    path = checked_output(
        source / "observations.parquet", quality["outputs"]["observations.parquet"]
    )
    frame = pd.read_parquet(path)
    primary = frame.date.eq(quality["config"]["primary"])
    if frame.duplicated(["date", "row", "col"]).any():
        raise ValueError("Leakage check failed: repeated dated cell")
    frame = frame[primary].copy()
    frame["target"] = (frame.label == FLOOD).astype(int)
    eligible = frame.label.isin([DRY, FLOOD]).to_numpy()
    full_features = TERRAIN + RAIN
    experiments = []
    failures = []
    meta = {
        "data_fingerprint": quality["fingerprint"],
        "protocol_sha256": protocol_hash,
        "primary_date": quality["config"]["primary"],
        "cutoff": quality["config"]["cutoff"],
        "seed": SEED,
        "missing_sources": quality["missing_sources"],
        "benchmark_implementation_sha256": sha256(Path(__file__)),
        "software": {
            p: metadata.version(p) for p in ("numpy", "pandas", "scikit-learn", "rasterio")
        },
        "scope": "Same-event geographic transfer within the supported pilot footprint",
        "experiments": experiments,
        "failures": failures,
        "ranking_supported": False,
        "probability_supported": False,
    }
    complete = np.isfinite(frame[list(full_features)]).all(axis=1).to_numpy()
    split = select_holdout(frame, eligible & complete)
    if split is None:
        meta["refusal"] = "No prespecified contiguous holdout has enough wet and dry blocks."
        write_json(output / "benchmark.json", meta)
        return meta

    edge, dev, test = split
    group = blocks(frame, 20_000)
    if set(group[dev]).intersection(group[test]):
        raise ValueError("Holdout leakage across spatial blocks")
    if set(dev).intersection(test):
        raise ValueError("Holdout leakage across cells")
    y = frame.target.to_numpy()
    prevalence = float(y[dev].mean())
    meta["split"] = {
        "edge": edge,
        "development_cells": len(dev),
        "holdout_cells": len(test),
        "development_groups": int(len(set(group[dev]))),
        "holdout_groups": int(len(set(group[test]))),
        "development_prevalence": prevalence,
        "holdout_prevalence": float(y[test].mean()),
    }
    scored = {}
    candidates = {}
    holdout_rows = frame.iloc[test][["row", "col", "target", "x", "y"]].copy()
    holdout_rows["spatial_block"] = group[test]
    subsets = {"terrain": TERRAIN, "terrain_rainfall": full_features}
    for subset, names in subsets.items():
        matrix = frame[list(names)].to_numpy(dtype=np.float32)
        try:
            folds = make_folds(matrix[dev], y[dev], group[dev], "spatial")
        except ValueError as err:
            failures.append(
                {"feature_set": subset, "stage": "spatial validation", "reason": str(err)}
            )
            continue
        for name, configs in SEARCH.items():
            start = time.perf_counter()
            trials = []
            for options in configs:
                try:
                    oof = crossfit(name, options, matrix[dev], y[dev], folds)
                    ap = float(average_precision_score(y[dev], oof))
                    trials.append((ap, options, oof))
                except (ValueError, RuntimeError) as err:
                    failures.append(
                        {
                            "model": name,
                            "feature_set": subset,
                            "configuration": options,
                            "reason": str(err),
                        }
                    )
            if not trials:
                continue
            ap, options, oof = max(trials, key=lambda trial: trial[0])
            estimator = train(name, options, matrix[dev], y[dev])
            predictions = predict(name, estimator, matrix[test])
            key = f"{subset} · {name}"
            experiment_id = hashlib.sha256(
                f"{quality['fingerprint']}/{key}/{options}".encode()
            ).hexdigest()[:12]
            holdout_rows[experiment_id] = predictions
            scored[key] = predictions
            record = {
                "id": experiment_id,
                "model": name,
                "feature_set": subset,
                "features": list(names),
                "configuration": options,
                "development_average_precision": ap,
                "trials": [
                    {"configuration": trial[1], "average_precision": trial[0]} for trial in trials
                ],
                "test": score_metric(y[test], predictions, prevalence),
                "elapsed_seconds": round(time.perf_counter() - start, 3),
                "working_set_at_completion_mib": round(
                    psutil.Process().memory_info().rss / 1024**2, 1
                ),
            }
            experiments.append(record)
            candidates[key] = (record, oof, estimator, matrix)
            print(key, round(record["test"]["average_precision"], 4), flush=True)
    if not candidates:
        meta["refusal"] = "Development blocks could not support grouped tuning."
        write_json(output / "benchmark.json", meta)
        return meta
    available = {key: item for key, item in candidates.items() if item[0]["model"] != "Prevalence"}
    key, (chosen, oof, estimator, matrix) = max(
        available.items(), key=lambda item: item[1][0]["development_average_precision"]
    )
    calibrator = LogisticRegression(C=10, max_iter=300).fit(sigmoid_input(oof), y[dev])
    calibrated = calibrator.predict_proba(sigmoid_input(scored[key]))[:, 1]
    meta["selected"] = chosen["id"]
    meta["calibrated_test"] = score_metric(y[test], calibrated, prevalence)
    true_prob, mean_pred = calibration_curve(y[test], calibrated, n_bins=8, strategy="quantile")
    meta["calibration"] = [
        {"mean_predicted": float(p), "observed_rate": float(t)}
        for t, p in zip(true_prob, mean_pred, strict=True)
    ]
    scored["Selected sigmoid calibration"] = calibrated
    intervals = paired_intervals(y[test], scored, group[test], prevalence)
    meta["intervals"] = intervals
    meta["ranking_supported"] = bool(
        intervals["supported"] and intervals["models"][key]["ap_gain_over_prevalence"][0] > 0
    )
    # Binary GFM agreement and a short same-event benchmark do not justify a flood probability.
    meta["probability_reason"] = (
        "Calibration was assessed against the reference labels for one event. "
        "External event validation is required before publishing numeric flood probabilities."
    )
    meta["refusal"] = (
        None
        if meta["ranking_supported"]
        else "Spatial uncertainty does not support publishing the relative score."
    )
    diagnostics = []
    for mode, size in (("spatial", 10_000), ("spatial", 30_000), ("random", None)):
        try:
            groups = blocks(frame.iloc[dev], size) if size else None
            folds = make_folds(matrix[dev], y[dev], groups, mode)
            score = crossfit(chosen["model"], chosen["configuration"], matrix[dev], y[dev], folds)
            diagnostics.append(
                {
                    "split": mode,
                    "block_m": size,
                    "average_precision": float(average_precision_score(y[dev], score)),
                }
            )
        except ValueError as err:
            failures.append({"mode": mode, "block_m": size, "reason": str(err)})
    meta["split_sensitivity"] = diagnostics
    rng = np.random.default_rng(SEED)
    importance = []
    for i, name in enumerate(chosen["features"]):
        perturbed = matrix[test].copy()
        for spatial_group in sorted(set(group[test])):
            idx = np.flatnonzero(group[test] == spatial_group)
            perturbed[idx, i] = rng.permutation(perturbed[idx, i])
        ap = average_precision_score(y[test], predict(chosen["model"], estimator, perturbed))
        importance.append(
            {"feature": name, "ap_change": float(chosen["test"]["average_precision"] - ap)}
        )
    meta["heldout_permutation"] = importance
    holdout_rows["calibrated_reference_score"] = calibrated
    holdout_rows.to_parquet(output / "holdout_scores.parquet", index=False)
    if meta["ranking_supported"]:
        low, high = np.min(matrix[dev], axis=0), np.max(matrix[dev], axis=0)
        applicability = scored_support(matrix, low, high)
        applicability[
            frame.valid_fraction.to_numpy() < quality["config"]["minimum_valid_fraction"]
        ] = "Insufficient evaluated observation coverage"
        score = np.full(len(frame), np.nan)
        appropriate = applicability == "Supported"
        score[appropriate] = predict(chosen["model"], estimator, matrix[appropriate])
        pd.DataFrame(
            {"row": frame.row, "col": frame.col, "score": score, "withholding": applicability}
        ).to_parquet(output / "relative_scores.parquet", index=False)
    meta["artifacts"] = {"holdout_scores.parquet": sha256(output / "holdout_scores.parquet")}
    if meta["ranking_supported"]:
        meta["artifacts"]["relative_scores.parquet"] = sha256(output / "relative_scores.parquet")
    write_json(output / "benchmark.json", meta)
    return meta
