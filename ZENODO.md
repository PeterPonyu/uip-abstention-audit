# Zenodo archives

- All versions (concept DOI): <https://doi.org/10.5281/zenodo.21130294>
- Version 0.5.2, the code archive of the article *Candidate-budget rules decide which chemistry gains
  most from abstention in machine-learning crystal stability screening*: <https://doi.org/10.5281/zenodo.25126671>
- Result tables and figure source data (Figshare): <https://doi.org/10.6084/m9.figshare.35276839.v2>

## Release procedure

1. Open a new version from the latest published record and note the reserved DOI.
2. Write the DOI into `README.md`, `CITATION.cff`, `.zenodo.json` and this file; commit and tag.
3. Build the release tree from the tagged commit with `python tools/build_release.py <dir>` (allowlist
   `PUBLIC_RELEASE_FILES.txt`, path and content scan, `RELEASE_MANIFEST.json`), then pack it as
   `uip-abstention-audit-<version>.tar.gz` with sorted members and fixed timestamps.
4. Unpack the archive and run the unit tests and a full `budget_rules` run whose output digests are
   compared with `budget_rules/expected/manifest.json`.
5. Upload the archive, check the remote checksum and metadata, and publish.
