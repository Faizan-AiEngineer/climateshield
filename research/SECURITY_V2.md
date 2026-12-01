# v2 security and reproducibility scope

The v2 security check covers the isolated Windows environment, source tree, dated release artifacts and local browser. The dependency audit was run on 1 December 2026. It reported no known vulnerabilities among 76 checked packages. Ruff and pip consistency passed. The local source scan reported no credential findings after review of recorded artifact hashes, experiment IDs and the baseline Git tree ID.

The new raw-data stage accepts pinned public EODC HTTPS origins only. It bounds file counts and byte sizes, checks the expected byte range on resume, validates TIFF magic and preserves SHA-256 identity before replacing a file. Project manifests bind outputs to names and hashes. Tests cover unsafe names and paths, resource ceilings, incorrect origins and cache validation. Inherited v1 tests cover truncated downloads, ZIP path traversal and invalid geometry.

The local app binds to loopback and reads gated artifacts. It has no uploads, fitting endpoint or user-provided filesystem path. Browser verification checked visible workspaces and exports, including actual file downloads. Hosted scanners and Docker runtime results remain unverified.
