# v2 limitations

- Geographic and event evaluation compare against SAR reference labels, which have retrieval and support errors. There is no independent field or optical truth evaluation.
- The 2024 Dadu same-version observation is the primary independent-event test. The 2025 observations are from one further episode under changed GFM processing. Larkana has terrain-only predictors and no qualified inventory exposure.
- Absolute average precision changes with outcome prevalence. The matched-cell analysis explicitly reports prevalence and lift, and block uncertainty remains broad on some comparisons.
- A nested spatial training diagnostic was withheld because a purged fold lacked both classes. Numeric flood probabilities remain withheld. Selective prediction did not improve balanced error on the primary external test.
- The 6 September 2022 acquisition remains unavailable for comparison. The alternate on 11 September is a separate acquisition and comparison covers only common observed land.
- Fixed 2022 population and 2021 land cover are historical inventory assumptions. Later overlap estimates are sensitivity scenarios. They cannot establish actual damage, individual presence, displacement or fatalities.
- Local elevation residuals do not implement flow, hydrodynamics, HAND or drainage physics. Infrastructure sources are unqualified for historical exposure.
- Provider transport can be slow or interrupted. Cache and resume logic preserves pinned bytes. Local verification covers Windows and Edge. Hosted CI and Docker remain unverified.
