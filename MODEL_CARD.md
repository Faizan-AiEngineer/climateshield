# v2 model card

## Model and intended use

Regularized logistic regression uses 2022 terrain and CHIRPS-derived rainfall climatology. It preserves an interpretable comparator while the benchmark also measures prevalence, the terrain heuristic, Random Forest and histogram gradient boosting. Its target is historical GFM-mapped inundation conditional on eligible observed pixels.

The research output is a relative score and an explicit applicability assessment. A geographic view and acquisition status identify withheld and unsupported evidence. Numeric flood probabilities are withheld.

## Training and evaluation

2022 fitting and calibration use disjoint groups with a 5 km purge. Configuration selection uses mean within-fold AP and 2 km training-fold purges. The 2022 north holdout has known v1 results and is kept for retest. The 2024 and 2025 independent episodes did not contribute to fitting. Same-version Dadu 2024 is the primary transfer test, and the 2025 version shift and terrain-only Larkana run are exploratory.

| Case | Logistic AP | Terrain heuristic AP | Notes |
|---|---:|---:|---|
| Dadu 2022 north | 0.4105 | 0.3729 | 6,968 frozen cells |
| Dadu 2024 | 0.0884 | 0.2408 | 18,037 spatially eligible cells |
| Dadu 2025 | 0.0217 | 0.0141 | 17,036 cells and GFM shift |
| Larkana 2025 | 0.0084 | 0.0082 | 20,709 terrain-only cells |

The 2024 calibrated Brier skill is −0.174, with a block interval of approximately −0.718 to +0.238. The model does not have sufficient calibration evidence for calibrated probabilities. Distance-based abstention did not improve 2024 balanced error in the fixed trial. The [benchmark](research/BENCHMARKS_V2.md) provides paired comparisons and interpretation.

## Refusals and limitations

The atlas withholds unsupported cells and dates. Local model contributions show how standardized predictors enter fitted log-odds and do not describe causes. There is no calibrated geographic generalization beyond these regional and episode tests. The Dadu trained model underperforms the simpler heuristic on the primary external scene. Wider use requires independent reference labels, more episodes, geographic validation and externally assessed calibration.
