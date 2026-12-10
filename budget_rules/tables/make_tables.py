"""Write the LaTeX tables of the revised article and its Supplementary Information.

Usage:
    python make_tables.py --results results --secondary secondary --out tables

Every value comes from the result CSVs written by run_analysis.py, summarise.py and
reference_10k.py, or (for the secondary analyses kept from the first submission) from the
exported CSVs of the submitted archive.  Values are rounded for display only.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

MODELS = ("chgnet", "m3gnet", "mace", "orb")
NAME = dict(chgnet="CHGNet", m3gnet="M3GNet", mace="MACE", orb="Orb")
FAM = ("oxide", "intermetallic", "chalcogenide", "halide", "pnictide", "other")
CODE = dict(oxide="OX", intermetallic="IM", chalcogenide="CH", halide="HA", pnictide="PN", other="OT")
RULES = ("count", "coverage", "own_half")
RULE_NAME = dict(count="Common count", coverage="Matched coverage", own_half="Own half")
FIGURE_SCRIPT = Path(__file__).resolve().parents[1] / "figures" / "make_figures.py"   # display names of records


def num(x: float, d: int, sign: bool = False) -> str:
    """Rounded value with a typeset minus sign; -0.00 prints as 0.00."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "--"
    s = f"{x:.{d}f}"
    if float(s) == 0:
        s = s.lstrip("-")
        return s
    if s.startswith("-"):
        return "$-$" + s[1:]
    return ("+" + s) if sign else s


def ci(lo: float, hi: float, d: int) -> str:
    return f"[{num(lo, d)}, {num(hi, d)}]"


def est(obs: float, lo: float, hi: float, d: int) -> str:
    return f"{num(obs, d)} {ci(lo, hi, d)}"


def thousands(n) -> str:
    return f"{int(n):,}"


def write(path: Path, body: str) -> None:
    path.write_text(body.rstrip() + "\n")
    print("wrote", path.name)


