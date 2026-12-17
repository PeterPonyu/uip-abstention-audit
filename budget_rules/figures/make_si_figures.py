"""Supplementary Figs. S1-S3 of the article, drawn with matplotlib from the analysis outputs.

Usage:
    python make_si_figures.py --results results --secondary secondary --out figures

S1: gains of every chemistry under the three rules and the multiplicity counts.
S2: checks of the oxide-halide contrast (confident oxide decile, U-metal oxides, oxyhalides,
    restricted populations, budget-ratio sweeps).
S3: temporal holdouts and the secondary analyses (within-oxide partitions, error tail, calibration,
    allocation), whose values are read from the CSVs in the secondary folder.
Each figure is written as PDF and PNG with one source-data workbook (one sheet per panel).
Style and helpers are shared with make_figures.py.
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
from make_figures import (CODE, COLOR, DARK, FAINT, FAM, FULL, GREY, INK, MID, MNAME, MODELS, RFACE,  # noqa: E402
                          RLABEL, RMARK, REDGE, RULES, U_DARK, VIOLET, Canvas, fmt2, fmt_tick, rule_handle,
                          rows_axis, write_source, zero_line)

OX_LIGHT = "#f3a68c"


def heat(ax, values, colour_values, cmap, vmin, vmax, outline=None, fontsize=7.8, fmt=fmt2, inset=(0.08, 0.14)):
    """Annotated heat map with one outlined cell per row (index in ``outline``), the outline inset by
    ``inset`` (x, y) cell units so that it clears column markings drawn on the cell borders."""
    n, m = values.shape
    ax.imshow(colour_values, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    for i in range(n):
        for j in range(m):
            c = (colour_values[i, j] - vmin) / (vmax - vmin)
            ax.text(j, i, fmt(values[i, j]), ha="center", va="center", fontsize=fontsize,
                    color="white" if c > 0.55 else INK)
        if outline is not None and outline[i] is not None:
            dx, dy = inset
            ax.add_patch(Rectangle((outline[i] - 0.5 + dx, i - 0.5 + dy), 1 - 2 * dx, 1 - 2 * dy, fill=False,
                                   ec=INK, lw=1.0))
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
    ax = cv.ax(116, 15, 36, 47.6)
    groups = [("tm_oxide", "TM", U_DARK), ("maingroup_oxide", "MG", OX_LIGHT)]
    y, rows = 0, []
    for k, m in enumerate(MODELS):
        for g, short, colour in groups:
            r = tm[(tm.model == m) & (tm.group == g)].iloc[0]
            ax.plot([r.precision_full, r.precision_conf_half], [y, y], color=colour, lw=1.3, zorder=1)
            ax.plot(r.precision_full, y, "o", ms=4.2, mfc="white", mec=colour, mew=1.0, zorder=2)
            ax.plot(r.precision_conf_half, y, "o", ms=4.2, mfc=colour, mec=colour, zorder=2)
            cv.text(115, 15 + 47.6 * (y + 0.5) / 8.0, short, fontsize=8, ha="right", va="center")
            cv.text(164.5, 15 + 47.6 * (y + 0.5) / 8.0, f"{int(r.n_called_stable):,}", fontsize=8, ha="right", va="center")
            cv.text(178.5, 15 + 47.6 * (y + 0.5) / 8.0, fmt2(r.daf_gain), fontsize=8, ha="right", va="center")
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
    cv.text(164.5, 13.2, "calls", fontsize=8, ha="right")
    cv.text(178.5, 13.2, "DAF gain", fontsize=8, ha="right")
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
    ax = cv.ax(18, 86, 64, 39)
    out = forest(cv, ax, sub[sub.axis == "Formal valence"], classes, 0, 86, 39)
    ax.set_xlim(-3.3, 1.9)
    cv.key(18, 78.5, [Line2D([], [], color=c, marker="o", ms=4, lw=1.2) for _, c in classes],
           ["mid (1.5, 2.5]", "high (2.5, 3.5]", "very high (>3.5)"], handlelength=1.2, columnspacing=0.8)
    return out


def panel_d(cv, sub: pd.DataFrame):
    cv.head(92, 75, "d", "Correction-sensitive element set")
    classes = [("corr_sensitive", U_DARK), ("corr_clean", GREY)]
    ax = cv.ax(110, 86, 66, 39)
    out = forest(cv, ax, sub[sub.axis == "Correction set"], classes, 92, 86, 39)
    ax.set_xlim(-1.4, 1.6)
    cv.key(110, 78.5, [Line2D([], [], color=c, marker="o", ms=4, lw=1.2) for _, c in classes],
           ["inside the set", "outside the set"], handlelength=1.2)
    return out


def panel_e(cv, tail: pd.DataFrame):
    cv.head(0, 138, "e", "Largest-error oxide prediction")
    t = tail.set_index("model").loc[MODELS]
    top, h = 146, 22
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
        a2.plot(t.loc[m, "rmse_all"], i, "s", ms=4.6, mfc="white", mec=INK, mew=0.9, zorder=2)
        a2.plot(t.loc[m, "rmse_drop_worst1_row"], i, "o", ms=2.4, color=INK, zorder=3)
    rows_axis(a2, 4)
    a2.set_xscale("log")
    a2.set_xlim(0.05, 4)
    a2.set_xticks([0.1, 1])
    a2.set_xticklabels(["0.1", "1"])
    a2.set_xlabel("RMSE (eV atom$^{-1}$)")
    cv.key(42, 141.2, [Line2D([], [], ls="none", marker="s", ms=4.6, mfc="white", mec=INK, mew=0.9),
                       Line2D([], [], ls="none", marker="o", ms=2.4, color=INK)], ["all predictions", "prediction removed"],
           handlelength=0.8, columnspacing=0.6)
    return t.reset_index()[["model", "share_of_sse_in_top1", "rmse_all", "rmse_drop_worst1_row"]]


def panel_f(cv, cal: pd.DataFrame):
    cv.head(72, 138, "f", "Calibration gap, test half")
    vals = np.array([[cal[(cal.model == m) & (cal.stratum == f)].gap.iloc[0] for f in FAM] for m in MODELS])
    x0, cw, top, rh = 85.0, 7.0, 150.0, 4.6
    ax = cv.ax(x0, top, 6 * cw, 4 * rh)
    heat(ax, vals, vals, VIOLET, 0.0, 0.36, outline=[int(np.argmax(v)) for v in vals], fontsize=7.6)
    for i, m in enumerate(MODELS):
        cv.text(x0 - 1.2, top + (i + 0.5) * rh, MNAME[m], fontsize=8, ha="right", va="center")
    for j, f in enumerate(FAM):
        cv.text(x0 + (j + 0.5) * cw, top - 1.4, CODE[f], fontsize=8, ha="center")
    rows = [dict(model=m, **{CODE[f]: vals[i, j] for j, f in enumerate(FAM)}) for i, m in enumerate(MODELS)]
    return pd.DataFrame(rows)


def panel_g(cv, alloc: pd.DataFrame):
    cv.head(134, 138, "g", "Allocation, 70% coverage")
    a = alloc.set_index("model").loc[MODELS]
    top, h = 150, 18.4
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
    cv.key(140, 141.2, [Line2D([], [], ls="none", marker="o", ms=4, mfc="white", mec=INK),
                        Line2D([], [], ls="none", marker="o", ms=4, color=INK)], ["global", "greedy"],
           handlelength=0.8, columnspacing=0.6)
    return a.reset_index()[["model", "mean_daf_global", "mean_daf_knap", "mean_daf_gain"]]




# --------------------------------------------------------------------------------------------
# Supplementary Fig. S1: gains of every chemistry and multiplicity
# --------------------------------------------------------------------------------------------
OFF3 = {"count": -0.26, "coverage": 0.0, "own_half": 0.26}


def interval(ax, x, y, rule, lo, hi, ms=3.6, lw=0.8):
    ax.plot([lo, hi], [y, y], color=REDGE[rule], lw=lw, solid_capstyle="butt", zorder=2)
    ax.plot(x, y, marker=RMARK[rule], ms=ms, mfc=RFACE[rule], mec=REDGE[rule], mew=0.7, ls="none", zorder=3)


def chemistry_labels(cv, right, top, rowh):
    for i, f in enumerate(FAM):
        yc = top + rowh * (i + 0.5)
        cv.text(right - 3.0, yc, FULL[f], ha="right", va="center", fontsize=8.5)
        ax = cv.ax(right - 2.2, yc - 0.9, 1.8, 1.8)
        ax.add_patch(Rectangle((0, 0), 1, 1, color=COLOR[f], lw=0))
        ax.set_axis_off()


def si_figure1(d, out):
    cv = Canvas(180, 145.5)
    g = d["gains"]
    g = g[(g.arm == "reference") & (g.population == "all") & g.rule.isin(RULES)]
    lab, cw, cg, rowh = 24.5, 35.6, 3.0, 4.1
    src = {}
    blocks = (("a", 4.0, "daf", "DAF gain of every chemistry", (-0.95, 2.25), [0, 1, 2], "DAF gain"),
              ("b", 50.5, "precision", "Precision gain of every chemistry", (-0.115, 0.315), [0, 0.1, 0.2, 0.3],
               "precision gain"))
    for letter, y0, metric, title, xlim, ticks, xlabel in blocks:
        cv.head(0, y0, letter, title)
        top = y0 + 7.5
        chemistry_labels(cv, lab, top, rowh)
        rows = []
        for k, m in enumerate(MODELS):
            x0 = lab + 1.0 + k * (cw + cg)
            ax = cv.ax(x0, top, cw, 6 * rowh)
            for i in range(0, 6, 2):
                ax.axhspan(i - 0.5, i + 0.5, color=FAINT, lw=0, zorder=0)
            zero_line(ax)
            for i, f in enumerate(FAM):
                x = g[(g.model == m) & (g.family == f) & (g.metric == metric)].set_index("rule")
                for r in RULES:
                    interval(ax, x.loc[r, "observed"], i + OFF3[r], r, x.loc[r, "lower"], x.loc[r, "upper"])
                    rows.append(dict(model=m, chemistry=f, rule=r, metric=metric, observed=x.loc[r, "observed"],
                                     median=x.loc[r, "median"], lower=x.loc[r, "lower"], upper=x.loc[r, "upper"]))
            rows_axis(ax, 6)
            ax.set_xlim(*xlim)
            ax.set_xticks(ticks)
            ax.set_xticklabels([fmt_tick(v) for v in ticks])
            ax.set_xlabel(xlabel)
            cv.text(x0 + cw / 2, top - 1.4, MNAME[m], ha="center", fontsize=8.5, fontweight="bold")
        src[letter] = pd.DataFrame(rows)
    cv.key(96, 1.3, [rule_handle(r, size=4.2) for r in RULES], [RLABEL[r] for r in RULES])

    # c: multiplicity
    y0 = 97.0
    cv.head(0, y0, "c", "Chemistry-pair contrasts whose interval excludes zero")
    mu, tk = d["mult"], d["mult10k"].set_index(["rule", "metric"])
    rules4 = ["count", "count_adaptive", "coverage", "own_half"]
    rname = {"count": "common count", "count_adaptive": "adaptive count", "coverage": "matched coverage",
             "own_half": "own half"}
    top, rh = y0 + 12.4, 3.45
    n = 2 * len(rules4)
    mk = {"ci": dict(marker="o", ms=2.6, mfc=INK, mec=INK, mew=0.5, zorder=3),
          "bh": dict(marker="D", ms=4.8, mfc="white", mec=INK, mew=0.8, zorder=2),
          "holm": dict(marker="x", ms=3.8, mfc="none", mec=GREY, mew=1.1, zorder=4)}
    rows = []
    a1 = cv.ax(46, top, 60, n * rh)
    a2 = cv.ax(116, top, 62, n * rh)
    for i, r in enumerate(rules4):
        for j, metric in enumerate(("daf", "precision")):
            y = 2 * i + j
            yc = top + rh * (y + 0.5)
            if j == 0:
                cv.text(0, yc + rh / 2, rname[r], ha="left", va="center", fontsize=8.5)
            cv.text(44.5, yc, "DAF" if metric == "daf" else "precision", ha="right", va="center", fontsize=8)
            a = mu[(mu.set == "reference") & (mu.population == "all") & (mu.rule == r) & (mu.metric == metric)].iloc[0]
            b = mu[(mu.set == "roster") & (mu.population == "all") & (mu.rule == r) & (mu.metric == metric)].iloc[0]
            s = mu[(mu.population == "confidence_shuffled") & (mu.rule == r) & (mu.metric == metric)]
            t = tk.loc[(r, metric)]
            for ax, vals in ((a1, (("ci", a.ci_excludes_zero), ("bh", a.bh), ("holm", t.holm))),
                             (a2, (("ci", b.ci_excludes_zero), ("bh", b.bh)))):
                xs = [v for _, v in vals]
                ax.plot([min(xs), max(xs)], [y, y], color=LIGHT_LINE, lw=1.0, zorder=1)
                for key, v in vals:
                    ax.plot(v, y, ls="none", **mk[key])
            rows.append(dict(rule=r, metric=metric, reference_cells=60, reference_ci_excludes_zero=int(a.ci_excludes_zero),
                             reference_bh=int(a.bh), reference_ci_excludes_zero_10000=int(t.ci_excludes_zero),
                             reference_holm_10000=int(t.holm), records_cells=480,
                             records_ci_excludes_zero=int(b.ci_excludes_zero), records_bh=int(b.bh),
                             shuffled_ci_excludes_zero=int(s.ci_excludes_zero.sum())))
    for ax, title, xlim, ticks in ((a1, "four reference potentials (60 pairs)", (26, 50), [30, 40, 50]),
                                   (a2, "32 additional records (480 pairs)", (330, 410), [340, 370, 400])):
        for i in range(0, n, 4):
            ax.axhspan(i - 0.5, i + 1.5, color=FAINT, lw=0, zorder=0)
        rows_axis(ax, n)
        ax.set_xlim(*xlim)
        ax.set_xticks(ticks)
        ax.set_xlabel("contrasts")
        ax.set_title(title, fontsize=8.5, pad=2.5)
    cv.key(4.3, y0 + 1.9, [Line2D([], [], ls="none", **mk[k]) for k in ("ci", "bh", "holm")],
           ["interval excludes 0", "Benjamini–Hochberg", "Holm (10,000 draws)"])
    src["c"] = pd.DataFrame(rows)
    cv.save(out, "supplementary_figure1")
    return src


# --------------------------------------------------------------------------------------------
# Supplementary Fig. S2: checks of the oxide-halide contrast
# --------------------------------------------------------------------------------------------
LIGHT_LINE = "#cfcfcf"
MSTYLE = {"chgnet": dict(color=GREY, ls="-"), "m3gnet": dict(color="#7c62e3", ls="-"),
          "mace": dict(color=INK, ls="-"), "orb": dict(color=GREY, ls=(0, (3, 1.6)))}


def si_panel_a(cv, um, y0):
    cv.head(0, y0, "a", "Most confident oxide decile")
    cv.key(64, y0 - 2.7, [Line2D([], [], ls="none", marker="o", ms=4, mfc=U_DARK, mec=U_DARK),
                          Line2D([], [], ls="none", marker="o", ms=4, mfc="white", mec=COLOR["oxide"], mew=1.0)],
           ["U-metal oxides", "other oxides"])
    top, rh = y0 + 5.0, 4.3
    H = 4 * rh
    u = um.set_index("model").loc[MODELS]
    for i, m in enumerate(MODELS):
        cv.text(15.0, top + rh * (i + 0.5), MNAME[m], ha="right", va="center", fontsize=8.5)
    axes = [cv.ax(17, top, 45, H), cv.ax(73, top, 45, H), cv.ax(129, top, 49, H)]
    for ax in axes:
        for i in (0, 2):
            ax.axhspan(i - 0.5, i + 0.5, color=FAINT, lw=0, zorder=0)
        rows_axis(ax, 4)
    rows = []
    for i, m in enumerate(MODELS):
        x = u.loc[m]
        for ax, a, b in ((axes[0], x.precision_top_u, x.precision_top_non_u),
                         (axes[2], x.median_err_top_u, x.median_err_top_non_u)):
            ax.plot([a, b], [i, i], color=LIGHT_LINE, lw=1.2, zorder=1)
            ax.plot(a, i, "o", ms=4, mfc=U_DARK, mec=U_DARK, zorder=3)
            ax.plot(b, i, "o", ms=4, mfc="white", mec=COLOR["oxide"], mew=1.0, zorder=3)
        n_u = int(round(x.false_top * x.u_share_false_top))
        axes[1].barh(i, n_u, height=0.56, color=U_DARK, lw=0)
        axes[1].barh(i, x.false_top - n_u, left=n_u, height=0.56, facecolor="white", edgecolor=COLOR["oxide"],
                     lw=0.8)
        axes[1].text(x.false_top + 5, i, f"{int(x.false_top)}", va="center", ha="left", fontsize=8)
        rows.append(dict(model=m, oxide_calls=int(x.oxide_calls), u_share_calls=x.u_share_calls,
                         u_share_top_decile=x.u_share_top, precision_top_decile=x.precision_top,
                         precision_top_u_metal=x.precision_top_u, precision_top_other=x.precision_top_non_u,
                         false_top_decile_calls=int(x.false_top), false_calls_u_metal=n_u,
                         median_delta_e_top_u_metal=x.median_err_top_u, median_delta_e_top_other=x.median_err_top_non_u))
    axes[0].set_xlim(0, 1.04)
    axes[0].set_xticks([0, 0.5, 1])
    axes[0].set_xticklabels(["0", "0.5", "1"])
    axes[0].set_xlabel("precision")
    axes[1].set_xlim(0, 262)
    axes[1].set_xticks([0, 100, 200])
    axes[1].set_xlabel("false calls")
    zero_line(axes[2])
    axes[2].set_xlim(-0.82, 0.1)
    axes[2].set_xticks([-0.75, -0.5, -0.25, 0])
    axes[2].set_xticklabels([fmt_tick(v) for v in (-0.75, -0.5, -0.25, 0)])
    axes[2].set_xlabel(r"median $\Delta E$ (eV atom$^{-1}$)")
    return pd.DataFrame(rows), top + H


def rule_rows(cv, top, unit, gap, x_right):
    ypos = {(m, r): g * (3 + gap) + k for g, m in enumerate(MODELS) for k, r in enumerate(RULES)}
    for (m, r), y in ypos.items():
        yy = top + unit * (y + 0.5)
        cv.text(x_right, yy, RLABEL[r].replace("matched ", "").replace("common ", ""), ha="right", va="center",
                fontsize=8.5)
        if r == "coverage":
            cv.text(0, yy, MNAME[m], ha="left", va="center", fontsize=8.5, fontweight="bold")
    return ypos


def si_panels_bc(cv, con, y0):
    cv.head(0, y0, "b", "Without U-metal oxides")
    cv.head(80, y0, "c", "Oxyhalides removed or counted as oxides")
    gap, unit = 0.7, 2.95
    n_units = 4 * 3 + 3 * gap
    top = y0 + 8.0
    H = n_units * unit
    ypos = rule_rows(cv, top, unit, gap, 26.0)
    oh = con[(con.arm == "reference") & (con.left == "oxide") & (con.right == "halide") & (con.metric == "daf")]
    full = oh[oh.population == "all"].set_index(["model", "rule"])
    out = {}
    for letter, pop, x0, w, sub in (("b", "oxides_without_U_metals", 27.5, 46, None),
                                    ("c", "oxyhalides_excluded", 81.5, 46, "removed"),
                                    ("c", "oxyhalides_as_oxides", 132.0, 46, "counted as oxides")):
        ax = cv.ax(x0, top, w, H)
        ax.set_ylim(n_units - 1 + 0.55, -0.55)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        for g_ in range(4):
            if g_ % 2 == 0:
                ax.axhspan(g_ * (3 + gap) - 0.5, g_ * (3 + gap) + 2.5, color=FAINT, lw=0, zorder=0)
        zero_line(ax)
        rows = []
        x = oh[oh.population == pop].set_index(["model", "rule"])
        for (m, r), y in ypos.items():
            ref = full.loc[(m, r), "observed"]
            ax.plot(ref, y, marker="|", ms=6.5, mew=1.3, color="#a0a0a0", ls="none", zorder=1)
            v = x.loc[(m, r)]
            interval(ax, v.observed, y, r, v.lower, v.upper, ms=4.2, lw=0.9)
            rows.append(dict(model=m, rule=r, population=pop, observed=v.observed, median=v["median"],
                             lower=v.lower, upper=v.upper, observed_all_structures=ref))
        ax.set_xlim(-1.15, 1.45)
        ax.set_xticks([-1, 0, 1])
        ax.set_xlabel("oxide − halide DAF gain")
        if sub:
            ax.set_title(sub, fontsize=8.5, pad=2.0)
        out.setdefault(letter, []).append(pd.DataFrame(rows))
    cv.key(27.5, y0 + 1.9, [rule_handle(r, size=4.2) for r in RULES] +
           [Line2D([], [], ls="none", marker="|", ms=6.5, mew=1.3, color="#a0a0a0")],
           [RLABEL[r] for r in RULES] + ["all structures"], ncol=4)
    return {k: pd.concat(v, ignore_index=True) for k, v in out.items()}, top + H


SUBSETS = ([("all structures", "all")],
           [("no U-metal oxides", "oxides_without_U_metals"), ("U-metal oxides only", "oxides_with_U_metals_only")],
           [("no oxyhalides", "oxyhalides_excluded"), ("oxyhalides as oxides", "oxyhalides_as_oxides")],
           [(f"without {e}", f"without_{e}") for e in ("Ni", "Al", "Ge", "Cu", "Fe", "Sn", "Si", "F", "S", "N", "P")],
           [(f"round {k} only", f"round_{k}") for k in range(1, 6)],
           [("shuffled ranking", "confidence_shuffled")])


def si_panel_d(cv, sens, y0):
    cv.head(0, y0, "d", "Count − coverage in restricted populations")
    sel = sens[(sens["first"] == "count") & (sens["second"] == "coverage") & (sens.metric == "daf")]
    rh, gap = 2.42, 0.55
    ys, labels, y = [], [], 0.0
    for group in SUBSETS:
        for label, pop in group:
            ys.append((y, label, pop))
            y += 1
        y += gap
    n = y - gap
    top = y0 + 7.0
    H = n * rh
    for yv, label, _ in ys:
        cv.text(29.0, top + rh * (yv + 0.5), label, ha="right", va="center", fontsize=8)
    rows = []
    cw, cg = 19.4, 2.4
    for k, m in enumerate(MODELS):
        x0 = 30.5 + k * (cw + cg)
        ax = cv.ax(x0, top, cw, H)
        ax.set_ylim(n - 0.5, -0.5)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        zero_line(ax)
        for yv, label, pop in ys:
            r = sel[(sel.model == m) & (sel.population == pop)]
            if r.empty:
                continue
            r = r.iloc[0]
            shuffled = pop == "confidence_shuffled"
            centre = r["median"] if shuffled else r.observed
            ax.plot([r.lower, r.upper], [yv, yv], color=INK, lw=0.8, solid_capstyle="butt")
            ax.plot(centre, yv, marker="D", ms=2.9, mfc="white" if shuffled else INK, mec=INK, mew=0.7, ls="none")
            rows.append(dict(model=m, population=pop, label=label, centre=centre,
                             centre_is="bootstrap median of the null" if shuffled else "observed",
                             lower=r.lower, upper=r.upper))
        ax.set_xlim(-0.85, 3.9)
        ax.set_xticks([0, 2])
        ax.set_xlabel("DAF")
        cv.text(x0 + cw / 2, top - 1.4, MNAME[m], ha="center", fontsize=8.5, fontweight="bold")
    return pd.DataFrame(rows), top + H


def si_panel_e(cv, sweeps, y0, x0=124.5, w=54.0):
    cv.head(x0 - 6.5, y0, "e", "Tight endpoint moved")
    sw = sweeps[(sweeps.arm == "reference") & (sweeps.population == "all") & (sweeps.metric == "daf")]
    leg = cv.key(x0 + 1.0, y0 + 1.6, [Line2D([], [], lw=1.0, **MSTYLE[m]) for m in MODELS],
                 [MNAME[m] for m in MODELS], ncol=2, handlelength=1.6, columnspacing=1.0, labelspacing=0.15)
    leg = cv.key(x0 + 1.0, cv.below(leg, 0.5), [Line2D([], [], ls="none", marker="o", ms=2.8, color=INK),
                                                 Line2D([], [], ls="none", marker="o", ms=2.8, mfc="white", mec=INK,
                                                        mew=0.7)],
                 ["interval excludes 0", "spans 0"], handlelength=0.8, columnspacing=1.0)
    bottom, gap = y0 + 61.2, 5.6
    top = cv.below(leg, 4.4)
    h = (bottom - top - 2 * gap) / 3
    rows = []
    names = {"count": r"common count, $Y_\mathrm{T}/Y_\mathrm{L}$", "own_half": "own half, share of own calls",
             "coverage": "matched coverage, tight coverage"}
    for i, rule in enumerate(("count", "own_half", "coverage")):
        ax = cv.ax(x0, top + i * (h + gap), w, h)
        ax.axhline(0, color=GREY, lw=0.6, ls=(0, (2, 2)), zorder=0)
        for m in MODELS:
            x = sw[(sw.model == m) & (sw.family_rule == rule)].sort_values("tight")
            sig = (x.lower > 0) | (x.upper < 0)
            ax.plot(x.tight, x.observed, lw=1.0, zorder=2, **MSTYLE[m])
            ax.plot(x.tight[sig], x.observed[sig], ls="none", marker="o", ms=2.8, color=MSTYLE[m]["color"], zorder=3)
            ax.plot(x.tight[~sig], x.observed[~sig], ls="none", marker="o", ms=2.8, mfc="white",
                    mec=MSTYLE[m]["color"], mew=0.7, zorder=3)
            for t in x.itertuples():
                rows.append(dict(rule=rule, model=m, tight=t.tight, observed=t.observed, median=t.median,
                                 lower=t.lower, upper=t.upper, interval_excludes_zero=bool((t.lower > 0) or (t.upper < 0))))
        ax.set_xlim(0.05, 0.95)
        ax.set_xticks([0.1, 0.3, 0.5, 0.7, 0.9])
        ax.set_xticklabels(["0.1", "0.3", "0.5", "0.7", "0.9"] if i == 2 else [])
        ax.set_title(names[rule], loc="left", fontsize=8.5, pad=1.2)
        ax.yaxis.set_major_locator(__import__("matplotlib").ticker.MaxNLocator(3, integer=True))
    ax.set_xlabel("tight endpoint")
    cv.text(x0 - 9.5, top + (3 * h + 2 * gap) / 2, "oxide − halide DAF gain", rotation=90, ha="center", va="center",
            fontsize=8.5)
    return pd.DataFrame(rows)


def si_figure2(d, out):
    cv = Canvas(180, 175)
    src = {}
    src["a"], end_a = si_panel_a(cv, d["umech"][d["umech"].arm == "reference"], 4.0)
    bc, end_bc = si_panels_bc(cv, d["contrasts"], end_a + 11.5)
    src.update(bc)
    y3 = end_bc + 12.0
    src["d"], _ = si_panel_d(cv, d["sens"], y3)
    src["e"] = si_panel_e(cv, d["sweeps"], y3)
    cv.save(out, "supplementary_figure2")
    return src


# --------------------------------------------------------------------------------------------
# Supplementary Fig. S3: holdouts and secondary analyses
# --------------------------------------------------------------------------------------------


def si_figure3(d, out):
    cv = Canvas(180, 177.0)
    old = d["secondary"]
    src = {
        "a": panel_a(cv, d["temporal"]),
        "b": panel_b(cv, pd.read_csv(old / "transition_metal_endpoints.csv")),
        "c": panel_c(cv, pd.read_csv(old / "oxide_subclass_intervals.csv")),
        "d": panel_d(cv, pd.read_csv(old / "oxide_subclass_intervals.csv")),
        "e": panel_e(cv, pd.read_csv(old / "oxide_error_tails.csv")),
        "f": panel_f(cv, pd.read_csv(old / "test_half_calibration.csv")),
        "g": panel_g(cv, pd.read_csv(old / "temporal_and_allocation.csv")),
    }
    cv.save(out, "supplementary_figure3")
    return src


def load(results: Path, secondary: Path) -> dict:
    s = results / "summary"
    return dict(gains=pd.read_csv(results / "gains.csv"), contrasts=pd.read_csv(results / "contrasts.csv"),
                mult=pd.read_csv(s / "multiplicity.csv"), mult10k=pd.read_csv(results / "reference_10k" / "multiplicity.csv"),
                umech=pd.read_csv(s / "u_mechanism.csv"), sens=pd.read_csv(s / "sensitivity.csv"),
                sweeps=pd.read_csv(s / "sweeps.csv"), temporal=pd.read_csv(s / "temporal.csv"), secondary=secondary)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--secondary", type=Path, required=True, help="folder with the secondary-analysis CSVs")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--only", nargs="*", type=int, default=[1, 2, 3])
    a = ap.parse_args()
    d = load(a.results, a.secondary)
    (a.out / "source_data").mkdir(parents=True, exist_ok=True)
    for k, fn in ((1, si_figure1), (2, si_figure2), (3, si_figure3)):
        if k in a.only:
            write_source(fn(d, a.out), a.out / "source_data" / f"Source_Data_Supplementary_Fig{k}.xlsx")


if __name__ == "__main__":
    main()
