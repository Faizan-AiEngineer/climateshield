# Transfer benchmark and uncertainty

## Preserved comparison basis

The v1 north holdout uses 6,968 frozen cells. The v2 geographic retest uses those same evaluated cells, but v2 separates buffered calibration and selects configurations on mean within-fold AP. The v1 and v2 fit sets therefore differ. The change from 0.4129 to 0.4105 is a protocol comparison, not evidence of degradation under an identical model fit. [Frozen v2 protocol](PROTOCOL_V2.md)

## Evaluation results

All methods within each row are evaluated on identical qualified cells. AP is average precision. The prevalence predictor's AP equals the observed event rate. Versions and coverage differ across some rows.

| Evaluation | Cells | Logistic AP | Terrain heuristic AP | Prevalence AP | Random forest AP | Histogram boosting AP |
|---|---:|---:|---:|---:|---:|---:|
| Dadu 2022 frozen north | 6,968 | 0.4105 | 0.3729 | 0.2131 | 0.3004 | 0.2867 |
| Dadu 2024 untouched episode, v3.1.0 | 18,037 | 0.0884 | 0.2408 | 0.0577 | 0.0687 | 0.0813 |
| Dadu 2025 untouched episode, v4.0.0 | 17,036 | 0.0217 | 0.0141 | 0.0195 | 0.0555 | 0.0507 |
| Larkana 2025 terrain-only transfer, v4.0.0 | 20,709 | 0.0084 | 0.0082 | 0.0141 | — | — |

The 2024 same-version episode has 1,040 eligible flood cells and 14 populated blocks after excluding 2022 development and its 5 km buffer. The terrain heuristic substantially outscored logistic regression there. The paired logistic-minus-heuristic interval is broad and crosses zero (point −0.1524, 95% interval −0.4249 to +0.0731). The 2022 v2 paired comparison also crosses zero (point +0.0376, interval −0.0301 to +0.2250). The 2025 Dadu model-version shift makes its between-event interpretation exploratory. The Larkana point estimates both fall below prevalence. Additional independent regions and episodes are required.

## Common cells across episodes

On 6,443 cells eligible both in the frozen 2022 north and in Dadu 2024, logistic AP dropped by 0.3073. The paired block interval was −0.4374 to −0.0840. Prevalence also changed from 16.79% to 1.91%. After subtracting each episode's prevalence AP, the lift drop was 0.1584 with interval −0.2755 to +0.0113. The raw AP decline on matched geography is clear, but the evidence for a prevalence-adjusted decline does not exclude zero. Subtracting prevalence is a descriptive comparison and does not fully standardize AP.

Dadu 2025 shared 6,325 cells with the 2022 north. The change in AP lift was −0.2083 with interval −0.3516 to −0.0145. Event dynamics, GFM version change and rare-event sampling limit interpretation.

## Calibration and abstention

A 5 km purge separates **14,319 fitting records** from **15,368 calibration records**. Sigmoid calibration uses the latter only. The resulting scores assess agreement with a satellite reference. Numeric flood probabilities remain withheld. The 2024 diagnostic Brier skill was −0.174 with a block interval of approximately −0.718 to +0.238. The generated benchmark records Brier-skill intervals, calibration diagnostic intercepts/slopes and reliability bins for supported Dadu evaluations.

On Dadu 2024, the 90% calibration target retained 72.3% of test cells and 67.2% of flood cells. Brier error fell from 0.0786 to 0.0690, while balanced error rose from 0.4975 to 0.5005. The 75% rule retained 38.7% of cells with balanced error 0.5000. This experiment does not show that abstention improves flood classification. Fewer positives and changes in which cases remain can make a retained-set metric look better.

## Feature and split sensitivity

On 6,673 common retest cells, logistic AP was 0.3595 with terrain, 0.4151 with terrain and rainfall, and 0.4537 with the 2.25 km elevation residual added. This is an ablation on the already known 2022 north, so the residual is exploratory. It did not select the independent-event comparator. The nested development diagnostic was withheld because a spatially purged fold lacked both classes. There is no fallback to random training validation.
