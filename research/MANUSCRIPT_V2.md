# Manuscript outline

## Working title

Spatial and event transfer of reference-label flood susceptibility in the lower Indus floodplain.

## Abstract

A checksum-pinned reproducible pipeline compared flood observation coverage, fixed-inventory exposure, and 2022-trained classifiers for the Dadu–Manchar floodplain. On the same-version 2024 episode, logistic average precision was 0.088 and the terrain heuristic achieved 0.241. On 6,443 matched eligible locations, logistic AP fell by 0.307 relative to 2022, while the prevalence-adjusted lift interval crossed zero. A fixed feature-distance abstention rule reduced Brier error at some thresholds but did not reduce balanced error on the primary external scene. The results support a focused engineering and methods case study with a negative transfer result. A broader preprint requires external label checks and additional scenes.

## Research questions and hypotheses

- Does ranking skill transfer from 2022 to a separately observed episode when geography is matched?
- How much do class prevalence and geographical support account for raw AP change?
- Does confidence-based abstention reduce error at useful class retention?
- Does a flexible model reliably outperform a simple terrain heuristic? Prespecify the strong baseline and retain negative comparisons.

## Related work and gap

The [Pakistan Sentinel-1 mapping study](https://www.sciencedirect.com/science/article/pii/S003442572400066X) characterizes the 2022 event. [Tellman et al.](https://doi.org/10.1038/s41586-021-03695-w) use satellite flood maps and population to estimate global exposure. [Roberts et al.](https://doi.org/10.1111/ecog.02881) explain the need for spatial separation in dependent observations. [Van Calster et al.](https://doi.org/10.1186/s12916-019-1466-7) distinguish discrimination from calibration. [Geifman and El-Yaniv](https://papers.neurips.cc/paper/2017/file/4a8423d5e91fda00bb7e46540e2b0cf1-Paper.pdf) motivate joint risk and coverage analysis. The project asks a narrower transfer question under qualified local observations. It does not establish novelty.

## Methods and results structure

- Present source provenance, model labels and UTC acquisitions, then show coverage and quality for each scene.
- Describe fixed spatial groups, 2022 model/calibration separation, independent episodes and matched-cell secondary analysis.
- Report model point metrics, paired block intervals, calibration, class retention and the exploratory feature ablation.
- Report exposure with a fixed inventory and explicit mask and allocation sensitivity.
- Discuss which shifts could plausibly reflect storm and river dynamics, mapping differences, and sampling effects, without assigning causality.

## Threats, ethics and future evidence

The 2024 test is one main same-version episode. The 2025 case adds a processing shift. Wet vegetation, built structures and sensor exclusions can alter retrieval. Historical labels and model inputs do not represent individual risk. Results should guide research follow-up only. Independent comparison against independently sampled ground or optical evidence and additional regions is needed before an empirical preprint. See the [external validation procedure](MULTI_EVENT_VALIDATION.md).
