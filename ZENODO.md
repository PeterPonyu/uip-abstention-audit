# Zenodo release status

Concept DOI (all versions): <https://doi.org/10.5281/zenodo.21130294>

| Version | DOI | Content |
| --- | --- | --- |
| 0.2.0 | <https://doi.org/10.5281/zenodo.21130295> | first archive of the project tree |
| 0.3.0 | <https://doi.org/10.5281/zenodo.21524096> | sanitized release of tag `v0.3.0` |
| 0.4.0 | <https://doi.org/10.5281/zenodo.21854248> | archive of the project tree |
| 0.4.1 | <https://doi.org/10.5281/zenodo.21854313> | archive of the project tree |
| 0.5.0 | <https://doi.org/10.5281/zenodo.25059482> | release of tag `v0.5.0`; adds `budget_rules/` |

Version 0.5.0 is the code archive of the article *Candidate-budget rules decide which chemistry gains
most from abstention in machine-learning crystal stability screening*. Its result tables and figure
source data are at Figshare, <https://doi.org/10.6084/m9.figshare.35276839.v1>.

## Release procedure

1. Open a new version from the latest published record and note the reserved DOI.
2. Write the DOI into `README.md`, `CITATION.cff`, `.zenodo.json` and this file; commit and tag.
3. Build the release tree from the tagged commit with `python tools/build_release.py <dir>` (allowlist
   `PUBLIC_RELEASE_FILES.txt`, path and content scan, `RELEASE_MANIFEST.json`), then pack it as
   `uip-abstention-audit-<version>.tar.gz` with sorted members and fixed timestamps.
4. Unpack the archive and run the smoke test, the unit tests and a full `budget_rules` run whose output
   digests are compared with `budget_rules/expected/manifest.json`.
5. Replace the inherited draft files with the verified archive and check the remote checksum, metadata,
   version, related tag and reserved DOI.
6. Publish once and check the public record.

External Matbench Discovery prediction files are documented by filename, size and SHA-256 in
`DATA_MANIFEST.md` and are not redistributed.
