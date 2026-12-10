"""Reference-model chemistry contrasts at 10,000 prototype-blocked draws.

With 1,000 draws the smallest two-sided sign probability is 2/1001 = 0.002, above the Holm
threshold for 60 related cells (0.05/60 = 0.00083), so Holm control cannot be reached at that
resolution.  This script repeats the full-population analysis of the four reference models with
10,000 draws (smallest probability 0.0002) and counts the cells that survive Benjamini-Hochberg
and Holm control for every rule and metric.

Usage:
    python reference_10k.py --data-root ~ --draws 10000 --seed 20261210 --out results/reference_10k
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E  # noqa: E402
from summarise import bh_count, holm_count  # noqa: E402

REFERENCE = ("chgnet", "m3gnet", "mace", "orb")


def _task(args):
    model, data_root, draws, seed, index = args
    t0 = time.time()
    ref = E.load_reference(Path(data_root))
    frame = E.join_predictions(ref, Path(data_root) / "mt_uip" / f"{model}_pred.csv")
    res = E.analyse_population(frame, list(E.FAMILIES), draws, (seed, 10_000, index), sweeps=False)
    rows = E.tables(res, dict(model=model, arm="reference", population="all"))["contrasts"]
    return model, rows, time.time() - t0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-root", type=Path, default=Path.home())
    ap.add_argument("--draws", type=int, default=10_000)
    ap.add_argument("--seed", type=int, default=20261210)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    tasks = [(m, str(a.data_root), a.draws, a.seed, i) for i, m in enumerate(REFERENCE)]
    rows = []
    with ProcessPoolExecutor(len(tasks)) as pool:
        for model, part, seconds in pool.map(_task, tasks):
            print(f"{model:8s} {seconds:7.1f} s", flush=True)
            rows.extend(part)
    contrasts = pd.DataFrame(rows)
    contrasts.to_csv(a.out / "contrasts.csv", index=False, float_format="%.6g")
    counts = []
    for (rule, metric), g in contrasts.groupby(["rule", "metric"], sort=False):
        p = g["p_sign"].to_numpy()
        counts.append(dict(rule=rule, metric=metric, cells=len(g),
                           ci_excludes_zero=int(((g["lower"] > 0) | (g["upper"] < 0)).sum()),
                           bh=bh_count(p), holm=holm_count(p), min_p=float(p.min())))
    pd.DataFrame(counts).to_csv(a.out / "multiplicity.csv", index=False)
    (a.out / "manifest.json").write_text(json.dumps(dict(
        draws=a.draws, seed=a.seed, seed_stream=[a.seed, 10_000, "model index"],
        engine_sha256=E.sha256(Path(E.__file__)), script_sha256=E.sha256(Path(__file__))), indent=2) + "\n")


if __name__ == "__main__":
    main()
