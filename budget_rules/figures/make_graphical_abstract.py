"""Graphical abstract: a layered Inkscape SVG drawn from code, exported to PDF and 600-dpi PNG.

Usage:
    python make_graphical_abstract.py --out figures

The picture carries no data.  Two confidence rankings (oxide crystals, halide crystals; most confident
on the left) are cut by two budget rules.  A common count keeps the same number of crystals in both
rankings and therefore spans the whole oxide ranking; a common fraction keeps the most confident part
of each, where cracked transition-metal-oxide crystals (confident errors) sit.  Podiums show which
chemistry gains more under each rule.  Tags are Arial Bold 12.5 pt.
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

W, H = 1600, 900                      # user units; 8 units per mm (200 mm x 112.5 mm)
MM = 8.0
TAG = 12.5 / 72 * 25.4 * MM            # 12.5 pt in user units
INK, GREY, LIGHT = "#1f1f1f", "#8c8c8c", "#e6e6e6"
OX = ("#f39a7c", "#e4572e", "#b23f1c")        # top, left, right faces
HA = ("#7fb3f1", "#257de0", "#185aa6")
TMO = ("#a9472c", "#7a2410", "#521506")
BAND_FILL, BAND_EDGE = "#ece8fb", "#5338c4"
TAGLINE = "#33208a"
S, STEP = 54.0, 60.0                   # cube size and pitch


def cube(cx, cy, faces, s=S, crack=False):
    top, left, right = faces
    h = s / 2
    q = s / 4
    out = [
        f'<polygon points="{cx},{cy - h} {cx + h},{cy - q} {cx},{cy} {cx - h},{cy - q}" fill="{top}"/>',
        f'<polygon points="{cx - h},{cy - q} {cx},{cy} {cx},{cy + h} {cx - h},{cy + q}" fill="{left}"/>',
        f'<polygon points="{cx},{cy} {cx + h},{cy - q} {cx + h},{cy + q} {cx},{cy + h}" fill="{right}"/>',
        f'<path d="M{cx - h},{cy - q} L{cx},{cy} L{cx + h},{cy - q} M{cx},{cy} L{cx},{cy + h}" '
        f'stroke="white" stroke-width="1.6" fill="none" stroke-linejoin="round"/>',
    ]
    if crack:
        pts = [(cx - 0.30 * s, cy - 0.05 * s), (cx - 0.12 * s, cy + 0.07 * s), (cx - 0.22 * s, cy + 0.18 * s),
               (cx - 0.02 * s, cy + 0.30 * s), (cx + 0.14 * s, cy + 0.12 * s), (cx + 0.30 * s, cy + 0.20 * s)]
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        out.append(f'<path d="{d}" stroke="white" stroke-width="3.2" fill="none" stroke-linecap="round" '
                   f'stroke-linejoin="round"/>')
    return "\n".join(out)


def ranking(x0, y, n, faces, cracked=0):
    return "\n".join(cube(x0 + i * STEP, y, TMO if i < cracked else faces, crack=i < cracked) for i in range(n))


def band(x, y, w, h):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{BAND_FILL}" stroke="{BAND_EDGE}" '
            f'stroke-width="3"/>')


def text(x, y, s, anchor="start", colour=INK, size=TAG):
    return (f'<text x="{x}" y="{y}" font-family="Arial" font-weight="bold" font-size="{size:.2f}" '
            f'fill="{colour}" text-anchor="{anchor}">{s}</text>')


def arrow(x1, y1, x2, y2, width=9, colour=GREY, head=26):
    """Straight block arrow from (x1, y1) to (x2, y2)."""
    import math
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    bx, by = x2 - ux * head, y2 - uy * head
    w2, hw = width / 2, head * 0.62
    pts = [(x1 + px * w2, y1 + py * w2), (bx + px * w2, by + py * w2), (bx + px * hw, by + py * hw), (x2, y2),
           (bx - px * hw, by - py * hw), (bx - px * w2, by - py * w2), (x1 - px * w2, y1 - py * w2)]
    return '<polygon points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f'" fill="{colour}"/>'


def podium(x, base, winner, loser):
    """Two-step podium; the winner's crystal stands on the taller step."""
    w = 120
    out = [f'<rect x="{x}" y="{base - 120}" width="{w}" height="120" rx="6" fill="#d4d4d4"/>',
           f'<rect x="{x + w + 8}" y="{base - 62}" width="{w}" height="62" rx="6" fill="{LIGHT}"/>',
           cube(x + w / 2, base - 120 - S / 2 - 4, winner, s=S * 1.25),
           cube(x + w * 1.5 + 8, base - 62 - S / 2 - 4, loser, s=S * 1.25)]
    return "\n".join(out)


