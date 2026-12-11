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
from matplotlib.legend_handler import HandlerTuple  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Patch, Polygon, Rectangle  # noqa: E402
from matplotlib.ticker import FuncFormatter, ScalarFormatter  # noqa: E402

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
TFACE = {"count": INK, "coverage": INK, "own_half": GREY}     # tight endpoints in Fig. 1 (loose ones are open)
VIOLET = LinearSegmentedColormap.from_list(
    "violet", ["#f4f1fd", "#d3c9f7", "#a996ee", "#7c62e3", "#5338c4", "#33208a"])
ARMS = [("MP-derived", "MPtrj only"), ("extended", "Extended data")]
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

    def after(self, artist, gap=2.0):
        """(x, y) in mm just right of a drawn artist, at its vertical centre."""
        bb = artist.get_window_extent(self.fig.canvas.get_renderer())
        return bb.x1 / self.fig.dpi / MM + gap, self.h - (bb.y0 + bb.y1) / 2 / self.fig.dpi / MM

    def below(self, artist, gap=1.0):
        """y in mm just below a drawn artist."""
        bb = artist.get_window_extent(self.fig.canvas.get_renderer())
        return self.h - bb.y0 / self.fig.dpi / MM + gap

    def save(self, out: Path, name: str):
        for ax in self.fig.axes:
            for axis in (ax.xaxis, ax.yaxis):
                if type(axis.get_major_formatter()) is ScalarFormatter:
                    axis.set_major_formatter(FuncFormatter(lambda v, _: fmt_tick(v)))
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
def _mix(c: str, other: str, t: float) -> str:
    a = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(other[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def _light(c: str, t: float) -> str:
    return _mix(c, "#ffffff", t)


def _dark(c: str, t: float) -> str:
    return _mix(c, "#000000", t)


def crystal(ax, kind, cx, cy, r, z=3):
    """Crystal glyph of one chemistry in a millimetre axes whose y axis points down."""
    base = COLOR[kind]
    if kind == "oxide":
        t, b = (cx, cy - r), (cx, cy + r)
        L, F = (cx - 0.95 * r, cy + 0.02 * r), (cx - 0.22 * r, cy + 0.30 * r)
        R, B = (cx + 0.95 * r, cy - 0.02 * r), (cx + 0.22 * r, cy - 0.30 * r)
        faces = [([t, B, R], _light(base, 0.15)), ([t, L, B], _light(base, 0.35)), ([t, L, F], _light(base, 0.45)),
                 ([t, F, R], _light(base, 0.2)), ([b, L, F], _dark(base, 0.12)), ([b, F, R], _dark(base, 0.32))]
    elif kind == "halide":
        h, q = r, r / 2
        faces = [([(cx, cy - h), (cx + h, cy - q), (cx, cy), (cx - h, cy - q)], _light(base, 0.4)),
                 ([(cx - h, cy - q), (cx, cy), (cx, cy + h), (cx - h, cy + q)], base),
                 ([(cx, cy), (cx + h, cy - q), (cx + h, cy + q), (cx, cy + h)], _dark(base, 0.25))]
    elif kind == "intermetallic":
        yt, hgt = cy - 0.45 * r, 0.85 * r
        top = [(cx + 0.95 * r * np.cos(a), yt + 0.42 * r * np.sin(a)) for a in np.arange(6) * np.pi / 3]
        front = sorted([p for p in top if p[1] >= yt - 1e-9], key=lambda p: p[0])
        faces = [([(x1, y1), (x2, y2), (x2, y2 + hgt), (x1, y1 + hgt)],
                  _dark(base, 0.12 + 0.2 * (x1 > cx - 0.05 * r))) for (x1, y1), (x2, y2) in zip(front[:-1], front[1:])]
        faces.append((top, _light(base, 0.35)))
    elif kind == "chalcogenide":
        t, l_, f, rr = (cx, cy - r), (cx - r, cy + 0.6 * r), (cx + 0.1 * r, cy + 0.85 * r), (cx + r, cy + 0.45 * r)
        faces = [([t, l_, f], _light(base, 0.15)), ([t, f, rr], _dark(base, 0.22))]
    elif kind == "pnictide":
        a, b, c = (cx - r, cy - 0.35 * r), (cx + 0.1 * r, cy - 0.15 * r), (cx + 0.55 * r, cy - 0.75 * r)
        hgt = 1.1 * r
        faces = [([a, b, (b[0], b[1] + hgt), (a[0], a[1] + hgt)], base),
                 ([b, c, (c[0], c[1] + hgt), (b[0], b[1] + hgt)], _dark(base, 0.25)), ([a, b, c], _light(base, 0.4))]
    else:
        p = [(cx, cy - r), (cx + 0.8 * r, cy - 0.15 * r), (cx, cy + r), (cx - 0.8 * r, cy - 0.15 * r)]
        mid = (cx, cy - 0.05 * r)
        faces = [(p, base), ([p[0], p[1], mid], _light(base, 0.4)), ([p[0], p[3], mid], _light(base, 0.15)),
                 ([p[2], p[1], mid], _dark(base, 0.25))]
    for pts, col in faces:
        ax.add_patch(Polygon(pts, closed=True, fc=col, ec="white", lw=0.25, joinstyle="round", zorder=z))


def chip(ax, cx, cy, s, colour, z=3):
    """A potential: a processor chip carrying a small graph."""
    for k in range(4):
        u = cx - 0.33 * s + k * 0.22 * s
        v = cy - 0.33 * s + k * 0.22 * s
        for x1, y1, x2, y2 in ((u, cy - 0.5 * s, u, cy - 0.66 * s), (u, cy + 0.5 * s, u, cy + 0.66 * s),
                               (cx - 0.5 * s, v, cx - 0.66 * s, v), (cx + 0.5 * s, v, cx + 0.66 * s, v)):
            ax.plot([x1, x2], [y1, y2], color=colour, lw=1.1, solid_capstyle="butt", zorder=z)
    ax.add_patch(FancyBboxPatch((cx - s / 2, cy - s / 2), s, s, boxstyle=f"round,pad=0,rounding_size={0.16 * s}",
                                fc=colour, ec="none", zorder=z + 0.1))
    nodes = np.array([(-0.24, -0.2), (0.22, -0.26), (0.27, 0.16), (-0.18, 0.25), (0.02, 0.0)]) * s + (cx, cy)
    for i, j in ((0, 4), (1, 4), (2, 4), (3, 4), (0, 1), (1, 2), (2, 3), (3, 0)):
        ax.plot(*zip(nodes[i], nodes[j]), color="white", lw=0.6, alpha=0.9, zorder=z + 0.2)
    for k, (x, y) in enumerate(nodes):
        ax.add_patch(Circle((x, y), 0.075 * s if k < 4 else 0.1 * s, fc=COLOR["chalcogenide"] if k == 4 else "white",
                            ec="none", zorder=z + 0.3))


def chevron(ax, x, y):
    ax.add_patch(Polygon([(x - 0.8, y - 2.0), (x + 1.0, y), (x - 0.8, y + 2.0), (x - 0.2, y)], closed=True, fc=MID,
                         ec="none"))


def rule_strip(ax, x0, y0, rule, name):
    """One budget rule on two confidence rankings: oxide calls (short row) and halide calls (long row)."""
    p, rad = 1.42, 0.52
    ax.plot(x0 + 0.8, y0, marker=RMARK[rule], ms=4.0, mfc=RFACE[rule], mec=REDGE[rule], mew=0.7, ls="none")
    ax.text(x0 + 2.4, y0, name, fontsize=8, va="center", ha="left")
    if rule == "coverage":                       # all structures ranked; calls coloured, other structures grey
        rows = [("oxide", [0, 2, 3, 6, 9, 11, 14, 16], 18), ("halide", [0, 1, 2, 4, 5, 7, 8, 10, 11, 13, 15, 17], 18)]
        keep = [9, 9]
    else:
        rows = [("oxide", list(range(8)), 8), ("halide", list(range(18)), 18)]
        keep = [4, 4] if rule == "count" else [4, 9]
    for k, ((fam, calls, n), kept) in enumerate(zip(rows, keep)):
        y = y0 + 2.55 + 2.25 * k
        ax.add_patch(FancyBboxPatch((x0 + 0.8 - 0.85, y - 0.85), (kept - 1) * p + 1.7, 1.7,
                                    boxstyle="round,pad=0,rounding_size=0.85", fc="#d3c9f7", ec="none", zorder=1))
        for i in range(n):
            col = COLOR[fam] if i in calls else "#c8c8c8"
            if i >= kept:
                col = _light(col, 0.55)
            ax.add_patch(Circle((x0 + 0.8 + i * p, y), rad, fc=col, ec="none", zorder=2))


def workflow(ax):
    """Panel a: the analysis from benchmark structures to paired rule contrasts, in millimetres."""
    ax.set_xlim(0, 180)
    ax.set_ylim(34.5, 7.0)
    ax.axis("off")
    tag = dict(fontsize=8.5, ha="center", va="baseline", color=INK)
    ty1, ty2 = 30.6, 33.9

    # 1 crystals of the benchmark
    kinds = ["intermetallic", "oxide", "halide", "pnictide", "chalcogenide", "other", "halide", "intermetallic",
             "oxide", "other"]
    spots = [(5.0, 11.6), (10.0, 11.0), (15.0, 11.8), (2.6, 16.6), (7.6, 16.2), (12.6, 16.8), (17.2, 16.3),
             (5.2, 21.4), (10.2, 21.2), (15.2, 21.6)]
    for kind, (x, y) in zip(kinds, spots):
        crystal(ax, kind, x, y, 1.95)
    ax.text(9.9, ty1, "256,963", **tag)
    ax.text(9.9, ty2, "crystals", **tag)
    chevron(ax, 20.6, 16.5)

    # 2 published potentials
    for k, col in enumerate(("#d3c9f7", "#a996ee")):
        off = 2.0 - k * 1.0
        ax.add_patch(FancyBboxPatch((25.0 + off, 11.0 - off), 10.4, 10.4, boxstyle="round,pad=0,rounding_size=1.7",
                                    fc=col, ec="none", zorder=1))
    chip(ax, 30.2, 16.2, 10.4, "#5338c4")
    ax.text(30.6, ty1, "36", **tag)
    ax.text(30.6, ty2, "potentials", **tag)
    chevron(ax, 40.6, 16.5)

    # 3 signed hull margin
    hx, hy = np.array([43.6, 48.4, 63.0, 68.2]), np.array([10.6, 21.4, 22.4, 11.4])
    ax.fill_between(hx, hy, 26.0, color=FAINT, lw=0, zorder=0)
    ax.plot(hx, hy, color=INK, lw=1.0, zorder=2)
    ax.scatter(hx, hy, s=6, color=INK, zorder=3)
    xa = 58.4
    hull_a = float(np.interp(xa, hx, hy))
    ref_a, pred_a = hull_a - 5.0, hull_a + 3.4
    ax.plot([xa - 1.6, xa - 1.6], [hull_a, ref_a], color=GREY, lw=0.7)
    ax.plot([xa - 2.1, xa - 1.1], [ref_a, ref_a], color=GREY, lw=0.7)
    ax.text(xa - 2.4, (hull_a + ref_a) / 2, r"$h^{\mathrm{ref}}$", ha="right", va="center", fontsize=8.5)
    ax.add_patch(FancyArrowPatch((xa, ref_a + 0.7), (xa, pred_a - 0.75), arrowstyle="-|>", lw=0.8, color=INK,
                                 mutation_scale=5.5, zorder=3))
    ax.text(xa + 0.9, ref_a + 1.4, r"$\Delta E$", ha="left", va="center", fontsize=8.5)
    ax.scatter([xa], [ref_a], s=14, facecolor="white", edgecolor=INK, lw=0.8, zorder=4)
    ax.scatter([xa], [pred_a], s=15, color=COLOR["oxide"], edgecolor=INK, lw=0.5, zorder=4)
    ax.plot([xa + 1.5, xa + 1.5], [hull_a, pred_a], color=COLOR["oxide"], lw=1.6, solid_capstyle="butt")
    ax.text(xa + 2.2, pred_a - 0.5, r"$\hat h<0$", ha="left", va="center", fontsize=8.5)
    ax.text(55.9, ty1, "signed", **tag)
    ax.text(55.9, ty2, "hull margin", **tag)
    chevron(ax, 71.2, 16.5)

    # 4 three budget rules cut each chemistry's confidence ranking
    for k, (rule, name) in enumerate((("count", "common count"), ("coverage", "matched coverage"),
                                      ("own_half", "own half"))):
        rule_strip(ax, 73.6, 9.0 + 8.55 * k, rule, name)
    chevron(ax, 102.6, 16.5)

    # 5 gains along the ranking
    ax.plot([106.2, 106.2, 128.6], [9.0, 25.4, 25.4], color=GREY, lw=0.6)
    u = np.linspace(0.02, 1, 60)
    y_of = lambda prec: 25.4 - (prec - 0.5) / 0.52 * 15.6  # noqa: E731
    x_of = lambda v: 107.4 + v * 20.6  # noqa: E731
    p_ha = 1.0 - 0.14 * u ** 2
    p_ox = 0.79 + 0.1 * np.sin(np.pi * u) - 0.26 * np.exp(-u / 0.07)
    for fam, prec in (("halide", p_ha), ("oxide", p_ox)):
        ax.plot(x_of(u), y_of(prec), color=COLOR[fam], lw=1.2, zorder=2)
        for v, filled in ((1.0, False), (0.5, True)):
            pv = np.interp(v, u, prec)
            ax.plot(x_of(v), y_of(pv), marker="o", ms=3.6, mfc=COLOR[fam] if filled else "white", mec=COLOR[fam],
                    mew=0.8, ls="none", zorder=3)
    ax.text(117.4, ty1, "precision,", **tag)
    ax.text(117.4, ty2, "DAF gains", **tag)
    chevron(ax, 132.0, 16.5)

    # 6 paired bootstrap over prototype clusters
    rng = np.random.default_rng(3)
    for cx_, cy_, n in ((138.0, 12.4, 3), (145.4, 11.6, 2), (140.6, 19.6, 4), (147.6, 18.4, 3)):
        ax.add_patch(Circle((cx_, cy_), 2.35, fc="white", ec=GREY, lw=0.6, ls=(0, (2, 1.4)), zorder=1))
        for _ in range(n):
            ang, rad_ = rng.uniform(0, 2 * np.pi), rng.uniform(0.3, 1.3)
            ax.add_patch(Circle((cx_ + rad_ * np.cos(ang), cy_ + rad_ * np.sin(ang)), 0.48, fc=DARK, ec="none",
                                zorder=2))
    ax.add_patch(FancyArrowPatch((151.0, 21.4), (150.6, 10.8), connectionstyle="arc3,rad=0.45", arrowstyle="-|>",
                                 lw=0.8, color=INK, mutation_scale=5.5))
    ax.text(143.2, ty1, "paired", **tag)
    ax.text(143.2, ty2, "bootstrap", **tag)
    chevron(ax, 155.6, 16.5)

    # 7 oxide-halide contrasts of two rules, with their paired difference
    ax.plot([169.0, 169.0], [9.0, 25.4], color=GREY, lw=0.6, ls=(0, (2, 2)))
    for rule, x, lo, hi, y in (("count", 174.8, 172.0, 177.4, 12.6), ("coverage", 162.8, 160.0, 165.8, 20.6)):
        ax.plot([lo, hi], [y, y], color=INK, lw=0.8)
        ax.plot(x, y, marker=RMARK[rule], ms=4.2, mfc=RFACE[rule], mec=REDGE[rule], mew=0.8, ls="none")
    ax.add_patch(FancyArrowPatch((164.0, 18.6), (173.4, 14.4), arrowstyle="<|-|>", lw=0.7, color=GREY,
                                 mutation_scale=5.0, connectionstyle="arc3,rad=-0.25"))
    ax.text(169.0, ty1, "oxide − halide", **tag)
    ax.text(169.0, ty2, "contrasts", **tag)


def figure1(D, out):
    cv = Canvas(180, 146.5)
    src = {}
    ref = D["baseline"]
    ref = ref[(ref.arm == "reference") & (ref.population == "all")]
    mace = ref[ref.model == "mace"].set_index("family").reindex(FAM)

    cv.head(0, 4, "a", "Study workflow")
    workflow(cv.ax(0, 7.0, 180, 27.5))

    y1 = 40.5
    top, rowh = 46.6, 5.2
    H = rowh * 6
    lab_r = 19.0
    for i, f in enumerate(FAM):
        yc = top + rowh * (i + 0.5)
        cv.text(lab_r, yc, FULL[f], ha="right", va="center", fontsize=8.5)
    # b structures
    cv.head(0, y1, "b", "Structures")
    ax = cv.ax(20, top, 26, H)
    n = mace.structures / 1000
    ax.barh(range(6), n, height=0.62, color=[COLOR[f] for f in FAM], lw=0)
    rows_axis(ax, 6)
    ax.set_xlim(0, 125)
    ax.set_xticks([0, 50, 100])
    ax.set_xlabel("thousands")
    src["b"] = pd.DataFrame(dict(chemistry=FAM, structures=mace.structures.to_numpy()))
    # c stable fraction
    cv.head(49, y1, "c", "Stable fraction")
    ax = cv.ax(50, top, 26, H)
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
    for letter, x0, w, title, mat, norm, fmt in (
            ("d", 83.0, 47.0, "Predicted-stable calls", calls, LogNorm(2000, 40000), lambda v: f"{v:,.0f}"),
            ("e", 134.0, 46.0, "Ranking AUROC", auroc, Normalize(0.55, 0.85), lambda v: f"{v:.2f}")):
        cv.head(x0 - 1, y1, letter, title)
        ax = cv.ax(x0, top, w, H)
        ax.imshow(mat.to_numpy(), cmap=VIOLET, norm=norm, aspect="auto")
        for i in range(6):
            for j in range(4):
                v = mat.iat[i, j]
                dark = norm(v) > 0.6
                ax.text(j, i, fmt(v), ha="center", va="center", fontsize=8, color="white" if dark else INK)
        ax.set_xticks(range(4))
        ax.set_xticklabels([MNAME[m] for m in MODELS], fontsize=8)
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
    y2 = top + H + 12.0
    cv.head(0, y2, "f", "Shortlist depth by rule, MACE")
    cv.head(71, y2, "g", "Precision of the kept calls, MACE")
    cv.head(129, y2, "h", "Same calls in DAF, MACE")
    pairs = [tuple(Line2D([], [], ls="none", marker=RMARK[r], ms=4.6, mfc=face, mec=REDGE[r], mew=0.8)
                   for face in ("white", TFACE[r])) for r in RULES]
    leg = cv.key(19.5, y2 + 1.8, pairs, [RLABEL[r] for r in RULES], handlelength=2.0,
                 handler_map={tuple: HandlerTuple(ndivide=None, pad=0.2)})
    leg = cv.key(cv.after(leg, 3.0)[0], y2 + 1.8,
                 [Line2D([], [], color=COLOR[f], lw=1.6) for f in ("oxide", "halide")], ["oxide", "halide"])
    x, y = cv.after(leg, 4.5)
    cv.text(x, y, "open, loose; filled, tight", va="center", fontsize=8.5)
    end = D["endpoints"]
    end = end[(end.arm == "reference") & (end.population == "all") & (end.model == "mace")]
    top2, blk = y2 + 8.5, 6.6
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
            ax.plot(lo, yy, marker=RMARK[r], ms=4.2, mfc=TFACE[r], mec=REDGE[r], mew=0.8, ls="none", zorder=3)
            rows.append(dict(chemistry=f, rule=r, calls=total, loose_calls=e.loc[f"{r}_L", "calls"],
                             tight_calls=e.loc[f"{r}_T", "calls"], loose_share=hi, tight_share=lo))
    rows_axis(ax, 6)
    ax.set_xlim(0, 1.03)
    ax.set_xticks([0, 0.5, 1])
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
                            mfc=TFACE[r] if filled else "white", zorder=4 if r == "own_half" else 3)
                    if letter == "g":
                        rows.append(dict(chemistry=f, rule=r, endpoint="tight" if filled else "loose", calls=y,
                                         share=frac, precision=val, daf=val / base))
        ax.set_xlim(0, 1.03)
        ax.set_ylim(*ylim)
        ax.set_yticks(yt)
        ax.set_xticks([0, 0.5, 1])
        if letter == "g":                      # one x label centred under g and h
            ax.set_xlabel("share of the chemistry's calls kept")
            ax.xaxis.label.set_x((136 + 42 - x0) / 2 / 42)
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
    cv = Canvas(180, 173.2)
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
    cv.head(0, 4, "a", "Oxide − halide, DAF")
    cv.head(61, 4, "b", "Oxide − halide, precision")
    cv.head(104.5, 4, "c", "Count − rule")
    cv.head(133, 4, "d", "DAF gain by chemistry")
    cv.key(27, 6.3, [rule_handle(r) for r in RULES], [RLABEL[r] for r in RULES])
    rows = []
    for letter, x0, w, metric, xlim, xt in (("a", 27, 31, "daf", (-1.1, 1.2), [-1, 0, 1]),
                                            ("b", 62, 33, "precision", (-0.16, 0.12), [-0.1, 0, 0.1])):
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
    ax = cv.ax(106, top, 25, H)
    frame(ax)
    zero_line(ax)
    rows = []
    for m in MODELS:
        for r in ("coverage", "own_half"):
            row = ohd[(ohd.population == "all") & (ohd.model == m) & (ohd["first"] == "count")
                      & (ohd.second == r) & (ohd.metric == "daf")].iloc[0]
            y = ypos[(m, r)]
            ax.plot([row.lower, row.upper], [y, y], color=REDGE[r], lw=0.9, solid_capstyle="butt")
            ax.plot(row.observed, y, marker=RMARK[r], ms=4.6, mfc=RFACE[r], mec=REDGE[r], mew=0.8, ls="none")
            rows.append(dict(model=m, difference=f"count - {r}", metric="daf", observed=row.observed,
                             median=row["median"], lower=row.lower, upper=row.upper))
    ax.set_xlim(-0.15, 1.75)
    ax.set_xticks([0, 0.5, 1, 1.5])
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
            ax.plot([p_drop, p_keep], [y, y], color=COLOR[f], lw=1.0, solid_capstyle="butt", zorder=2)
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
    gt, gh, sh, sg = y3 + 7.5, 19, 7.5, 2.8          # precision axes, share axes, gap between them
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
        bx = cv.ax(x0, gt + gh + sg, mw, sh)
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
    cv.text(mx0 + 2 * (mw + mgap) - mgap / 2, gt + gh + sg + sh + 7.3,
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
    hh = gh + sg + sh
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
    cv = Canvas(180, 163.2)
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
        cv.text(0, top + unit * (yy + 0.5), title, ha="left", va="center", fontsize=8.5, fontweight="bold")
    for r in order:
        cv.text(25.5, top + unit * (ypos[r] + 0.5), RECORD[r], ha="right", va="center", fontsize=8)
    cv.head(0, 4, "a", "Oxide − halide, DAF")
    cv.head(68, 4, "b", "Oxide − halide, precision")
    cv.head(111.5, 4, "c", "Count − rule")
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
    v = 0.0 if abs(v) < 1e-12 else v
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
