"""Supplementary Fig. S1: holdout ranks and the secondary analyses kept from the first submission.

Usage:
    python make_si_figure.py --results results --secondary secondary --out figures

Panel a uses the revision analysis (summary/temporal.csv).  Panels b-g use the exported CSVs of the
submitted archive (within-oxide partitions, error tail, calibration and allocation), which the
revision did not recompute.  Style and helpers are shared with make_figures.py.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_figures import (CODE, COLOR, DARK, FAM, GREY, INK, MID, MNAME, MODELS, U_DARK, VIOLET,  # noqa: E402
                          Canvas, fmt2, rows_axis, write_source, zero_line)

OX_LIGHT = "#f3a68c"


def heat(ax, values, colour_values, cmap, vmin, vmax, outline=None, fontsize=7.8, fmt=fmt2):
    """Annotated heat map with one outlined cell per row (index in ``outline``)."""
    n, m = values.shape
    ax.imshow(colour_values, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    for i in range(n):
        for j in range(m):
            c = (colour_values[i, j] - vmin) / (vmax - vmin)
            ax.text(j, i, fmt(values[i, j]), ha="center", va="center", fontsize=fontsize,
                    color="white" if c > 0.55 else INK)
        if outline is not None and outline[i] is not None:
            ax.add_patch(Rectangle((outline[i] - 0.5, i - 0.5), 1, 1, fill=False, ec=INK, lw=1.0))
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def panel_a(cv, temporal: pd.DataFrame):
    cv.head(0, 4, "a", "Own-half DAF gain by holdout")
    pops = ["all rounds", "round 5", "rounds 4-5"]
    shown = {"all rounds": "all rounds", "round 5": "round 5", "rounds 4-5": "rounds 4–5"}
    x0, cw, rh, gap, y0 = 27.0, 7.6, 3.5, 1.4, 15.0
    rows = []
    for k, m in enumerate(MODELS):
        t = temporal[temporal.model == m].set_index("population").loc[pops]
        vals = t[[f"daf_gain_{CODE[f]}" for f in FAM]].to_numpy()
        ranks = np.argsort(np.argsort(-vals, axis=1), axis=1)          # 0 = largest gain
        top = y0 + k * (3 * rh + gap)
        ax = cv.ax(x0, top, 6 * cw, 3 * rh)
        heat(ax, vals, 5 - ranks, VIOLET, -0.5, 5.5, outline=[int(np.argmax(v)) for v in vals], fontsize=7.6)
        ax.add_patch(Rectangle((-0.5, -0.5), 1, 3, fill=False, ec=COLOR["oxide"], lw=1.3, ls=(0, (2, 1))))
        cv.text(0, top + 1.5 * rh, MNAME[m], fontsize=8.5, fontweight="bold", va="center")
        for i, p in enumerate(pops):
            cv.text(x0 - 1.2, top + (i + 0.5) * rh, shown[p], fontsize=8, ha="right", va="center")
            cv.text(x0 + 6 * cw + 4.5, top + (i + 0.5) * rh, str(int(t.loc[p, "oxide_rank"])), fontsize=8,
                    ha="center", va="center")
            rows.append(dict(model=m, population=p, oxide_rank=int(t.loc[p, "oxide_rank"]),
                             **{CODE[f]: vals[i, j] for j, f in enumerate(FAM)}))
    for j, f in enumerate(FAM):
        cv.text(x0 + (j + 0.5) * cw, y0 - 2.0, CODE[f], fontsize=8, ha="center")
    cv.text(x0 + 6 * cw + 4.5, y0 - 2.0, "OX rank", fontsize=8, ha="center")
    return pd.DataFrame(rows)


def panel_b(cv, tm: pd.DataFrame):
    cv.head(92, 4, "b", "Transition-metal and main-group oxides")
    ax = cv.ax(116, 15, 40, 47.6)
    groups = [("tm_oxide", "TM", U_DARK), ("maingroup_oxide", "MG", OX_LIGHT)]
    y, rows = 0, []
    for k, m in enumerate(MODELS):
        for g, short, colour in groups:
            r = tm[(tm.model == m) & (tm.group == g)].iloc[0]
            ax.plot([r.precision_full, r.precision_conf_half], [y, y], color=colour, lw=1.3, zorder=1)
            ax.plot(r.precision_full, y, "o", ms=4.2, mfc="white", mec=colour, mew=1.0, zorder=2)
            ax.plot(r.precision_conf_half, y, "o", ms=4.2, mfc=colour, mec=colour, zorder=2)
            cv.text(115, 15 + 47.6 * (y + 0.5) / 8.0, short, fontsize=8, ha="right", va="center")
            cv.text(162, 15 + 47.6 * (y + 0.5) / 8.0, f"{int(r.n_called_stable):,}", fontsize=8, ha="right", va="center")
            cv.text(176, 15 + 47.6 * (y + 0.5) / 8.0, fmt2(r.daf_gain), fontsize=8, ha="right", va="center")
            rows.append(dict(model=m, group=short, calls=int(r.n_called_stable), precision_all=r.precision_full,
                             precision_half=r.precision_conf_half, daf_gain=r.daf_gain))
            y += 1
        cv.text(92, 15 + 47.6 * (2 * k + 1) / 8.0, MNAME[m], fontsize=8.5, fontweight="bold", va="center")
        if k % 2 == 0:
            ax.axhspan(2 * k - 0.5, 2 * k + 1.5, color="#f2f2f2", lw=0, zorder=0)
    rows_axis(ax, 8)
    ax.set_xlim(0.48, 1.0)
    ax.set_xticks([0.5, 0.75, 1.0])
    ax.set_xticklabels(["0.5", "0.75", "1"])
    ax.set_xlabel("precision, all calls → half")
    cv.text(162, 13.2, "calls", fontsize=8, ha="right")
    cv.text(176, 13.2, "DAF gain", fontsize=8, ha="right")
    cv.key(116, 7.0, [Line2D([], [], color=U_DARK, lw=1.3), Line2D([], [], color=OX_LIGHT, lw=1.3)],
           ["transition-metal (TM)", "main-group (MG)"], handlelength=1.2)
    return pd.DataFrame(rows)


def forest(cv, ax, sub: pd.DataFrame, classes, label_x, top, height):
    rows, y = [], 0
    n = len(MODELS) * len(classes)
    for k, m in enumerate(MODELS):
        for cls, colour in classes:
            r = sub[(sub.model == m) & (sub.subclass == cls)].iloc[0]
            ax.plot([r.lower, r.upper], [y, y], color=colour, lw=1.2)
            ax.plot(r["median"], y, "o", ms=4.0, color=colour)
            rows.append(dict(model=m, subclass=cls, structures=int(r.n), y_loose=int(r.y_loose),
                             median=r["median"], lower=r.lower, upper=r.upper))
            y += 1
        cv.text(label_x, top + height * (k * len(classes) + len(classes) / 2) / n, MNAME[m], fontsize=8.5,
                fontweight="bold", va="center")
        if k % 2 == 0:
            ax.axhspan(k * len(classes) - 0.5, (k + 1) * len(classes) - 0.5, color="#f2f2f2", lw=0, zorder=0)
    rows_axis(ax, n)
    zero_line(ax)
    ax.set_xlabel("common-count DAF gain")
    return pd.DataFrame(rows)


def panel_c(cv, sub: pd.DataFrame):
    cv.head(0, 75, "c", "Formal cation valence")
    classes = [("mid", OX_LIGHT), ("high", COLOR["oxide"]), ("very_high", U_DARK)]
    ax = cv.ax(18, 86, 64, 44)
    out = forest(cv, ax, sub[sub.axis == "Formal valence"], classes, 0, 86, 44)
    ax.set_xlim(-3.3, 1.9)
    cv.key(18, 78.5, [Line2D([], [], color=c, marker="o", ms=4, lw=1.2) for _, c in classes],
           ["mid (1.5–2.5]", "high (2.5–3.5]", "very high (>3.5)"], handlelength=1.2, columnspacing=0.8)
    return out


def panel_d(cv, sub: pd.DataFrame):
    cv.head(92, 75, "d", "Correction-sensitive element set")
    classes = [("corr_sensitive", U_DARK), ("corr_clean", GREY)]
    ax = cv.ax(110, 86, 66, 44)
    out = forest(cv, ax, sub[sub.axis == "Correction set"], classes, 92, 86, 44)
    ax.set_xlim(-1.4, 1.6)
    cv.key(110, 78.5, [Line2D([], [], color=c, marker="o", ms=4, lw=1.2) for _, c in classes],
           ["inside the set", "outside the set"], handlelength=1.2)
    return out


def panel_e(cv, tail: pd.DataFrame):
    cv.head(0, 143, "e", "Largest-error oxide row")
    t = tail.set_index("model").loc[MODELS]
    top, h = 151, 22
    a1 = cv.ax(15, top, 20, h)
    a1.barh(range(4), t.share_of_sse_in_top1 * 100, height=0.55, color=DARK)
    rows_axis(a1, 4)
    a1.set_xlim(0, 100)
    a1.set_xticks([0, 50, 100])
    a1.set_xlabel("SSE share (%)")
    for i, m in enumerate(MODELS):
        cv.text(13.5, top + h * (i + 0.5) / 4, MNAME[m], fontsize=8, ha="right", va="center")
        v = t.loc[m, "share_of_sse_in_top1"] * 100
        a1.text(v + 3 if v < 60 else v - 3, i, f"{v:.1f}", fontsize=7.6, va="center",
                ha="left" if v < 60 else "right", color=INK if v < 60 else "white")
    a2 = cv.ax(42, top, 24, h)
    for i, m in enumerate(MODELS):
        a2.plot([t.loc[m, "rmse_drop_worst1_row"], t.loc[m, "rmse_all"]], [i, i], color=MID, lw=1.2, zorder=1)
        a2.plot(t.loc[m, "rmse_all"], i, "s", ms=4, mfc="white", mec=INK, mew=0.9, zorder=2)
        a2.plot(t.loc[m, "rmse_drop_worst1_row"], i, "o", ms=4, color=INK, zorder=2)
    rows_axis(a2, 4)
    a2.set_xscale("log")
    a2.set_xlim(0.05, 4)
    a2.set_xticks([0.1, 1])
    a2.set_xticklabels(["0.1", "1"])
    a2.set_xlabel("RMSE (eV atom$^{-1}$)")
    cv.key(42, 146.2, [Line2D([], [], ls="none", marker="s", ms=4, mfc="white", mec=INK),
                       Line2D([], [], ls="none", marker="o", ms=4, color=INK)], ["all rows", "row removed"],
           handlelength=0.8, columnspacing=0.6)
    return t.reset_index()[["model", "share_of_sse_in_top1", "rmse_all", "rmse_drop_worst1_row"]]


def panel_f(cv, cal: pd.DataFrame):
    cv.head(72, 143, "f", "Calibration gap, test half")
    vals = np.array([[cal[(cal.model == m) & (cal.stratum == f)].gap.iloc[0] for f in FAM] for m in MODELS])
    x0, cw, top, rh = 85.0, 7.0, 155.0, 4.6
    ax = cv.ax(x0, top, 6 * cw, 4 * rh)
    heat(ax, vals, vals, VIOLET, 0.0, 0.36, outline=[int(np.argmax(v)) for v in vals], fontsize=7.6)
    for i, m in enumerate(MODELS):
        cv.text(x0 - 1.2, top + (i + 0.5) * rh, MNAME[m], fontsize=8, ha="right", va="center")
    for j, f in enumerate(FAM):
        cv.text(x0 + (j + 0.5) * cw, top - 1.4, CODE[f], fontsize=8, ha="center")
    rows = [dict(model=m, **{CODE[f]: vals[i, j] for j, f in enumerate(FAM)}) for i, m in enumerate(MODELS)]
    return pd.DataFrame(rows)


def panel_g(cv, alloc: pd.DataFrame):
    cv.head(134, 143, "g", "Allocation, 70% coverage")
    a = alloc.set_index("model").loc[MODELS]
    top, h = 155, 18.4
    ax = cv.ax(146, top, 21, h)
    for i, m in enumerate(MODELS):
        ax.plot([a.loc[m, "mean_daf_knap"], a.loc[m, "mean_daf_global"]], [i, i], color=MID, lw=1.2, zorder=1)
        ax.plot(a.loc[m, "mean_daf_global"], i, "o", ms=4, mfc="white", mec=INK, mew=0.9, zorder=2)
        ax.plot(a.loc[m, "mean_daf_knap"], i, "o", ms=4, color=INK, zorder=2)
        cv.text(145, top + h * (i + 0.5) / 4, MNAME[m], fontsize=8, ha="right", va="center")
        cv.text(178.5, top + h * (i + 0.5) / 4, fmt2(a.loc[m, "mean_daf_gain"]), fontsize=7.8, ha="right", va="center")
    rows_axis(ax, 4)
    ax.set_xlim(2.8, 6.2)
    ax.set_xticks([3, 4, 5, 6])
    ax.set_xlabel("mean DAF")
    cv.text(178.5, top - 1.4, "Δ", fontsize=8, ha="right")
    cv.key(140, 146.2, [Line2D([], [], ls="none", marker="o", ms=4, mfc="white", mec=INK),
                        Line2D([], [], ls="none", marker="o", ms=4, color=INK)], ["global", "greedy"],
           handlelength=0.8, columnspacing=0.6)
    return a.reset_index()[["model", "mean_daf_global", "mean_daf_knap", "mean_daf_gain"]]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--secondary", type=Path, required=True, help="folder with the secondary-analysis CSVs")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    old = a.secondary
    cv = Canvas(180, 182)
    src = {
        "a": panel_a(cv, pd.read_csv(a.results / "summary" / "temporal.csv")),
        "b": panel_b(cv, pd.read_csv(old / "transition_metal_endpoints.csv")),
        "c": panel_c(cv, pd.read_csv(old / "oxide_subclass_intervals.csv")),
        "d": panel_d(cv, pd.read_csv(old / "oxide_subclass_intervals.csv")),
        "e": panel_e(cv, pd.read_csv(old / "oxide_error_tails.csv")),
        "f": panel_f(cv, pd.read_csv(old / "test_half_calibration.csv")),
        "g": panel_g(cv, pd.read_csv(old / "temporal_and_allocation.csv")),
    }
    cv.save(a.out, "supplementary_figure1")
    (a.out / "source_data").mkdir(parents=True, exist_ok=True)
    write_source(src, a.out / "source_data" / "Source_Data_Supplementary_Fig1.xlsx")


if __name__ == "__main__":
    main()
