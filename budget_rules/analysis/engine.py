"""Selection rules, metrics and prototype-blocked bootstrap for chemistry-resolved screening.

Every rule in this module selects a prefix of one ranking: the predicted-stable calls of a
chemistry ordered by decreasing confidence |h_hat|.  A rule only decides how many calls the
loose and the tight shortlist keep.

* common count     - the same number of calls in every chemistry (Y_L = min calls, Y_T = Y_L // 2)
* matched coverage - the calls inside the most confident 90% and 50% of all structures
* own half         - all calls of the chemistry and its most confident half

Precision is the reference-stable fraction of a shortlist; the discovery acceleration factor
(DAF) divides precision by the chemistry's reference stable fraction.  A gain is tight minus
loose.  Bootstrap draws resample prototype clusters with replacement inside each full
chemistry population, so all rules and both metrics are scored on the same resampled rows.
"""
from __future__ import annotations

import hashlib
import re
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

FAMILIES = ("oxide", "intermetallic", "chalcogenide", "halide", "pnictide", "other")
SHORT = {"oxide": "OX", "intermetallic": "IM", "chalcogenide": "CH",
         "halide": "HA", "pnictide": "PN", "other": "OT"}
TRUE_HULL = "e_above_hull_mp2020_corrected_ppd_mp"
TRUE_FORM = "e_form_per_atom_mp2020_corrected"
WBM_FILE = "mt_stage0/data/2023-12-13-wbm-summary.csv.gz"

# Anion-priority classifier: halide > oxide > chalcogenide > pnictide > intermetallic > other.
HALOGENS = {"F", "Cl", "Br", "I", "At"}
CHALCOGENS = {"S", "Se", "Te"}
PNICTOGENS = {"N", "P", "As", "Sb", "Bi"}
METALS = {
    "Li", "Be", "Na", "Mg", "Al", "K", "Ca", "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu",
    "Zn", "Ga", "Rb", "Sr", "Y", "Zr", "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd", "In", "Sn",
    "Cs", "Ba", "La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb",
    "Lu", "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg", "Tl", "Pb", "Fr", "Ra", "Ac", "Th",
    "Pa", "U", "Np", "Pu", "Ge", "Sb", "Bi", "Po",
}
_TOKEN = re.compile(r"([A-Z][a-z]?)(\d*)")

# Operating points.
COVERAGE_LOOSE, COVERAGE_MID, COVERAGE_TIGHT = 0.9, 0.7, 0.5
SWEEP_RATIOS = tuple(np.round(np.arange(0.1, 0.91, 0.1), 2))           # tight / loose
COVERAGE_SWEEP = tuple(np.round(np.arange(0.1, 0.81, 0.1), 2))          # tight coverage, loose 0.9
RULES = ("count", "coverage", "own_half", "count_adaptive")
METRICS = ("precision", "daf")
N_BINS = 10
# Metals that receive a Hubbard U in MP2020-compatible oxide and fluoride calculations.
HUBBARD_U_METALS = {"V", "Cr", "Mn", "Fe", "Co", "Ni", "Mo", "W"}


def elements(formula: str) -> set[str]:
    return {m.group(1) for m in _TOKEN.finditer(str(formula)) if m.group(1)}


def family(formula: str) -> str:
    els = elements(formula)
    if els & HALOGENS:
        return "halide"
    if "O" in els:
        return "oxide"
    if els & CHALCOGENS:
        return "chalcogenide"
    if els & PNICTOGENS:
        return "pnictide"
    return "intermetallic" if not (els - METALS) else "other"


def sha256(path: Path) -> str:
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def load_reference(data_root: Path) -> pd.DataFrame:
    """WBM reference rows with finite corrected labels, in file order."""
    cols = ["material_id", "formula", TRUE_FORM, TRUE_HULL, "protostructure_spglib"]
    wbm = pd.read_csv(Path(data_root) / WBM_FILE, usecols=cols)
    wbm = wbm.dropna(subset=[TRUE_FORM, TRUE_HULL]).reset_index(drop=True)
    wbm["row"] = np.arange(len(wbm))
    wbm["family"] = wbm["formula"].map(family)
    wbm["stable"] = wbm[TRUE_HULL].to_numpy() < 0
    wbm["round"] = wbm["material_id"].str.extract(r"wbm-(\d+)-")[0].astype(int)
    return wbm


