"""Graphical abstract: a layered Inkscape SVG drawn from code, exported to PDF and 600-dpi PNG.

Usage:
    python make_graphical_abstract.py --out figures

Reading path, left to right, almost all drawn:
  1. a heap of candidate crystals (six chemistries, six shapes) pours through a funnel into a stack of
     ML-potential chips; a convex-hull sketch shows a predicted energy dropping below the hull;
  2. a pipe carries the ranking into two scenes: a short oxide row above a long halide row, most confident
     on the left (confidence wedge); highlighter bands keep the same count or the same fraction;
  3. under the same fraction, cracked Hubbard-U oxides fill the kept oxide head (a lens magnifies one);
  4. podiums with a medal: oxides win under the same count, halides under the same fraction;
  5. a tally of the 32 further potentials under each rule (chemistry whose interval is favoured, grey when
     the interval spans zero), and a clipboard of what to report: rule, counts, base rate.
"""
from __future__ import annotations

import argparse
import math
import random
import subprocess
from pathlib import Path

W, H = 1600, 746                      # user units; 8 units per mm (200 mm x 93.25 mm)
INK, GREY, MIDGREY, LIGHT = "#1f1f1f", "#6f6f6f", "#b9b9b9", "#ececec"
COLOR = {"oxide": "#e4572e", "intermetallic": "#00b894", "chalcogenide": "#f2a600",
         "halide": "#257de0", "pnictide": "#008a17", "other": "#ee7fac"}
UOX = "#8a2a12"                        # Hubbard-U transition-metal oxides
VIOLET, VIOLET_DARK, VIOLET_FILL = "#5338c4", "#33208a", "#e9e4fb"
OX_DARK, HA_DARK = "#a83a17", "#1a5aa6"
TAG, SMALL, TITLE = 33.0, 27.0, 42.0


