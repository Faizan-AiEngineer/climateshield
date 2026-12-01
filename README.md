# ClimateShield — Geospatial Climate Risk & Disaster Intelligence Platform

ClimateShield is an open-source research platform for historical flood analysis in Sindh, Pakistan. It maps Sentinel-1-derived inundation, estimates overlap with population and cropland inventories, and evaluates how susceptibility models transfer across geography and flood episodes. A local Streamlit dashboard presents the verified outputs and their limits. It includes an interactive flood atlas, fixed-inventory exposure views, and cross-event model comparison.

![ClimateShield executive overview with the 30 August 2022 flood map](docs/screenshots/release-overview.png)

[Application gallery](docs/SCREENSHOTS.md) · [Research case study and releases](https://github.com/Faizan-AiEngineer/climateshield/releases) · [Engineering handover](HANDOVER.md)

## Findings

- **Historical extent.** The 30 August 2022 observation mapped **539.8 km²** of inundation on a **9,427 km²** pilot with **46.8%** reliable observed land. The 11 September observation supports change analysis on **4,160.5 km²** of shared observed land. The 6 September observation remains withheld.
- **Exposure.** August inundation intersected an estimated **80,390 modelled residents** and **417.1 km²** of mapped cropland. Later results use fixed WorldPop 2022 and ESA WorldCover 2021 inventories. These are overlap estimates. They do not measure damage, displacement or people present at the time.
- **Transfer.** On the independent 2024 Dadu episode, the terrain heuristic scored **0.241 average precision**, the 2022-trained logistic model **0.088**, and the prevalence baseline **0.058**. The paired spatial interval crossed zero. Calibration did not support numeric flood probabilities.

Use the platform for retrospective research. It does not issue operational forecasts or response recommendations.

## Reproduce locally

The verified environment is Windows with Python 3.13. Raw provider files and generated artifacts are acquired or rebuilt locally. The data-acquisition stages need internet access and do not require a paid account.

```powershell
. ./scripts-env.ps1
py -3.13 -m venv .venv
$ClimateShieldPython = './.venv/Scripts/python.exe'
& $ClimateShieldPython -m pip install --only-binary=:all: -r requirements-lock.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }

$ClimateShieldStages = @(
    'acquire', 'prepare', 'benchmark', 'expose', 'report',
    'v2-acquire', 'v2-atlas', 'v2-benchmark', 'v2-exposure', 'v2-report'
)
foreach ($Stage in $ClimateShieldStages) {
    & $ClimateShieldPython -m climateshield $Stage
    if ($LASTEXITCODE -ne 0) { throw "Stage failed: $Stage" }
}

& $ClimateShieldPython -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 --server.port 8504 --browser.gatherUsageStats false
```

Open [localhost on port 8504](http://127.0.0.1:8504). See the [reproduction guide](research/REPRODUCIBILITY_V2.md) for pinned inputs, replay checks and provider-change handling. The original `v1.0.0` and `v2.0.0` tags preserve the prior reports, protocols and evidence. The installed distribution and Python import retain `climateshield-ai` and `climateshield` respectively for compatibility.

## Research and engineering

| Topic | Reference |
| --- | --- |
| Observation definitions, source quality and attribution | [Data sources](DATA_SOURCES.md) and [dataset qualification](research/DATASET_QUALIFICATION.md) |
| Validation design and negative results | [Frozen protocol](research/PROTOCOL_V2.md), [benchmarks](research/BENCHMARKS_V2.md) and [multi-event validation](research/MULTI_EVENT_VALIDATION.md) |
| Exposure assumptions | [Exposure methods and sensitivity](research/EXPOSURE_V2.md) |
| Architecture and quality checks | [Architecture](ARCHITECTURE.md), [handover](HANDOVER.md) and [security](SECURITY.md) |
| Interpretation and future validation | [Model card](MODEL_CARD.md), [limitations](LIMITATIONS.md) and [manuscript outline](research/MANUSCRIPT_V2.md) |

Run `ruff check app src tests` and `python -m pytest -q` in the pinned environment. Tests that require verified real-data artifacts skip in a fresh checkout until those artifacts have been built.

## Licence and credit

Project code is available under the [MIT licence](LICENSE). Provider terms apply to third-party data and derived material. See [data sources and attribution](DATA_SOURCES.md) and the [citation metadata](CITATION.cff). AI assistance was used in software development and documentation. The reported maps and statistics were generated from pinned provider data by the checked pipeline.
