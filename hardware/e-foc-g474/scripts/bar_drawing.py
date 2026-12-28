#!/usr/bin/env python3
"""bar_drawing.py: the drilling drawing of the heatsink bar HS401 (D-068), docs/heatsink-bar.svg, A4 at true size.

    bar_drawing.py            write it
    bar_drawing.py --check    exit 1 if it differs from the board

The holes come from the footprint on the board, the size from HS401's value.
"""
import re
import sys
from pathlib import Path

import title_block as TB

PR = TB.KS.PR
OUT = TB.BOARD.parent / "docs" / "heatsink-bar.svg"
INK, THIN, FILL = "#111", "#666", "#e4e6e8"
GAP, BOARD_T, FET_T = 3.0, 1.6, 1.0              # mm: spacer (HW-DRV-006, D-059), board, FET


def bar():
    """((length, width, height), [(x, y) of each hole from the bar's centre], the pad's (x0, y0, x1, y1)), as seen from above."""
    for fp in PR.children(PR.parse_sexpr(TB.BOARD.read_text(encoding="utf-8")), "footprint"):
        fields = {p[1]: p[2] for p in PR.children(fp, "property")}
        if fields.get("Reference") == "HS401":
            size = tuple(float(v) for v in re.findall(r"[\d.]+", fields["Value"])[:3])
            holes = [tuple(float(v) for v in PR.child(p, "at")[1:3]) for p in PR.children(fp, "pad") if p[2] == "thru_hole"]
            pad = next(r for r in PR.children(fp, "fp_rect") if PR.child(r, "layer")[1] == "Dwgs.User")
            return size, holes, tuple(float(v) for k in ("start", "end") for v in PR.child(pad, k)[1:3])
    raise SystemExit("HS401 is not on the board")


class Page:
    def __init__(self):
        self.parts = []

    def add(self, text):
        self.parts.append(text)

    def line(self, x1, y1, x2, y2, w=0.18, ink=THIN, dash=""):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{ink}" stroke-width="{w}"{extra}/>')

    def rect(self, x, y, w, h, fill="none", ink=INK, sw=0.35, dash=""):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="{ink}" stroke-width="{sw}"{extra}/>')

    def circle(self, x, y, r, fill="none", sw=0.3):
        self.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}" stroke="{INK}" stroke-width="{sw}"/>')

    def text(self, x, y, s, size=3.2, anchor="start", turn=0, bold=False):
        spin = f' transform="rotate({turn} {x:.2f} {y:.2f})"' if turn else ""
        weight = ' font-weight="bold"' if bold else ""
        s = s.replace("&", "&amp;").replace("<", "&lt;")
        self.add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" fill="{INK}"{weight}{spin}>{s}</text>')

    def across(self, x1, x2, y, edge, label):
        """A horizontal dimension at y; edge is where the measured edge is."""
        for x in (x1, x2):
            self.line(x, edge, x, y + (1.2 if y > edge else -1.2))
            self.line(x - 0.7, y + 0.7, x + 0.7, y - 0.7, 0.3, INK)
        self.line(x1, y, x2, y)
        self.text((x1 + x2) / 2 if x2 - x1 > 9 else max(x1, x2) + 1.8, y - 1 if x2 - x1 > 9 else y + 1.1, label, anchor="middle" if x2 - x1 > 9 else "start")

    def down(self, y1, y2, x, edge, label):
        for y in (y1, y2):
            self.line(edge, y, x + (1.2 if x > edge else -1.2), y)
            self.line(x - 0.7, y + 0.7, x + 0.7, y - 0.7, 0.3, INK)
        self.line(x, y1, x, y2)
        self.text(x - 1, (y1 + y2) / 2, label, anchor="middle", turn=-90)


def hole(page, x, y, k):
    page.circle(x, y, 1.0 * k, "white")
    page.line(x - 2.2 * k, y, x + 2.2 * k, y, 0.12)
    page.line(x, y - 2.2 * k, x, y + 2.2 * k, 0.12)


