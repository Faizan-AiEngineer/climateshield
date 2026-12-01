# Data dictionary

| Artifact | Fields |
|---|---|
| `data/raw/registry.json` | Asset identifier, URL, licence, version, CRS, coverage, temporal support, local file, byte length, SHA-256, UTC acquisition timestamp, processing history and limitations |
| `quality.json` | Source and implementation fingerprint, pilot area, grid WKT and affine, class areas and counts by date, feature availability, district overlap, common observed land and output hashes |
| `observation_DATE.tif` | Two 25 m bands, strict and advisory-inclusive. 0 unknown, 1 dry, 2 mapped inundation, 3 reference water, 4 excluded, 5 advisory, 255 file NoData |
| `observations.parquet` | Date, unique row/column key, projected x/y metres, WGS84 lon/lat, observed land fraction, flood fraction within observed land, label and before-cutoff features |
| `features.tif` | Elevation in m, slope in degrees, Laplacian curvature in inverse metres, 50 m within-cell relief in m, June–September rainfall normal in mm. NaN indicates withholding |
| `districts.geojson` | WGS84 clipped ADM2 polygons, WFP district ID and analysis index |
| `change.tif` | 0 no common reliable land, 1 dry both, 2 persistent mapped flood, 3 newly mapped flood, 4 no longer mapped flood |
| `exposure.csv` | Dated district observed area, inundation area, modelled residents and cropland within each footprint. Area in km², population in modelled people |
| `land_cover.csv` | WorldCover code and class, observed and inundated area by district and date |
| `scenarios.csv` | Footprint under a stated alternative, supporting area and potentially exposed WorldPop estimate |
| `benchmark.json` | Protocol checksum, data fingerprint, model and feature settings, split sizes, metrics, calibration, spatial uncertainty, refusals, artifact hashes and failed configurations |
| `relative_scores.parquet` | Row, column, bounded relative score and explicit applicability or withholding reason |
