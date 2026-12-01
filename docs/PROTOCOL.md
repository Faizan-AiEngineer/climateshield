# Prespecified 2022 pilot protocol

The pilot examines whether terrain and historical rainfall climatology rank Sentinel-1–derived mapped inundation in geographically held-out parts of Dadu–Manchar. Its target is flood detected by GFM on 30 August 2022. The 6 September acquisition describes the same episode and is reserved for historical comparison. A score calibrated for this sample would estimate agreement with the reference labels within their observed scope.

## Frozen choices

- Use the 250 m equal-area grid, 1 June 2022 predictor cutoff, and a single row per primary observation cell.
- A model label requires at least 90% reliable observed land. Positive cells have at least 50% mapped flood within reliable land. Dry cells have at most 5%. Exclude mixed, reference-water, missing, and flagged cells from model fitting.
- Use elevation, slope, curvature, and within-cell relief. Test addition of 1991–2020 June–September CHIRPS climatology. These covariates describe conditions before the cutoff. Withhold recent land cover, imagery, exposure inputs, and all target-derived variables.
- Try the north, west, east, and south contiguous edges in that order. Each edge holdout is the outer 20 km of the approved grid, buffered by a 5 km training exclusion strip. Use the first viable edge with at least 200 cells of each class on both sides and at least four distinct observed 20 km blocks on the holdout side. Viability checks see labels only and precede model fitting.
- Tune within development observations using grouped folds of approximately 20 km, with a fixed grid origin. Use 10 and 30 km groupings as sensitivities. Additional random validation is diagnostic.
- Compare prevalence, a low-elevation and low-slope rank heuristic, regularized logistic regression, Random Forest, and histogram gradient boosting. No more than two hyperparameter configurations per trainable model per feature set. Pick by development average precision. All test metrics use the same natural, unbalanced holdout.
- Train a sigmoid on development out-of-fold scores for the development-selected candidate. Use holdout calibration curves and Brier skill versus development prevalence. Never expose numeric probabilities unless separated validation and block intervals support positive Brier skill and calibration. Publication of a relative score requires positive paired average-precision skill versus prevalence with supported uncertainty.
- Compute 95% percentile intervals by drawing whole 20 km holdout blocks with replacement, paired across models. Require at least five populated blocks with both classes represented in at least three blocks each for intervals. Report variation and support when this requirement fails.
- Report average precision, ROC-AUC, precision, recall, F1, balanced accuracy, Brier score and skill, confusion matrix, and IoU at a 0.5 score threshold. This threshold is a comparison convention and is independent of the flood-fraction label threshold.
- Hypotheses: terrain improves withheld ranking over prevalence, random diagnostic estimates exceed spatial estimates, and rainfall contributes limited local skill at this scale. Negative and inconclusive results remain part of the record.

If spatial support fails, the project delivers observation and exposure products with the model workspace explaining why predictions are unavailable. Changes to the protocol after holdout inspection are exploratory and must be recorded.
