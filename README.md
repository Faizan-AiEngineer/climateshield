# ClimateShield AI

ClimateShield AI is a local, reproducible research platform for the 2022 floods around Dadu and Manchar Lake, Sindh. It combines satellite-observed flood extent with population and land-cover estimates, evaluates susceptibility rankings on separated spatial blocks, and explains when the evidence cannot support an output.

- The historical workspace maps the flood fraction among reliably observed land. It preserves masks for reference water, exclusion, advisory flags and unobserved locations.
- The exposure workspaces overlay the strict flood footprint with WorldPop and WorldCover. District estimates describe the part of each district inside observable pilot coverage.
- The model laboratory compares five methods under a frozen protocol. It displays calibration diagnostics and withholds numeric flood probabilities.
- The application serves precomputed artifacts. It runs locally and supports PDF, CSV, JSON, GeoJSON and GeoTIFF downloads.

See the [case study](CASE_STUDY.md), [benchmark](BENCHMARKS.md), [sources](DATA_SOURCES.md), and [screenshot gallery](docs/SCREENSHOTS.md). This is a historical engineering case study. Emergency decisions require authoritative guidance.

## Run locally

Windows PowerShell with Python 3.13 and Git. Run from the repository root.

```powershell
. ./scripts-env.ps1
python -m venv .venv
& .venv/Scripts/python.exe -m pip install --only-binary=:all: -r requirements-lock.txt
foreach ($Stage in 'acquire','prepare','benchmark','expose','report') {
  & .venv/Scripts/python.exe -m climateshield $Stage
  if ($LASTEXITCODE -ne 0) { break }
}
& .venv/Scripts/python.exe -m streamlit run app/streamlit_app.py --server.address 127.0.0.1 --server.port 8503 --browser.gatherUsageStats false
```

Open [localhost on port 8503](http://127.0.0.1:8503). The `acquire` stage uses free public endpoints with pinned checksums. See [reproduction details](REPRODUCIBILITY.md) for network recovery, versioned artifacts and data terms.

Code is MIT-licensed. Provider terms cover data and derived materials independently of the code licence.
