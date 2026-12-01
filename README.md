# ClimateShield AI v2.0.0

ClimateShield AI examines historical inundation in Sindh, Pakistan. The reproducible pipeline qualifies satellite observations, measures fixed-inventory overlap, and tests how models transfer across geography and separate flood episodes. The Streamlit app reads verified local artifacts.

- **Historical atlas.** Six acquisitions in two regions, coverage and exclusion maps, and a 2022 comparison on common observed land.
- **Transfer and reliability.** A frozen 2022 geographic retest, a same-version 2024 independent episode, and exploratory 2025 tests. The stronger 2024 terrain heuristic is an important result. Numeric flood probabilities are withheld.
- **Exposure.** Population and cropland overlap with strict and advisory-inclusive masks, district reconciliation, and explicit inventory vintages.
- **Reports.** Three-page research case study, analytical data exports, and original v1 evidence.

[Handover](HANDOVER.md) · [Scientific review](research/CRITICAL_REVIEW.md) · [Dataset qualification](research/DATASET_QUALIFICATION.md) · [Transfer validation](research/MULTI_EVENT_VALIDATION.md) · [Reproduction package](research/REPRODUCIBILITY_V2.md) · [Screenshots](docs/SCREENSHOTS_V2.md)

## Run locally

Use Python 3.13 and the [pinned dependency lock](requirements-lock.txt). Rebuild verified v1 inputs if absent, then run the v2 stages from the repository root.

```powershell
. ./scripts-env.ps1
foreach ($Stage in 'v2-acquire','v2-atlas','v2-benchmark','v2-exposure','v2-report') {
  & .venv/Scripts/python.exe -m climateshield $Stage
  if ($LASTEXITCODE -ne 0) { break }
}
& .venv/Scripts/python.exe -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 --server.port 8504 --browser.gatherUsageStats false
```

Open [localhost on port 8504](http://127.0.0.1:8504). The code is MIT-licensed. Provider terms cover the input data and derived material. The research application has no operational forecasting workflow.
