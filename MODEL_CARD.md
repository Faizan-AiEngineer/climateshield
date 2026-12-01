# Model card

**Model.** Regularized logistic regression, selected from a prevalence predictor, terrain heuristic, logistic regression, Random Forest and histogram gradient boosting. Standardization and parameter selection used development folds only. Inputs are elevation, slope, curvature, local relief and pre-2022 monsoon rainfall normal.

**Target and intended uses.** Rank relative agreement with mapped GFM inundation on 30 August 2022 within the supported pilot. Use the results for historical research and benchmark discussion. Numeric flood probabilities are withheld. Each displayed score carries a support check for missing predictors, range extrapolation and inadequate observation coverage.

**Evaluation.** AP 0.4129 on 6,968 eligible north-edge cells versus prevalence AP 0.2131 and terrain heuristic AP 0.3930. Sigmoid calibration gave Brier skill 0.1301 with a block interval crossing zero. Precision 0.7183 and recall 0.1030 at the prespecified score threshold describe the observed reference labels. See [BENCHMARKS.md](BENCHMARKS.md).

**Limitations and oversight.** Optical or field validation did not establish the reference errors in this pilot. Cross-event transfer remains unevaluated. Coarse rainfall can encode spatial location. GFM exclusions change the population of observed cells. Reference agreement and forecast validity are different research questions. The implementation offers a relative ranking inside validated support and an explicit refusal outside it.