def join_predictions(reference: pd.DataFrame, pred_path: Path) -> pd.DataFrame:
    pred = pd.read_csv(pred_path, usecols=["material_id", "e_form_pred"])
    frame = reference.merge(pred, on="material_id", how="inner", validate="one_to_one")
    frame = frame.dropna(subset=["e_form_pred"]).sort_values("row").reset_index(drop=True)
    frame["margin"] = frame[TRUE_HULL] + (frame["e_form_pred"] - frame[TRUE_FORM])
    frame["called"] = frame["margin"].to_numpy() < 0
    return frame


class Stratum:
    """One chemistry, rows sorted by decreasing confidence (ties: reference file order)."""

    def __init__(self, frame: pd.DataFrame):
        conf = np.abs(frame["margin"].to_numpy())
        order = np.lexsort((frame["row"].to_numpy(), -conf))
        self.called = frame["called"].to_numpy()[order]
        self.stable = frame["stable"].to_numpy()[order]
        self.conf = conf[order]
        codes, labels = pd.factorize(frame["protostructure_spglib"].to_numpy()[order])
        self.codes = codes
        self.n_groups = len(labels)
        self.size = len(order)

    def rows(self, rng: np.random.Generator | None) -> np.ndarray:
        """Row indices of one draw, kept in confidence order (copies stay adjacent)."""
        if rng is None:
            return np.arange(self.size)
        picks = np.bincount(rng.integers(0, self.n_groups, self.n_groups), minlength=self.n_groups)
        return np.repeat(np.arange(self.size), picks[self.codes])


class Ranking:
    """Prefix statistics of one (possibly resampled) stratum."""

    def __init__(self, called: np.ndarray, stable: np.ndarray):
        self.size = len(called)
        self.base = float(stable.mean())
        self.callpos = np.flatnonzero(called)
        self.calls = len(self.callpos)
        self.hits = np.concatenate(([0], np.cumsum(stable[self.callpos], dtype=np.int64)))

    def hits_at(self, y: int) -> int:
        return int(self.hits[min(max(int(y), 0), self.calls)])

    def precision(self, y: int) -> float:
        y = min(max(int(y), 0), self.calls)
        return self.hits[y] / y if y > 0 else 0.0

    def calls_in_coverage(self, c: float) -> int:
        k = max(1, int(np.rint(c * self.size)))
        return int(np.searchsorted(self.callpos, k))


def endpoints(rank: Ranking, y_loose: int, y_adaptive: int) -> dict[str, int]:
    """Shortlist sizes (numbers of calls) of every rule endpoint for one ranking."""
    sizes = {
        "count_L": y_loose, "count_T": y_loose // 2,
        "count_adaptive_L": y_adaptive, "count_adaptive_T": y_adaptive // 2,
        "coverage_L": rank.calls_in_coverage(COVERAGE_LOOSE),
        "coverage_M": rank.calls_in_coverage(COVERAGE_MID),
        "coverage_T": rank.calls_in_coverage(COVERAGE_TIGHT),
        "own_half_L": rank.calls, "own_half_T": rank.calls // 2,
    }
    for t in SWEEP_RATIOS:
        sizes[f"count@{t:.1f}"] = int(np.floor(t * y_loose + 1e-9))
        sizes[f"own_half@{t:.1f}"] = int(np.floor(t * rank.calls + 1e-9))
    for c in COVERAGE_SWEEP:
        sizes[f"coverage@{c:.1f}"] = rank.calls_in_coverage(c)
    return {k: min(v, rank.calls) for k, v in sizes.items()}


