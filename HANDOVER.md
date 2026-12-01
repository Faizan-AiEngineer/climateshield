# ClimateShield AI v1.0.0 handover

## Overall status

**B. Ready with documented limitations.** The implemented engineering case study, pipeline, local app and exports were verified on Windows. The study does not support an independent-event research preprint. The repository, announcement and manuscript remain local. Release files are staged in Git. This workstation has no configured Git author identity.

The verified server is running at [127.0.0.1:8503](http://127.0.0.1:8503). This is a loopback service for the workstation.

## Phase-by-phase completion

| Phase | Outcome |
|---|---|
| 1. Geospatial data foundation | Pinned and validated 17 real assets across GFM, GLO-30, CHIRPS, WorldCover, WorldPop and WFP boundaries. The 25 m observation grid nests inside the 250 m equal-area analysis grid. |
| 2. Modelling and validation | Executed the frozen protocol on 39,478 development cells and 6,968 north-edge holdout cells. Compared five methods in two feature sets and published supported relative scores with an applicability mask. Numeric flood probabilities are withheld. |
| 3. Exposure and scenarios | Reconciled native-grid population allocation and land-class areas. Reported district and boundary sensitivity, advisory handling, classification thresholds, population allocation and offline relative score thresholds. September exposure and change were withheld. |
| 4. Application | Eight workspaces read validated files. The app includes maps, district and observation controls, exposure and rainfall charts, calibration and relative scores, provenance and exports. |
| 5. Research case study | Produced the frozen benchmark, historical case study, sensitivity analysis, negative findings, manuscript outline and technical interview material. |
| 6. Release verification | Reproduced the pipeline in a clean environment, ran automated and security checks, verified desktop and mobile browser behavior and exports, and rendered both pages of the case-study PDF. |

## Data, geography and methodology

The Dadu–Manchar bounding box spans 67.45–68.40° E and 26.25–27.15° N in Sindh. Processed scope is 9,427.3 km². GFM supplies 20 m archive observations on 30 August and 6 September 2022. Four GLO-30 tiles supply terrain. Monthly CHIRPS v2 supplies a 1991–2020 monsoon normal. ESA WorldCover 2021 v200 and WorldPop Global2 R2025A provide retrospective exposure layers, with WFP/OCHA COD-AB for district summaries. CEMS and DEM products use provider terms, CHIRPS is public-domain, WorldCover and WorldPop use CC BY 4.0, and COD-AB catalogue terms specify CC BY 3.0 IGO. Exact versions, attribution, bounds and hashes are in the [source catalogue](DATA_SOURCES.md) and [pinned manifest](configs/sources.json).

A modular Python CLI separates acquisition, preprocessing, spatial evaluation, exposure and reporting. It uses typed geospatial formats and a tractable local runtime. The Streamlit app uses these outputs without running hydrology, acquisition or training. The [architecture](ARCHITECTURE.md) explains the stages. The [methodology](METHODOLOGY.md) covers classification, spatial resampling, feature availability, population allocation and withholding.

## Scientific results

- The strict August observation has 4,409.1 km² of reliable observed land and 539.8 km² of mapped inundation. This footprint overlaps about 80,390 modelled residents and 417.1 km² of mapped cropland. The population district sum reconciled with the direct whole-area calculation.
- Logistic regression with terrain and climatological rainfall achieved holdout AP 0.4129. Prevalence achieved 0.2131 and the terrain heuristic 0.3930. Random Forest and histogram gradient boosting with rainfall achieved 0.3178 and 0.2887 respectively.
- The selected model's paired block interval for AP improvement over prevalence was about 0.056 to 0.338. Its advantage over the terrain heuristic is a point comparison. Calibrated Brier skill was 0.1301 with an interval crossing zero. Recall at the fixed 0.5 score convention was 0.103.
- The selected September archive slice had no reliable observed land within the pilot. The system withheld comparison and September exposure. Single-event reference agreement does not establish independent-event transfer.

See the [case study](CASE_STUDY.md), [benchmark table](BENCHMARKS.md), [model card](MODEL_CARD.md), and [screenshot gallery](docs/SCREENSHOTS.md).

## Verification and fixes

- The final automated suite passed all 20 tests and covers the registry, timestamps, grid, masks, spatial holdout, evaluation, withholding, population conservation, artifact integrity, PDF metadata and application startup.
- The clean replay reused 17 acquired checksum-verified sources via NTFS hard links, rebuilt 10 processed artifacts with identical hashes, reproduced all 10 benchmark records and four exposure CSV hashes, and generated the PDF and identical map figure. A fresh download of every remote asset was outside this replay.
- Edge 158 rendered all eight workspaces. Browser checks switched dates and districts, loaded charts and refusals, downloaded five export formats, and checked a 390 px viewport. There were no browser errors or unexpected failed requests recorded.
- Ruff and both environment dependency checks passed. The dependency audit checked 76 packages, with no known advisories reported. See [security verification](SECURITY.md).
- The separate [internal critical review](docs/CRITICAL_REVIEW.md) identified catalogue coverage and seasonal-water issues, stale-output weaknesses, and near-zero residue for empty district masks. Corrections and regression coverage are documented in [failure analysis](FAILURE_ANALYSIS.md).

## Resources and reproduction

Representative final local measurements were roughly 22 seconds for preparation, 94 seconds for benchmarking, 18 seconds for exposure and 2 seconds for the report. The largest sampled working set was **667 MiB** during preprocessing. Clean replay benchmark time was 88 seconds. Acquisition is network-dependent. Raw assets occupy about **196 MiB** and processed outputs about **12.4 MiB**. The checkout including the isolated environments, wheel cache and retained evidence is approximately **2.4 GiB**, within the 15 GiB cap. Replay hard links reuse physical source bytes.

```powershell
. ./scripts-env.ps1
& .venv/Scripts/python.exe -m pip install --only-binary=:all: -r requirements-lock.txt
foreach ($Stage in 'acquire','prepare','benchmark','expose','report') {
  & .venv/Scripts/python.exe -m climateshield $Stage
  if ($LASTEXITCODE -ne 0) { break }
}
& .venv/Scripts/python.exe -m pytest --basetemp=.local/pytest -q
```

To start a new session from the repository root when the port is free:

```powershell
. ./scripts-env.ps1
& .venv/Scripts/python.exe -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 --server.port 8503 --browser.gatherUsageStats false
```

## Remaining limitations and next research

The observed source cannot establish full August coverage, September change, event transfer, damage, or operational skill. Model calibration and exposure estimates are conditional on the historical reference and source assumptions. Public source hosts may interrupt transfers, and the clean replay verified cached content. CI and Docker definitions are prepared. Hosted CI and a container build have not been executed.

The next research priority is an independently labelled event and a comparable overlapping reference over a wider geographic test area. Assess whether the simple terrain baseline remains competitive and whether numeric probabilities pass external calibration requirements. The [manuscript outline](research.md) explains why current evidence supports an engineering case study.

## Portfolio deliverables

- [CV bullets, LinkedIn draft, GitHub description and topics](docs/PORTFOLIO.md)
- [Research abstract and manuscript outline](research.md)
- [Technical interview preparation](docs/INTERVIEW.md)
- [Release file scope](docs/RELEASE_FILES.md)
