# Reproducibility package

## Inputs and environment

- Windows Python 3.13 with the exact [environment lock](../requirements-lock.txt).
- Baseline versions, registry and fingerprints are in [the v1 snapshot](baseline/manifest.json) and the Git tag `v1.0.0`.
- [Pinned new acquisitions](../configs/acquisitions-v2.json) provide provider URL, UTC time, GFM version, tiles, country episode, file length, ETag and SHA-256.
- The [v2 protocol](PROTOCOL_V2.md) uses random seed 427 and specifies model, spatial buffer, class support and resampling choices. Stage metadata records PDF generation time, runtime and platform differences. Benchmark runtime fields and PDF metadata naturally vary between replays.

## Commands

With v1 inputs and outputs already prepared, run from the project root.

```powershell
. ./scripts-env.ps1
& .venv/Scripts/python.exe -m pip install --only-binary=:all: -r requirements-lock.txt
foreach ($Stage in 'v2-acquire','v2-atlas','v2-benchmark','v2-exposure','v2-report') {
  & .venv/Scripts/python.exe -m climateshield $Stage
  if ($LASTEXITCODE -ne 0) { break }
}
& .venv/Scripts/python.exe -m pytest -q --basetemp=.local/v2-tests
```

A clean clone should build the legacy inputs first by running the v1 acquisition, preparation and benchmark against the tagged versions and verified configuration. The legacy score column data is fingerprinted before use. The live checkout's legacy run remains in place. A cold v2 replay can reuse SHA-verified raw bytes without copying large rasters. Do not feed v2 outputs back into the v1 baseline.

## Outputs and checks

The runtime JSON log and stage manifests live under `artifacts/v2`. Atlas rasters and per-acquisition Parquet files have stable hashes within the pinned environment. The benchmark persists a frozen `split.parquet`, scored evaluation rows, model comparisons and reasons for withheld results. Exposure is partitioned by acquisition and district in its export. The report stores hashes and varies by generation timestamp. Clean replay compares scientific metrics and artifacts while ignoring run timing.

A fresh remote download is independent of analysis reproducibility. Existing verified bytes are used first. Interrupted EODC downloads are resumable, with expected file size and digest checks before replacement. Original source URLs can fail or change. If a mutable upstream product changes, qualify it as a new revision rather than replacing archived evidence.
