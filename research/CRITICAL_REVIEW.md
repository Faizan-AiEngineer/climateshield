# Phase 7 scientific and engineering audit

## Preserved baseline

Local tag `v1.0.0` points to commit `4030cb52a91673461f2ceec054eb14b171a7bd2a`. The initial Git tree and source, benchmark, exposure, report and audit hashes are in [the baseline manifest](baseline/manifest.json). A fresh output workspace in the separate pinned Windows environment reproduced the original result using hard-linked raw sources. Original benchmark and exposure files stay in place.

## Finding on the terrain baseline

The v1 model's AP advantage over the terrain heuristic was **+0.0199** on the same 6,968 cells. Paired bootstrap over 10 spatial 20 km blocks gave a 95% percentile interval of **−0.0243 to +0.1912**. The 10 km sensitivity also crossed zero, and only four 30 km blocks were available. The data do not establish an improvement over the heuristic. Absolute AP depends on event prevalence and support. [Paired comparison evidence](baseline/paired-terrain-comparison.json)

## Prioritized findings

| Severity | Evidence and implication | v2 treatment |
|---|---|---|
| High | v1 evaluated AP uncertainty against prevalence only. The strong terrain baseline can change the conclusion. | Test on the same geographic and temporal rows with paired block intervals. Keep the exact v1 comparison above. |
| High | v1 accepted any projected CRS with metre units. Putting an arbitrary projected CRS into the configuration could invalidate area estimates. | v2 requires a declared equal-area operation and rejects UTM for area reporting. A regression fixture exercises both. |
| High | v1 compared one known event, and the September slice supplied no land observations. Numeric calibration support cannot follow from grouping dates of that event together. | Separate acquisitions and episodes, enforce predictor cutoff and disjoint episode IDs, qualify dates by four-mask pixels, and evaluate independent events only if both classes and blocks pass. Preserve the September refusal. |
| High | v1's asset readers can be safe on the checked inputs but no generic catalogue contract binds a new date to its GFM slice. | v2 requires the known four named rasters, exact SHA-256, supported mask code domains and a matching timestamped item ID. It rejects misaligned masks. |
| Medium | v1 pooled out-of-fold AP across folds with different prevalences. Model-score ranks across folds can affect it. | v2 selects on mean within-fold AP and retains fold values. Calibration is separated spatially from training. The historic north split is a retest and external episodes remain untouched by training. |
| Medium | Terrain height is a surface model and valid coverage can vary with classification and masks. | v2 adds a full-neighbourhood relative elevation experiment with refusal at edges. Hydrological flow accumulation, wetness and HAND remain unsupported without suitable terrain and catchment preprocessing. |
| Medium | A hypothetical application change could cause an analyst to confuse class agreement, impact or probabilities. | v2 separates coverage, fixed-inventory overlap and relative model evidence. Diagnostics and explanatory associations are explicitly labelled. |
| Low | NOAA's global summary calls the series “monthly averages” and includes a global start date, which can be confused with our query dates. | Verified the actual NetCDF dimensions `360×22×23`, monthly precipitation units `mm/month`, UCSB provenance, NOAA request history and timestamp range January 1991 to December 2020. Annual JJAS totals are averaged across 30 years. No source or period mismatch was found. |

Population conservation and district overlaps were checked against the v1 evidence. v1 labels exclude both permanent and seasonal reference water, invalid exclusion codes, and advisory pixels in strict mode. The reference remains a sensor product with retrieval errors. An independently reproduced computation is separate from independent validation of flood truth.