# ---------------------------------------------------------------- colour and SVG helpers
def mix(c: str, other: str, t: float) -> str:
    a = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(other[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def light(c, t):
    return mix(c, "#ffffff", t)


def dark(c, t):
    return mix(c, "#000000", t)


def poly(pts, fill, extra=""):
    return '<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f'" fill="{fill}" {extra}/>'


def text(x, y, s, size=TAG, colour=INK, anchor="start", weight="bold", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="Arial" font-weight="{weight}" font-size="{size:.1f}" '
            f'fill="{colour}" text-anchor="{anchor}" {extra}>{s}</text>')


def layer(name, body):
    return (f'<g inkscape:groupmode="layer" inkscape:label="{name}" '
            f'id="layer-{name.lower().replace(" ", "-")}">\n{body}\n</g>')


def arrow_path(d, colour=MIDGREY, width=7, marker="head"):
    return (f'<path d="{d}" stroke="{colour}" stroke-width="{width}" fill="none" stroke-linecap="round" '
            f'marker-end="url(#{marker})"/>')


# ---------------------------------------------------------------- crystal glyphs
def octahedron(cx, cy, r, base, crack=False, opacity=1.0):
    t, b = (cx, cy - r), (cx, cy + r)
    L, F = (cx - 0.95 * r, cy + 0.02 * r), (cx - 0.22 * r, cy + 0.30 * r)
    R, B = (cx + 0.95 * r, cy - 0.02 * r), (cx + 0.22 * r, cy - 0.30 * r)
    g = [poly([t, B, R], light(base, 0.15)), poly([t, L, B], light(base, 0.35)),
         poly([t, L, F], light(base, 0.45)), poly([t, F, R], light(base, 0.2)),
         poly([b, L, F], dark(base, 0.12)), poly([b, F, R], dark(base, 0.32)),
         f'<path d="M{t[0]:.1f},{t[1]:.1f} L{F[0]:.1f},{F[1]:.1f} L{b[0]:.1f},{b[1]:.1f} M{L[0]:.1f},{L[1]:.1f} '
         f'L{F[0]:.1f},{F[1]:.1f} L{R[0]:.1f},{R[1]:.1f}" stroke="white" stroke-width="{max(1.0, r / 18):.1f}" '
         f'stroke-opacity="0.8" fill="none" stroke-linejoin="round"/>']
    if crack:
        pts = [(-0.55, -0.20), (-0.18, 0.02), (-0.32, 0.22), (0.05, 0.38), (0.22, 0.12), (0.55, 0.26)]
        d = "M" + " L".join(f"{cx + u * r:.1f},{cy + v * r:.1f}" for u, v in pts)
        g.append(f'<path d="{d}" stroke="white" stroke-width="{max(2.2, r / 7):.1f}" fill="none" '
                 f'stroke-linecap="round" stroke-linejoin="round"/>')
    return f'<g opacity="{opacity:.2f}">' + "".join(g) + "</g>"


def cube(cx, cy, r, base, opacity=1.0):
    h, q = r, r / 2
    top = [(cx, cy - h), (cx + h, cy - q), (cx, cy), (cx - h, cy - q)]
    left = [(cx - h, cy - q), (cx, cy), (cx, cy + h), (cx - h, cy + q)]
    right = [(cx, cy), (cx + h, cy - q), (cx + h, cy + q), (cx, cy + h)]
    g = [poly(top, light(base, 0.4)), poly(left, base), poly(right, dark(base, 0.25)),
         f'<path d="M{cx - h:.1f},{cy - q:.1f} L{cx:.1f},{cy:.1f} L{cx + h:.1f},{cy - q:.1f} M{cx:.1f},{cy:.1f} '
         f'L{cx:.1f},{cy + h:.1f}" stroke="white" stroke-width="{max(1.0, r / 16):.1f}" stroke-opacity="0.8" '
         f'fill="none"/>',
         f'<circle cx="{cx:.1f}" cy="{cy - q:.1f}" r="{r * 0.16:.1f}" fill="white" fill-opacity="0.85"/>']
    return f'<g opacity="{opacity:.2f}">' + "".join(g) + "</g>"


def hexprism(cx, cy, r, base, opacity=1.0):
    yt = cy - 0.45 * r
    top = [(cx + 0.95 * r * math.cos(a), yt + 0.42 * r * math.sin(a)) for a in [i * math.pi / 3 for i in range(6)]]
    hgt = 0.85 * r
    front = sorted([p for p in top if p[1] >= yt - 1e-6], key=lambda p: p[0])
    g = []
    for (x1, y1), (x2, y2) in zip(front[:-1], front[1:]):
        g.append(poly([(x1, y1), (x2, y2), (x2, y2 + hgt), (x1, y1 + hgt)],
                      dark(base, 0.12 + 0.2 * (x1 > cx - 1))))
    g.append(poly(top, light(base, 0.35)))
    return f'<g opacity="{opacity:.2f}">' + "".join(g) + "</g>"


def tetrahedron(cx, cy, r, base, opacity=1.0):
    t, l, f, rr = (cx, cy - r), (cx - r, cy + 0.6 * r), (cx + 0.1 * r, cy + 0.85 * r), (cx + r, cy + 0.45 * r)
    return (f'<g opacity="{opacity:.2f}">' + poly([t, l, f], light(base, 0.15)) + poly([t, f, rr], dark(base, 0.22))
            + "</g>")


def trigprism(cx, cy, r, base, opacity=1.0):
    a, b, c = (cx - r, cy - 0.35 * r), (cx + 0.1 * r, cy - 0.15 * r), (cx + 0.55 * r, cy - 0.75 * r)
    hgt = 1.1 * r
    return (f'<g opacity="{opacity:.2f}">' + poly([a, b, (b[0], b[1] + hgt), (a[0], a[1] + hgt)], base)
            + poly([b, c, (c[0], c[1] + hgt), (b[0], b[1] + hgt)], dark(base, 0.25))
            + poly([a, b, c], light(base, 0.4)) + "</g>")


def gem(cx, cy, r, base, opacity=1.0):
    pts = [(cx, cy - r), (cx + 0.8 * r, cy - 0.15 * r), (cx, cy + r), (cx - 0.8 * r, cy - 0.15 * r)]
    mid = (cx, cy - 0.05 * r)
    return (f'<g opacity="{opacity:.2f}">' + poly(pts, base) + poly([pts[0], pts[1], mid], light(base, 0.4))
            + poly([pts[0], pts[3], mid], light(base, 0.15)) + poly([pts[2], pts[1], mid], dark(base, 0.25))
            + "</g>")


GLYPH = {"oxide": octahedron, "halide": cube, "intermetallic": hexprism, "chalcogenide": tetrahedron,
         "pnictide": trigprism, "other": gem}


def glyph(kind, cx, cy, r, opacity=1.0, crack=False):
    if kind == "uox":
        return octahedron(cx, cy, r, UOX, crack=crack, opacity=opacity)
    return GLYPH[kind](cx, cy, r, COLOR[kind], opacity=opacity)


def sparkle(cx, cy, r, colour="#f2a600"):
    pts = []
    for i in range(8):
        a = i * math.pi / 4 - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return poly(pts, colour)


# ---------------------------------------------------------------- scene pieces
def pool(cx, cy, rx, ry, seed=7):
    """A loose heap: a jittered hexagonal lattice clipped to an ellipse, chemistries shuffled."""
    rng = random.Random(seed)
    step = 47
    placed = []
    for j in range(-6, 7):
        for i in range(-8, 9):
            x = cx + i * step + (j % 2) * step / 2 + rng.uniform(-7, 7)
            y = cy + j * step * 0.87 + rng.uniform(-6, 6)
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
                placed.append((x, y, rng.uniform(19, 23)))
    weights = {"intermetallic": 5, "oxide": 3, "halide": 3, "chalcogenide": 2, "pnictide": 2, "other": 2}
    kinds = [k for k, n in weights.items() for _ in range(n)]
    return "\n".join(glyph(rng.choice(kinds), x, y, r) for x, y, r in sorted(placed, key=lambda p: p[1]))


def potentials(cx, cy, s):
    """A fanned stack of model chips with a message-passing graph on the front one; scales with s."""
    k = s / 120
    out = []
    for i, (dx, dy, tone) in enumerate(((0.22, -0.18, 0.75), (0.11, -0.09, 0.55), (0, 0, 0.0))):
        fill = light(VIOLET, tone) if i < 2 else VIOLET_DARK
        out.append(f'<rect x="{cx - s / 2 + dx * s:.1f}" y="{cy - s / 2 + dy * s:.1f}" width="{s}" height="{s}" '
                   f'rx="{0.18 * s:.1f}" fill="{fill}"/>')
    for j in range(5):                                  # chip pins
        px = cx - s / 2 + 0.18 * s + j * 0.64 * s / 4
        out.append(f'<rect x="{px - 4 * k:.1f}" y="{cy + s / 2:.1f}" width="{8 * k:.1f}" height="{12 * k:.1f}" '
                   f'rx="{2 * k:.1f}" fill="{VIOLET_DARK}"/>')
        out.append(f'<rect x="{cx - s / 2 - 12 * k:.1f}" y="{cy - s / 2 + 0.18 * s + j * 0.64 * s / 4 - 4 * k:.1f}" '
                   f'width="{12 * k:.1f}" height="{8 * k:.1f}" rx="{2 * k:.1f}" fill="{VIOLET_DARK}"/>')
    nodes = [(-0.28, -0.22), (0.05, -0.30), (0.30, -0.05), (-0.22, 0.18), (0.10, 0.25), (0.0, -0.02)]
    edges = [(0, 1), (1, 2), (0, 3), (3, 4), (4, 2), (5, 0), (5, 1), (5, 2), (5, 3), (5, 4)]
    for i, j in edges:
        (u1, v1), (u2, v2) = nodes[i], nodes[j]
        out.append(f'<line x1="{cx + u1 * s:.1f}" y1="{cy + v1 * s:.1f}" x2="{cx + u2 * s:.1f}" '
                   f'y2="{cy + v2 * s:.1f}" stroke="#c9bdf5" stroke-width="{max(1.2, 3 * k):.1f}"/>')
    for j, (u, v) in enumerate(nodes):
        out.append(f'<circle cx="{cx + u * s:.1f}" cy="{cy + v * s:.1f}" r="{(9 if j == 5 else 7) * k:.1f}" '
                   f'fill="{"#f2a600" if j == 5 else "white"}"/>')
    return "\n".join(out)


def hull_sketch(x0, y0, w, h):
    """Formation energy against composition: hull, and a candidate predicted to fall below it."""
    out = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="18" fill="#f7f6fd" stroke="{LIGHT}" '
           f'stroke-width="2"/>']
    ax, ay = x0 + 30, y0 + h - 24
    out.append(f'<path d="M{ax},{y0 + 22} L{ax},{ay} L{x0 + w - 18},{ay}" stroke="{GREY}" stroke-width="2.5" '
               f'fill="none" marker-end="url(#small)"/>')
    hull = [(0.0, 0.08), (0.28, 0.62), (0.55, 0.80), (0.80, 0.52), (1.0, 0.10)]
    px = lambda u: ax + 14 + u * (w - 70)
    py = lambda v: y0 + 18 + v * (h - 56)
    d = "M" + " L".join(f"{px(u):.1f},{py(v):.1f}" for u, v in hull)
    out.append(f'<path d="{d}" stroke="{INK}" stroke-width="3.5" fill="none" stroke-linejoin="round"/>')
    for u, v in hull:
        out.append(f'<circle cx="{px(u):.1f}" cy="{py(v):.1f}" r="6" fill="{INK}"/>')
    for u, v in ((0.18, 0.28), (0.43, 0.42), (0.92, 0.12)):
        out.append(f'<circle cx="{px(u):.1f}" cy="{py(v):.1f}" r="6" fill="white" stroke="{GREY}" '
                   f'stroke-width="2.5"/>')
    ux, uy0, uy1 = px(0.67), py(0.40), py(0.98)          # reference above the hull, predicted below it
    out.append(f'<circle cx="{ux:.1f}" cy="{uy0:.1f}" r="7" fill="white" stroke="{COLOR["oxide"]}" '
               f'stroke-width="3"/>')
    out.append(f'<path d="M{ux:.1f},{uy0 + 10:.1f} L{ux:.1f},{uy1 - 16:.1f}" stroke="{COLOR["oxide"]}" '
               f'stroke-width="3.5" marker-end="url(#small-ox)"/>')
    out.append(f'<circle cx="{ux:.1f}" cy="{uy1:.1f}" r="8" fill="{COLOR["oxide"]}"/>')
    out.append(text(ax - 9, y0 + h / 2 - 8, "energy", SMALL * 0.75, GREY, "middle", "normal",
                    f'transform="rotate(-90 {ax - 9} {y0 + h / 2 - 8})"'))
    out.append(text(ux - 14, uy1 + 7, "stable call", SMALL * 0.78, OX_DARK, "end"))
    out.append(text(x0 + w - 20, ay + 20, "composition", SMALL * 0.72, GREY, anchor="end", weight="normal"))
    return "\n".join(out)


def ribbon_points(x0, y, n, pitch, amp=9, phase=0.0):
    return [(x0 + i * pitch, y + amp * math.sin(phase + i * 0.55)) for i in range(n)]


def smooth(pts):
    """Catmull-Rom through the points, as a cubic Bezier path."""
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def ranking(pts, kinds, r0=27, r1=17):
    n = len(pts)
    out = [f'<path d="{smooth(pts)}" stroke="{LIGHT}" stroke-width="5" fill="none" stroke-linecap="round"/>']
    for i, ((x, y), k) in enumerate(zip(pts, kinds)):
        t = i / max(n - 1, 1)
        out.append(glyph(k, x, y, r0 + (r1 - r0) * t, opacity=1.0 - 0.45 * t, crack=(k == "uox")))
    return "\n".join(out)


def keep_band(pts, trim=10):
    """Highlighter band around the kept head of a ranking; ends pulled in so the cap clears the next crystal."""
    pts = list(pts)
    pts[0] = (pts[0][0] + trim, pts[0][1])
    pts[-1] = (pts[-1][0] - trim, pts[-1][1])
    d = smooth(pts)
    return (f'<path d="{d}" stroke="{VIOLET}" stroke-width="78" fill="none" stroke-linecap="round" '
            f'stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{VIOLET_FILL}" stroke-width="71" fill="none" stroke-linecap="round" '
            f'stroke-linejoin="round"/>')


def medal(cx, cy):
    return (poly([(cx - 13, cy - 34), (cx - 2, cy - 34), (cx + 4, cy - 8), (cx - 7, cy - 8)], VIOLET)
            + poly([(cx + 2, cy - 34), (cx + 13, cy - 34), (cx + 7, cy - 8), (cx - 4, cy - 8)], VIOLET_DARK)
            + f'<circle cx="{cx}" cy="{cy + 6}" r="17" fill="#f2a600"/>'
            + f'<circle cx="{cx}" cy="{cy + 6}" r="11" fill="none" stroke="#fff2c7" stroke-width="3"/>')


def podium(cx, base, winner, loser):
    """Two steps; the winner stands on the taller one, with a medal and sparkles."""
    w, hi, lo = 108, 128, 64
    wx, lx = cx - w / 2 - 4, cx + w / 2 + 4
    return "\n".join([
        f'<rect x="{cx - w - 4}" y="{base - hi}" width="{w}" height="{hi}" rx="8" fill="#d9d9d9"/>',
        f'<rect x="{cx + 4}" y="{base - lo}" width="{w}" height="{lo}" rx="8" fill="#ebebeb"/>',
        medal(wx, base - hi + 52),
        glyph(winner, wx, base - hi - 44, 42),
        glyph(loser, lx, base - lo - 30, 28),
        sparkle(wx - 60, base - hi - 82, 15), sparkle(wx + 56, base - hi - 98, 11),
        sparkle(wx + 52, base - hi - 22, 8)])


def same_count_icon(x, y):
    return "\n".join(glyph(k, x + j * 28, y - i * 16, 10) for j, k in enumerate(("oxide", "halide"))
                     for i in range(3))


def same_fraction_icon(x, y):
    out = []
    for j, c in enumerate((COLOR["oxide"], COLOR["halide"])):
        cx, r = x + j * 38, 15
        a = -math.pi / 2 + 2 * math.pi * 0.5
        out += [f'<circle cx="{cx}" cy="{y}" r="{r}" fill="{light(c, 0.7)}"/>',
                f'<path d="M{cx},{y} L{cx},{y - r} A{r},{r} 0 0 1 {cx + r * math.cos(a):.1f},'
                f'{y + r * math.sin(a):.1f} Z" fill="{c}"/>']
    return "\n".join(out)


def lens(cx, cy, r, handle=25):
    """Magnified Hubbard-U transition-metal oxide octahedron: metal with d lobes, six oxygens, a crack."""
    out = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff8f4"/>']
    o = [(0, -0.62), (0, 0.62), (-0.62, 0.0), (0.62, 0.0), (-0.30, 0.30), (0.30, -0.30)]
    for u, v in o:
        out.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + u * r:.1f}" y2="{cy + v * r:.1f}" stroke="#c9a79a" '
                   f'stroke-width="5"/>')
    for ang in (45, 135):
        out.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{0.46 * r:.1f}" ry="{0.13 * r:.1f}" fill="{VIOLET}" '
                   f'fill-opacity="0.35" transform="rotate({ang} {cx} {cy})"/>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{0.17 * r:.1f}" fill="url(#metal)"/>')
    for u, v in sorted(o, key=lambda p: p[1] - p[0]):
        out.append(f'<circle cx="{cx + u * r:.1f}" cy="{cy + v * r:.1f}" r="{0.13 * r:.1f}" fill="url(#oxy)"/>')
    out.append(text(cx, cy + 0.07 * r, "U", 0.2 * r, "white", "middle"))
    pts = [(-0.95, -0.45), (-0.5, -0.22), (-0.62, 0.05), (-0.15, 0.28), (0.05, 0.62), (0.35, 0.48), (0.9, 0.55)]
    d = "M" + " L".join(f"{cx + u * r:.1f},{cy + v * r:.1f}" for u, v in pts)
    out += [f'<path d="{d}" stroke="{UOX}" stroke-width="7" fill="none" stroke-linejoin="round" '
            f'stroke-linecap="round"/>',
            f'<path d="{d}" stroke="white" stroke-width="2.5" fill="none" stroke-linejoin="round"/>',
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#4a4a4a" stroke-width="9"/>']
    c, s_ = math.cos(math.radians(handle)), math.sin(math.radians(handle))
    out.append(f'<line x1="{cx + (r + 6) * c:.1f}" y1="{cy + (r + 6) * s_:.1f}" x2="{cx + (r + 40) * c:.1f}" '
               f'y2="{cy + (r + 40) * s_:.1f}" stroke="#4a4a4a" stroke-width="16" stroke-linecap="round"/>')
    return "\n".join(out)


def wedge(x0, x1, y, h=18):
    """Confidence wedge: thick at the confident end, tapering away."""
    return (f'<polygon points="{x0},{y - h / 2} {x1},{y - 1.5} {x1},{y + 1.5} {x0},{y + h / 2}" '
            f'fill="url(#conf)"/>')


def stream(d, width=20):
    """Soft flow band; drawn under the panels so it disappears into them."""
    return (f'<path d="{d}" stroke="#ddd6f7" stroke-width="{width}" fill="none" stroke-linecap="round"/>')


def chevron(cx, cy, s=16, colour="#c3b8f0"):
    return poly([(cx - s, cy - s * 0.55), (cx + s, cy - s * 0.55), (cx, cy + s * 0.6)], colour)


def ruler_icon(x, y, length=74):
    out = [f'<rect x="{x}" y="{y - 16}" width="{length}" height="28" rx="4" fill="#f2a600" '
           f'transform="rotate(-18 {x} {y})"/>']
    for i in range(int((length - 8) // 10)):
        h = 12 if i % 2 == 0 else 7
        out.append(f'<line x1="{x + 8 + i * 10}" y1="{y - 16}" x2="{x + 8 + i * 10}" y2="{y - 16 + h}" '
                   f'stroke="white" stroke-width="2.5" transform="rotate(-18 {x} {y})"/>')
    return "\n".join(out)


def counts_icon(x, y, dx=30, r=11):
    return "\n".join(glyph(k, x + i * dx, y - j * 18, r)
                     for i, k in enumerate(("oxide", "halide", "intermetallic")) for j in range(1 + i))


def base_rate_icon(x, y):
    r = 22
    a = -math.pi / 2 + 2 * math.pi * 0.2
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="#d9d9d9"/>'
            f'<path d="M{x},{y} L{x},{y - r} A{r},{r} 0 0 1 {x + r * math.cos(a):.1f},{y + r * math.sin(a):.1f} Z" '
            f'fill="{COLOR["intermetallic"]}"/>')


def clipboard(x, y, w, h):
    """A report sheet on a clipboard holding the three things to report."""
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" fill="#7b6fb8"/>',
           f'<rect x="{x + 16}" y="{y + 26}" width="{w - 32}" height="{h - 42}" rx="8" fill="white"/>',
           f'<rect x="{x + w / 2 - 60}" y="{y - 12}" width="120" height="40" rx="12" fill="#4a4a4a"/>',
           f'<rect x="{x + w / 2 - 34}" y="{y - 22}" width="68" height="22" rx="10" fill="none" stroke="#4a4a4a" '
           f'stroke-width="7"/>']
    cy = y + 26 + (h - 42) / 2                          # icon then word, items packed and centred
    size = SMALL * 0.88
    items = [(64, lambda a: ruler_icon(a, cy + 14, 62), "rule"),
             (70, lambda a: counts_icon(a + 10, cy + 14, 25, 10), "counts"),
             (44, lambda a: base_rate_icon(a + 22, cy), "base rate")]
    widths = [iw + 10 + 0.58 * size * len(word) for iw, _, word in items]
    gap = (w - 32 - sum(widths)) / 4
    a = x + 16 + gap
    for (iw, draw, word), wd in zip(items, widths):
        out += [draw(a), text(a + iw + 10, cy + 9, word, size, INK)]
        a += wd + gap
    return "\n".join(out)


def tally(x, y, kinds, pitch=25):
    """One small glyph per further potential: the chemistry its interval favours, grey when undecided."""
    out = []
    for i, k in enumerate(kinds):
        cx = x + i * pitch
        if k == "none":
            out.append(f'<circle cx="{cx}" cy="{y}" r="7" fill="#cfcfcf"/>')
        else:
            out.append(glyph(k, cx, y, 10.5))
    return "\n".join(out)


# ---------------------------------------------------------------- composition
DEFS = f"""<defs>
<marker id="small" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto">
<path d="M0,0 L10,5 L0,10 Z" fill="{GREY}"/></marker>
<marker id="small-ox" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4" markerHeight="4" orient="auto">
<path d="M0,0 L10,5 L0,10 Z" fill="{COLOR['oxide']}"/></marker>
<radialGradient id="metal" cx="35%" cy="35%" r="70%"><stop offset="0" stop-color="#c46a52"/>
<stop offset="1" stop-color="#521506"/></radialGradient>
<radialGradient id="oxy" cx="35%" cy="35%" r="70%"><stop offset="0" stop-color="#ffd2c2"/>
<stop offset="1" stop-color="#e4572e"/></radialGradient>
<linearGradient id="conf" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{VIOLET}"/>
<stop offset="1" stop-color="{VIOLET}" stop-opacity="0.15"/></linearGradient>
</defs>"""

PANEL_X, PANEL_W = 440, 1140
A_TOP, B_TOP, PANEL_H = 14, 298, 270
X0, PITCH = 612, 60
OX_KINDS = ["uox", "uox", "oxide", "oxide", "oxide", "oxide"]
HA_KINDS = ["halide"] * 12
STRIP_TOP, STRIP_H = 592, 140


def build() -> str:
    # pipe first, so the panels cover its ends: hull sketch -> spine -> both scenes
    flow = [stream("M382,498 L412,498"),
            stream(f"M412,498 L412,{A_TOP + 170} Q412,{A_TOP + 145} 440,{A_TOP + 145} L470,{A_TOP + 145}"),
            stream(f"M412,{B_TOP + 145} L470,{B_TOP + 145}")]
    bg = [f'<rect width="{W}" height="{H}" fill="white"/>'] + flow + [
        f'<rect x="{PANEL_X}" y="{top}" width="{PANEL_W}" height="{PANEL_H}" rx="28" fill="#faf9fe" '
        f'stroke="#ece8fb" stroke-width="3"/>' for top in (A_TOP, B_TOP)] + [
        f'<rect x="20" y="{STRIP_TOP}" width="1560" height="{STRIP_H}" rx="28" fill="#f6f5fc"/>']

    left = [text(215, 40, "256,963 crystals", SMALL, INK, "middle"),
            poly([(62, 168), (368, 168), (258, 238), (172, 238)], "#ecebf3"),
            pool(215, 112, 180, 60),
            potentials(215, 298, 108),
            text(215, 395, "36 potentials", SMALL, VIOLET_DARK, "middle"),
            chevron(215, 414, 13),
            hull_sketch(48, 428, 334, 150),
            text(215, 562 + 12, "", SMALL)]
    left[-1] = ""

    rules, scenes = [], []
    for top, keep_ox, keep_ha, phase in ((A_TOP, 6, 6, 0.0), (B_TOP, 3, 6, 0.9)):
        oy, hy = top + 112, top + 214
        ox = ribbon_points(X0, oy, len(OX_KINDS), PITCH, 8, phase)
        ha = ribbon_points(X0, hy, len(HA_KINDS), PITCH, 8, phase + 1.4)
        rules += [keep_band(ox[:keep_ox]), keep_band(ha[:keep_ha])]
        scenes += [ranking(ox, OX_KINDS, 31, 20), ranking(ha, HA_KINDS, 31, 20),
                   text(X0 - 50, oy + 11, "Oxide", TAG * 0.9, OX_DARK, "end"),
                   text(X0 - 50, hy + 11, "Halide", TAG * 0.9, HA_DARK, "end")]
    rules += [same_count_icon(478, A_TOP + 50), text(546, A_TOP + 46, "Same count", TAG, VIOLET_DARK),
              same_fraction_icon(483, B_TOP + 34), text(546, B_TOP + 46, "Same fraction", TAG, VIOLET_DARK)]
    # confidence wedge fills the space after the short oxide row
    scenes += [wedge(968, 1300, A_TOP + 112, 22), text(1300, A_TOP + 84, "confidence", SMALL, VIOLET, "end")]

    cracked = (X0 + PITCH / 2, B_TOP + 112 - 34)
    lcx, lcy, lr = 1040, B_TOP + 112, 62
    lens_layer = [f'<path d="M{cracked[0]:.0f},{cracked[1]:.0f} C{cracked[0] + 90:.0f},{B_TOP + 58} '
                  f'{lcx - lr - 120:.0f},{B_TOP + 58} {lcx - lr - 6:.0f},{lcy - 22:.0f}" stroke="{UOX}" '
                  f'stroke-width="3" fill="none" stroke-dasharray="8 6" stroke-linecap="round"/>',
                  lens(lcx, lcy, lr, handle=30),
                  text(lcx + lr + 18, lcy - 8, "confident", SMALL, UOX),
                  text(lcx + lr + 18, lcy + 22, "errors", SMALL, UOX)]

    outcome = [podium(1462, A_TOP + 252, "oxide", "halide"), podium(1462, B_TOP + 252, "halide", "oxide")]

    count_row = ["oxide"] * 32
    frac_row = ["halide"] * 19 + ["none"] * 9 + ["oxide"] * 4
    t = STRIP_TOP
    further = [potentials(70, t + 48, 46), text(118, t + 50, "32 more", SMALL, VIOLET_DARK),
               text(118, t + 82, "potentials", SMALL, VIOLET_DARK),
               same_count_icon(262, t + 60), tally(330, t + 46, count_row, pitch=21),
               same_fraction_icon(260, t + 100), tally(330, t + 100, frac_row, pitch=21)]
    report = [clipboard(1010, t + 22, 558, STRIP_H - 34)]

    body = [DEFS, layer("Background", "\n".join(bg)), layer("Screening", "\n".join(x for x in left if x)),
            layer("Budget rules", "\n".join(rules)), layer("Rankings", "\n".join(scenes)),
            layer("Confident errors", "\n".join(lens_layer)), layer("Outcomes", "\n".join(outcome)),
            layer("Further potentials", "\n".join(further)), layer("Reporting", "\n".join(report))]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
            f'width="{W / 8:.1f}mm" height="{H / 8:.1f}mm" viewBox="0 0 {W} {H}">\n' + "\n".join(body) + "\n</svg>\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    svg = a.out / "graphical_abstract.svg"
    svg.write_text(build())
    subprocess.run(["inkscape", str(svg), "--export-type=pdf", f"--export-filename={a.out / 'graphical_abstract.pdf'}",
                    "--export-text-to-path"], check=True, capture_output=True)
    subprocess.run(["inkscape", str(svg), "--export-type=png", "--export-dpi=600", "--export-background=white",
                    f"--export-filename={a.out / 'graphical_abstract.png'}"], check=True, capture_output=True)
    from PIL import Image                               # flatten to an RGB PNG at 600 dpi
    png = a.out / "graphical_abstract.png"
    Image.open(png).convert("RGB").save(png, dpi=(600, 600))
    print("wrote", svg, "and its PDF and PNG")


if __name__ == "__main__":
    main()
