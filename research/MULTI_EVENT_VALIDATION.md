# Multi-event validation report

The main cross-episode comparison uses Dadu–Manchar Sentinel-1 scenes on 30 August 2022 and 31 August 2024 with similar overpass geometry and matching GFM v3.1.0 processing. The historical 2022 scene supplies training, calibration and a known geographic retest. The 2024 scene was held out entirely and its comparison excludes all 2022 development locations plus 5 km. September 2022 dates remain one episode.

The 7 September 2025 scenes are a secondary independent episode. GFM v4.0.0 processing differs. The Larkana comparison uses terrain alone and does not combine with the Dadu rainfall benchmark. Documented episodes and selected asset identities are in [dataset qualification](DATASET_QUALIFICATION.md).

The main logistic model lost raw AP on shared eligible cells between 2022 and 2024. Its prevalence-adjusted lift change remains uncertain, and the terrain heuristic produced the stronger 2024 point estimate. See the [full benchmark](BENCHMARKS_V2.md). No probability is released. Nested calibration evidence, cross-product label agreement, and broad cross-basin conclusions remain out of scope or insufficiently supported.

## Proposed external validation procedure

1. Select at least two additional independently documented episodes and a geographically separated Indus region before model scoring. Log provider processing version, SAR orbit, timing and reference-water definition.
2. Build a two-class validation frame from independently mapped optical or field evidence where cloud, acquisition timing and dry support are known. Preserve observer disagreement and unobserved masks. Use a common confirmed-land denominator.
3. Have independent reviewers re-run the frozen split and training, verify artifact digests, and score identical rows. Estimate uncertainty across regions, episodes and spatial blocks. Report prevalence, eligible area and baseline strength alongside raw AP.
4. Validate calibration, class-specific retention and threshold decisions in each episode before releasing numeric probabilities or recommending an operational workflow.
5. Replace fixed inventory comparisons with dated, completeness-checked local population, cropland and infrastructure inventories where policy use requires them.
