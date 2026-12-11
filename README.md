# UIP abstention audit

Code and analysis records for chemistry-stratified selective abstention with universal
machine-learning interatomic potentials (UIPs) in Matbench Discovery crystal stability screening.
No model is trained and no density-functional-theory calculation is run. Every analysis reads
published predictions for the 256,963 WBM structures and runs on a CPU.

## Version 0.5.0: candidate-budget rules

[`budget_rules/`](budget_rules/README.md) holds the code of the article *Candidate-budget rules decide
which chemistry gains most from abstention in machine-learning crystal stability screening*
(Yiyao Liu and Zeyu Fu). It scores three rules that set the shortlist sizes of an abstaining screen:
a common candidate count, matched coverage and each chemistry's own half. The scoring covers six
anion-priority chemistries and 36 published prediction sets, with paired prototype-blocked bootstrap
intervals. The folder's README lists the inputs, commands, outputs and the check of a rerun against
the article's manifests.

- Code archive of this version: [10.5281/zenodo.25059482](https://doi.org/10.5281/zenodo.25059482)
- All versions: [10.5281/zenodo.21130294](https://doi.org/10.5281/zenodo.21130294)
- Result tables and figure source data: [10.6084/m9.figshare.35276839.v1](https://doi.org/10.6084/m9.figshare.35276839.v1)

## Earlier analysis records

`research/results/MT29/` and `results_expansion_2026-07-11/` to `results_expansion_2026-07-14/` hold
the scripts and result records of the earlier audit. It covers matched-yield abstention for four
reference UIPs and a 32-model roster, prototype-blocked intervals, multiplicity control, and mechanism
and robustness controls. `manuscripts/` holds the sources of the earlier manuscript.
`relmetrics/` is a vendored MIT subset used by those scripts, so the archive does not depend on a
sibling checkout. `DATA_MANIFEST.md` lists every external input file with its size and SHA-256.

## Reproduce

```bash
python -m pip install -r requirements.txt
bash smoke_test.sh                 # earlier records; no external data needed
python -m pytest tests/test_*.py   # unit tests, including budget_rules
```

The inputs are public Matbench Discovery files and are not redistributed here.
`budget_rules/fetch_predictions.py` downloads them by Figshare file id and checks them against the
analysed copies. The earlier scripts read the same files from `MT_DATA_ROOT` (default
`~/mt_stage0/data`, WBM summary) and `MT_UIP_ROOT` (default `~/mt_uip`, four reference prediction sets).

## Versions

| Version | DOI | Content |
| --- | --- | --- |
| 0.2.0 | [10.5281/zenodo.21130295](https://doi.org/10.5281/zenodo.21130295) | first archive of the project tree |
| 0.3.0 | [10.5281/zenodo.21524096](https://doi.org/10.5281/zenodo.21524096) | sanitized release of tag `v0.3.0` |
| 0.4.0, 0.4.1 | [10.5281/zenodo.21854248](https://doi.org/10.5281/zenodo.21854248), [10.5281/zenodo.21854313](https://doi.org/10.5281/zenodo.21854313) | archives of the project tree |
| 0.5.0 | [10.5281/zenodo.25059482](https://doi.org/10.5281/zenodo.25059482) | release of tag `v0.5.0`; adds `budget_rules/` |

`CITATION.cff` is the software record. The public page
[peterponyu.github.io/uip-abstention-audit](https://peterponyu.github.io/uip-abstention-audit/)
describes the code and carries no results.

## License

MIT (`LICENSE`).
