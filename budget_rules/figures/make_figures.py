"""Main figures 1-3 of the article, drawn with matplotlib from the analysis outputs.

Usage:
    python make_figures.py --results results --out figures

Each figure is written as PDF (vector, fonts embedded) and PNG (600 dpi), with one source-data
workbook per figure (one sheet per panel).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, LogNorm, Normalize  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Patch, Rectangle  # noqa: E402

MM = 1 / 25.4
INK, DARK, GREY, MID, LIGHT, FAINT = "#1f1f1f", "#4d4d4d", "#8c8c8c", "#b5b5b5", "#dcdcdc", "#f2f2f2"
FAM = ["oxide", "intermetallic", "chalcogenide", "halide", "pnictide", "other"]
FULL = {"oxide": "Oxide", "intermetallic": "Intermetallic", "chalcogenide": "Chalcogenide",
        "halide": "Halide", "pnictide": "Pnictide", "other": "Other"}
CODE = {"oxide": "OX", "intermetallic": "IM", "chalcogenide": "CH", "halide": "HA", "pnictide": "PN", "other": "OT"}
COLOR = {"oxide": "#e4572e", "intermetallic": "#00b894", "chalcogenide": "#f2a600",
         "halide": "#257de0", "pnictide": "#008a17", "other": "#ee7fac"}
U_DARK = "#7a2410"                     # oxides of Hubbard-U metals (darker oxide hue)
MODELS = ["chgnet", "m3gnet", "mace", "orb"]
MNAME = {"chgnet": "CHGNet", "m3gnet": "M3GNet", "mace": "MACE", "orb": "Orb"}
RULES = ["count", "coverage", "own_half"]
RLABEL = {"count": "common count", "coverage": "matched coverage", "own_half": "own half"}
RMARK = {"count": "o", "coverage": "s", "own_half": "^"}
RFACE = {"count": INK, "coverage": "white", "own_half": GREY}
REDGE = {"count": INK, "coverage": INK, "own_half": "#5e5e5e"}
VIOLET = LinearSegmentedColormap.from_list(
    "violet", ["#f4f1fd", "#d3c9f7", "#a996ee", "#7c62e3", "#5338c4", "#33208a"])
ARMS = [("MP-derived", "Materials Project-derived records"), ("extended", "Extended-data records")]
RECORD = {
    "allegro_mp": "Allegro MP", "alphanet_mp": "AlphaNet MP", "dpa3_v1_mptrj": "DPA3 v1 MPtrj",
    "dpa3_v2_mptrj": "DPA3 v2 MPtrj", "eqnorm_mptrj": "Eqnorm MPtrj", "eqv2_s_mp": "eqV2 S MP",
    "esen_mp": "eSEN MP", "grace_2l_mptrj": "GRACE-2L MPtrj", "hienet": "HIENet",
    "matris_10m_mp": "MatRIS 10M MP", "matris_mptrj": "MatRIS MPtrj", "mattersim": "MatterSim",
    "nequip_mp": "NequIP MP", "nequix_mp": "Nequix MP", "sevennet_0": "SevenNet-0",
    "sevennet_l3i5": "SevenNet l3i5", "allegro_oam": "Allegro OAM", "alphanet_oma": "AlphaNet OMA",
    "dpa31_ft": "DPA3.1 FT", "dpa3_v1_openlam": "DPA3 v1 OpenLAM", "dpa3_v2_openlam": "DPA3 v2 OpenLAM",
    "eqv2_m_omat": "eqV2 M OMat", "esen_oam": "eSEN OAM", "grace_1l_oam": "GRACE-1L OAM",
    "grace_2l_oam": "GRACE-2L OAM", "grace_2l_oam_l": "GRACE-2L OAM L", "grace_3l_oam": "GRACE-3L OAM",
    "mace_mpa": "MACE-MPA", "matris_oam": "MatRIS OAM", "nequip_oam": "NequIP OAM",
    "nequip_oam_xl": "NequIP OAM XL", "orb_v3": "Orb v3",
}

plt.rcParams.update({
    "font.family": "Arial", "font.size": 9, "axes.labelsize": 9.5, "axes.titlesize": 9.5,
    "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8.5,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.major.size": 2.4, "ytick.major.size": 2.4, "xtick.major.pad": 1.5, "ytick.major.pad": 1.5,
    "axes.labelpad": 1.5, "lines.linewidth": 1.1, "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42, "svg.fonttype": "none", "mathtext.fontset": "custom", "mathtext.rm": "Arial",
    "mathtext.it": "Liberation Sans:italic", "mathtext.bf": "Arial:bold", "axes.unicode_minus": True,
})


class Canvas:
    """A figure laid out in millimetres from the top-left corner."""

    def __init__(self, width: float, height: float):
        self.w, self.h = width, height
        self.fig = plt.figure(figsize=(width * MM, height * MM))

    def ax(self, x, y, w, h, **kw):
        return self.fig.add_axes((x / self.w, 1 - (y + h) / self.h, w / self.w, h / self.h), **kw)

    def text(self, x, y, s, **kw):
        kw.setdefault("va", "baseline")
        return self.fig.text(x / self.w, 1 - y / self.h, s, **kw)

    def head(self, x, y, letter, title):
        self.text(x, y, letter, fontsize=12, fontweight="bold")
        self.text(x + 4.3, y, title, fontsize=9.5)

    def key(self, x, y, handles, labels, ncol=None, **kw):
        opts = dict(handlelength=1.4, handletextpad=0.4, columnspacing=1.0, fontsize=8.5)
        opts.update(kw)
        leg = self.fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(x / self.w, 1 - y / self.h),
                              ncol=ncol or len(handles), frameon=False, borderaxespad=0, borderpad=0, **opts)
        return leg

    def save(self, out: Path, name: str):
        self.fig.savefig(out / f"{name}.pdf")
        self.fig.savefig(out / f"{name}.png", dpi=600)
        plt.close(self.fig)


def rule_handle(rule, filled=True, size=4.6):
    return Line2D([], [], ls="none", marker=RMARK[rule], ms=size, mfc=RFACE[rule] if filled else "white",
                  mec=REDGE[rule], mew=0.8)


def zero_line(ax, vertical=True):
    (ax.axvline if vertical else ax.axhline)(0, color=GREY, lw=0.6, ls=(0, (2, 2)), zorder=0)


def rows_axis(ax, n, labels=None):
    ax.set_ylim(n - 0.5, -0.5)
    ax.set_yticks(range(n) if labels else [])
    if labels:
        ax.set_yticklabels(labels)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)


def load(results: Path) -> dict[str, pd.DataFrame]:
    names = ["contrasts", "rule_differences", "gains", "endpoints", "local_precision", "curves", "baseline"]
    d = {n: pd.read_csv(results / f"{n}.csv") for n in names}
    for n in ["leaders", "rank_agreement", "u_mechanism", "u_deciles"]:
        d[n] = pd.read_csv(results / "summary" / f"{n}.csv")
    return d


# --------------------------------------------------------------------------------------------
# Figure 1
# --------------------------------------------------------------------------------------------
def hull_schematic(ax):
    ax.set_xlim(0, 1)
    ax.set_ylim(-1.02, 0.66)
    ax.axis("off")
    hx, hy = np.array([0.02, 0.3, 0.68, 0.98]), np.array([0.02, -0.56, -0.5, 0.12])
    ax.fill_between(hx, hy, -1.02, color=FAINT, lw=0, zorder=0)
    ax.plot(hx, hy, color=INK, lw=1.3, zorder=2)
    ax.scatter(hx, hy, s=12, color=INK, zorder=3)
    # legend of the two point styles
    ax.scatter([0.05], [0.58], s=20, facecolor="white", edgecolor=INK, lw=0.9)
    ax.text(0.1, 0.58, "reference", fontsize=8.5, va="center")
    ax.scatter([0.05], [0.44], s=20, color=MID, edgecolor=INK, lw=0.6)
    ax.text(0.1, 0.44, "predicted", fontsize=8.5, va="center")
    ax.plot([0.015, 0.085], [0.30, 0.30], color=INK, lw=1.3)
    ax.text(0.1, 0.30, "reference hull", fontsize=8.5, va="center")
    # a structure predicted below the hull: a stable call
    xa = 0.5
    hull_a = np.interp(xa, hx, hy)
    ref_a, pred_a = hull_a + 0.34, hull_a - 0.24
    ax.plot([xa - 0.1, xa - 0.1], [hull_a, ref_a], color=GREY, lw=0.8)
    ax.plot([xa - 0.12, xa - 0.08], [ref_a, ref_a], color=GREY, lw=0.8)
    ax.text(xa - 0.13, (hull_a + ref_a) / 2, r"$h_{\mathrm{ref}}$", ha="right", va="center", fontsize=9)
    ax.add_patch(FancyArrowPatch((xa, ref_a - 0.04), (xa, pred_a + 0.045), arrowstyle="-|>", lw=0.9,
                                 color=INK, mutation_scale=7, zorder=3))
    ax.text(xa + 0.03, ref_a - 0.14, r"$\Delta E$", ha="left", va="center", fontsize=9)
    ax.scatter([xa], [ref_a], s=20, facecolor="white", edgecolor=INK, lw=0.9, zorder=4)
    ax.scatter([xa], [pred_a], s=22, color=COLOR["oxide"], edgecolor=INK, lw=0.6, zorder=4)
    ax.plot([xa + 0.07, xa + 0.07], [hull_a, pred_a], color=COLOR["oxide"], lw=1.8, solid_capstyle="butt")
    ax.text(xa + 0.1, hull_a - 0.1, r"$\hat h<0$", ha="left", va="center", fontsize=9)
    ax.text(xa - 0.47, pred_a - 0.2, r"stable call, confidence $|\hat h|$", ha="left", va="center", fontsize=8.5)
    # a structure that stays above the hull: no call
    xb = 0.86
    hull_b = np.interp(xb, hx, hy)
    ref_b, pred_b = hull_b + 0.44, hull_b + 0.22
    ax.scatter([xb], [ref_b], s=20, facecolor="white", edgecolor=INK, lw=0.9, zorder=4)
    ax.add_patch(FancyArrowPatch((xb, ref_b - 0.035), (xb, pred_b + 0.04), arrowstyle="-|>", lw=0.9,
                                 color=INK, mutation_scale=6, zorder=3))
    ax.scatter([xb], [pred_b], s=22, color=MID, edgecolor=INK, lw=0.6, zorder=4)
    ax.text(xb - 0.05, pred_b, r"$\hat h>0$", ha="right", va="center", fontsize=9)


def figure1(D, out):
    cv = Canvas(180, 117)
    src = {}
    ref = D["baseline"]
    ref = ref[(ref.arm == "reference") & (ref.population == "all")]
    mace = ref[ref.model == "mace"].set_index("family").reindex(FAM)

    cv.head(0, 4, "a", "Signed hull margin")
    hull_schematic(cv.ax(0, 7.5, 34, 47))

    top, rowh = 13.5, 5.2
    H = rowh * 6
    lab_r = 54.5
    for i, f in enumerate(FAM):
        yc = top + rowh * (i + 0.5)
        cv.text(lab_r, yc, FULL[f], ha="right", va="center", fontsize=8.5)
    # b structures
    cv.head(55, 4, "b", "Structures")
    ax = cv.ax(56, top, 19.5, H)
    n = mace.structures / 1000
    ax.barh(range(6), n, height=0.62, color=[COLOR[f] for f in FAM], lw=0)
    rows_axis(ax, 6)
    ax.set_xlim(0, 125)
    ax.set_xticks([0, 50, 100])
    ax.set_xlabel("thousands")
    src["b"] = pd.DataFrame(dict(chemistry=FAM, structures=mace.structures.to_numpy()))
    # c stable fraction
    cv.head(78.5, 4, "c", "Stable fraction")
    ax = cv.ax(79.5, top, 22, H)
    ax.barh(range(6), mace.base_rate, height=0.62, color=[COLOR[f] for f in FAM], lw=0)
    rows_axis(ax, 6)
    ax.set_xlim(0, 0.3)
    ax.set_xticks([0, 0.1, 0.2, 0.3])
    ax.set_xticklabels(["0", "0.1", "0.2", "0.3"])
    ax.set_xlabel("of structures")
    src["c"] = pd.DataFrame(dict(chemistry=FAM, reference_stable_fraction=mace.base_rate.to_numpy()))
    # d, e heat maps
    calls = ref.pivot(index="family", columns="model", values="calls").reindex(index=FAM, columns=MODELS)
    auroc = ref.pivot(index="family", columns="model", values="auroc_calls").reindex(index=FAM, columns=MODELS)
    for letter, x0, title, mat, norm, fmt in (
            ("d", 106.5, "Predicted-stable calls", calls, LogNorm(2000, 40000), lambda v: f"{v:,.0f}"),
            ("e", 150.5, "Ranking AUROC", auroc, Normalize(0.55, 0.85), lambda v: f"{v:.2f}")):
        cv.head(x0 - 1, 4, letter, title)
        ax = cv.ax(x0, top, 40.5 if letter == "d" else 29.5, H)
        ax.imshow(mat.to_numpy(), cmap=VIOLET, norm=norm, aspect="auto")
        for i in range(6):
            for j in range(4):
                v = mat.iat[i, j]
                dark = norm(v) > 0.6
                ax.text(j, i, fmt(v), ha="center", va="center", fontsize=8, color="white" if dark else INK)
        ax.set_xticks(range(4))
        ax.set_xticklabels([MNAME[m] for m in MODELS], fontsize=8, rotation=30, ha="left",
                           rotation_mode="anchor")
        ax.xaxis.tick_top()
        ax.tick_params(length=0, pad=1.5)
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        if letter == "d":
            for j, m in enumerate(MODELS):
                i = int(np.argmin(calls[m].to_numpy()))
                ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, ec=INK, lw=1.2))
        src[letter] = mat.reset_index().rename(columns={"family": "chemistry"})

    # Row 2: rule depths and precision curves (MACE)
    y2 = 59
    cv.head(0, y2, "f", "Shortlist depth by rule, MACE")
    cv.head(71, y2, "g", "Precision of the kept calls, MACE")
    cv.head(129, y2, "h", "Same calls in DAF, MACE")
    handles = [rule_handle(r) for r in RULES] + [
        Line2D([], [], ls="none", marker="o", ms=4.6, mfc="white", mec=INK, mew=0.8),
        Line2D([], [], ls="none", marker="o", ms=4.6, mfc=INK, mec=INK),
        Line2D([], [], color=COLOR["oxide"], lw=1.6), Line2D([], [], color=COLOR["halide"], lw=1.6)]
    cv.key(19.5, y2 + 1.8, handles, [RLABEL[r] for r in RULES] + ["loose", "tight", "oxide", "halide"])
    end = D["endpoints"]
    end = end[(end.arm == "reference") & (end.population == "all") & (end.model == "mace")]
    top2, blk = 67.5, 6.6
    ax = cv.ax(20.5, top2, 45, blk * 6)
    rows = []
    for i, f in enumerate(FAM):
        e = end[end.family == f].set_index("endpoint")
        total = e.calls_total.iloc[0]
        cv.text(19.5, top2 + blk * (i + 0.5), FULL[f], ha="right", va="center", fontsize=8.5)
        if i % 2 == 0:
            ax.axhspan(i - 0.5, i + 0.5, color=FAINT, lw=0, zorder=0)
        for k, r in enumerate(RULES):
            yy = i - 0.27 + 0.27 * k
            lo, hi = e.loc[f"{r}_T", "calls"] / total, e.loc[f"{r}_L", "calls"] / total
            ax.plot([lo, hi], [yy, yy], color=REDGE[r], lw=0.9, zorder=2)
            ax.plot(hi, yy, marker=RMARK[r], ms=4.2, mfc="white", mec=REDGE[r], mew=0.8, ls="none", zorder=3)
            ax.plot(lo, yy, marker=RMARK[r], ms=4.2, mfc=RFACE[r], mec=REDGE[r], mew=0.8, ls="none", zorder=3)
            rows.append(dict(chemistry=f, rule=r, calls=total, loose_calls=e.loc[f"{r}_L", "calls"],
                             tight_calls=e.loc[f"{r}_T", "calls"], loose_share=hi, tight_share=lo))
    rows_axis(ax, 6)
    ax.set_xlim(0, 1.03)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(["0", "0.25", "0.5", "0.75", "1"])
    ax.set_xlabel("share of the chemistry's calls kept")
    src["f"] = pd.DataFrame(rows)
    cur = D["curves"]
    cur = cur[(cur.arm == "reference") & (cur.population == "all") & (cur.model == "mace")]
    rows = []
    for letter, x0, metric, ylim, yt in (("g", 79, "precision", (0.5, 1.01), [0.6, 0.8, 1.0]),
                                         ("h", 136, "daf", (2.6, 7.6), [3, 5, 7])):
        ax = cv.ax(x0, top2, 42, blk * 6)
        for f in ("oxide", "halide"):
            c = cur[(cur.family == f) & (cur.fraction >= 0.02)]
            ax.plot(c.fraction, c[metric], color=COLOR[f], lw=1.4, zorder=1)
            e = end[end.family == f].set_index("endpoint")
            base = e.base_rate.iloc[0]
            for r in RULES:
                for s, filled in (("L", False), ("T", True)):
                    y = e.loc[f"{r}_{s}", "calls"]
                    frac = y / e.calls_total.iloc[0]
                    val = e.loc[f"{r}_{s}", "precision"] / (base if metric == "daf" else 1)
                    ms = 3.4 if (r == "own_half" and f == "oxide") else 4.6
                    ax.plot(frac, val, marker=RMARK[r], ms=ms, ls="none", mec=REDGE[r], mew=0.8,
                            mfc=RFACE[r] if filled else "white", zorder=4 if r == "own_half" else 3)
                    if letter == "g":
                        rows.append(dict(chemistry=f, rule=r, endpoint="tight" if filled else "loose", calls=y,
                                         share=frac, precision=val, daf=val / base))
        ax.set_xlim(0, 1.03)
        ax.set_ylim(*ylim)
        ax.set_yticks(yt)
        ax.set_xticks([0, 0.5, 1])
        ax.set_xticklabels(["0", "0.5", "1"])
        ax.set_xlabel("share of calls kept")
        ax.set_ylabel("precision" if metric == "precision" else "DAF")
    src["g_h"] = pd.DataFrame(rows)
    src["g_h_curves"] = cur[cur.family.isin(["oxide", "halide"])][["family", "calls", "fraction", "hits",
                                                                    "precision", "daf"]]
    cv.save(out, "figure1")
    return src


# --------------------------------------------------------------------------------------------
# Figure 2
# --------------------------------------------------------------------------------------------
def figure2(D, out):
    cv = Canvas(180, 183)
    src = {}
    con, dif = D["contrasts"], D["rule_differences"]
    oh = con[(con.arm == "reference") & (con.population == "all") & (con.left == "oxide") & (con.right == "halide")]
    ohd = dif[(dif.arm == "reference") & (dif.left == "oxide") & (dif.right == "halide")]
    # row geometry shared by a-d
    gap = 0.7
    ypos = {(m, r): g * (3 + gap) + k for g, m in enumerate(MODELS) for k, r in enumerate(RULES)}
    n_units = 4 * 3 + 3 * gap
    top, unit = 13.5, 3.85
    H = n_units * unit

    def frame(ax):
        ax.set_ylim(n_units - 1 + 0.55, -0.55)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        for g in range(4):
            if g % 2 == 0:
                ax.axhspan(g * (3 + gap) - 0.5, g * (3 + gap) + 2.5, color=FAINT, lw=0, zorder=0)

    for (m, r), y in ypos.items():
        yy = top + unit * (y + 0.5)
        cv.text(25.5, yy, RLABEL[r].replace("matched ", "").replace("common ", ""), ha="right", va="center",
                fontsize=8.5)
        if r == "coverage":
            cv.text(0, yy, MNAME[m], ha="left", va="center", fontsize=8.5, fontweight="bold")
    cv.head(0, 4, "a", "Oxide − halide, precision")
    cv.head(61, 4, "b", "Oxide − halide, DAF")
    cv.head(98.5, 4, "c", "Paired difference")
    cv.head(133, 4, "d", "DAF gain by chemistry")
    cv.key(27, 6.3, [rule_handle(r) for r in RULES], [RLABEL[r] for r in RULES])
    rows = []
    for letter, x0, w, metric, xlim, xt in (("a", 27, 31, "precision", (-0.16, 0.12), [-0.1, 0, 0.1]),
                                            ("b", 62, 33, "daf", (-1.1, 1.2), [-1, 0, 1])):
        ax = cv.ax(x0, top, w, H)
        frame(ax)
        zero_line(ax)
        for (m, r), y in ypos.items():
            row = oh[(oh.model == m) & (oh.rule == r) & (oh.metric == metric)].iloc[0]
            ax.plot([row.lower, row.upper], [y, y], color=REDGE[r], lw=0.9, solid_capstyle="butt")
            ax.plot(row.observed, y, marker=RMARK[r], ms=4.6, mfc=RFACE[r], mec=REDGE[r], mew=0.8, ls="none")
            rows.append(dict(model=m, rule=r, metric=metric, observed=row.observed, median=row["median"],
                             lower=row.lower, upper=row.upper))
        ax.set_xlim(*xlim)
        ax.set_xticks(xt)
        ax.set_xlabel("precision" if metric == "precision" else "DAF")
    src["a_b"] = pd.DataFrame(rows)
    ax = cv.ax(100, top, 30, H)
    frame(ax)
    zero_line(ax)
    rows = []
    for m in MODELS:
        ax.plot(0, ypos[(m, "count")], marker="|", ms=5, color=GREY, ls="none")
        for r in ("coverage", "own_half"):
            row = ohd[(ohd.population == "all") & (ohd.model == m) & (ohd["first"] == "count")
                      & (ohd.second == r) & (ohd.metric == "daf")].iloc[0]
            y = ypos[(m, r)]
            ax.plot([row.lower, row.upper], [y, y], color=INK, lw=0.9, solid_capstyle="butt")
            ax.plot(row.observed, y, marker="D", ms=3.8, mfc=INK, mec=INK, ls="none")
            rows.append(dict(model=m, difference=f"count - {r}", metric="daf", observed=row.observed,
                             median=row["median"], lower=row.lower, upper=row.upper))
    ax.set_xlim(-0.15, 1.75)
    ax.set_xticks([0, 0.5, 1, 1.5])
    ax.set_xticklabels(["0", "0.5", "1", "1.5"])
    ax.set_xlabel("DAF")
    src["c"] = pd.DataFrame(rows)
    # d heat map: DAF gain of each chemistry, coloured by rank within the row
    g = D["gains"]
    g = g[(g.arm == "reference") & (g.population == "all") & (g.metric == "daf") & g.rule.isin(RULES)]
    ax = cv.ax(134, top, 46, H)
    rows = []
    rank_norm = Normalize(0.5, 6.5)
    for (m, r), y in ypos.items():
        x = g[(g.model == m) & (g.rule == r)].set_index("family").observed.reindex(FAM)
        ranks = x.rank(ascending=False, method="min").astype(int)
        for j, f in enumerate(FAM):
            col = VIOLET(rank_norm(7 - ranks[f]))
            ax.add_patch(Rectangle((j - 0.5, y - 0.5), 1, 1, color=col, lw=0))
            ax.text(j, y, fmt2(x[f]), ha="center", va="center", fontsize=7.8,
                    color="white" if ranks[f] <= 2 else INK)
            rows.append(dict(model=m, rule=r, chemistry=f, daf_gain=x[f], rank=int(ranks[f])))
        ax.add_patch(Rectangle((-0.5, y - 0.5), 1, 1, fill=False, ec=INK, lw=0.5))
    ax.set_xlim(-0.5, 5.5)
    ax.set_ylim(n_units - 1 + 0.55, -0.55)
    ax.set_yticks([])
    ax.set_xticks(range(6))
    ax.set_xticklabels([CODE[f] for f in FAM], fontsize=8)
    ax.xaxis.tick_top()
    ax.tick_params(length=0, pad=1.0)
    for s in ax.spines.values():
        s.set_visible(False)
    for j, f in enumerate(FAM):
        ax.add_patch(Rectangle((j - 0.32, n_units - 1 + 0.62), 0.64, 0.32, color=COLOR[f], lw=0, clip_on=False))
    src["d"] = pd.DataFrame(rows)

    # Row 2: local precision along the ranking, oxide vs halide
    y2 = top + H + 12.5
    cv.head(0, y2, "e", "Precision along the confidence ranking")
    cv.key(80, y2 - 3.0, [Line2D([], [], color=COLOR["oxide"], lw=1.6), Line2D([], [], color=COLOR["halide"], lw=1.6)],
           ["oxide", "halide"])
    lp = D["local_precision"]
    lp = lp[(lp.arm == "reference") & (lp.population == "all")]
    mt, mh, mw, mx0, mgap = y2 + 7.5, 27, 22.2, 12.5, 3.8
    rows = []
    axes_e = []
    for k, m in enumerate(MODELS):
        ax = cv.ax(mx0 + k * (mw + mgap), mt, mw, mh)
        axes_e.append(ax)
        cv.text(mx0 + k * (mw + mgap) + mw / 2, mt - 1.2, MNAME[m], ha="center", fontsize=8.5)
        for f in ("oxide", "halide"):
            x = lp[(lp.model == m) & (lp.family == f)].sort_values("decile")
            ax.fill_between(x.decile, x.lower, x.upper, color=COLOR[f], alpha=0.22, lw=0)
            ax.plot(x.decile, x.observed, color=COLOR[f], lw=1.3, marker="o", ms=2.4)
            for t in x.itertuples():
                rows.append(dict(model=m, chemistry=f, decile=t.decile, observed=t.observed, lower=t.lower,
                                 upper=t.upper))
        ax.set_ylim(0.15, 1.02)
        ax.set_xlim(0.5, 10.5)
        ax.set_xticks([1, 5, 10])
        ax.set_yticks([0.25, 0.5, 0.75, 1])
        if k:
            ax.set_yticklabels([])
        else:
            ax.set_yticklabels(["0.25", "0.5", "0.75", "1"])
            ax.set_ylabel("precision")
    cv.text(mx0 + 2 * (mw + mgap) - mgap / 2, mt + mh + 7.3, "confidence decile of calls (1 = most confident)",
            ha="center", fontsize=9.5)
    src["e"] = pd.DataFrame(rows)

    # f: calls dropped and kept when coverage tightens from 90% to 50%
    cv.head(116, y2, "f", "Calls dropped and kept")
    cv.key(131, y2 + 1.8, [Line2D([], [], ls="none", marker="o", ms=4.4, mfc="white", mec=INK, mew=0.8),
                           Line2D([], [], ls="none", marker="o", ms=4.4, mfc=INK, mec=INK)],
           ["dropped", "kept"])
    end = D["endpoints"]
    end = end[(end.arm == "reference") & (end.population == "all")]
    ax = cv.ax(131, mt, 47, mh)
    rows = []
    for i, m in enumerate(MODELS):
        cv.text(129.5, mt + mh / 4 * (i + 0.5), MNAME[m], ha="right", va="center", fontsize=8.5)
        if i % 2 == 0:
            ax.axhspan(i - 0.5, i + 0.5, color=FAINT, lw=0, zorder=0)
        for k, f in enumerate(("oxide", "halide")):
            e = end[(end.model == m) & (end.family == f)].set_index("endpoint")
            lc, lh = e.loc["coverage_L", ["calls", "hits"]]
            tc, th = e.loc["coverage_T", ["calls", "hits"]]
            p_drop, p_keep = (lh - th) / (lc - tc), th / tc
            y = i - 0.17 + 0.34 * k
            ax.add_patch(FancyArrowPatch((p_drop, y), (p_keep, y), arrowstyle="-|>", mutation_scale=6,
                                         lw=1.0, color=COLOR[f], shrinkA=2.2, shrinkB=2.2, zorder=2))
            ax.plot(p_drop, y, marker="o", ms=4.0, mfc="white", mec=COLOR[f], mew=0.9, ls="none", zorder=3)
            ax.plot(p_keep, y, marker="o", ms=4.0, mfc=COLOR[f], mec=COLOR[f], ls="none", zorder=3)
            rows.append(dict(model=m, chemistry=f, calls_90=lc, hits_90=lh, calls_50=tc, hits_50=th,
                             dropped_calls=lc - tc, dropped_precision=p_drop, kept_precision=p_keep))
    rows_axis(ax, 4)
    ax.set_xlim(0.38, 1.0)
    ax.set_xticks([0.4, 0.6, 0.8, 1.0])
    ax.set_xticklabels(["0.4", "0.6", "0.8", "1"])
    ax.set_xlabel("precision")
    src["f"] = pd.DataFrame(rows)

    # Row 3: Hubbard-U oxides by decile
    y3 = mt + mh + 13.5
    cv.head(0, y3, "g", "Oxides with and without Hubbard-U metals")
    cv.key(76, y3 - 3.0, [Line2D([], [], color=U_DARK, lw=1.5, marker="o", ms=2.6),
                          Line2D([], [], color=COLOR["oxide"], lw=1.5, marker="o", ms=2.6, mfc="white")],
           ["U metal", "no U metal"])
    ud = D["u_deciles"]
    ud = ud[ud.model.isin(MODELS)].copy()
    ud["precision"] = ud.hits / ud.calls
    gt, gh, sh = y3 + 7.5, 20, 7.5
    rows = []
    for k, m in enumerate(MODELS):
        x0 = mx0 + k * (mw + mgap)
        ax = cv.ax(x0, gt, mw, gh)
        cv.text(x0 + mw / 2, gt - 1.2, MNAME[m], ha="center", fontsize=8.5)
        u = ud[(ud.model == m) & ud.u_metal].set_index("decile").sort_index()
        o = ud[(ud.model == m) & ~ud.u_metal].set_index("decile").sort_index()
        ax.plot(o.index, o.precision, color=COLOR["oxide"], lw=1.3, marker="o", ms=2.4, mfc="white")
        ax.plot(u.index, u.precision, color=U_DARK, lw=1.3, marker="o", ms=2.4)
        ax.set_ylim(0, 1.04)
        ax.set_xlim(0.5, 10.5)
        ax.set_xticks([1, 5, 10])
        ax.set_xticklabels([])
        ax.set_yticks([0, 0.5, 1])
        if k:
            ax.set_yticklabels([])
        else:
            ax.set_yticklabels(["0", "0.5", "1"])
            ax.set_ylabel("precision")
        bx = cv.ax(x0, gt + gh + 1.6, mw, sh)
        share = u.calls / (u.calls + o.calls)
        bx.bar(share.index, share, width=0.72, color=U_DARK, lw=0)
        bx.set_xlim(0.5, 10.5)
        bx.set_ylim(0, 0.62)
        bx.set_xticks([1, 5, 10])
        bx.set_yticks([0, 0.5])
        if k:
            bx.set_yticklabels([])
        else:
            bx.set_yticklabels(["0", "0.5"])
            bx.set_ylabel("U share", labelpad=2.5)
        for dcl in u.index:
            rows.append(dict(model=m, decile=dcl, u_calls=u.calls[dcl], u_hits=u.hits[dcl],
                             other_calls=o.calls[dcl], other_hits=o.hits[dcl], u_share=share[dcl],
                             u_precision=u.precision[dcl], other_precision=o.precision[dcl],
                             u_median_error=u.median_error[dcl], other_median_error=o.median_error[dcl]))
    cv.text(mx0 + 2 * (mw + mgap) - mgap / 2, gt + gh + 1.6 + sh + 7.3,
            "confidence decile of oxide calls", ha="center", fontsize=9.5)
    src["g"] = pd.DataFrame(rows)

    # h: sensitivity of the paired count - coverage difference
    cv.head(116, y3, "h", "Count − coverage, subsets")
    cv.key(140, y3 + 1.8, [Line2D([], [], ls="none", marker="o", ms=4.2, mfc=INK, mec=INK),
                           Line2D([], [], ls="none", marker="o", ms=4.2, mfc="white", mec=INK, mew=0.8)],
           ["MACE", "M3GNet"])
    sel = ohd[(ohd["first"] == "count") & (ohd.second == "coverage") & (ohd.metric == "daf")]
    groups = [("all structures", ["all"]), ("no oxyhalides", ["oxyhalides_excluded"]),
              ("oxyhalides as oxides", ["oxyhalides_as_oxides"]), ("no U-metal oxides", ["oxides_without_U_metals"]),
              ("U-metal oxides only", ["oxides_with_U_metals_only"]),
              ("one element removed", sorted(p for p in sel.population.unique() if p.startswith("without_"))),
              ("one round", [f"round_{i}" for i in range(1, 6)]), ("shuffled ranking", ["confidence_shuffled"])]
    hh = gt + gh + 1.6 + sh - gt
    ax = cv.ax(148, gt, 31, hh)
    rows = []
    for i, (label, pops) in enumerate(groups):
        cv.text(146.5, gt + hh / len(groups) * (i + 0.5), label, ha="right", va="center", fontsize=8.5)
        for k, m in enumerate(("mace", "m3gnet")):
            y = i - 0.16 + 0.32 * k
            x = sel[(sel.model == m) & sel.population.isin(pops)]
            face = INK if m == "mace" else "white"
            if len(pops) == 1:
                r = x.iloc[0]
                centre = r["median"] if pops[0] == "confidence_shuffled" else r.observed
                ax.plot([r.lower, r.upper], [y, y], color=INK, lw=0.9, solid_capstyle="butt")
                ax.plot(centre, y, marker="o", ms=3.8, mfc=face, mec=INK, mew=0.8, ls="none", zorder=3)
            else:
                ax.plot([x.observed.min(), x.observed.max()], [y, y], color=MID, lw=2.2, solid_capstyle="butt")
                ax.plot(x.observed, [y] * len(x), marker="o", ms=2.6, mfc=face, mec=INK, mew=0.6, ls="none")
            for t in x.itertuples():
                rows.append(dict(model=m, subset=label, population=t.population, observed=t.observed,
                                 median=t.median, lower=t.lower, upper=t.upper))
    rows_axis(ax, len(groups))
    zero_line(ax)
    ax.set_xlim(-0.75, 3.9)
    ax.set_xticks([0, 1, 2, 3])
    ax.set_xlabel("DAF")
    src["h"] = pd.DataFrame(rows)
    cv.save(out, "figure2")
    return src


# --------------------------------------------------------------------------------------------
# Figure 3
# --------------------------------------------------------------------------------------------
def figure3(D, out):
    cv = Canvas(180, 168)
    src = {}
    con, dif, um = D["contrasts"], D["rule_differences"], D["u_mechanism"]
    oh = con[(con.population == "all") & (con.left == "oxide") & (con.right == "halide") & (con.arm != "reference")]
    ohd = dif[(dif.population == "all") & (dif.left == "oxide") & (dif.right == "halide") & (dif.arm != "reference")]
    um = um.set_index("model")
    order, ypos, headers, y = [], {}, {}, 0
    for arm, title in ARMS:
        headers[y] = title
        y += 1
        for r in um[um.arm == arm].sort_values("precision_top", ascending=False).index:
            ypos[r] = y
            order.append(r)
            y += 1
    n_units = y
    top, unit = 12.5, 2.86
    H = n_units * unit

    def frame(ax):
        ax.set_ylim(n_units - 0.5, -0.5)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        for r in order:
            if ypos[r] % 2 == 0:
                ax.axhspan(ypos[r] - 0.5, ypos[r] + 0.5, color=FAINT, lw=0, zorder=0)

    def span(values, pad):
        lo, hi = np.min(values), np.max(values)
        return lo - pad * (hi - lo), hi + pad * (hi - lo)

    for yy, title in headers.items():
        cv.text(0, top + unit * (yy + 0.62), title, ha="left", va="center", fontsize=8.5, fontweight="bold")
    for r in order:
        cv.text(25.5, top + unit * (ypos[r] + 0.5), RECORD[r], ha="right", va="center", fontsize=8)
    cv.head(0, 4, "a", "Oxide − halide, DAF")
    cv.head(68, 4, "b", "Oxide − halide, precision")
    cv.head(111.5, 4, "c", "Paired difference")
    cv.head(147.5, 4, "d", "Top oxide decile")
    cv.key(27, 6.4, [rule_handle(r) for r in RULES], [RLABEL[r] for r in RULES])
    rows = []
    off = {"count": -0.27, "coverage": 0.0, "own_half": 0.27}
    for letter, x0, w, metric, xt in (("a", 27, 37, "daf", [-1, 0, 1, 2]),
                                      ("b", 69, 37, "precision", [-0.2, -0.1, 0, 0.1])):
        ax = cv.ax(x0, top, w, H)
        frame(ax)
        zero_line(ax)
        sel = oh[(oh.metric == metric) & oh.rule.isin(RULES)]
        for rec in order:
            for r in RULES:
                row = sel[(sel.model == rec) & (sel.rule == r)].iloc[0]
                yy = ypos[rec] + off[r]
                ax.plot([row.lower, row.upper], [yy, yy], color=REDGE[r], lw=0.7, solid_capstyle="butt")
                ax.plot(row.observed, yy, marker=RMARK[r], ms=3.3, mfc=RFACE[r], mec=REDGE[r], mew=0.6, ls="none")
                rows.append(dict(record=rec, arm=row.arm, rule=r, metric=metric, observed=row.observed,
                                 median=row["median"], lower=row.lower, upper=row.upper))
        ax.set_xlim(*span(np.r_[sel.lower, sel.upper], 0.03))
        ax.set_xticks(xt)
        ax.set_xticklabels([fmt_tick(v) for v in xt])
        ax.set_xlabel("DAF" if metric == "daf" else "precision")
    src["a_b"] = pd.DataFrame(rows)
    ax = cv.ax(112.5, top, 32, H)
    frame(ax)
    zero_line(ax)
    rows = []
    vals = []
    for rec in order:
        for r, dy in (("coverage", -0.17), ("own_half", 0.17)):
            row = ohd[(ohd.model == rec) & (ohd["first"] == "count") & (ohd.second == r) & (ohd.metric == "daf")].iloc[0]
            yy = ypos[rec] + dy
            ax.plot([row.lower, row.upper], [yy, yy], color=REDGE[r], lw=0.7, solid_capstyle="butt")
            ax.plot(row.observed, yy, marker=RMARK[r], ms=3.3, mfc=RFACE[r], mec=REDGE[r], mew=0.6, ls="none")
            vals += [row.lower, row.upper]
            rows.append(dict(record=rec, difference=f"count - {r}", metric="daf", observed=row.observed,
                             median=row["median"], lower=row.lower, upper=row.upper))
    ax.set_xlim(*span(vals, 0.03))
    ax.set_xticks([0, 1, 2])
    ax.set_xlabel("DAF")
    src["c"] = pd.DataFrame(rows)
    ax = cv.ax(148.5, top, 30.5, H)
    frame(ax)
    cv.key(148.5, 6.4, [Patch(color=COLOR["oxide"], lw=0), Patch(color=U_DARK, lw=0)],
           ["precision", "U-metal share"], ncol=1, handlelength=0.8, handletextpad=0.3, labelspacing=0.15)
    rows = []
    for rec in order:
        yy = ypos[rec]
        p, s_ = um.loc[rec, "precision_top"], um.loc[rec, "u_share_top"]
        ax.barh(yy - 0.17, p, height=0.34, color=COLOR["oxide"], lw=0)
        ax.barh(yy + 0.17, s_, height=0.34, color=U_DARK, lw=0)
        rows.append(dict(record=rec, arm=um.loc[rec, "arm"], oxide_calls=um.loc[rec, "oxide_calls"],
                         precision_top_decile=p, u_metal_share_top_decile=s_))
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.5, 1])
    ax.set_xticklabels(["0", "0.5", "1"])
    ax.set_xlabel("fraction of calls")
    src["d"] = pd.DataFrame(rows)

    # ---- row 2
    y2 = top + H + 13
    bt, bh = y2 + 8.5, 24
    rule_rows = {r: i for i, r in enumerate(RULES)}
    for r, i in rule_rows.items():
        cv.text(15, bt + bh / 3 * (i + 0.5), RLABEL[r].replace("matched ", "").replace("common ", ""),
                ha="right", va="center", fontsize=8.5)
    cv.head(0, y2, "e", "Sign of oxide − halide")
    cv.head(57.5, y2, "f", "Leading chemistry")
    cats = [("OX larger", COLOR["oxide"]), ("spans 0", LIGHT), ("HA larger", COLOR["halide"])]
    cv.key(0, y2 + 1.9, [Patch(color=c, lw=0) for _, c in cats], [n for n, _ in cats], handlelength=0.9,
           columnspacing=0.7, handletextpad=0.3)
    rows = []
    for k, metric in enumerate(("daf", "precision")):
        x0 = 16 + k * 20.5
        ax = cv.ax(x0, bt, 17, bh)
        cv.text(x0 + 8.5, bt - 1.0, "DAF" if metric == "daf" else "precision", ha="center", fontsize=8.5)
        for r, i in rule_rows.items():
            x = oh[(oh.rule == r) & (oh.metric == metric)]
            vals = [(x.lower > 0).sum(), ((x.lower <= 0) & (x.upper >= 0)).sum(), (x.upper < 0).sum()]
            left = 0
            for (name, col), v in zip(cats, vals):
                ax.barh(i, v, left=left, height=0.62, color=col, lw=0)
                if v >= 3:
                    ax.text(left + v / 2, i, str(v), ha="center", va="center", fontsize=8,
                            color="white" if col != LIGHT else INK)
                left += v
                rows.append(dict(rule=r, metric=metric, category=name, records=int(v)))
        rows_axis(ax, 3)
        ax.set_xlim(0, 32)
        ax.set_xticks([0, 16, 32])
        ax.set_xlabel("records")
    src["e"] = pd.DataFrame(rows)
    lead = D["leaders"]
    lead = lead[lead.arm != "reference"]
    rows = []
    for k, metric in enumerate(("daf", "precision")):
        x0 = 58.5 + k * 20.5
        ax = cv.ax(x0, bt, 17, bh)
        cv.text(x0 + 8.5, bt - 1.0, "DAF" if metric == "daf" else "precision", ha="center", fontsize=8.5)
        for r, i in rule_rows.items():
            counts = lead[(lead.rule == r) & (lead.metric == metric)].leader.value_counts()
            left = 0
            for f in FAM:
                v = int(counts.get(f, 0))
                if v:
                    ax.barh(i, v, left=left, height=0.62, color=COLOR[f], lw=0)
                    if v >= 4:
                        ax.text(left + v / 2, i, str(v), ha="center", va="center", fontsize=8,
                                color="white" if f in ("oxide", "halide", "pnictide") else INK)
                left += v
                rows.append(dict(rule=r, metric=metric, chemistry=f, records=v))
        rows_axis(ax, 3)
        ax.set_xlim(0, 32)
        ax.set_xticks([0, 16, 32])
        ax.set_xlabel("records")
    cv.key(57.5, y2 + 1.9, [Patch(color=COLOR[f], lw=0) for f in FAM], [CODE[f] for f in FAM], handlelength=0.75,
           columnspacing=0.35, handletextpad=0.2)
    src["f"] = pd.DataFrame(rows)

    # g: agreement between the chemistry orderings of two rules, rule pairs drawn as marker pairs
    cv.head(100.5, y2, "g", "Ordering agreement")
    cv.key(110, y2 + 1.9, [Line2D([], [], ls="none", marker="o", ms=3.6, mfc=GREY, mec=INK, mew=0.5),
                           Line2D([], [], ls="none", marker="o", ms=3.6, mfc="white", mec=INK, mew=0.7)],
           ["DAF", "precision"])
    ag = D["rank_agreement"]
    ag = ag[(ag.arm != "reference") & ag.metric.isin(["daf", "precision"])]
    pairs = [("count", "coverage"), ("count", "own_half"), ("coverage", "own_half")]
    gx, gw = 110, 23
    ax = cv.ax(gx, bt, gw, bh)
    rng = np.random.default_rng(7)
    rows = []
    for i, (a_, b_) in enumerate(pairs):
        yy0 = bt + bh / 3 * (i + 0.5)
        for j, rr in enumerate((a_, b_)):
            mk = cv.ax(gx - 7.6 + j * 3.4, yy0 - 1.3, 2.6, 2.6)
            mk.axis("off")
            mk.plot(0, 0, marker=RMARK[rr], ms=4.4, mfc=RFACE[rr], mec=REDGE[rr], mew=0.8, ls="none")
        for k, metric in enumerate(("daf", "precision")):
            x = ag[(ag["first"] == a_) & (ag.second == b_) & (ag.metric == metric)]
            yc = i - 0.18 + 0.36 * k
            yy = yc + rng.uniform(-0.08, 0.08, len(x))
            ax.plot(x.tau, yy, marker="o", ms=2.4, ls="none", mfc=GREY if metric == "daf" else "white", mec=INK,
                    mew=0.45)
            med = x.tau.median()
            ax.plot([med, med], [yc - 0.16, yc + 0.16], color=INK, lw=1.8, zorder=4)
            for t in x.itertuples():
                rows.append(dict(rule_pair=f"{a_}-{b_}", metric=metric, record=t.model, kendall_tau=t.tau))
    rows_axis(ax, 3)
    zero_line(ax)
    ax.set_xlim(-1.08, 1.08)
    ax.set_xticks([-1, 0, 1])
    ax.set_xlabel("Kendall τ")
    src["g"] = pd.DataFrame(rows)

    # h: coverage contrast with and without oxides of Hubbard-U metals
    cv.head(136.5, y2, "h", "Removing U-metal oxides")
    cov = con[(con.rule == "coverage") & (con.metric == "daf") & (con.left == "oxide") & (con.right == "halide")
              & (con.arm != "reference")]
    a_ = cov[cov.population == "all"].set_index("model")
    b_ = cov[cov.population == "oxides_without_U_metals"].set_index("model").reindex(a_.index)
    ax = cv.ax(146.5, bt, 30, bh)
    rows = []
    for rec in a_.index:
        neg = a_.loc[rec, "upper"] < 0
        ax.plot([0, 1], [a_.loc[rec, "observed"], b_.loc[rec, "observed"]], color=INK if neg else MID,
                lw=0.7 if neg else 0.6, zorder=2 if neg else 1, marker="o", ms=1.8)
        rows.append(dict(record=rec, all_observed=a_.loc[rec, "observed"], all_lower=a_.loc[rec, "lower"],
                         all_upper=a_.loc[rec, "upper"], without_u_observed=b_.loc[rec, "observed"],
                         without_u_lower=b_.loc[rec, "lower"], without_u_upper=b_.loc[rec, "upper"]))
    zero_line(ax, vertical=False)
    ax.set_xlim(-0.3, 1.3)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["all oxides", "removed"])
    ax.set_ylabel("coverage, DAF")
    ax.set_ylim(-1.55, 1.6)
    ax.set_yticks([-1, 0, 1])
    n_before, n_after = int((a_.upper < 0).sum()), int((b_.upper < 0).sum())
    cv.key(148, y2 + 1.9, [Line2D([], [], color=INK, lw=0.8)], [f"interval < 0: {n_before} → {n_after}"])
    src["h"] = pd.DataFrame(rows)
    cv.save(out, "figure3")
    return src


def fmt_tick(v: float) -> str:
    return ("%g" % v).replace("-", "−")


def fmt2(v: float) -> str:
    v = 0.0 if abs(v) < 0.005 else v
    return f"{v:.2f}".replace("-", "−")


def write_source(src: dict[str, pd.DataFrame], path: Path):
    with pd.ExcelWriter(path) as xw:
        for sheet, frame in src.items():
            frame.to_excel(xw, sheet_name=f"panel_{sheet}", index=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    D = load(a.results)
    (a.out / "source_data").mkdir(parents=True, exist_ok=True)
    for k, fn in enumerate((figure1, figure2, figure3), start=1):
        write_source(fn(D, a.out), a.out / "source_data" / f"Source_Data_Fig{k}.xlsx")


if __name__ == "__main__":
    main()
