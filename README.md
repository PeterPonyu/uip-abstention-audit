# UIP abstention audit

Code and analysis records for chemistry-stratified selective abstention with universal
machine-learning interatomic potentials (UIPs) in Matbench Discovery crystal stability screening.
No model is trained and no density-functional-theory calculation is run. Every analysis reads
published predictions for the 256,963 WBM structures and runs on a CPU.

![Overview picture: 36 machine-learning potentials screen 256,963 crystals for stability, and abstention keeps their most confident stable calls. A common candidate count favours oxides over halides because it ranks the oxides, the chemistry with the fewest stable calls, to full depth. Matched coverage can reverse the contrast, because the most confident oxide calls are enriched in unstable Hubbard-corrected transition-metal oxides. The budget rule, the retained counts and the base rate decide which chemistry gains most.](docs/graphical_abstract.png)

## Candidate-budget rules

[`budget_rules/`](budget_rules/README.md) holds the code of the article *Candidate-budget rules decide
which chemistry gains most from abstention in machine-learning crystal stability screening*
(Yiyao Liu and Zeyu Fu). It scores three rules that set the shortlist sizes of an abstaining screen:
a common candidate count, matched coverage and each chemistry's own half. The scoring covers six
anion-priority chemistries and 36 published prediction sets, with paired prototype-blocked bootstrap
intervals. The folder's README lists the inputs, commands, outputs and the check of a rerun against
the article's manifests.

- Code archive, version 0.5.1: [10.5281/zenodo.25077459](https://doi.org/10.5281/zenodo.25077459)
- All versions: [10.5281/zenodo.21130294](https://doi.org/10.5281/zenodo.21130294)
- Result tables and figure source data: [10.6084/m9.figshare.35276839.v2](https://doi.org/10.6084/m9.figshare.35276839.v2)

## Analysis records

`research/results/MT29/` and `results_expansion_2026-07-11/` to `results_expansion_2026-07-14/` hold
the scripts and result records of matched-yield abstention for four reference UIPs and a 32-model
roster, with prototype-blocked intervals, multiplicity control, and mechanism and robustness controls.
The secondary tables of `budget_rules/` are exported from these records. `relmetrics/` is a vendored
MIT subset used by those scripts. `DATA_MANIFEST.md` lists every external input file with its size
and SHA-256.

## Reproduce

```bash
python -m pip install -r requirements.txt
bash smoke_test.sh                 # analysis records; no external data needed
python -m pytest tests/test_*.py   # unit tests, including budget_rules
```

The inputs are public Matbench Discovery files and are not redistributed here.
`budget_rules/fetch_predictions.py` downloads them by Figshare file id and checks them against the
analysed copies. The scripts in `research/` and `results_expansion_*/` read the same files from
`MT_DATA_ROOT` (default `~/mt_stage0/data`, WBM summary) and `MT_UIP_ROOT` (default `~/mt_uip`, four
reference prediction sets).

## Citation

`CITATION.cff` holds the software record, and `ZENODO.md` lists the archived versions.

## License

MIT (`LICENSE`).
