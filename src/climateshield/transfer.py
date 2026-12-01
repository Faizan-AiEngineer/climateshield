"""Frozen historical geographic and independent-event transfer experiments."""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio as rio
from scipy.spatial import cKDTree
from sklearn.calibration import calibration_curve
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupKFold

from . import atlas, features, grid, models
from .evidence import (
    additive_explanation,
    approved_artifact,
    block_brier_skill,
    calibration_diagnostic,
    feature_distance,
    fit_sigmoid,
    paired_ap,
    probability_logits,
    risk_coverage,
    validate_event_split,
)
from .observations import DRY, FLOOD
from .processing import raw_path, read_json
from .registry import sha256, write_json

TERRAIN = features.TERRAIN
FULL = TERRAIN + features.RAIN
EXTENDED = FULL + ("relative_elevation_m",)
LOGISTIC = "Logistic regression"
HEURISTIC = "Terrain heuristic"
PREVALENCE = "Prevalence"
SEED = 427


def outside_buffer(xy, reference, metres):
    if not len(reference):
        raise ValueError("Spatial protection requires a nonempty reference footprint")
    return cKDTree(np.asarray(reference)).query(np.asarray(xy), workers=1)[0] >= metres


def grouped_splits(y, xy, groups, splits, purge):
    if len(set(groups)) < splits:
        raise ValueError("Insufficient spatial groups")
    cv = GroupKFold(n_splits=splits, shuffle=True, random_state=SEED)
    output = []
    for fit, valid in cv.split(xy, y, groups):
        fit = fit[outside_buffer(xy[fit], xy[valid], purge)]
        if np.unique(y[fit]).size != 2 or np.unique(y[valid]).size != 2:
            raise ValueError("A purged spatial fold has fewer than two classes")
        if np.intersect1d(groups[fit], groups[valid]).size:
            raise ValueError("Spatial holdout groups overlap")
        output.append((fit, valid))
    return output


def separation(y, xy, groups):
    splitter = GroupKFold(n_splits=4, shuffle=True, random_state=SEED)
    for fit, cal in splitter.split(xy, y, groups):
        fit = fit[outside_buffer(xy[fit], xy[cal], 5000)]
        if min(*np.bincount(y[fit], minlength=2), *np.bincount(y[cal], minlength=2)) >= 200:
            return fit, cal
    raise ValueError("No buffered calibration split supports both classes")


def select_candidate(name, x, y, folds, options):
    scores = []
    for option in options:
        fold_scores = []
        for train, test in folds:
            model = models.train(name, option, x[train], y[train])
            scored = models.predict(name, model, x[test])
            fold_scores.append(float(average_precision_score(y[test], scored)))
        scores.append(
            {
                "configuration": option,
                "fold_ap": fold_scores,
                "mean_ap": float(np.mean(fold_scores)),
            }
        )
    winner = max(scores, key=lambda row: row["mean_ap"])
    return winner["configuration"], scores


def nested_diagnostic(frame, columns):
    y = frame.target.to_numpy()
    xy = frame[["x", "y"]].to_numpy()
    groups = models.blocks(frame, 20000)
    outer = grouped_splits(y, xy, groups, 3, 2000)
    records = []
    for fit, test in outer:
        inner = grouped_splits(y[fit], xy[fit], groups[fit], 3, 2000)
        matrix = frame[list(columns)].to_numpy()
        option, _ = select_candidate(LOGISTIC, matrix[fit], y[fit], inner, models.SEARCH[LOGISTIC])
        model = models.train(LOGISTIC, option, matrix[fit], y[fit])
        records.append(
            {
                "ap": float(
                    average_precision_score(y[test], models.predict(LOGISTIC, model, matrix[test]))
                ),
                "test_n": len(test),
                "configuration": option,
            }
        )
    return records


def safe_labels(table):
    table = table[table.label.isin([DRY, FLOOD])].copy()
    table["target"] = table.label.eq(FLOOD).astype(np.uint8)
    return table