def gains(rank: Ranking, sizes: dict[str, int]) -> dict[tuple[str, str], float]:
    """Tight-minus-loose gains (precision and DAF) for every rule and sweep point."""
    p = {k: rank.precision(v) for k, v in sizes.items()}
    out = {}
    pairs = {rule: (f"{rule}_T", f"{rule}_L") for rule in RULES}
    pairs.update({f"count@{t:.1f}": (f"count@{t:.1f}", "count_L") for t in SWEEP_RATIOS})
    pairs.update({f"own_half@{t:.1f}": (f"own_half@{t:.1f}", "own_half_L") for t in SWEEP_RATIOS})
    pairs.update({f"coverage@{c:.1f}": (f"coverage@{c:.1f}", "coverage_L") for c in COVERAGE_SWEEP})
    for name, (tight, loose) in pairs.items():
        delta = p[tight] - p[loose]
        out[(name, "precision")] = delta
        out[(name, "daf")] = delta / rank.base
    return out


def local_precision(rank: Ranking) -> np.ndarray:
    """Precision of calls in each tenth of the confidence ranking (most confident first)."""
    edges = np.floor(np.arange(N_BINS + 1) * rank.calls / N_BINS).astype(int)
    hits = rank.hits[edges]
    width = np.diff(edges)
    return np.divide(np.diff(hits), width, out=np.full(N_BINS, np.nan), where=width > 0)


def usable_families(frame: pd.DataFrame, min_rows: int, min_calls: int) -> list[str]:
    out = []
    for f in FAMILIES:
        sub = frame[frame["family"] == f]
        if len(sub) >= min_rows and sub["called"].sum() >= min_calls and sub["stable"].any():
            out.append(f)
    return out


