"""Write the LaTeX tables of the article (Tables 1 and 2) and Supplementary Table S1.

Usage:
    python make_tables.py --results results --secondary secondary --out tables

Values come from the result CSVs written by run_analysis.py and summarise.py.  Supplementary
Table S1 takes the arms and training sets from roster.json and the architecture references from
secondary/model_attribution.csv; its citations resolve in the Supplementary References.  Values
are rounded for display only.
"""
from __future__ import annotations

import argparse
import itertools
import json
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
ROSTER = Path(__file__).resolve().parents[1] / "roster.json"
DATA_ORDER = ("MPtrj", "OMat24", "sAlex", "Alex", "OpenLAM", "MatterSim", "Orb-LINUS")
DATA_NAME = {"Orb-LINUS": "Orb"}
CITE_OVERRIDE = {"eqnorm_mptrj": "eqnorm2025"}     # no publication; the model-owner repository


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
# Supplementary Table S1
# ---------------------------------------------------------------------------------------------
def record_names(figure_script: Path) -> dict[str, str]:
    """Display names of the roster records, read from the RECORD literal of make_figures.py."""
    import ast
    tree = ast.parse(figure_script.read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "RECORD" for t in node.targets):
            return ast.literal_eval(node.value)
    return {}


def table_attribution(secondary: Path, figure_script: Path, roster_file: Path) -> str:
    """Training data and architecture reference of the 32 records, MPtrj-only arm beside the extended arm."""
    names = record_names(figure_script)
    roster = json.loads(roster_file.read_text())
    sets = roster["training_sets"]
    att = pd.read_csv(secondary / "model_attribution.csv").set_index("record")
    cite = {r: CITE_OVERRIDE.get(r) or att.loc[r, "architecture_reference"] for r in sets}
    left, right = sorted(roster["MP_arm"]["models"]), sorted(roster["OMat_arm"]["models"])
    assert all(sets[r] == ["MPtrj"] for r in left) and all(sets[r] != ["MPtrj"] for r in right)

    def data(r):
        return ", ".join(DATA_NAME.get(d, d) for d in sorted(sets[r], key=DATA_ORDER.index))

    out = [r"\begin{tabular}{@{}ll@{\hspace{16pt}}lll@{}}", r"\toprule",
           rf"\multicolumn{{2}}{{@{{}}l}}{{MPtrj only ({len(left)})}} & "
           rf"\multicolumn{{3}}{{l@{{}}}}{{Extended data ({len(right)})}}\\",
           r"\cmidrule(r{10pt}){1-2}\cmidrule(l){3-5}",
           r"Record & Ref. & Record & Training data & Ref.\\", r"\midrule"]
    for a, b in itertools.zip_longest(left, right):
        cells = [names[a], rf"\citep{{{cite[a]}}}"] if a else ["", ""]
        cells += [names[b], data(b), rf"\citep{{{cite[b]}}}"] if b else ["", "", ""]
        out.append(" & ".join(cells) + r"\\")
    out += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--secondary", type=Path, required=True, help="folder with the secondary-analysis CSVs")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--roster", type=Path, default=ROSTER, help="roster.json with arms and training sets")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    s = a.results / "summary"
    write(a.out / "table1_contrasts.tex", table_contrasts(s))
    write(a.out / "table2_shortlists.tex", table_shortlists(s))
    write(a.out / "supp_model_attribution.tex", table_attribution(a.secondary, FIGURE_SCRIPT, a.roster))

if __name__ == "__main__":
    main()
