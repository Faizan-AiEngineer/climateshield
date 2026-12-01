# Technical interview preparation

## Give the problem in one minute

ClimateShield AI uses masked satellite flood observations, before-event terrain and rainfall features, and later population and cropland layers to study the 2022 floods around Dadu and Manchar Lake. The local app presents mapped inundation, exposure estimates, a benchmark, and explicit coverage limitations. The most important engineering choice was to preserve the distinction between unknown and reliably observed dry land.

## Explain the data flow

- An asset manifest fixes versions and checksums. A local registry records actual acquisition and transformations. Windowed reads keep the observational analysis within laptop memory.
- A 25 m equal-area observation grid subdivides the 250 m analysis grid exactly. We keep georeferencing explicit, restrict categorical resampling to nearest neighbour, preserve unknown classes and aggregate flood area relative to valid land.
- We derive features from the DEM and a 1991–2020 monsoon normal. Later maps contribute to exposure only. Dataset availability and observation time are different checks.
- Group-based tuning is carried out on development blocks. A contiguous holdout preserves geographic separation with a buffer. Each model uses identical eligible cells for the primary comparison.
- The app reads checked artifacts and uses a deterministic report generator. Web requests do not launch experiments.

## Be ready to discuss trade-offs

**Why use logistic regression?** It was selected by development average precision. In the holdout it surpassed the prevalence score and showed a small point advantage over the terrain heuristic. The more flexible methods underperformed, which is compatible with geography-specific patterns and a limited training event.

**How is population conserved?** WorldPop counts are multiplied by overlap in each native population cell. Disjoint district assignments include unassigned area. Compare their sum against a single whole-footprint calculation and test hand-calculable allocations. A centre-based variant tests sensitivity to the within-cell assumption.

**Why withhold probabilities?** The apparent calibration benefit had an uncertainty interval crossing zero, and the reference labels came from one event. Brier skill, calibration assessment and ranking answer different questions. The application exposes relative scores with feature and coverage checks.

**What failed in practice?** Some catalogue items overlapped the study area geometrically while all relevant pixels were NoData. Adjacent slices had to be checked. Even after locating a September slice, valid land in the actual pilot remained absent. Native windows and resumable transfers reduced storage and avoided partial-file contamination.

**What would make it publishable as research?** Obtain independent event labels, examine reference errors against another sensor or defensible field evidence, expand the pilot over separated regions, and strengthen spatial calibration and extrapolation evaluation. The engineering evidence supports a case study today.