def analyse_population(frame: pd.DataFrame, families: list[str], draws: int, seed: tuple,
                       sweeps: bool = True, shuffle: bool = False) -> dict:
    """Observed values and bootstrap draws for one prediction set on one population.

    With ``shuffle`` every bootstrap draw also permutes the confidence order inside each
    chemistry, which removes the ranking signal (a null control for the gains)."""
    strata = {f: Stratum(frame[frame["family"] == f]) for f in families}
    rng = np.random.default_rng(np.random.SeedSequence(list(seed)))

    def one(draw_rng):
        ranks = {}
        for f, st in strata.items():
            rows = st.rows(draw_rng)
            if shuffle and draw_rng is not None:
                rows = rows[draw_rng.permutation(len(rows))]
            ranks[f] = Ranking(st.called[rows], st.stable[rows])
        y_adaptive = min(r.calls for r in ranks.values())
        return ranks, y_adaptive

    observed, y_loose = one(None)
    obs_sizes = {f: endpoints(r, y_loose, y_loose) for f, r in observed.items()}
    obs_gains = {f: gains(r, obs_sizes[f]) for f, r in observed.items()}
    keys = list(next(iter(obs_gains.values())).keys())
    if not sweeps:
        keys = [k for k in keys if "@" not in k[0]]
    boot = {f: np.empty((draws, len(keys))) for f in families}
    bins = {f: np.empty((draws, N_BINS)) for f in families}
    capped = {f: np.zeros(2, dtype=int) for f in families}
    for b in range(draws):
        ranks, y_adaptive = one(rng)
        for f, r in ranks.items():
            g = gains(r, endpoints(r, y_loose, y_adaptive))
            boot[f][b] = [g[k] for k in keys]
            bins[f][b] = local_precision(r)
            capped[f] += [r.calls < y_loose, r.calls < y_loose // 2]
    return dict(families=families, y_loose=y_loose, strata=strata, observed=observed,
                sizes=obs_sizes, obs_gains=obs_gains, keys=keys, boot=boot, bins=bins,
                capped=capped, draws=draws)


def sign_probability(samples: np.ndarray) -> float:
    """Two-sided bootstrap sign probability with the (count + 1) / (B + 1) convention."""
    b = len(samples)
    tail = min(int((samples <= 0).sum()), int((samples >= 0).sum()))
    return min(1.0, 2 * (tail + 1) / (b + 1))


def summarise(samples: np.ndarray) -> dict[str, float]:
    lo, med, hi = np.quantile(samples, [0.025, 0.5, 0.975])
    return dict(median=med, lower=lo, upper=hi, p_sign=sign_probability(samples))


def tables(result: dict, labels: dict) -> dict[str, list[dict]]:
    """Long tables of endpoints, gains, chemistry contrasts and paired rule differences."""
    fams, keys = result["families"], result["keys"]
    rows = {k: [] for k in ("endpoints", "gains", "contrasts", "rule_differences", "local_precision", "diagnostics")}
    for f in fams:
        st, r, sizes = result["strata"][f], result["observed"][f], result["sizes"][f]
        for name, y in sizes.items():
            if "@" in name:
                continue
            rows["endpoints"].append(dict(**labels, family=f, structures=r.size, prototypes=st.n_groups,
                                          base_rate=r.base, calls_total=r.calls, y_loose=result["y_loose"],
                                          endpoint=name, calls=y, hits=r.hits_at(y), precision=r.precision(y),
                                          daf=r.precision(y) / r.base))
        for j, key in enumerate(keys):
            rows["gains"].append(dict(**labels, family=f, rule=key[0], metric=key[1],
                                      observed=result["obs_gains"][f][key], **summarise(result["boot"][f][:, j])))
        obs_bins = local_precision(r)
        for d in range(N_BINS):
            col = result["bins"][f][:, d]
            col = col[np.isfinite(col)]
            lo, med, hi = np.quantile(col, [0.025, 0.5, 0.975])
            rows["local_precision"].append(dict(**labels, family=f, decile=d + 1, observed=obs_bins[d],
                                                median=med, lower=lo, upper=hi))
        rows["diagnostics"].append(dict(**labels, family=f, structures=st.size, prototypes=st.n_groups,
                                        calls=int(st.called.sum()), draws=result["draws"],
                                        loose_capped=int(result["capped"][f][0]),
                                        tight_capped=int(result["capped"][f][1])))
    main_rules = [i for i, k in enumerate(keys) if "@" not in k[0]]
    for a, b in combinations(fams, 2):
        diff = result["boot"][a] - result["boot"][b]
        obs = {k: result["obs_gains"][a][k] - result["obs_gains"][b][k] for k in keys}
        for j, key in enumerate(keys):
            if "@" in key[0] and not (a == "oxide" and b == "halide"):
                continue
            rows["contrasts"].append(dict(**labels, left=a, right=b, rule=key[0], metric=key[1],
                                          observed=obs[key], **summarise(diff[:, j])))
        for metric in METRICS:
            idx = {keys[j][0]: j for j in main_rules if keys[j][1] == metric}
            for first, second in (("count", "coverage"), ("count", "own_half"), ("coverage", "own_half"),
                                  ("count_adaptive", "coverage")):
                i1, i2 = idx[first], idx[second]
                rows["rule_differences"].append(dict(
                    **labels, left=a, right=b, first=first, second=second, metric=metric,
                    observed=obs[(first, metric)] - obs[(second, metric)],
                    **summarise(diff[:, i1] - diff[:, i2])))
    return rows


def curves(result: dict, labels: dict, grid: int = 200) -> list[dict]:
    """Observed precision of the top-y calls on a grid of retained-call fractions."""
    out = []
    for f in result["families"]:
        r = result["observed"][f]
        ys = np.unique(np.clip(np.rint(np.linspace(0, 1, grid + 1)[1:] * r.calls), 1, r.calls).astype(int))
        for y in ys:
            out.append(dict(**labels, family=f, calls=int(y), fraction=y / r.calls,
                            hits=r.hits_at(y), precision=r.precision(y), daf=r.precision(y) / r.base))
    return out


def auroc_among_calls(frame: pd.DataFrame) -> float:
    """Confidence discrimination between reference-stable and unstable predicted-stable calls."""
    calls = frame[frame["called"]]
    pos = calls["stable"].to_numpy()
    if pos.all() or not pos.any():
        return float("nan")
    ranks = pd.Series(np.abs(calls["margin"].to_numpy())).rank(method="average").to_numpy()
    n_pos, n_neg = pos.sum(), (~pos).sum()
    return float((ranks[pos].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))