def layer(name, body):
    return f'<g inkscape:groupmode="layer" inkscape:label="{name}" id="layer-{name.lower().replace(" ", "-")}">\n{body}\n</g>'


def build() -> str:
    x0 = 330.0                         # centre of the most confident crystal
    r1_ox, r1_ha = 200.0, 292.0        # row 1 (common count)
    r2_ox, r2_ha = 590.0, 682.0        # row 2 (common fraction)
    n_ox, n_ha, cracked = 7, 13, 2
    left = x0 - STEP / 2 - 8

    rankings = "\n".join([
        ranking(x0, r1_ox, n_ox, OX, cracked), ranking(x0, r1_ha, n_ha, HA),
        ranking(x0, r2_ox, n_ox, OX, cracked), ranking(x0, r2_ha, n_ha, HA),
    ])
    bands = "\n".join([
        band(left, r1_ox - 46, n_ox * STEP + 16, (r1_ha - r1_ox) + 92),           # same count: one shared band
        band(left, r2_ox - 44, 3 * STEP + 16, 88),                                # same fraction: top 3 of 7
        band(left, r2_ha - 44, 6 * STEP + 16, 88),                                # top 6 of 13
    ])
    mid1, mid2 = (r1_ox + r1_ha) / 2, (r2_ox + r2_ha) / 2
    arrows = "\n".join([
        arrow(x0 + 6 * STEP + 20, 46, x0 - 26, 46, width=7, head=22),
        arrow(1140, mid1, 1222, mid1),
        arrow(1140, mid2, 1222, mid2),
        # leader from the callout to the cracked crystals of row 2
        f'<path d="M 772,{r2_ox - 70} C 690,{r2_ox - 104} 470,{r2_ox - 98} {x0 + STEP / 2 + 6},{r2_ox - 38}" '
        f'stroke="{INK}" stroke-width="2.2" fill="none"/>',
    ])
    podiums = "\n".join([podium(1250, mid1 + 70, OX, HA), podium(1250, mid2 + 70, HA, OX)])
    baseline = TAG * 0.36
    tags = "\n".join([
        text(x0 + 6 * STEP + 34, 46 + baseline, "More confident"),
        text(40, r1_ox - 64, "Same count", colour=TAGLINE, size=TAG * 1.08),
        text(40, r2_ox - 64, "Same fraction", colour=TAGLINE, size=TAG * 1.08),
        text(left - 16, r1_ox + baseline, "Oxide", "end", OX[2]),
        text(left - 16, r1_ha + baseline, "Halide", "end", HA[2]),
        text(left - 16, r2_ox + baseline, "Oxide", "end", OX[2]),
        text(left - 16, r2_ha + baseline, "Halide", "end", HA[2]),
        text(782, r2_ox - 74, "Confident errors on"),
        text(782, r2_ox - 74 + TAG * 1.2, "transition-metal oxides"),
        text(1374, mid1 + 70 + TAG * 1.3, "Oxides gain more", "middle"),
        text(1374, mid2 + 70 + TAG * 1.3, "Halides gain more", "middle"),
        text(W / 2, H - 26, "The budget rule decides which chemistry gains most", "middle", TAGLINE, TAG * 1.12),
    ])
    divider = f'<line x1="40" y1="440" x2="{W - 40}" y2="440" stroke="{LIGHT}" stroke-width="2.5"/>'
    body = "\n".join([
        f'<rect width="{W}" height="{H}" fill="white"/>',
        layer("Background", divider),
        layer("Bands", bands),
        layer("Rankings", rankings),
        layer("Arrows", arrows),
        layer("Podiums", podiums),
        layer("Tags", tags),
    ])
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
            f'width="{W / MM}mm" height="{H / MM}mm" viewBox="0 0 {W} {H}">\n{body}\n</svg>\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    svg = a.out / "graphical_abstract.svg"
    svg.write_text(build())
    subprocess.run(["inkscape", str(svg), "--export-type=pdf", f"--export-filename={a.out / 'graphical_abstract.pdf'}",
                    "--export-text-to-path"], check=True, capture_output=True)
    subprocess.run(["inkscape", str(svg), "--export-type=png", "--export-dpi=600", "--export-background=white",
                    f"--export-filename={a.out / 'graphical_abstract.png'}"], check=True, capture_output=True)


if __name__ == "__main__":
    main()
