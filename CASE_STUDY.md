# Dadu–Manchar flood case study

## Historical context

The 2022 monsoon floods affected large parts of Pakistan. The government-led post-disaster assessment records impacts across multiple sectors. ClimateShield examines selected satellite observations around Dadu and Manchar Lake and reports the part of the pilot that its masks can support. It does not extrapolate local exposure to official national totals. [Pakistan 2022 Post-Disaster Needs Assessment](https://documents.worldbank.org/en/publication/documents-reports/documentdetail/099910201032325572).

## Data and footprint

The 67.45–68.40° E and 26.25–27.15° N analysis window covers 9,427.3 km² on the 25 m equal-area mask. It intersects six WFP district polygons. On 30 August, **4,409.1 km²** of observed land passed the strict mask, or **46.8%** of the pilot. **539.8 km²** was mapped as inundated. The remaining pilot includes reference water, exclusion and advisory classes, and unobserved areas. The 6 September reprocessed slice yields zero reliable observed land inside the pilot. Comparison and September exposure are therefore withheld.

## Population and agriculture

The strict 30 August footprint overlaps an estimated **80,390 modelled residents** and **417.1 km² of mapped cropland**. Both values are estimates of potential exposure. The district sum for population reconciled with the independently calculated whole-pilot allocation to substantially less than one person.

| Analysed district portion | Mapped inundation (km²) | Potentially exposed population | Potentially exposed cropland (km²) |
|---|---:|---:|---:|
| Dadu | 216.5 | 19,738 | 186.1 |
| Jamshoro | 15.7 | 1,624 | 11.7 |
| Khairpur | 32.8 | 8,253 | 25.8 |
| Naushahro Feroze | 202.2 | 40,556 | 150.0 |
| Shaheed Benazir Abad | 72.7 | 10,218 | 43.5 |

Numbers above round independently. The observed part of Larkana contributed no reliable land to the strict footprint. A native population cell-centre rule gives about **76,722** people. Including lower-confidence advisory pixels expands the apparent extent to **1,176.4 km²** and overlap to about **145,488** people. These are sensitivity scenarios with different evidentiary support. At 25%, 50% and 75% 250 m flood-fraction rules the corresponding exposure counts are about 141,735, 72,770 and 27,804.

## Model evidence and implications

Logistic regression with terrain and rainfall had holdout AP **0.413**, compared with prevalence AP **0.213** and terrain heuristic AP **0.393**. The relative ranking adds information over prevalence within this pilot. Its calibration and threshold behaviour limit interpretation, and the application withholds numeric probabilities. The study cannot support an operational forecast, causal claim, or independent-event generalization.

The [benchmark](BENCHMARKS.md) provides complete comparison context. The [screenshot gallery](docs/SCREENSHOTS.md) contains the application maps, and the local PDF export records methods, caveats, acquisition dates and source versions.
