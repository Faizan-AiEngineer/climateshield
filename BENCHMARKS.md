# Benchmark results

The 30 August 2022 target is mapped GFM inundation on the fixed 250 m grid. The [frozen protocol](docs/PROTOCOL.md) reserved the north edge and grouped by 20 km blocks. The final data run used four DEM tiles and all 17 pinned assets.

- Development contained 39,478 cells across 19 groups. Development prevalence was 10.26%.
- The contiguous holdout contained 6,968 eligible cells across 10 groups. Holdout prevalence was 21.31%.
- Model selection used development out-of-fold average precision. The final selected logistic regression used terrain and rainfall.

| Model | Terrain AP | Terrain and rainfall AP | Terrain and rainfall Brier skill |
|---|---:|---:|---:|
| Prevalence | 0.2131 | 0.2131 | 0.0000 |
| Terrain heuristic | 0.3930 | 0.3930 | 0.0478 |
| Logistic regression | 0.3733 | 0.4129 | 0.1194 |
| Random Forest | 0.3489 | 0.3178 | 0.0498 |
| Histogram Gradient Boosting | 0.3538 | 0.2887 | −0.2847 |

Average precision measures ranking. The selected model's gain over holdout prevalence was 0.200 with a paired spatial block 95% interval of approximately 0.056 to 0.338. Its gain over the much stronger terrain heuristic was about 0.020 in this evaluation. The study does not establish a reliable gain over that heuristic. The more flexible tree models underperformed the selected logistic model on the separated area.

Sigmoid calibration retained AP 0.4129 and yielded ROC-AUC 0.7049, Brier score 0.1565 and Brier skill 0.1301. The block interval for calibrated Brier skill was approximately −0.0004 to 0.3019. At the fixed 0.5 score convention, precision was 0.7183, recall 0.1030, F1 0.1802, balanced accuracy 0.5460 and IoU 0.0990. The confusion matrix was 5,423 true negatives, 60 false positives, 1,332 false negatives and 153 true positives. The low recall matters for any interpretation of the thresholded result. The application withholds numeric flood probabilities.

On development cells, the selected settings scored 0.2991 under 10 km blocks, 0.2786 under 20 km blocks, 0.2350 under 30 km blocks and 0.3032 under random splits. These are development diagnostics. The geographic holdout remains the primary test. Full metrics, configuration trials, grouped uncertainty, calibration bins, within-block permutation results and artifact checksums are recorded in the generated benchmark JSON.