def support(table):
    counts = np.bincount(table.target.to_numpy(), minlength=2)
    blocks = len(set(models.blocks(table, 20000)))
    return {
        "dry": int(counts[0]),
        "flood": int(counts[1]),
        "blocks": blocks,
        "qualified": bool(counts.min() >= 200 and blocks >= 4),
    }


def metrics(y, scores, prevalence):
    return models.score_metric(y, scores, prevalence) | {"sample_prevalence": float(y.mean())}


def assess_case(frame, model_dict, main_model, prevalence, cal_model, center, scale, cal_dist):
    info = support(frame)
    if not info["qualified"]:
        return {
            "support": info,
            "status": "Insufficient evidence",
            "reason": "Requires at least 200 cells per class and four populated 20 km blocks",
        }, None
    labels = frame.target.to_numpy()
    groups = models.blocks(frame, 20000)
    x = frame[list(FULL)].to_numpy()
    raw = {}
    for name, (model, columns) in model_dict.items():
        raw[name] = models.predict(name, model, frame[list(columns)].to_numpy())
    scores = raw[LOGISTIC]
    p = cal_model.predict_proba(probability_logits(scores))[:, 1]
    actual, pred = calibration_curve(labels, p, n_bins=8, strategy="quantile")
    distance = feature_distance(x, center, scale)
    result = {
        "support": info,
        "status": "Supported",
        "metrics": {name: metrics(labels, scored, prevalence) for name, scored in raw.items()},
        "paired_logistic_vs_terrain": paired_ap(labels, scores, raw[HEURISTIC], groups),
        "calibrated_diagnostic": metrics(labels, p, prevalence),
        "brier_skill_blocks": block_brier_skill(labels, p, groups, prevalence),
        "calibration_intercept_slope": calibration_diagnostic(labels, p),
        "reliability": [
            {"prediction": float(t), "observed": float(f)}
            for t, f in zip(pred, actual, strict=True)
        ],
        "selective": risk_coverage(labels, p, distance, cal_dist, 0.5),
    }
    scored = frame[["row", "col", "x", "y", "target"]].copy()
    scored["block"] = groups
    scored["model_score"] = scores
    scored["terrain_score"] = raw[HEURISTIC]
    scored["distance"] = distance
    # Diagnostic calibration scores are not published as operational probabilities.
    scored["calibration_score_for_audit"] = p
    sample = np.argmin(np.linalg.norm(x - center, axis=1))
    result["local_explanation"] = additive_explanation(main_model, x[sample], FULL) | {
        "row": int(frame.iloc[sample].row),
        "col": int(frame.iloc[sample].col),
    }
    return result, scored


def event_frame(root, key, details, original, refs, relative):
    item = details["observations"][key]
    table = pd.read_parquet(approved_artifact(refs, item["table"], details["outputs"]))
    if item["region"] == "dadu":
        known = original[["row", "col", *FULL]].drop_duplicates(["row", "col"])
        result = table.merge(known, on=["row", "col"], validate="one_to_one")
        result["relative_elevation_m"] = relative[result.row, result.col]
    else:
        quality = read_json(root / "data/processed/quality.json")
        cfg = quality["config"] | {"bbox": atlas.LARKANA}
        parent, _ = grid.pilot_grid(cfg)
        entries = read_json(root / "data/raw/registry.json")
        assets = [raw_path(root, k, entries) for k in entries if k.startswith("dem_")]
        derived = features.terrain(assets, parent)
        result = table.assign(
            **{k: derived[i, table.row, table.col] for i, k in enumerate(TERRAIN)}
        )
    return safe_labels(result)


