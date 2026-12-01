# Security

The original local verification below was performed on 1 December 2026 in the isolated Python 3.13 Windows environment.

| Check | Outcome |
|---|---|
| Ruff 0.17.6 | Passed for app, source and tests, including the selected security rule family |
| pip 26.3 consistency | Both working and clean replay environments passed `pip check` |
| pip-audit 2.10.1 | Reported no known vulnerabilities in 76 checked installed packages, with zero skipped dependencies |
| detect-secrets 1.5.0 | Scanned release text files locally. No findings reported. Known pinned SHA-256 values were excluded from entropy matching. |
| Input and artifact tests | Checked invalid file magic, truncated bodies, wrong digests, disallowed hosts, archive path traversal, invalid geometry inputs and changed analytic artifacts |
| Local HTTP verification | App bound to loopback. Edge verification reported no browser errors or unexpected failed requests. |

Evidence is preserved locally in `artifacts/dependency-audit.json`, `artifacts/secret-scan.json`, and `artifacts/browser-check.json`. The dependency scan assesses package advisories available to the audit service when run. It does not cover the Windows host, unmanaged binaries, or future advisories.

The app reads local validated artifacts. It accepts no file uploads and invokes no trainer. Acquisition accepts manifest-scoped HTTPS and applies file signatures, exact length and byte limits, checksum verification and atomic replacement. ZIP access reads a bounded member without extraction. Publishable source records omit transient signed URLs. If a security defect is found, share a minimal reproduction privately with the repository maintainer. Keep credentials and personal data out of the report.

## v2 audit

See [v2 security scope and actual checks](research/SECURITY_V2.md). Both Python environments and the new EODC byte-range acquisition are checked locally.