def draw():
    (length, width, height), holes, pad = bar()
    # The underside is drilled, so the view is from below: left and right change places. u, v: from the terminals' side and the upper end.
    points = sorted(((x + width / 2, y + length / 2) for x, y in holes), key=lambda p: p[1])
    page = Page()
    page.text(15, 16, "e-foc-g474: heatsink bar HS401", 5.5, bold=True)
    page.text(15, 22, f"Aluminium bar {length:g} x {width:g} x {height:g} mm, black (anodised or thin matt paint), except the underside. Dimensions in mm, ±0.3; hole positions ±0.1.")

    k, x0, y0 = 2.0, 42.0, 48.0                                          # the main view, 2:1
    right = x0 + width * k                                               # the terminals' side, seen from below
    page.text(x0 + width * k / 2, 34, "UNDERSIDE: drill this face (2:1)", 4, "middle", bold=True)
    page.rect(x0, y0, width * k, length * k, FILL)
    left_pad, right_pad = right - (pad[2] + width / 2) * k, right - (pad[0] + width / 2) * k
    page.rect(left_pad, y0 + (pad[1] + length / 2) * k, right_pad - left_pad, (pad[3] - pad[1]) * k, "#f4d9c6", THIN, 0.2, "1.5 1")
    page.text((left_pad + right_pad) / 2, y0 + length * k * 0.44, "thermal pad", 3.2, "middle", -90)
    for n, (u, v) in enumerate(points):
        x, y = right - u * k, y0 + v * k
        hole(page, x, y, k)
        page.down(y0, y, x0 - 7 - 9 * n, x0, f"{v:.1f}")
        page.across(min(x, right), right, (y0 - 5) if n == 0 else (y0 + length * k + 6), y0 if n == 0 else y0 + length * k, f"{u:.2f}".rstrip("0").rstrip("."))
    page.down(y0, y0 + length * k, x0 - 25, x0, f"{length:g}")
    page.across(x0, right, y0 + length * k + 15, y0 + length * k, f"{width:g}")
    page.text(right + 4, y0 + length * k / 2, "this side faces the TERMINALS", 3.6, "middle", 90, True)
    page.text(x0 + width * k / 2 - 8, y0 - 2.5, "LED end of the board", 3, "middle")
    page.text(x0 + width * k / 2, y0 + length * k + 22, "2 holes M2: drill 1.6, 10 deep; thread at least 8 deep. Do not drill through.", 3.2, "middle")

    tx, ty = 128.0, 48.0                                                 # the template, 1:1
    page.text(tx + width / 2, 34, "TEMPLATE, UNDERSIDE (1:1)", 4, "middle", bold=True)
    page.text(tx + width / 2, 39, "cut out, stick on, centre-punch", 3, "middle")
    page.rect(tx, ty, width, length, "none", INK, 0.2)
    for u, v in points:
        hole(page, tx + width - u, ty + v, 1.0)
    page.text(tx + width + 3.5, ty + length / 2, "TERMINALS", 3, "middle", 90, True)
    page.line(tx - 12.5, ty + length + 12, tx + 37.5, ty + length + 12, 0.3, INK)
    for x in (tx - 12.5, tx + 37.5):
        page.line(x, ty + length + 10.5, x, ty + length + 13.5, 0.3, INK)
    page.text(tx + 12.5, ty + length + 17, "This line must measure 50 mm. If not, print at 100 %.", 3, "middle")

    sx, sy, z = 193.0, 48.0, 2.0                                         # the stack, 2:1, not all to scale across
    page.text(sx + 38, 34, "HOW IT STANDS ON THE BOARD (heights 2:1)", 4, "middle", bold=True)
    under = sy + height * z
    board = under + GAP * z
    page.rect(sx, sy, 50, height * z, FILL)
    page.rect(sx + 14, under, 26, GAP * z, "#f4d9c6", THIN, 0.2)
    page.rect(sx + 23, board - FET_T * z, 8, FET_T * z, "#333")
    page.rect(sx - 6, board, 62, BOARD_T * z, "#cfe3d3")
    for at in (sx + 5, sx + 45):
        page.rect(at - 3.4, under, 6.8, GAP * z, "white")
        page.rect(at - 1.9, under - 5.4 * z, 3.8, (5.4 + GAP + BOARD_T) * z, "#bbb", INK, 0.2)
        page.rect(at - 3.6, board + BOARD_T * z, 7.2, 2.6, "#bbb", INK, 0.2)
    page.down(sy, under, sx - 9, sx, f"{height:g}")
    page.down(under, board, sx - 9, sx, f"{GAP:g}")
    for label, y, to, at in (("bar, on GND", sy + 8, sy + 8, sx + 50), ("soft pad, 3 mm", under + 1.5, under - 5, sx + 40), ("FET, 1 mm", board - 1, board - 3.6, sx + 31), ("board", board + 1.7, board + 1.7, sx + 56),
                             ("screw M2 x 10", board + 4.5, board + 7.2, sx + 48.6)):
        page.line(at, y, sx + 59, to)
        page.text(sx + 60, to + 1.1, label, 3)

    notes = ["Parts", f"1  Thermal pad, soft, {GAP:g} mm, 3 W/mK or more: {pad[2] - pad[0]:g} x {pad[3] - pad[1]:g} mm or a little more. It must cover all six FETs.",
             f"2  Spacers for M2, {GAP:g} mm long, ROUND, 3.8 mm across at most. No washer on the top side: PH_A is 0.5 mm away.",
             "2  Screws M2 x 10, from below the board. A washer up to 5 mm is allowed on the bottom side.",
             "", "Steps", "1  Solder every part first. Set the bar on its spacers and mark the holes from below, through the board.",
             "2  Compare the marks with this drawing. Drill, thread and deburr. Paint, but keep the underside and threads bare.",
             "3  Lay the pad on the FETs, then set the spacers and the bar.",
             "4  Tighten both screws in turns, by hand, until the bar sits on the spacers.",
             "5  Measure before power: bar to GND below 1 Ohm; bar to each motor terminal and to +VM not shorted.",
             f"", f"The bar gets hot: up to about 75 °C at full load in a room at 40 °C. Never run 5 A without it."]
    for n, note in enumerate(notes):
        page.text(128, 126 + 5.5 * n, note, 3.2, bold=note in ("Parts", "Steps"))
    page.text(15, 202, "Made by scripts/bar_drawing.py from the board file. D-068.", 2.8)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210" font-family="Arial, Helvetica, sans-serif">\n'
            '<rect width="297" height="210" fill="white"/>\n' + "\n".join(page.parts) + "\n</svg>\n")


if __name__ == "__main__":
    if "--check" in sys.argv:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == draw()
        print("PASS bar drawing" if same else "docs/heatsink-bar.svg differs from the board (run: bar_drawing.py)")
        sys.exit(0 if same else 1)
    OUT.write_text(draw(), encoding="utf-8")
    print(OUT)
