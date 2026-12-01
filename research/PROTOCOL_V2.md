# Frozen v2 evaluation protocol

The primary question is whether a model fitted to 2022 development cells retains ranking skill on the untouched part of the August 2024 Sindh flood observation. Secondary questions concern the increment over a terrain heuristic, transfer to the 2025 Indus episode, and whether feature-distance abstention reduces error. No external model predictions or outcome-based model choices were inspected before writing these rules.

## Observations and qualification

- Use Copernicus GFM single Sentinel-1 slices at 01:25:51 UTC on 30 August 2022, 11 September 2022, and 31 August 2024. The shared orbit geometry and v3.1.0 archive version make the 2024 Dadu scene the primary independent-event candidate.
- Use the 7 September 2025 01:25:43 UTC Dadu and Larkana tiles as secondary checks. This independently documented episode uses GFM v4.0.0, so version changes confound event and geographic differences. The two 2025 windows are part of one episode.
- Require complete four-layer provenance, co-registration, supported mask codes, positive pilot overlap, and at least 200 qualified flood and 200 dry cells for a model comparison. Report actual land support; require at least four 20 km blocks for transfer estimates. Block intervals require five blocks and three class-bearing blocks for each class.
- The historical v1 north holdout is a comparability check with known results. Freeze its original cell IDs. The independent Dadu transfer excludes all cells within 5 km of the entire 2022 development footprint, including calibration data. A separate common-support comparison evaluates both episodes on the intersection with the frozen 2022 north holdout. A Larkana transfer may use terrain-only features if the real spatial footprint and both labels qualify. Do not pool year, region or sensor versions.
- Label construction follows 90% reliable observed land, at least 50% mapped flood for positives, and at most 5% for dry. Unknown, excluded, mixed and normal-water cells are ineligible. Report observed classes separately at 25 m.

## Training, calibration and uncertainty

Use only 2022 historical development observations and predictors measured before 1 June 2022. Preserve elevation, slope, curvature, local relief and the CHIRPS normal. Investigate a 9×9-cell elevation residual with full-neighbourhood support and no fill at edges. This is a local terrain descriptor and does not model drainage or inundation depth.

Separate a fixed four-fold group partition for calibration and purge training points within 5 km of it. Use four spatial training folds where feasible, with 2 km cross-fold purging. Report a three-fold nested logistic feature and regularization sensitivity check on 2022 training only, if both classes and all folds remain viable. Compare prevalence, terrain heuristic, logistic regression (C in 0.1 and 1.0), Random Forest and histogram gradient boosting. Freeze all model choices using development outcomes. The temporal-transfer main comparator is the development-selected logistic terrain-plus-rainfall candidate, even when another model does better. The narrower feature sets have separate common-sample ablation checks.

Evaluate raw AP, prevalence, AUC, Brier score and Brier skill versus training prevalence. Compare models on identical rows using paired whole-block bootstrap, seed 427. Resample whole 20 km blocks for the calibrated Brier-skill interval against training prevalence. Report selected-minus-heuristic and matched episode contrasts. Fit sigmoid calibration on disjoint calibration groups only. Intercept and slope on evaluation data are diagnostics. Continue withholding numeric flood probabilities. Use calibration-derived distance cuts for selective prediction, report actual retention, flood-class retention, Brier score and balanced error, and withhold causal statements about the effects of abstention.

## Exposure and interpretation

The historical target is mapped water beyond reference water under the stated support. Exposure uses a fixed 2022 population and 2021 cropland inventory for cross-date comparability. Later overlaps are explicitly fixed-inventory scenarios. No damage, infrastructure impacts or official response recommendation is inferred. Areas with unavailable evidence receive explicit reasons. Within-episode union or transition statistics always retain observation dates and common valid denominators.

Measures of transfer rely on observed GFM labels, which have spatially structured retrieval errors. A result on one independent episode is useful evidence under this protocol. A large generalization claim would require additional genuinely independent flood episodes, label sources and geography.

