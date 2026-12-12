# Candidate-budget rules for chemistry-stratified abstention

Code for chemistry-stratified selective abstention with universal machine-learning interatomic
potentials (UIPs) in Matbench Discovery crystal stability screening. No model is trained and no
density-functional-theory calculation is run. The analysis reads published predictions for the
256,963 WBM structures and runs on a CPU.

![Overview picture: 36 machine-learning potentials screen 256,963 crystals for stability, and abstention keeps their most confident stable calls. A common candidate count favours oxides over halides because it ranks the oxides, the chemistry with the fewest stable calls, to full depth. Matched coverage can reverse the contrast, because the most confident oxide calls are enriched in unstable Hubbard-corrected transition-metal oxides. The budget rule, the retained counts and the base rate decide which chemistry gains most.](docs/graphical_abstract.png)

## Candidate-budget rules

[`budget_rules/`](budget_rules/README.md) holds the code of the article *Candidate-budget rules decide
which chemistry gains most from abstention in machine-learning crystal stability screening*
(Yiyao Liu and Zeyu Fu). It scores three rules that set the shortlist sizes of an abstaining screen:
a common candidate count, matched coverage and each chemistry's own half. The scoring covers six
anion-priority chemistries and 36 published prediction sets, with paired prototype-blocked bootstrap
intervals. The folder's README lists the inputs, commands, outputs and the check of a rerun against
the expected manifests.

- Code archive, version 0.5.2: [10.5281/zenodo.25126671](https://doi.org/10.5281/zenodo.25126671)
- All versions: [10.5281/zenodo.21130294](https://doi.org/10.5281/zenodo.21130294)
- Result tables and figure source data: [10.6084/m9.figshare.35276839.v2](https://doi.org/10.6084/m9.figshare.35276839.v2)

## Reproduce

```bash
python -m pip install -r requirements.txt
python -m pytest tests/
cd budget_rules && python fetch_predictions.py --data-root ~/mbd
```

The inputs are public Matbench Discovery files and are not redistributed here.
`budget_rules/fetch_predictions.py` downloads them by Figshare file id and checks them against the
analysed copies; `budget_rules/README.md` gives the analysis commands.

## Citation

`CITATION.cff` holds the software record, and `ZENODO.md` gives the archive DOIs.

## License

MIT (`LICENSE`).
