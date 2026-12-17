# Candidate-budget rules for chemistry-stratified abstention

Code for the article *Candidate-budget rules decide which chemistry gains most from abstention in
machine-learning crystal stability screening* (Yiyao Liu and Zeyu Fu).

A screen calls a structure stable when its predicted signed hull margin is negative and ranks the calls
by the size of that margin. Abstention keeps the most confident calls. The gain of abstention in one
chemistry is the precision of a tight shortlist minus that of a loose shortlist, reported in precision
points and as a discovery-acceleration-factor (DAF) gain (divided by the stratum's stable base rate).
The engine computes that gain for six anion-priority chemistries (oxides, intermetallics,
chalcogenides, halides, pnictides, other) under three rules that size the shortlists:

| Rule | Loose shortlist | Tight shortlist |
| --- | --- | --- |
| Common count | the same number of calls in every chemistry: the smallest call count (oxides in the full set) | half of it |
| Matched coverage | calls among the most confident 90% of each chemistry's structures | calls among the most confident 50% |
| Own half | all calls of the chemistry | the more confident half of them |

Intervals come from a paired bootstrap that resamples prototype clusters (`protostructure_spglib`)
within each chemistry and re-estimates base rates in every draw (1,000 draws, seed 20261210). The four
reference models also run with 10,000 draws, which resolve the sign probabilities that Holm control
needs. The analysis also covers an adaptive common count that is reset in every draw, tight-to-loose ratio sweeps (0.1-0.9 of the loose
shortlist; tight coverage 10-80% against 90%), a confidence-shuffle null, populations without each of
twelve frequent elements, two oxyhalide assignments, the five WBM rounds, and oxides with and without
Hubbard-U transition metals (V, Cr, Mn, Fe, Co, Ni, Mo, W).

## Inputs

The analysis reads public Matbench Discovery files below one data root:

```
mt_stage0/data/2023-12-13-wbm-summary.csv.gz   WBM structures, MP2020 hull distances, prototypes
mt_uip/{chgnet,m3gnet,mace,orb}_pred.csv       four reference prediction sets
mt_uip_roster25/<record>_pred.csv              32 further prediction sets (roster.json)
```

`roster.json` lists the 32 further records in two training-data groups: 15 trained on MPtrj only
(`MP_arm`) and 17 trained with additional data (`OMat_arm`), with the training sets of each record.

`fetch_predictions.py` downloads them by Figshare file id and converts each prediction file to two
columns (`material_id`, `e_form_pred`):

```bash
python fetch_predictions.py --data-root ~/mbd
```

The M3GNet and MACE reference sets come from an earlier Matbench Discovery release whose values differ
from the current Figshare files; place those two files in `mt_uip/`. `prediction_sources.json` (WBM
summary and reference sets) and `roster_sources.json` (the 32 further sets) list the file ids and
SHA-256 digests.

## Run

```bash
cd budget_rules
python analysis/run_analysis.py --data-root ~/mbd --roster roster.json --draws 1000 --seed 20261210 --out results
python analysis/reference_10k.py --data-root ~/mbd --draws 10000 --seed 20261210 --out results/reference_10k
python analysis/summarise.py --results results --data-root ~/mbd --out results/summary
python tables/make_tables.py --results results --secondary secondary --out tables
python figures/make_figures.py --results results --out figures
python figures/make_si_figures.py --results results --secondary secondary --out figures
python figures/make_graphical_abstract.py --out figures
```

`--workers` sets the number of worker processes. `secondary/` holds the six tables of secondary
analyses (within-oxide partitions, error tails, test-half calibration, temporal holdout and allocation,
model attribution) from the Figshare item below; code version 0.5.0
(<https://doi.org/10.5281/zenodo.25059482>) holds their scripts. `make_graphical_abstract.py` exports
the picture with Inkscape 1.4.

## Outputs

`run_analysis.py` writes long tables, one row per prediction set, population, chemistry and quantity:

| File | Content |
| --- | --- |
| `populations.csv`, `baseline.csv` | structures, chemistries, common count, base rates, calls, call precision |
| `endpoints.csv` | every shortlist endpoint: calls, hits, precision, DAF |
| `gains.csv` | tight-minus-loose gains with bootstrap median, 95% interval and sign probability |
| `contrasts.csv` | between-chemistry differences of gains |
| `rule_differences.csv` | differences of one contrast between two rules |
| `curves.csv`, `local_precision.csv` | precision along the confidence ranking and per decile of it |
| `diagnostics.csv` | prototypes per stratum and draws in which the common count exceeded the calls |
| `manifest.json` | settings, package versions, and SHA-256 of every input, output and script |

`summarise.py` derives the article's summary tables (`summary/`), and `reference_10k.py` writes the
10,000-draw contrasts and multiplicity counts (`reference_10k/`). `expected/manifest.json` and
`expected/reference_10k_manifest.json` hold the output digests of the article's run with Python 3.13.5,
NumPy 2.2.6, pandas 2.3.3, SciPy 1.16.3, matplotlib 3.10.8 and openpyxl 3.1.5; a run with the same
inputs, seed and package versions gives the same digests. Unit tests:
`python -m pytest ../tests/test_budget_rules.py`.

## Archives

- Code: Zenodo, [10.5281/zenodo.25126671](https://doi.org/10.5281/zenodo.25126671) (tag `v0.5.2`).
- Result tables, bootstrap summaries, secondary tables and figure source data: Figshare,
  [10.6084/m9.figshare.35276839.v3](https://doi.org/10.6084/m9.figshare.35276839.v3).
