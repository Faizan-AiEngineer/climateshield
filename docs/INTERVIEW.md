# Technical interview preparation

## Problem and architecture

Describe the pilot as historical SAR observation, area and inventory overlap, and model transfer. The research CLI pins provider bytes and validates scene and mask alignment. It partitions the atlas by acquisition. The UI reads checked cached artifacts with evidence statuses and never fits a model or makes a forecast.

## Explain the validation

- Distinguish OS data availability from pixels actually observed in the study window. A catalogue bbox can overlap even when the tile contains no reliable data there.
- Describe the 25 m equal-area observation grid and 250 m model cells. Reliable area is a denominator, and both seasonal and permanent reference water are excluded. Pixel gaps cannot become dry labels.
- Explain why a 5 km buffer reduces geographic leakage and why an independent event is more stringent than another image of the same episode.
- Cite unchanged v1 test rows and the separate v2 calibration fit. On 2024 external data, the terrain heuristic AP was 0.241 against logistic AP 0.088, and the paired interval crossed zero. Raw AP across dates also changes with prevalence.
- Explain why the 2025 result is exploratory because GFM v4 replaced v3.1 processing and regional support changed.
- Explain why distance-based abstention must report flood retention and balanced error, since removing difficult or positive samples can reduce Brier error without improving classification.

## Exposure, latency and pitfalls

WorldPop values are modelled counts, allocated by fractional footprint overlap in native cells. Cropland is categorical and sampled on an equal-area grid. Date masks and fixed inventory vintages are separate. Province and national totals are outside the designed footprint.

Content-addressed cache checks make a valid rerun inexpensive. Cold atlas preparation uses bounded raster windows. Full clean replay uses hard links to verified inputs and compares scientific outputs. A field or independently mapped optical reference and additional external episodes would be the next scientific steps before considering a preprint.
