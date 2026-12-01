# Methodology

See the [frozen evaluation protocol](docs/PROTOCOL.md). This study models agreement with a satellite-derived historical reference and estimates potential exposure within validated observations.

## Geospatial evidence

The Dadu–Manchar rectangle covers 67.45–68.40° E and 26.25–27.15° N. Analysis uses a local Lambert azimuthal equal-area projection in metres. The geographic rectangle is densified before projection. Its 25 m cell-centre mask is aligned exactly to the 250 m analysis grid. Raster alignment is validated before labels are generated.

GFM flood extent, exclusion, reference water and advisory codes are checked before nearest-neighbour reprojection. A pixel is observed land only when an unexcluded valid flood value and complete mask data exist and reference water is absent. The strict mask also removes pixels with advisory flags. Both permanent and seasonal reference water are excluded. Mixed 250 m cells retain their observed fraction and flood fraction for display while training uses the frozen thresholds.

Slope and curvature are calculated from projected DEM height at 50 m and aggregated. Curvature is the local Laplacian of surface height. Within-cell relief measures maximum minus minimum. The CHIRPS normal is the mean annual June–September total for 1991–2020. Nearest resampling preserves the 0.05° source support. The DEM is a surface model and terrain indices do not simulate flow.

## Exposure

Metrics use reliable observed land as their denominator. Overlap fractions are estimated on the native WorldPop grid by average remapping of the 25 m binary footprint with a zero border. This approximates the fraction of a native cell intersecting the observed mask. Population counts are multiplied by overlap, assuming a uniform within-cell allocation. A nearest-neighbour centre rule provides a sensitivity comparison.

WorldCover class areas are sampled from the 10 m map onto a nested 12.5 m equal-area lattice and summed by district and flood mask. This approximates partial area without treating source degrees as physical area. The projected district mask assigns each subcell once and preserves an unassigned category. Cropland is class 40. The study reports cropland exposure as a land class intersected by mapped flood.

## Safeguards

The principal predictor cutoff is 1 June 2022. Satellite-derived reference masks and labels, WorldCover 2021 v200 and retrospective population are excluded from predictors. Same-event overlap supports a change estimate only with valid observations on both dates. Geographic transfer, operational forecast validity and individual welfare outcomes require independent evidence.
