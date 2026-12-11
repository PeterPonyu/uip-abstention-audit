"""Score the three selection rules on every prediction set and population (CPU only).

Usage:
    python run_analysis.py --data-root ~ --roster roster.json --draws 1000 --seed 20261210 --out results

The data root holds mt_stage0/data (WBM summary), mt_uip (four reference prediction sets) and
mt_uip_roster25 (the additional prediction sets).  Outputs are long CSV tables plus a manifest
with input and output SHA-256 digests.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E  # noqa: E402

REFERENCE = ("chgnet", "m3gnet", "mace", "orb")
REMOVED_ELEMENTS = ("O", "Ni", "Al", "Ge", "Cu", "Fe", "Sn", "Si", "F", "S", "N", "P")
_REF = None


def _init(data_root: str):
    global _REF
    _REF = E.load_reference(Path(data_root))


def _populations(frame: pd.DataFrame, model: str, reference: bool):
    """(name, frame, families, sweeps) for every population scored for one prediction set."""
    yield "all", frame, list(E.FAMILIES), True
    if reference:
        yield from _reference_populations(frame)
    u_oxide = (frame["family"] == "oxide") & frame["formula"].map(lambda s: bool(E.elements(s) & E.HUBBARD_U_METALS))
    yield "oxides_without_U_metals", frame[~u_oxide], list(E.FAMILIES), True
    yield "oxides_with_U_metals_only", frame[~((frame["family"] == "oxide") & ~u_oxide)], list(E.FAMILIES), True
    yield "confidence_shuffled", frame, list(E.FAMILIES), False


def _reference_populations(frame: pd.DataFrame):
    oxyhalide = (frame["family"] == "halide") & frame["formula"].map(lambda s: "O" in E.elements(s))
    yield "oxyhalides_excluded", frame[~oxyhalide], list(E.FAMILIES), True
    moved = frame.copy()
    moved.loc[oxyhalide, "family"] = "oxide"
    yield "oxyhalides_as_oxides", moved, list(E.FAMILIES), True
    for el in REMOVED_ELEMENTS:
        sub = frame[~frame["formula"].map(lambda s, el=el: el in E.elements(s))]
        yield f"without_{el}", sub, E.usable_families(sub, 500, 40), False
    for rnd in range(1, 6):
        sub = frame[frame["round"] == rnd]
        yield f"round_{rnd}", sub, E.usable_families(sub, 500, 40), False


def _task(args):
    model, arm, pred_path, draws, seed, index = args
    t0 = time.time()
    frame = E.join_predictions(_REF, Path(pred_path))
    reference = arm == "reference"
    out = {k: [] for k in ("endpoints", "gains", "contrasts", "rule_differences", "local_precision",
                           "diagnostics", "curves", "baseline", "populations")}
    for v, (name, sub, fams, sweeps) in enumerate(_populations(frame, model, reference)):
        labels = dict(model=model, arm=arm, population=name)
        res = E.analyse_population(sub, fams, draws, (seed, index, v), sweeps=sweeps,
                                   shuffle=name == "confidence_shuffled")
        for key, rows in E.tables(res, labels).items():
            out[key].extend(rows)
        out["populations"].append(dict(**labels, structures=len(sub), families="|".join(fams),
                                       y_loose=res["y_loose"]))
        if name == "all":
            out["curves"].extend(E.curves(res, labels))
            for f in fams:
                part = sub[sub["family"] == f]
                out["baseline"].append(dict(**labels, family=f, structures=len(part),
                                            base_rate=float(part["stable"].mean()),
                                            calls=int(part["called"].sum()),
                                            call_precision=float(part.loc[part["called"], "stable"].mean()),
                                            auroc_calls=E.auroc_among_calls(part)))
    out["elapsed_s"] = time.time() - t0
    out["model"] = model
    out["rows"] = len(frame)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-root", type=Path, default=Path.home())
    ap.add_argument("--roster", type=Path, required=True, help="roster.json with MP_arm/OMat_arm lists")
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20261210)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 4))
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    roster = json.loads(a.roster.read_text())
    sets = [(m, "reference", a.data_root / "mt_uip" / f"{m}_pred.csv") for m in REFERENCE]
    mp_arm = set(roster["MP_arm"]["models"])
    order = roster.get("run_order", roster["MP_arm"]["models"] + roster["OMat_arm"]["models"])
    assert sorted(order) == sorted(roster["MP_arm"]["models"] + roster["OMat_arm"]["models"])
    sets += [(m, "MP-derived" if m in mp_arm else "extended", a.data_root / "mt_uip_roster25" / f"{m}_pred.csv")
             for m in order]
    inputs = {E.WBM_FILE: E.sha256(a.data_root / E.WBM_FILE)}
    inputs.update({str(p.relative_to(a.data_root)): E.sha256(p) for _, _, p in sets})
    tasks = [(m, arm, str(p), a.draws, a.seed, i) for i, (m, arm, p) in enumerate(sets)]
    # Reference sets carry many populations; start them first.
    tasks.sort(key=lambda t: t[1] != "reference")
    merged = {}
    t0 = time.time()
    with ProcessPoolExecutor(a.workers, initializer=_init, initargs=(str(a.data_root),)) as pool:
        for res in pool.map(_task, tasks):
            print(f"{res['model']:16s} rows {res['rows']:7,d}  {res['elapsed_s']:6.1f} s", flush=True)
            for key, rows in res.items():
                if isinstance(rows, list):
                    merged.setdefault(key, []).extend(rows)
    outputs = {}
    for key, rows in merged.items():
        path = a.out / f"{key}.csv"
        pd.DataFrame(rows).to_csv(path, index=False, float_format="%.6g")
        outputs[path.name] = E.sha256(path)
    manifest = dict(draws=a.draws, seed=a.seed, cluster="protostructure_spglib",
                    tie_break="reference file order", coverage=[E.COVERAGE_LOOSE, E.COVERAGE_MID, E.COVERAGE_TIGHT],
                    sweep_ratios=list(E.SWEEP_RATIOS), coverage_sweep=list(E.COVERAGE_SWEEP),
                    removed_elements=list(REMOVED_ELEMENTS), restricted_strata=dict(min_rows=500, min_calls=40),
                    hubbard_u_metals=sorted(E.HUBBARD_U_METALS),
                    prediction_sets=[dict(model=m, arm=arm) for m, arm, _ in sets],
                    inputs_sha256=inputs, outputs_sha256=outputs,
                    python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__,
                    engine_sha256=E.sha256(Path(E.__file__)), runner_sha256=E.sha256(Path(__file__)),
                    wall_seconds=round(time.time() - t0, 1))
    (a.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
