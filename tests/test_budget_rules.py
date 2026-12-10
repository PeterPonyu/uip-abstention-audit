"""Unit tests for budget_rules/analysis/engine.py on small hand-checked fixtures (no external data)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "budget_rules" / "analysis"))
import engine as E  # noqa: E402


@pytest.mark.parametrize("formula, expected", [
    ("Fe2O3", "oxide"), ("LiCl", "halide"), ("FeOCl", "halide"), ("ZnS", "chalcogenide"),
    ("GaN", "pnictide"), ("Fe3Al", "intermetallic"), ("B4C", "other"), ("SiO2", "oxide"),
])
def test_anion_priority(formula, expected):
    assert E.family(formula) == expected


def ranking():
    # Ten structures in confidence order: calls at positions 0,1,2,4,5,7; stable flags below.
    called = np.array([1, 1, 1, 0, 1, 1, 0, 1, 0, 0], bool)
    stable = np.array([0, 1, 1, 1, 1, 0, 0, 1, 0, 1], bool)
    return E.Ranking(called, stable)


def test_prefix_precision_and_base_rate():
    r = ranking()
    assert r.calls == 6 and r.base == pytest.approx(0.6)
    assert r.precision(2) == pytest.approx(0.5)          # calls 0,1 -> one hit
    assert r.precision(6) == pytest.approx(4 / 6)
    assert r.precision(10) == pytest.approx(4 / 6)       # capped at the number of calls


def test_coverage_counts_calls_inside_the_retained_structures():
    r = ranking()
    assert r.calls_in_coverage(0.5) == 4                 # top 5 structures hold calls 0,1,2,4
    assert r.calls_in_coverage(0.9) == 6


def test_rule_endpoints_and_gains():
    r = ranking()
    sizes = E.endpoints(r, y_loose=4, y_adaptive=4)
    assert (sizes["count_L"], sizes["count_T"]) == (4, 2)
    assert (sizes["own_half_L"], sizes["own_half_T"]) == (6, 3)
    g = E.gains(r, sizes)
    assert g[("count", "precision")] == pytest.approx(0.5 - 0.75)
    assert g[("count", "daf")] == pytest.approx((0.5 - 0.75) / 0.6)
    assert g[("own_half", "precision")] == pytest.approx(2 / 3 - 4 / 6)


def synthetic_frame(n=400, seed=0):
    rng = np.random.default_rng(seed)
    fam = rng.choice(["oxide", "halide"], n)
    stable = rng.random(n) < np.where(fam == "oxide", 0.15, 0.3)
    margin = np.where(stable, -rng.random(n), rng.random(n)) + rng.normal(0, 0.4, n)
    return pd.DataFrame({"family": fam, "stable": stable, "margin": margin, "called": margin < 0,
                         "row": np.arange(n), "protostructure_spglib": rng.integers(0, 120, n)})


def test_bootstrap_is_reproducible_and_paired():
    frame = synthetic_frame()
    a = E.analyse_population(frame, ["oxide", "halide"], draws=50, seed=(1, 2), sweeps=False)
    b = E.analyse_population(frame, ["oxide", "halide"], draws=50, seed=(1, 2), sweeps=False)
    assert a["y_loose"] == min(r.calls for r in a["observed"].values())
    for f in ("oxide", "halide"):
        np.testing.assert_array_equal(a["boot"][f], b["boot"][f])
        assert a["boot"][f].shape == (50, len(a["keys"]))


def test_sign_probability_convention():
    assert E.sign_probability(np.ones(999)) == pytest.approx(2 / 1000)
    assert E.sign_probability(np.r_[np.ones(500), -np.ones(499)]) == pytest.approx(1.0)
