# Reproducibility

Use the [README](README.md) commands from a Python 3.13 Windows PowerShell. The tested registers pin published source bytes or deterministic native COG windows. The project's PowerShell environment script places temporary files and pip caches on the project drive.

1. Install `requirements-lock.txt` into an isolated environment. Run `python -m pip check`.
2. Run `python -m climateshield acquire`. SHA-256-valid existing files are reused. Incomplete transfers are refused.
3. Run `python -m climateshield prepare` for the full manifest. `prepare --available` is an explicit partial mode when verified core GFM and district inputs exist. It records missing sources and avoids filling them with synthetic data.
4. Run `python -m climateshield benchmark`, then `expose`, then `report`. The report requires matching fingerprints.
5. Run `python -m pytest --basetemp=.local/pytest -q` and `ruff check app src tests`.

Windows endpoint interruptions were observed. Where AWS paths differ only by endpoint, compare content checksums before reusing files. Do not change a checksum merely to accommodate a new provider revision. Reproduce a short-lived Azure COG ticket through the public signer. Never add a signed URL to the manifest.

The app can serve the most recent consistent local set. The dated report includes its generation time, so compare analytical content and figure hashes across reruns rather than assuming the PDF bytes repeat.
