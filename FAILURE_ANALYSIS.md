# Failure analysis

| Finding | Resolution and remaining effects |
|---|---|
| GFM catalogue envelope appeared to cover the pilot while the first selected slices had only NoData | Scouted the adjacent slices and verified pixels and mask codes. August coverage is usable and September change remains withheld. |
| Reference water has both permanent and seasonal codes | Verified 0/1/2/255 from JRC specifications and classified codes 1 and 2 as reference water. Missing flags cannot become observed dry. |
| Early NOAA daily endpoint returned a different date | Switched to a pinned, bounded 360-month ERDDAP NetCDF. Explicitly verified time index, units, coordinates and all dates before use. |
| Direct HTTP transfers reset or ended early | Validated content length and checksum, used range requests and a resumable transfer of the same AWS objects. Used provider-identified COG windows for WorldPop and WorldCover. |
| Initial spatial run used partial terrain coverage | Preserved its run logs locally. Reapplied the unchanged protocol after all four planned tiles validated. |
| Raster size guard initially rejected the Equi7 source window | Recalculated the required valid source footprint. The explicit 40 million native pixel ceiling accepts this pilot and remains covered by bounded tiled processing for land cover. |

See [PROGRESS.md](PROGRESS.md) and the local runtime and benchmark logs for actual outcomes and failures.

## v2 failures and remaining evidence limits

- Paired block resampling of the archived v1 scores found the point advantage over terrain statistically inconclusive. v2 retains the negative transfer result when the heuristic is stronger.
- Some provider requests closed early. Retried byte ranges, exact ETags and complete SHA-256 checks recovered downloaded assets. Two independently identical reference-water tiles were reused. The v2 acquisition code also fetched and checked a fresh 177,392-byte advisory asset.
- A purged training fold lacked both classes. Nested development validation was withheld, with no optimistic random-split fallback.
- Browser QA found a duplicated title argument after adding new navigation. The Reports route was corrected, covered by an AppTest regression and rechecked in Edge.
- The 2025 processing version changes. Cross-product label agreement and historical infrastructure estimates remain unsupported by qualified common coverage. See [multi-event evaluation](research/MULTI_EVENT_VALIDATION.md).
