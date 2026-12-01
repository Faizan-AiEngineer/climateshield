# v1.0.0 versus v2.0.0

| Dimension | v1.0.0 | v2.0.0 |
|---|---|---|
| Pinned source assets | 17 | Original 17 preserved. 16 additional references across four acquired bundles, with reused identical tiles where verified. |
| Episodes and regions | One 2022 episode, Dadu | 2022 plus 2024 same-version external test and 2025 exploratory version shift. Dadu and a Larkana window. |
| Reliable observation coverage | 46.8% on August 30. September 6 unavailable. | Same baseline; 50.7% on 11 September 2022, 52.7% on 31 August 2024, 49.2% on 7 September 2025 in Dadu and 76.9% in the Larkana window. |
| Historical comparison | Withheld for original September acquisition | August-to-11-September report on 4,160.5 km² shared observed land, plus a multi-date union with dates labelled |
| Feature evidence | Terrain and rainfall | Adds exploratory local elevation residual with full-neighbourhood support |
| Geographic test | Logistic 0.4129, heuristic 0.3930, prevalence 0.2131 AP | Same 6,968 test cells; new fitting/calibration procedure. Logistic 0.4105, heuristic 0.3729, prevalence 0.2131. |
| Strong baseline inference | Point gain only | Reanalysis of v1 finds paired +0.0199, interval −0.0243 to +0.1912. No reliable superiority. |
| Transfer | Unavailable | Same-version 2024 logistic AP 0.0884, heuristic 0.2408 and prevalence 0.0577. Models, cells and prevalences vary across events. |
| Calibration | Withheld, v1 Brier-skill interval crosses zero | Buffered calibration partition, diagnostic intercept and slope, spatial Brier-skill intervals and class retention. Probabilities remain withheld. |
| Exposure | One strict August date and sensitivity | Reconciled fixed inventories for four supported Dadu dates, separate support and advisory variants. Larkana remains unsupported for exposure. |
| Application | Eight verified workspaces, five formats | Historical atlas plus transfer and reliability. Five formats with additional v2 PDF, JSON and CSV files. |
| Test and security scope | 20 tests; 76 dependency packages; no reported advisories or secrets | 36 tests passed. The dependency audit found no known vulnerabilities in 76 packages, and the reviewed source scan found no credentials. Hosted CI and Docker remain unverified. |
| Cold preparation | Approximately 22 s, 667 MiB sampled; two observations | Approximately 36 s, 748 MiB sampled; six acquisitions and derived geography. Scope is larger. |
| Training/evaluation runtime | About 94 s measured for the final v1 benchmark | About 51 s measured for v2 transfer, with different training support and configuration structure. Direct speed comparison is not controlled. |
| Exposure runtime | Approximately 18 s at v1 release | Approximately 96 s on four Dadu acquisition scenarios. Cached v2 exposure checks complete in well under a second, excluding process startup. |
| Data-foundation storage | Approximately 196 MiB raw | 224 MiB of pinned raw data, including the bounded SAR archive addition. The local workspace with environments and caches occupied about 2.5 GiB at measurement. |
| Research readiness | Historical engineering case study | Stronger methods case study with a negative external transfer result. Independent reference labels and additional episodes remain necessary for a broader preprint. |

Raw average precision depends on prevalence. Compare models within the same evaluation frame and read paired intervals in [the benchmark](BENCHMARKS_V2.md).
