# Data sources and attribution

The [pinned source manifest](configs/sources.json) records each asset, original resolution, version, license terms, provenance, native coverage and SHA-256. Downloaded and clipped bytes remain in the ignored local registry.

| Source | Used version and scale | Conditions |
|---|---|---|
| [Copernicus GFM](https://stac.eodc.eu/api/v1/collections/GFM) | GFM v3.1.0 archive V02, 20 m. Sentinel-1 slices at 01:25:51 UTC on 30 Aug and 01:17:59 UTC on 6 Sep 2022 | Credit Copernicus Emergency Management Service, Global Flood Monitoring. See [CEMS terms](https://global-flood.emergency.copernicus.eu/terms-of-service/). |
| [Copernicus GLO-30](https://registry.opendata.aws/copernicus-dem/) | Four public DGED 2021_1 tiles, nominal 1 arc-second, EGM2008 height | Attribution and use conditions in the [GLO-30 licence](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM/resources/license/License-COPDEM-30.pdf). |
| [CHIRPS v2](https://www.chc.ucsb.edu/data/chirps) | Monthly final 1991–2020, 0.05°, compact NOAA ERDDAP NetCDF | Public-domain product. Credit UCSB Climate Hazards Center and NOAA SWFSC ERDDAP access. |
| [ESA WorldCover](https://esa-worldcover.org/en/data-access) | 2021 v200, native 10 m windows of two COGs via Microsoft Planetary Computer | CC BY 4.0. ESA WorldCover project 2021. Contains modified Copernicus Sentinel data (2021). |
| [WorldPop](https://doi.org/10.5258/SOTON/WP00839) | Pakistan 2022 Global2 R2025A v1 constrained, nominal 100 m. Native window from [Baobab's losslessly re-encoded COG](https://data-geo.baobabtech.app/worldpop) | CC BY 4.0. Credit WorldPop, University of Southampton, and identify the mirror. Estimates are modelled. |
| [WFP / OCHA COD-AB](https://data.humdata.org/dataset/cod-ab-pak) | ADM2 from [WFP 2022-09-09 feature service](https://services.arcgis.com/Sf0q24s0oDKgX14j/ArcGIS/rest/services/pak_admbnda_adm2_wfp_20220909/FeatureServer), bounded query | CC BY 3.0 IGO catalogue terms. District boundaries are for analysis and imply no official endorsement. |

Elevation processing used Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30.

HydroRIVERS retrieval failed on the tested public links. IMERG, ERA5-Land, raw Sentinel archives, UNOSAT vectors and OSM were feasible candidates with differing eligibility, but are outside the final analytical inputs. The official PDNA supplies case context only.

## v2 additions

The original 17 sources are unchanged. The [v2 pinned manifest](configs/acquisitions-v2.json) adds 16 asset references in four GFM bundles. See [qualification, dates, region bounds and licence terms](research/DATASET_QUALIFICATION.md).
