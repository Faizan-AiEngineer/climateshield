# Manuscript outline

**Working title.** A reproducible flood observation and exposure case study for Dadu–Manchar during the 2022 Pakistan floods.

## Abstract

We built a local workflow for interpreting two Copernicus Sentinel-1-derived flood observations and evaluating historical susceptibility around Dadu and Manchar Lake. The pipeline combines a fixed equal-area grid, masked inundation labels, four terrain features, 1991–2020 CHIRPS climatology, and retrospective population and cropland layers. On 30 August, 539.8 km² of mapped inundation intersected an estimated 80,390 modelled residents and 417.1 km² of cropland within the valid footprint. In a contiguous geographic holdout, logistic regression with terrain and rainfall achieved average precision 0.413, against 0.213 for prevalence and 0.393 for a terrain heuristic. Calibrated Brier-skill uncertainty crossed zero. The second acquisition offered no shared valid land coverage, so change and numeric flood probabilities were withheld. The result supports a transparent single-event engineering case study.

## Introduction and related work

- Establish historical context from the [government-led PDNA](https://documents.worldbank.org/en/publication/documents-reports/documentdetail/099910201032325572).
- Compare 2022 SAR interpretation with the [Pakistan Sentinel-1 mapping study](https://www.sciencedirect.com/science/article/pii/S003442572400066X) and [GFM quality assessment](https://publications.jrc.ec.europa.eu/repository/handle/JRC135249).
- Compare national susceptibility and exposure research with the [Pakistan national modelling study](https://doi.org/10.1016/J.IJDRR.2025.105442). State the pilot's smaller scope and motivation for spatial validation.
- Describe exposure as an overlay of observed footprint and modelled population, with precedent in [Tellman et al.](https://doi.org/10.1038/s41586-021-03695-w). Discuss [WorldPop's source and assumptions](https://doi.org/10.5258/SOTON/WP00839).
- Describe spatial dependence, imbalanced ranking and calibration with [Roberts et al.](https://doi.org/10.1111/ecog.02881), [Saito and Rehmsmeier](https://doi.org/10.1371/journal.pone.0118432), and [Niculescu-Mizil and Caruana](https://doi.org/10.1145/1102351.1102430).

## Questions and methods

- Ask whether ranking skill transfers to a separated pilot region, how models compare, whether scores calibrate, and how exposure estimates change with masks and allocation.
- Report harmonization, cutoff, label construction, class support and exposure uncertainty. Include the [frozen protocol](docs/PROTOCOL.md) and exact dataset revisions.
- Provide the observation map, comparison table, calibration curve and exposure sensitivity chart.

## Results and discussion

- Report valid land, flood classes and outcome gaps on both dates. Present the paired block intervals and the terrain versus rainfall comparison.
- Discuss the useful terrain heuristic, negative results from flexible models, high heterogeneity and low recall at the fixed threshold.
- Discuss why spatial validity and exposure estimates are conditional on GFM retrieval support, input version and district boundaries. Report how advisory pixels change the footprint.
- Separate project measurements from PDNA contextual statistics. Treat location-dependent feature shifts and source classification errors as threats to validity.

## Conclusion and publication assessment

A transparent engineering case study is supported. A wider research preprint would need an independent flood event, more separated geographic regions, comparison with another reference, and a richer account of exposure and calibration uncertainty. No novelty or publication claim is made.
