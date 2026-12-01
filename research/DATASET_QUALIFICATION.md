# Dataset qualification and regional design

## Scope

The existing Dadu–Manchar footprint uses the original 250 m equal-area grid and 25 m observation pixels. The Larkana floodplain test window, 67.98–68.42° E and 27.31–27.72° N, has native elevation coverage but sits north of the pinned rainfall and exposure products. Its model therefore uses terrain alone. A Larkana observation from the same 2025 episode does not increase the episode count.

The catalogue was queried over September 2022, August–September 2024, September 2025, and the Larkana window. Product bboxes were used to discover scenes, not to infer valid observation coverage. Candidate acquisition UTC times were fixed in the protocol before transfer fitting. All accepted raster assets require a checksum and the complete flood, exclusion, reference water and advisory bundle.

- **2022 archive:** Sentinel-1 C-band SAR, GFM v3.1.0, nominal 20 m. August 30 is the frozen training and geographic-holdout scene. The 6 September slice remains unsuitable. The 11 September alternate is a same-episode change candidate.
- **2024 archive:** 31 August 01:25:51 UTC, GFM v3.1.0, same Dadu tile and matching approximate overpass geometry. Sindh PDMA documents the monsoon emergency. Treat the scene as a separate season and episode, with no effect on fitting.
- **2025 GFM:** 7 September 01:25:43 UTC, GFM v4.0.0. Dadu and Larkana use neighbouring output tiles from the same slice. Pakistan NDMA documents downstream flooding, including Dadu. The v4 algorithm upgrade makes comparisons exploratory across versions. The common codes for dry, mapped flood, reference water, and no observation must validate against actual bytes before use.

[PDMA 2024 situation reports](https://pdma.gos.pk/monsoon-2024-situation-reports/) · [NDMA 2025 hydrological assessment](https://www.ndma.gov.pk/storage/publications/November2025/FweqUWhEX19cob8DvM4L.pdf) · [EODC catalogue and download method](https://docs.eodc.eu/tutorials/download_gfm_python.html) · [GFM v4 update](https://global-flood.emergency.copernicus.eu/news/208-major-update-of-the-cems-global-flood-monitoring-released/) · [GFM attribution terms](https://global-flood.emergency.copernicus.eu/terms-of-service/)

## Candidates outside the primary benchmark

| Candidate | Qualification decision |
|---|---|
| Global Flood Database 2010, 2011 or 2014 candidate episodes | MODIS event composites cover 2000–2018 and include clear-view and permanent-water bands. The temporal support, effective sensor resolution and feature availability differ from the single-date GFM target. In particular the 2022 predictor vintage cannot be replayed as prospective for earlier episodes. Archive-level availability verified. Individual pilot masks remain unqualified. |
| UNOSAT August 2022 | Product 3348 is a 31 August Sentinel-2 preliminary surface-water assessment. The date and sensor differ. The release does not establish a common qualified dry/unknown mask with the 30 August GFM slice. Use for context only. |
| CEMS Rapid Mapping and NASA | CEMS Rapid Mapping areas of interest differ in dates and support. Available catalogues are useful for later external comparison. This release qualifies only scenes with matching grid, date semantics and support checks. |
| Jacobabad and Qambar Shahdadkot | Candidate northern floodplain. The bounded Larkana test fulfils a tractable second spatial window. Jacobabad and Qambar remain outside the qualified analytical footprint. |
| Roads, schools, settlements, health facilities | Current OSM extracts are available under ODbL. This release does not establish historical snapshot completeness, location accuracy or impact labels. No infrastructure exposure output is released. |

[Global Flood Database](https://developers.google.com/earth-engine/datasets/catalog/GLOBAL_FLOOD_DB_MODIS_EVENTS_V1) · [UNOSAT 3348](https://unosat.org/products/3348) · [CEMS Rapid Mapping](https://mapping.emergency.copernicus.eu/activations/EMSR629/) · [OSM copyright and licence](https://www.openstreetmap.org/copyright)

Observation qualification is distinct from model qualification. A scene can support mapped historical extent yet have insufficient labels or spatial groups for transfer metrics. The atlas records reliable observed area, class areas, coverage score, and withheld reasons.
