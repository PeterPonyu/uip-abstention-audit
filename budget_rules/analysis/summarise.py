"""Derived tables for the article from the long outputs of run_analysis.py.

Usage:
    python summarise.py --results results --data-root ~ --out results/summary
"""
from __future__ import annotations

import argparse
import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E  # noqa: E402

MAIN_RULES = ("count", "coverage", "own_half")
RULE_PAIRS = (("count", "coverage"), ("count", "own_half"), ("coverage", "own_half"))
REFERENCE = ("chgnet", "m3gnet", "mace", "orb")


def bh_count(p: np.ndarray, q: float = 0.05) -> int:
    p = np.sort(np.asarray(p))
    ok = np.flatnonzero(p <= q * np.arange(1, len(p) + 1) / len(p))
    return int(ok[-1] + 1) if len(ok) else 0


def holm_count(p: np.ndarray, alpha: float = 0.05) -> int:
    p = np.sort(np.asarray(p))
    n = 0
    for i, v in enumerate(p):
        if v > alpha / (len(p) - i):
            break
        n += 1
    return n


def excludes_zero(df: pd.DataFrame) -> pd.Series:
    return (df["lower"] > 0) | (df["upper"] < 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--data-root", type=Path, default=Path.home())
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    R = a.results
    con = pd.read_csv(R / "contrasts.csv")
    dif = pd.read_csv(R / "rule_differences.csv")
    gai = pd.read_csv(R / "gains.csv")
    end = pd.read_csv(R / "endpoints.csv")
    loc = pd.read_csv(R / "local_precision.csv")
    numbers = {}

    allc = con[con.population == "all"]
    oh = allc[(allc.left == "oxide") & (allc.right == "halide")]
    ohd = dif[(dif.population == "all") & (dif.left == "oxide") & (dif.right == "halide")]

    # 1. Reference oxide-minus-halide contrasts and paired rule differences.
    rows = []
    for m in REFERENCE:
        for metric in E.METRICS:
            for rule in MAIN_RULES + ("count_adaptive",):
                r = oh[(oh.model == m) & (oh.rule == rule) & (oh.metric == metric)].iloc[0]
                rows.append(dict(model=m, metric=metric, quantity=rule, observed=r.observed,
                                 median=r["median"], lower=r.lower, upper=r.upper, p_sign=r.p_sign))
            for first, second in RULE_PAIRS + (("count_adaptive", "coverage"),):
                r = ohd[(ohd.model == m) & (ohd["first"] == first) & (ohd.second == second) & (ohd.metric == metric)].iloc[0]
                rows.append(dict(model=m, metric=metric, quantity=f"{first}-{second}", observed=r.observed,
                                 median=r["median"], lower=r.lower, upper=r.upper, p_sign=r.p_sign))
    ref_tab = pd.DataFrame(rows)
    ref_tab.to_csv(a.out / "reference_oxide_halide.csv", index=False, float_format="%.6g")

    # 2. Shortlist sizes and hits behind every endpoint (reference models, all chemistries).
    e = end[(end.population == "all") & (end.arm == "reference")]
    e.to_csv(a.out / "reference_shortlists.csv", index=False, float_format="%.6g")

    # 3. Chemistry orderings: leaders, oxide rank and rank agreement between rules.
    g = gai[(gai.population == "all") & gai.rule.isin(MAIN_RULES)]
    lead, agree = [], []
    for (m, arm), gm in g.groupby(["model", "arm"]):
        vec = {}
        for (rule, metric), x in gm.groupby(["rule", "metric"]):
            s = x.set_index("family").observed.reindex(list(E.FAMILIES))
            vec[(rule, metric)] = s
            order = s.sort_values(ascending=False)
            lead.append(dict(model=m, arm=arm, rule=rule, metric=metric, leader=order.index[0],
                             oxide_rank=int(list(order.index).index("oxide") + 1),
                             halide_rank=int(list(order.index).index("halide") + 1),
                             ranking="|".join(E.SHORT[f] for f in order.index)))
        for metric in E.METRICS:
            for r1, r2 in RULE_PAIRS:
                tau = kendalltau(vec[(r1, metric)], vec[(r2, metric)]).statistic
                agree.append(dict(model=m, arm=arm, metric=metric, first=r1, second=r2, tau=tau))
        for rule in MAIN_RULES:
            tau = kendalltau(vec[(rule, "precision")], vec[(rule, "daf")]).statistic
            agree.append(dict(model=m, arm=arm, metric="precision_vs_daf", first=rule, second=rule, tau=tau))
    lead, agree = pd.DataFrame(lead), pd.DataFrame(agree)
    lead.to_csv(a.out / "leaders.csv", index=False)
    agree.to_csv(a.out / "rank_agreement.csv", index=False, float_format="%.6g")

    # 4. Oxide-halide reversals across the 32 additional records.
    ros = oh[oh.arm != "reference"]
    rosd = ohd[ohd.arm != "reference"]
    rev = []
    for metric in E.METRICS:
        for rule in MAIN_RULES:
            x = ros[(ros.rule == rule) & (ros.metric == metric)]
            rev.append(dict(kind="rule", metric=metric, first=rule, second="", records=len(x),
                            positive=int((x.observed > 0).sum()), ci_positive=int((x.lower > 0).sum()),
                            ci_negative=int((x.upper < 0).sum())))
        for r1, r2 in RULE_PAIRS:
            x1 = ros[(ros.rule == r1) & (ros.metric == metric)].set_index("model")
            x2 = ros[(ros.rule == r2) & (ros.metric == metric)].set_index("model").reindex(x1.index)
            dd = rosd[(rosd["first"] == r1) & (rosd.second == r2) & (rosd.metric == metric)].set_index("model").reindex(x1.index)
            flip = np.sign(x1.observed) != np.sign(x2.observed)
            opposite = ((x1.lower > 0) & (x2.upper < 0)) | ((x1.upper < 0) & (x2.lower > 0))
            rev.append(dict(kind="pair", metric=metric, first=r1, second=r2, records=len(x1),
                            sign_changes=int(flip.sum()), opposite_intervals=int(opposite.sum()),
                            paired_ci_excludes_zero=int(excludes_zero(dd).sum()),
                            paired_positive=int((dd.lower > 0).sum())))
    pd.DataFrame(rev).to_csv(a.out / "roster_reversals.csv", index=False)

    # 5. Interval exclusions and multiplicity over all chemistry pairs, with the shuffle null.
    mult = []
    for label, arms in (("reference", ["reference"]), ("roster", ["MP-derived", "extended"])):
        for pop in ("all", "confidence_shuffled"):
            x = con[(con.population == pop) & con.arm.isin(arms) & con.rule.isin(MAIN_RULES + ("count_adaptive",))]
            for (rule, metric), y in x.groupby(["rule", "metric"]):
                mult.append(dict(set=label, population=pop, rule=rule, metric=metric, cells=len(y),
                                 ci_excludes_zero=int(excludes_zero(y).sum()),
                                 bh=bh_count(y.p_sign.to_numpy()), holm=holm_count(y.p_sign.to_numpy()),
                                 min_p=float(y.p_sign.min())))
    pd.DataFrame(mult).to_csv(a.out / "multiplicity.csv", index=False)

    # 6. Training-data metadata arms (MP-derived versus extended), permutation and record bootstrap.
    rng = np.random.default_rng(20261210)
    arms = []
    for metric in E.METRICS:
        for rule in MAIN_RULES:
            x = ros[(ros.rule == rule) & (ros.metric == metric)]
            v, lab = x.observed.to_numpy(), (x.arm == "MP-derived").to_numpy()
            obs = v[lab].mean() - v[~lab].mean()
            perm = np.array([(lambda p: v[p].mean() - v[~p].mean())(rng.permutation(lab)) for _ in range(10000)])
            boot = np.array([rng.choice(v[lab], lab.sum()).mean() - rng.choice(v[~lab], (~lab).sum()).mean()
                             for _ in range(10000)])
            arms.append(dict(metric=metric, rule=rule, mp_mean=v[lab].mean(), extended_mean=v[~lab].mean(),
                             difference=obs, lower=np.quantile(boot, 0.025), upper=np.quantile(boot, 0.975),
                             p_permutation=(np.sum(np.abs(perm) >= abs(obs)) + 1) / (len(perm) + 1)))
    pd.DataFrame(arms).to_csv(a.out / "arms.csv", index=False, float_format="%.6g")

    # 7. Own-half gains on the later substitution rounds (reference models, observed values).
    ref = E.load_reference(a.data_root)
    temporal, mech, deciles = [], [], []
    sets = [(m, "reference", a.data_root / "mt_uip" / f"{m}_pred.csv") for m in REFERENCE]
    roster_models = sorted(set(con.model) - set(REFERENCE))
    sets += [(m, con[con.model == m].arm.iloc[0], a.data_root / "mt_uip_roster25" / f"{m}_pred.csv") for m in roster_models]
    for m, arm, path in sets:
        frame = E.join_predictions(ref, path)
        if arm == "reference":
            for label, mask in (("all rounds", np.ones(len(frame), bool)), ("round 5", frame["round"] == 5),
                                ("rounds 4-5", frame["round"] >= 4)):
                sub = frame[mask]
                gains = {}
                for f in E.FAMILIES:
                    st = E.Stratum(sub[sub.family == f])
                    rk = E.Ranking(st.called, st.stable)
                    gains[f] = (rk.precision(rk.calls // 2) - rk.precision(rk.calls)) / rk.base
                order = sorted(gains, key=gains.get, reverse=True)
                temporal.append(dict(model=m, population=label, structures=len(sub), leader=order[0],
                                     oxide_rank=order.index("oxide") + 1,
                                     **{f"daf_gain_{E.SHORT[f]}": gains[f] for f in E.FAMILIES}))
        # 8. Hubbard-U oxides among the most confident oxide calls.
        ox = frame[(frame.family == "oxide") & frame.called].copy()
        ox["conf"] = ox.margin.abs()
        ox = ox.sort_values(["conf", "row"], ascending=[False, True]).reset_index(drop=True)
        ox["decile"] = np.floor(np.arange(len(ox)) * 10 / len(ox)).astype(int) + 1
        ox["u"] = ox.formula.map(lambda s: bool(E.elements(s) & E.HUBBARD_U_METALS))
        ox["err"] = ox.e_form_pred - ox[E.TRUE_FORM]
        for (dec, u), grp in ox.groupby(["decile", "u"]):
            deciles.append(dict(model=m, arm=arm, decile=int(dec), u_metal=bool(u), calls=len(grp),
                                hits=int(grp.stable.sum()), median_error=grp.err.median()))
        top = ox[ox.decile == 1]
        rest = ox[ox.decile.between(2, 5)]
        fp_top = top[~top.stable]
        mech.append(dict(model=m, arm=arm, oxide_calls=len(ox), u_share_calls=ox.u.mean(),
                         u_share_top=top.u.mean(), precision_top=top.stable.mean(),
                         precision_2_5=rest.stable.mean(),
                         precision_top_u=top[top.u].stable.mean() if top.u.any() else np.nan,
                         precision_top_non_u=top[~top.u].stable.mean(),
                         u_share_false_top=fp_top.u.mean() if len(fp_top) else np.nan,
                         false_top=len(fp_top),
                         median_err_top_u=top[top.u].err.median() if top.u.any() else np.nan,
                         median_err_top_non_u=top[~top.u].err.median(),
                         median_err_calls_u=ox[ox.u].err.median(), median_err_calls_non_u=ox[~ox.u].err.median()))
    pd.DataFrame(temporal).to_csv(a.out / "temporal.csv", index=False, float_format="%.6g")
    pd.DataFrame(deciles).to_csv(a.out / "u_deciles.csv", index=False, float_format="%.6g")
    mech = pd.DataFrame(mech)
    for pop, tag in (("all", ""), ("oxides_without_U_metals", "_noU"), ("oxides_with_U_metals_only", "_Uonly")):
        x = con[(con.population == pop) & (con.left == "oxide") & (con.right == "halide") & (con.metric == "daf")]
        for rule in MAIN_RULES:
            mech = mech.merge(x[x.rule == rule].set_index("model")[["observed", "lower", "upper"]]
                              .rename(columns=lambda c, r=rule, t=tag: f"{r}{t}_{c}"), left_on="model", right_index=True)
        y = dif[(dif.population == pop) & (dif.left == "oxide") & (dif.right == "halide") & (dif.metric == "daf")
                & (dif["first"] == "count") & (dif.second == "coverage")]
        mech = mech.merge(y.set_index("model")[["observed", "lower", "upper"]]
                          .rename(columns=lambda c, t=tag: f"count_minus_coverage{t}_{c}"), left_on="model", right_index=True)
    mech.to_csv(a.out / "u_mechanism.csv", index=False, float_format="%.6g")

    # 9. Paired count-minus-coverage difference (oxide - halide) across populations.
    sens = dif[(dif.left == "oxide") & (dif.right == "halide") & (dif["first"].isin(["count", "count_adaptive"]))
               & (dif.second == "coverage") & (dif.arm == "reference")]
    sens.to_csv(a.out / "sensitivity.csv", index=False, float_format="%.6g")

    # 10. Sweeps of the tight-to-loose ratio (oxide - halide).
    sw = con[(con.population == "all") & (con.left == "oxide") & (con.right == "halide") & con.rule.str.contains("@")].copy()
    sw["family_rule"] = sw.rule.str.split("@").str[0]
    sw["tight"] = sw.rule.str.split("@").str[1].astype(float)
    sw["ratio"] = np.where(sw.family_rule == "coverage", sw.tight / E.COVERAGE_LOOSE, sw.tight)
    sw.to_csv(a.out / "sweeps.csv", index=False, float_format="%.6g")

    # Key numbers for the text.
    rv = pd.DataFrame(rev)
    lead_r = lead[lead.arm != "reference"]
    numbers["roster_records"] = int(ros.model.nunique())
    numbers["leaders_daf"] = {rule: lead_r[(lead_r.rule == rule) & (lead_r.metric == "daf")].leader.value_counts().to_dict()
                              for rule in MAIN_RULES}
    numbers["leaders_precision"] = {rule: lead_r[(lead_r.rule == rule) & (lead_r.metric == "precision")].leader.value_counts().to_dict()
                                    for rule in MAIN_RULES}
    numbers["reference_leaders"] = {f"{r.model} {r.rule} {r.metric}": f"{r.leader} (oxide rank {r.oxide_rank})"
                                    for r in lead[lead.arm == "reference"].itertuples()}
    numbers["reversals"] = rv.to_dict(orient="records")
    numbers["tau_median"] = agree[agree.arm != "reference"].groupby(["metric", "first", "second"]).tau.median().round(3).reset_index().to_dict(orient="records")
    (a.out / "numbers.json").write_text(json.dumps(numbers, indent=1, default=str) + "\n")
    print(json.dumps(numbers, indent=1, default=str)[:4000])


if __name__ == "__main__":
    main()
