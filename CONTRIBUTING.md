# Contributing

Keep observation, feature and exposure datasets separate. Any change that affects training selection, classes, denominators or calibration requires a record of the altered protocol and rerun of affected validation. Preserve prior results where the comparison matters. Add a regression test for confirmed correctness defects.

Start with the [reproduction guide](REPRODUCIBILITY.md). Run Ruff and pytest, and describe source changes and coverage gaps. Use synthetic fixtures in automated tests and keep source files and local credentials outside Git.