# ---------------------------------------------------------------------------------------------
# Main Table 1: oxide-minus-halide contrasts under every rule, both metrics, observed and bootstrap
# ---------------------------------------------------------------------------------------------
def table_contrasts(summary: Path) -> str:
    oh = pd.read_csv(summary / "reference_oxide_halide.csv")
    cols = ("count", "coverage", "own_half", "count-coverage", "count-own_half")
    out = [r"\begin{tabular}{@{}llrrrrr@{}}", r"\toprule",
           r" & & \multicolumn{3}{c}{Oxide $-$ halide gain} & \multicolumn{2}{c}{Paired rule difference}\\",
           r"\cmidrule(lr){3-5}\cmidrule(l){6-7}",
           r"Model & Estimate & Common count & Matched coverage & Own half & Count $-$ coverage & Count $-$ own half\\",
           r"\midrule"]
    for k, (metric, title, d) in enumerate((("daf", "DAF gain", 2), ("precision", "Precision gain", 3))):
        if k:
            out.append(r"\addlinespace[2pt]")
        out.append(rf"\multicolumn{{7}}{{@{{}}l}}{{\textit{{{title}}}}}\\")
        for m in MODELS:
            x = oh[(oh.model == m) & (oh.metric == metric)].set_index("quantity")
            obs = " & ".join(num(x.loc[c, "observed"], d) for c in cols)
            boot = " & ".join(f"{num(x.loc[c, 'median'], d)} {ci(x.loc[c, 'lower'], x.loc[c, 'upper'], d)}" for c in cols)
            out.append(rf"{NAME[m]} & observed & {obs}\\")
            out.append(rf" & median [CI] & {boot}\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------
# Main Table 2: predicted-stable calls and reference-stable hits behind every endpoint
# ---------------------------------------------------------------------------------------------
def table_shortlists(summary: Path) -> str:
    sl = pd.read_csv(summary / "reference_shortlists.csv")
    sl = sl[(sl.arm == "reference") & (sl.population == "all")]
    ends = ("own_half_L", "own_half_T", "count_L", "count_T", "coverage_L", "coverage_M", "coverage_T")
    out = [r"\begin{tabular}{@{}llrrrrrrr@{}}", r"\toprule",
           r" & & \multicolumn{2}{c}{Own half} & \multicolumn{2}{c}{Common count} & \multicolumn{3}{c}{Matched coverage}\\",
           r"\cmidrule(lr){3-4}\cmidrule(lr){5-6}\cmidrule(l){7-9}",
           r"Model ($Y_\mathrm{L}$) & & All calls & Half & $Y_\mathrm{L}$ & $Y_\mathrm{T}$ & 90\% & 70\% & 50\%\\",
           r"\midrule"]
    for i, m in enumerate(MODELS):
        if i:
            out.append(r"\addlinespace[2pt]")
        for j, f in enumerate(("oxide", "halide")):
            x = sl[(sl.model == m) & (sl.family == f)].set_index("endpoint")
            label = rf"{NAME[m]} ({thousands(x.y_loose.iloc[0])})" if j == 0 else ""
            hits = " & ".join(f"{thousands(x.loc[e, 'hits'])}/{thousands(x.loc[e, 'calls'])}" for e in ends)
            prec = " & ".join(rf"\textit{{{x.loc[e, 'precision']:.3f}}}" for e in ends)
            out.append(rf"{label} & {CODE[f]} & {hits}\\")
            out.append(rf" & & {prec}\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------
# Supplementary tables
# ---------------------------------------------------------------------------------------------
def table_gains(results: Path, metric: str, d: int) -> str:
    g = pd.read_csv(results / "gains.csv")
    g = g[(g.arm == "reference") & (g.population == "all") & (g.metric == metric)]
    out = [r"\begin{tabular}{@{}llrrr@{}}", r"\toprule",
           r"Model & Chemistry & Common count & Matched coverage & Own half\\", r"\midrule"]
    for i, m in enumerate(MODELS):
        if i:
            out.append(r"\addlinespace[2pt]")
        for j, f in enumerate(FAM):
            x = g[(g.model == m) & (g.family == f)].set_index("rule")
            cells = " & ".join(est(x.loc[r, "observed"], x.loc[r, "lower"], x.loc[r, "upper"], d) for r in RULES)
            out.append(rf"{NAME[m] if j == 0 else ''} & {CODE[f]} & {cells}\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


def table_multiplicity(summary: Path, ref10k: Path) -> str:
    mu = pd.read_csv(summary / "multiplicity.csv")
    tk = pd.read_csv(ref10k / "multiplicity.csv").set_index(["rule", "metric"])
    out = [r"\begin{tabular}{@{}llrrrrrrr@{}}", r"\toprule",
           r" & & \multicolumn{4}{c}{Reference models (60 cells)} & \multicolumn{2}{c}{32 records (480 cells)} & Shuffled\\",
           r"\cmidrule(lr){3-6}\cmidrule(lr){7-8}\cmidrule(l){9-9}",
           r"Rule & Metric & CI excl.\ 0 & BH & CI excl.\ 0$^{a}$ & Holm$^{a}$ & CI excl.\ 0 & BH & CI excl.\ 0\\",
           r"\midrule"]
    names = dict(RULE_NAME, count_adaptive="Adaptive count")
    for r in ("count", "count_adaptive", "coverage", "own_half"):
        for metric in ("daf", "precision"):
            a = mu[(mu.set == "reference") & (mu.population == "all") & (mu.rule == r) & (mu.metric == metric)].iloc[0]
            b = mu[(mu.set == "roster") & (mu.population == "all") & (mu.rule == r) & (mu.metric == metric)].iloc[0]
            s = mu[(mu.population == "confidence_shuffled") & (mu.rule == r) & (mu.metric == metric)]
            t = tk.loc[(r, metric)]
            label = names[r] if metric == "daf" else ""
            out.append(rf"{label} & {'DAF' if metric == 'daf' else 'precision'} & {a.ci_excludes_zero} & {a.bh} & "
                       rf"{int(t.ci_excludes_zero)} & {int(t.holm)} & {b.ci_excludes_zero} & {b.bh} & {int(s.ci_excludes_zero.sum())}\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


def table_oxyhalides(summary: Path) -> str:
    oh = pd.read_csv(summary / "reference_oxide_halide.csv")
    sens = pd.read_csv(summary / "sensitivity.csv")
    out = [r"\begin{tabular}{@{}llrrrr@{}}", r"\toprule",
           r" & & \multicolumn{3}{c}{Oxide $-$ halide DAF gain} & Paired\\", r"\cmidrule(lr){3-5}",
           r"Model & Population & Common count & Matched coverage & Own half & Count $-$ coverage\\", r"\midrule"]
    pops = (("all", "all structures"), ("oxyhalides_excluded", "oxyhalides removed"),
            ("oxyhalides_as_oxides", "oxyhalides as oxides"))
    g = pd.read_csv(summary.parent / "contrasts.csv")
    g = g[(g.arm == "reference") & (g.left == "oxide") & (g.right == "halide") & (g.metric == "daf")]
    for i, m in enumerate(MODELS):
        if i:
            out.append(r"\addlinespace[2pt]")
        for j, (p, label) in enumerate(pops):
            x = g[(g.model == m) & (g.population == p)].set_index("rule")
            cells = [est(x.loc[r, "observed"], x.loc[r, "lower"], x.loc[r, "upper"], 2) for r in RULES]
            y = sens[(sens.model == m) & (sens.population == p) & (sens["first"] == "count")
                     & (sens["second"] == "coverage") & (sens.metric == "daf")].iloc[0]
            cells.append(est(y.observed, y.lower, y.upper, 2))
            out.append(rf"{NAME[m] if j == 0 else ''} & {label} & {' & '.join(cells)}\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


def table_subsets(summary: Path) -> str:
    sens = pd.read_csv(summary / "sensitivity.csv")
    sens = sens[(sens["first"] == "count") & (sens["second"] == "coverage") & (sens.metric == "daf")]
    rows = [("all", "All structures")]
    rows += [(f"without_{e}", f"without {e}") for e in ("Ni", "Al", "Ge", "Cu", "Fe", "Sn", "Si", "F", "S", "N", "P")]
    rows += [(f"round_{k}", f"round {k} only") for k in range(1, 6)]
    rows += [("oxides_without_U_metals", "U-metal oxides removed"), ("oxides_with_U_metals_only", "U-metal oxides only"),
             ("confidence_shuffled", "shuffled ranking (null)")]
    out = [r"\begin{tabular}{@{}lrrrr@{}}", r"\toprule",
           r"Population & " + " & ".join(NAME[m] for m in MODELS) + r"\\", r"\midrule"]
    for p, label in rows:
        cells = []
        for m in MODELS:
            y = sens[(sens.model == m) & (sens.population == p)]
            if y.empty:
                cells.append("--")
                continue
            y = y.iloc[0]
            centre = y["median"] if p == "confidence_shuffled" else y.observed
            cells.append(est(centre, y.lower, y.upper, 2))
        out.append(rf"{label} & {' & '.join(cells)}\\")
        if p in ("all", "without_P", "round_5"):
            out.append(r"\addlinespace[2pt]")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


def table_mechanism(summary: Path) -> str:
    u = pd.read_csv(summary / "u_mechanism.csv").set_index("model")
    out = [r"\begin{tabular}{@{}lrrrrrrrr@{}}", r"\toprule",
           r" & \multicolumn{2}{c}{U-metal share} & \multicolumn{3}{c}{Top-decile precision} & False top-decile & \multicolumn{2}{c}{Median $\Delta E$ (eV atom$^{-1}$)}\\",
           r"\cmidrule(lr){2-3}\cmidrule(lr){4-6}\cmidrule(l){8-9}",
           r"Model & all calls & top decile & all & U metal & other & calls, U share & U metal & other\\",
           r"\midrule"]
    for m in MODELS:
        x = u.loc[m]
        out.append(rf"{NAME[m]} & {x.u_share_calls:.2f} & {x.u_share_top:.2f} & {x.precision_top:.2f} & "
                   rf"{x.precision_top_u:.2f} & {x.precision_top_non_u:.2f} & {int(x.false_top)}, {x.u_share_false_top:.2f} & "
                   rf"{num(x.median_err_top_u, 2)} & {num(x.median_err_top_non_u, 3)}\\")
    out += [r"\midrule",
            r" & \multicolumn{4}{c}{Oxide $-$ halide DAF gain, matched coverage} & \multicolumn{4}{c}{Count $-$ coverage, DAF}\\",
            r"\cmidrule(lr){2-5}\cmidrule(l){6-9}",
            r" & \multicolumn{2}{r}{all oxides} & \multicolumn{2}{r}{U-metal oxides removed} & \multicolumn{2}{r}{all oxides} & \multicolumn{2}{r}{U-metal oxides removed}\\",
            r"\midrule"]
    for m in MODELS:
        x = u.loc[m]
        out.append(rf"{NAME[m]} & \multicolumn{{2}}{{r}}{{{est(x.coverage_observed, x.coverage_lower, x.coverage_upper, 2)}}} & "
                   rf"\multicolumn{{2}}{{r}}{{{est(x.coverage_noU_observed, x.coverage_noU_lower, x.coverage_noU_upper, 2)}}} & "
                   rf"\multicolumn{{2}}{{r}}{{{est(x.count_minus_coverage_observed, x.count_minus_coverage_lower, x.count_minus_coverage_upper, 2)}}} & "
                   rf"\multicolumn{{2}}{{r}}{{{est(x.count_minus_coverage_noU_observed, x.count_minus_coverage_noU_lower, x.count_minus_coverage_noU_upper, 2)}}}\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


def table_temporal(summary: Path) -> str:
    t = pd.read_csv(summary / "temporal.csv")
    out = [r"\begin{tabular}{@{}llr" + "r" * len(FAM) + r"rl@{}}", r"\toprule",
           r"Model & Population & Structures & " + " & ".join(CODE[f] for f in FAM) + r" & OX rank & Leader\\",
           r"\midrule"]
    for i, m in enumerate(MODELS):
        if i:
            out.append(r"\addlinespace[2pt]")
        for j, (_, x) in enumerate(t[t.model == m].iterrows()):
            gains = [x[f"daf_gain_{CODE[f]}"] for f in FAM]
            best = int(np.nanargmax(gains))
            cells = [(rf"\textbf{{{num(v, 2)}}}" if k == best else num(v, 2)) for k, v in enumerate(gains)]
            pop = x.population.replace("rounds 4-5", "rounds 4--5")
            out.append(rf"{NAME[m] if j == 0 else ''} & {pop} & {thousands(x.structures)} & {' & '.join(cells)} & "
                       rf"{int(x.oxide_rank)} & {CODE[x.leader]}\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


def table_roster(summary: Path, results: Path) -> str:
    c = pd.read_csv(results / "contrasts.csv")
    c = c[(c.arm != "reference") & (c.population == "all") & (c.left == "oxide") & (c.right == "halide") & (c.metric == "daf")]
    d = pd.read_csv(results / "rule_differences.csv")
    d = d[(d.arm != "reference") & (d.population == "all") & (d.left == "oxide") & (d.right == "halide") & (d.metric == "daf")
          & (d["first"] == "count") & (d["second"] == "coverage")].set_index("model")
    names = record_names(FIGURE_SCRIPT)
    out = [r"\begin{tabular}{@{}llrrrr@{}}", r"\toprule",
           r" & & \multicolumn{3}{c}{Oxide $-$ halide DAF gain} & Paired\\", r"\cmidrule(lr){3-5}",
           r"Arm & Record & Common count & Matched coverage & Own half & Count $-$ coverage\\", r"\midrule"]
    for k, (arm, label) in enumerate((("MP-derived", "MP-derived"), ("extended", "Extended"))):
        if k:
            out.append(r"\addlinespace[2pt]")
        sub = c[c.arm == arm]
        for j, rec in enumerate(sorted(sub.model.unique())):
            x = sub[sub.model == rec].set_index("rule")
            cells = [est(x.loc[r, "observed"], x.loc[r, "lower"], x.loc[r, "upper"], 2) for r in RULES]
            y = d.loc[rec]
            cells.append(est(y.observed, y.lower, y.upper, 2))
            shown = names.get(rec, rec)
            shown = shown.replace("_", r"\_")
            out.append(rf"{label if j == 0 else ''} & {shown} & {' & '.join(cells)}\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


def table_sweeps(summary: Path) -> str:
    """Oxide-halide DAF contrast as the tight endpoint moves; bold where the 95% interval excludes zero."""
    sw = pd.read_csv(summary / "sweeps.csv")
    sw = sw[(sw.arm == "reference") & (sw.population == "all") & (sw.metric == "daf")]

    def cells(x, keys):
        out = []
        for k in keys:
            r = x[np.isclose(x.tight, k)]
            if r.empty:
                out.append("")
                continue
            r = r.iloc[0]
            v = num(r.observed, 2)
            out.append(rf"\textbf{{{v}}}" if (r.lower > 0 or r.upper < 0) else v)
        return out

    ratios = [round(0.1 * k, 1) for k in range(1, 10)]
    out = [r"\begin{tabular}{@{}ll" + "r" * 9 + r"@{}}", r"\toprule",
           r" & & \multicolumn{9}{c}{Tight endpoint}\\", r"\cmidrule(l){3-11}",
           r"Rule & Model & " + " & ".join(f"{k:.1f}" for k in ratios) + r"\\", r"\midrule"]
    for k, (rule, label) in enumerate((("count", "Common count"), ("own_half", "Own half"), ("coverage", "Matched coverage"))):
        if k:
            out.append(r"\addlinespace[2pt]")
        for j, m in enumerate(MODELS):
            x = sw[(sw.model == m) & (sw.family_rule == rule)]
            out.append(rf"{label if j == 0 else ''} & {NAME[m]} & {' & '.join(cells(x, ratios))}\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


def record_names(figure_script: Path) -> dict[str, str]:
    """Display names of the roster records, read from the RECORD literal of make_figures.py."""
    import ast
    tree = ast.parse(figure_script.read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "RECORD" for t in node.targets):
            return ast.literal_eval(node.value)
    return {}


def table_attribution(secondary: Path, figure_script: Path) -> str:
    """Architecture attribution of the 32 records: two arms side by side, sources linked."""
    names = record_names(figure_script)
    att = pd.read_csv(secondary / "model_attribution.csv").sort_values("record")
    arms = [att[att.training_arm == "MP-derived"], att[att.training_arm != "MP-derived"]]

    def cell(r):
        return rf"{names.get(r.record, r.record)} & \href{{{r.architecture_url}}}{{{r.architecture_source}}}"

    out = [r"\begin{tabular}{@{}llll@{}}", r"\toprule",
           r"\multicolumn{2}{c}{MP-derived} & \multicolumn{2}{c}{Extended-data-derived}\\",
           r"\cmidrule(lr){1-2}\cmidrule(l){3-4}",
           r"Record & Architecture source & Record & Architecture source\\", r"\midrule"]
    for a, b in zip(arms[0].itertuples(), arms[1].itertuples()):
        out.append(cell(a) + " & " + cell(b) + r"\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


# Secondary analyses: exported CSVs of the study archive (Zenodo concept 10.5281/zenodo.21130294).
def table_tm(old: Path) -> str:
    t = pd.read_csv(old / "transition_metal_endpoints.csv")
    lab = dict(tm_oxide="TM", maingroup_oxide="MG")
    out = [r"\begin{tabular}{@{}llrrrr@{}}", r"\toprule",
           r"Model & Group & Calls & Precision, all calls & Precision, own half & DAF gain\\", r"\midrule"]
    for i, m in enumerate(MODELS):
        for j, (_, x) in enumerate(t[t.model == m].iterrows()):
            out.append(rf"{NAME[m] if j == 0 else ''} & {lab[x.group]} & {thousands(x.n_called_stable)} & "
                       rf"{x.precision_full:.3f} & {x.precision_conf_half:.3f} & {x.daf_gain:.2f}\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


def table_subclasses(old: Path) -> str:
    t = pd.read_csv(old / "oxide_subclass_intervals.csv")
    lab = {"mid": "mid", "high": "high", "very_high": "very high", "corr_sensitive": "inside", "corr_clean": "outside"}
    out = [r"\begin{tabular}{@{}lllrrr@{}}", r"\toprule",
           r"Partition & Model & Group & Structures & $Y_\mathrm{L}$ & DAF gain [95\% CI]\\", r"\midrule"]
    prev = None
    for _, x in t.iterrows():
        if prev is not None and x.axis != prev:
            out.append(r"\addlinespace[2pt]")
        out.append(rf"{x.axis if x.axis != prev else ''} & {NAME[x.model]} & {lab.get(x.subclass, x.subclass)} & "
                   rf"{thousands(x.n)} & {thousands(x.y_loose)} & {num(x['median'], 2)} {ci(x.lower, x.upper, 2)}\\")
        prev = x.axis
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


def sig3(x: float) -> str:
    """Three significant figures without scientific notation (2.212 -> 2.21, 0.11734 -> 0.117)."""
    from math import floor, log10
    if x == 0 or not np.isfinite(x):
        return "0"
    d = max(0, 2 - int(floor(log10(abs(x)))))
    return num(round(x, d), d)


def table_tail_calibration(old: Path) -> str:
    tail = pd.read_csv(old / "oxide_error_tails.csv").set_index("model")
    cal = pd.read_csv(old / "test_half_calibration.csv")
    alloc = pd.read_csv(old / "temporal_and_allocation.csv").set_index("model")
    out = [r"\begin{tabular}{@{}lrrrr" + "r" * len(FAM) + r"rrr@{}}", r"\toprule",
           r" & \multicolumn{3}{c}{Oxide error tail} & & \multicolumn{6}{c}{Calibration gap, test half} & \multicolumn{3}{c}{Mean DAF at 70\% coverage}\\",
           r"\cmidrule(lr){2-4}\cmidrule(lr){6-11}\cmidrule(l){12-14}",
           r"Model & SSE share & RMSE & without & $\sigma$ & " + " & ".join(CODE[f] for f in FAM)
           + r" & global & greedy & difference\\", r"\midrule"]
    for m in MODELS:
        x = tail.loc[m]
        c = cal[cal.model == m].set_index("stratum")
        a = alloc.loc[m]
        gaps = " & ".join(f"{c.loc[f, 'gap']:.2f}" for f in FAM)
        out.append(rf"{NAME[m]} & {sig3(x.share_of_sse_in_top1)} & {sig3(x.rmse_all)} & {sig3(x.rmse_drop_worst1_row)} & "
                   rf"{sig3(c.sigma.iloc[0])} & {gaps} & {a.mean_daf_global:.2f} & {a.mean_daf_knap:.2f} & {num(a.mean_daf_gain, 2)}\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--secondary", type=Path, required=True, help="folder with the secondary-analysis CSVs")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    s = a.results / "summary"
    write(a.out / "table1_contrasts.tex", table_contrasts(s))
    write(a.out / "table2_shortlists.tex", table_shortlists(s))
    write(a.out / "supp_gains_daf.tex", table_gains(a.results, "daf", 2))
    write(a.out / "supp_gains_precision.tex", table_gains(a.results, "precision", 3))
    write(a.out / "supp_multiplicity.tex", table_multiplicity(s, a.results / "reference_10k"))
    write(a.out / "supp_oxyhalides.tex", table_oxyhalides(s))
    write(a.out / "supp_subsets.tex", table_subsets(s))
    write(a.out / "supp_mechanism.tex", table_mechanism(s))
    write(a.out / "supp_sweeps.tex", table_sweeps(s))
    write(a.out / "supp_temporal.tex", table_temporal(s))
    write(a.out / "supp_roster.tex", table_roster(s, a.results))
    write(a.out / "supp_model_attribution.tex",
          table_attribution(a.secondary, FIGURE_SCRIPT))
    write(a.out / "supp_tm.tex", table_tm(a.secondary))
    write(a.out / "supp_subclasses.tex", table_subclasses(a.secondary))
    write(a.out / "supp_tail_calibration.tex", table_tail_calibration(a.secondary))


if __name__ == "__main__":
    main()