def same_cell_contrast(before, after, draws=999):
    paired = before.merge(
        after, on=["row", "col"], suffixes=("_2022", "_external"), validate="one_to_one"
    )
    size = len(paired)
    groups = np.asarray(paired.block_2022)
    if not size or min(paired.target_2022.nunique(), paired.target_external.nunique()) < 2:
        return {
            "status": "Insufficient evidence",
            "n": size,
            "reason": "Common eligible support lacks both labels",
        }

    def statistic(i):
        a, b = paired.target_2022.to_numpy()[i], paired.target_external.to_numpy()[i]
        if min(len(np.unique(a)), len(np.unique(b))) < 2:
            return None
        s1, s2 = paired.model_score_2022.to_numpy()[i], paired.model_score_external.to_numpy()[i]
        v1, v2 = average_precision_score(a, s1), average_precision_score(b, s2)
        return float(v2 - v1), float((v2 - b.mean()) - (v1 - a.mean()))

    point = statistic(np.arange(size))
    unique = np.unique(groups)
    result = {
        "n": size,
        "blocks": len(unique),
        "ap_delta": point[0],
        "ap_lift_delta": point[1],
        "prevalence_2022": float(paired.target_2022.mean()),
        "prevalence_external": float(paired.target_external.mean()),
    }
    sets = [np.flatnonzero(groups == block) for block in unique]
    if (
        len(unique) < 5
        or min(
            sum(bool(np.any(paired[field].to_numpy()[ix] == c)) for ix in sets)
            for field in ("target_2022", "target_external")
            for c in (0, 1)
        )
        < 3
    ):
        return result | {
            "status": "Exploratory",
            "reason": "Too few class-bearing blocks for matched intervals",
        }
    rng = np.random.default_rng(SEED)
    values = [
        statistic(np.concatenate([sets[j] for j in sample]))
        for sample in rng.integers(len(sets), size=(draws, len(sets)))
    ]
    usable = [value for value in values if value is not None]
    if len(usable) < draws * 0.8:
        return result | {
            "status": "Exploratory",
            "reason": "Too many resamples lacked both classes",
        }
    q = np.quantile(usable, [0.025, 0.975], axis=0)
    return result | {
        "status": "Supported",
        "ap_interval": q[:, 0].tolist(),
        "ap_lift_interval": q[:, 1].tolist(),
        "valid_draws": len(usable),
    }


