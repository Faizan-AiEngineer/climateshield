# Critical review

This was a separate internal review of the implemented pilot. It is an engineering and scientific self-review.

| Perspective | Finding | Severity | Action |
|---|---|---|---|
| Geospatial science | Geometric STAC intersection overstated the valid Sentinel-1 footprint. Seasonal reference water initially failed the code-domain check. | High | Scouted adjacent items and verified pixels. Implemented explicit permanent and seasonal reference-water classes and retained the September refusal. |
| ML research | High relative ranking skill could be mistaken for calibrated flood probabilities. A first result changed when the geography of eligible terrain pixels expanded. | High | Replayed the same frozen design after all terrain tiles arrived. Kept the block interval, threshold recall, strong terrain comparator, and probability refusal visible. |
| Data engineering | A downstream table could be changed after its source fingerprint had been created. Transfers could also stop before the declared length. | High | Added bounded reads, per-source hashes, scoped redirects, and downstream hash validation. Added a regression case for a changed artifact. |
| Security | The app is a local analyst interface with privileged filesystem access to its own artifacts. Browser-supplied paths, unbounded uploads and model deserialization would add risk without value. | High if introduced | Bound the verified server to loopback. The UI selects only known exports, limits export size, and does not load uploaded artifacts. |
| Exposure analysis | GDAL returned a tiny positive floating-point residue for empty contribution masks. | Medium | A truly empty mask now returns exactly zero. Added a regression test and reran exposure and report generation. |
| University applications | A single-event project cannot support a broad causal, vulnerability, or forecast claim. | High for scientific claims | Limited claims to labelled scope, negative calibration evidence and checked exposure. Manuscript outline states what independent evidence is missing. |
| Technical recruiting | A benchmark can look stronger when reporting only the prevalence comparator. | Medium | Named the 0.393 terrain heuristic, reported complex-model underperformance, and retained operational limitations and reproduction commands. |
