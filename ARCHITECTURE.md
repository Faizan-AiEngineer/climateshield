# Architecture

```text
public assets + checksums
    → bounded acquisition and native windows
    → source registry and fixed equal-area preprocessing
    → dated masks, analysis table and quality manifest
    → spatial benchmark and exposure scenarios
    → human-readable PDF, CSV and spatial outputs
    → read-only Streamlit workspaces
```

- `registry.py` verifies identifiers, requests, sizes, signatures and SHA-256. The local registry records actual acquisition timestamps, coverage, attribution and source versions. Native COG windows carry a checksum of the acquired crop.
- `grid.py`, `observations.py`, `boundaries.py` and `features.py` define reproducible alignment, district coverage, target semantics and before-cutoff features. The analysis grid is 250 m and the observation grid is exactly nested at 25 m.
- `processing.py` fingerprints the processing implementation, pilot configuration and input bytes. It reuses outputs only when their checksums still agree. The quality manifest identifies gaps and supplies the grid definition.
- `models.py` separates the frozen holdout from group-aware tuning and calibration. Predictions and reasons for withholding are persisted. UI reads are keyed to the data fingerprint.
- `exposure.py` operates on the fine-grid strict mask, preserving source counts and adding alternative assumptions.
- `report.py` validates fingerprint agreement and renders a documented case study. The Streamlit process contains no training endpoint, download credentials, or HTTP API for arbitrary raster paths.

GeoTIFF is used for masks and features, columnar Parquet for cell-level analysis, CSV for interoperability, and JSON for evidence manifests. The application does not need a database or external basemap. Processing uses bounded windows and one numerical worker. The configuration and manifest schema can be extended for additional pilots after checking regional data comparability.

## v2 acquisition and transfer

The v2 CLI uses a separate artifacts/v2 tree. Pinned GFM bundles flow through the resumable acquisition stage, a partitioned single-timestamp atlas, the buffered transfer benchmark, fixed-vintage inventory overlap and the final research report. Stage fingerprints and output hashes govern cache reuse. The UI serializes mapped evidence and diagnostic scores without launching the pipeline. Git tag v1.0.0 and research/baseline retain the original evidence.