def run_transfer(root: Path):
    refs = atlas.stage_dir(root, "atlas")
    details = read_json(refs / "atlas.json")
    target = atlas.stage_dir(root, "benchmark")
    quality = read_json(root / "data/processed/quality.json")
    if quality["fingerprint"] != details["source_fingerprint"]:
        raise ValueError("Atlas source version changed")
    base_scores = root / "artifacts/holdout_scores.parquet"
    preserved = read_json(root / "research/baseline/manifest.json")
    base_scores = approved_artifact(
        base_scores.parent,
        base_scores.name,
        {base_scores.name: preserved["files"]["artifacts/holdout_scores.parquet"]["sha256"]},
    )
    protocol = root / "research/PROTOCOL_V2.md"
    ticket = atlas.stage_key(
        [
            Path(__file__),
            Path(__file__).with_name("evidence.py"),
            refs / "atlas.json",
            protocol,
            base_scores,
        ],
        {"seed": SEED},
    )
    cached = atlas.valid_cache(target, "benchmark.json", ticket)
    if cached:
        print("Transfer cache verified", flush=True)
        return cached
    print("Fitting transfer models on 2022 development cells", flush=True)
    source = root / "data/processed"
    original = pd.read_parquet(
        approved_artifact(source, "observations.parquet", quality["outputs"])
    )
    original = original[original.date.eq(quality["config"]["primary"])]
    with rio.open(approved_artifact(refs, "dadu-relative-elevation.tif", details["outputs"])) as ds:
        relative = ds.read(1)
    frame = safe_labels(original)
    frame = frame[np.isfinite(frame[list(FULL)]).all(axis=1)].copy()
    frame["relative_elevation_m"] = relative[frame.row, frame.col]
    frozen = pd.read_parquet(base_scores)[["row", "col", "target"]]
    observed = frame.merge(
        frozen, on=["row", "col"], validate="one_to_one", suffixes=("", "_frozen")
    )
    if len(observed) != len(frozen) or not observed.target.eq(observed.target_frozen).all():
        raise ValueError("Frozen 2022 holdout cells or labels changed")
    edge, dev_ids, holdout_ids = models.select_holdout(frame, np.ones(len(frame), dtype=bool))
    test = frame.iloc[holdout_ids].copy()
    if edge != "north" or set(zip(test.row, test.col, strict=True)) != set(
        zip(frozen.row, frozen.col, strict=True)
    ):
        raise ValueError("2022 split differs from the frozen basis")
    dev = frame.iloc[dev_ids].copy()
    xy = dev[["x", "y"]].to_numpy()
    y = dev.target.to_numpy()
    g = models.blocks(dev, 20000)
    fit, cal = separation(y, xy, g)
    train, calib = dev.iloc[fit], dev.iloc[cal]
    train_y = train.target.to_numpy()
    train_xy = train[["x", "y"]].to_numpy()
    groups = models.blocks(train, 20000)
    folds = grouped_splits(train_y, train_xy, groups, 4, 2000)
    prevalence = float(train_y.mean())
    metrics_table = []
    model_dict = {}
    fitted_lite = None
    for name in models.SEARCH:
        names = TERRAIN if name in (HEURISTIC, PREVALENCE) else FULL
        started = time.perf_counter()
        xx = train[list(names)].to_numpy()
        opt, trials = select_candidate(name, xx, train_y, folds, models.SEARCH[name])
        model = models.train(name, opt, xx, train_y)
        model_dict[name] = (model, names)
        metrics_table.append(
            {
                "model": name,
                "configuration": opt,
                "trials": trials,
                "train_tune_seconds": time.perf_counter() - started,
            }
        )
    main = model_dict[LOGISTIC][0]
    cal_x = calib[list(FULL)].to_numpy()
    cal_scores = models.predict(LOGISTIC, main, cal_x)
    cal_model = fit_sigmoid(cal_scores, calib.target.to_numpy())
    center, scale = main[0].mean_, main[0].scale_
    cal_dist = feature_distance(cal_x, center, scale)
    fitted_lite, trials = select_candidate(
        LOGISTIC, train[list(TERRAIN)].to_numpy(), train_y, folds, models.SEARCH[LOGISTIC]
    )
    terrain_model = models.train(LOGISTIC, fitted_lite, train[list(TERRAIN)].to_numpy(), train_y)
    audit = {
        "fingerprint": ticket,
        "atlas_fingerprint": details["fingerprint"],
        "protocol_sha256": sha256(protocol),
        "tests": {},
        "paired_events": {},
        "comparators": metrics_table,
        "calibration_split": {
            "train": len(train),
            "calibration": len(calib),
            "train_groups": len(set(groups)),
            "calibration_groups": len(set(models.blocks(calib, 20000))),
            "buffer_m": 5000,
            "train_prevalence": prevalence,
        },
        "probabilities": "Unsupported",
        "probability_reason": "Reference agreement under limited events and spatial support cannot qualify operational flood probabilities.",
        "standardized_coefficients": dict(zip(FULL, map(float, main[1].coef_[0]), strict=True)),
        "outputs": {},
    }
    split_file = target / "split.parquet"
    split = pd.concat(
        [
            train.assign(role="training"),
            calib.assign(role="calibration"),
            test.assign(role="frozen_2022_holdout"),
        ]
    )
    atlas.store_table(split[["row", "col", "x", "y", "target", "role"]], split_file)
    audit["outputs"][split_file.name] = sha256(split_file)
    baseline, scores = assess_case(
        test, model_dict, main, prevalence, cal_model, center, scale, cal_dist
    )
    audit["tests"]["dadu-aug22"] = baseline
    trial_scores = {"dadu-aug22": scores}
    for key in ("dadu-aug24", "dadu-sep25", "larkana-sep25"):
        item = details["observations"].get(key)
        if item is None:
            audit["tests"][key] = {
                "status": "Insufficient evidence",
                "reason": "No pinned acquisition",
            }
            continue
        print("Evaluating untouched event", key, flush=True)
        validate_event_split(
            {"indus-2022"}, {item["event"]}, quality["config"]["cutoff"], [item["date"]]
        )
        sample = event_frame(root, key, details, original, refs, relative)
        sample = sample[outside_buffer(sample[["x", "y"]].to_numpy(), xy, 5000)]
        if item["region"] != "dadu":
            sample = sample[np.isfinite(sample[list(TERRAIN)]).all(axis=1)]
            criteria = support(sample)
            audit["tests"][key] = {
                "support": criteria,
                "status": "Exploratory" if criteria["qualified"] else "Insufficient evidence",
                "features": "Terrain only",
                "reason": "The Larkana window is outside the pinned rainfall and exposure products.",
            }
            if criteria["qualified"]:
                audit["tests"][key]["metrics"] = {
                    LOGISTIC: metrics(
                        sample.target.to_numpy(),
                        models.predict(LOGISTIC, terrain_model, sample[list(TERRAIN)].to_numpy()),
                        prevalence,
                    ),
                    HEURISTIC: metrics(
                        sample.target.to_numpy(),
                        models.predict(
                            HEURISTIC, model_dict[HEURISTIC][0], sample[list(TERRAIN)].to_numpy()
                        ),
                        prevalence,
                    ),
                }
            continue
        sample = sample[np.isfinite(sample[list(FULL)]).all(axis=1)]
        stats, scored = assess_case(
            sample, model_dict, main, prevalence, cal_model, center, scale, cal_dist
        )
        if key == "dadu-sep25" and stats["status"] == "Supported":
            stats["status"] = "Exploratory"
            stats["reason"] = "Independent episode with a GFM processing-version shift."
        audit["tests"][key] = stats
        if scores is not None and scored is not None:
            trial_scores[key] = scored
            audit["paired_events"][key] = same_cell_contrast(scores, scored)
    common_train = train[np.isfinite(train[list(EXTENDED)]).all(axis=1)]
    common_test = test[np.isfinite(test[list(EXTENDED)]).all(axis=1)]
    ablation = {}
    ay = common_train.target.to_numpy()
    xy2 = common_train[["x", "y"]].to_numpy()
    ablation_folds = grouped_splits(ay, xy2, models.blocks(common_train, 20000), 4, 2000)
    for title, names in (
        ("terrain", TERRAIN),
        ("terrain_rainfall", FULL),
        ("terrain_rainfall_residual", EXTENDED),
    ):
        x = common_train[list(names)].to_numpy()
        opt, trials = select_candidate(LOGISTIC, x, ay, ablation_folds, models.SEARCH[LOGISTIC])
        model = models.train(LOGISTIC, opt, x, ay)
        test_score = models.predict(LOGISTIC, model, common_test[list(names)].to_numpy())
        ablation[title] = {
            "test_n": len(common_test),
            "ap": float(average_precision_score(common_test.target, test_score)),
            "configuration": opt,
            "development_trials": trials,
        }
    audit["ablation"] = ablation
    try:
        audit["nested_training_validation"] = nested_diagnostic(train, FULL)
    except ValueError as err:
        audit["nested_training_validation"] = {
            "status": "Insufficient evidence",
            "reason": str(err),
        }
    for key, table in trial_scores.items():
        if table is None:
            continue
        filename = f"scores-{key}.parquet"
        atlas.store_table(table, target / filename)
        audit["outputs"][filename] = sha256(target / filename)
    write_json(target / "benchmark.json", audit)
    return audit
