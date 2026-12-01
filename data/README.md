# Data directory

The tracked source manifest lives in configs/sources.json. The local data/raw directory contains downloaded provider bytes and the acquisition registry. The data/processed directory holds derived, validated pilot rasters and tables. Their manifests record checksums and source lineage. These directories are excluded from Git.

Synthetic input fixtures appear only in automated tests. Real-data provenance and terms are documented in DATA_SOURCES.md.
