#!/usr/bin/env python3
"""S5: inductance of each half-bridge loop on the board, from the pads as placed.

Loop: bus end of the leg's 100 nF, high side, phase node, low side, shunt, SHUNT_COM end of the 100 nF. Each stretch is a flat strip of
even current over the ground plane, which mirrors it (images). Partial inductances of parallel filaments: Grover, chapter 7.
The parts count as copper at board level, so the limit is S2's loop plus S2's shunt and capacitor. Good to about 20 %:
it ranks placements and finds a leg that is far off; it is not a field solver.
"""
import math
import sys

import common
from common import a

sys.path.insert(0, str(common.ROOT.parents[2] / ".claude" / "skills" / "pcb-placement" / "scripts"))
import boardgeo  # noqa: E402

BOARD = common.ROOT.parent / "e-foc-g474.kicad_pcb"
HEIGHT, COPPER = 1.6, 0.035          # mm: JLCPCB's 2-layer board, 1 oz
VIAS = 0.35                          # nH: ASSUMPTION, six 0.3 mm vias at each end of the return
WIDE, FET = 3.0, 2.2                 # mm: pour between the parts; the FET's own pads


def mutual(p, q, d):
    """nH between two filaments on parallel axes d mm apart, from p[0] to p[1] and q[0] to q[1]; signed by direction."""
    sign = (1 if p[1] > p[0] else -1) * (1 if q[1] > q[0] else -1)
    (a1, a2), (b1, b2) = sorted(p), sorted(q)
    g = lambda u: u * math.asinh(u / d) - math.hypot(u, d)
    return sign * 0.1 * (g(b2 - a1) - g(b2 - a2) - g(b1 - a1) + g(b1 - a2))


def inductance(strips, n=9):
    """nH of a path of axis-parallel strips ((x1, y1), (x2, y2), width) over a plane."""
    filaments = []
    for (x1, y1), (x2, y2), width in strips:
        for k in range(n):
            shift = ((k + 0.5) / n - 0.5) * width
            filaments.append(("x", (x1, x2), y1 + shift, width / n) if abs(x2 - x1) > abs(y2 - y1) else ("y", (y1, y2), x1 + shift, width / n))
    total = 0.0
    for axis, p, u, w in filaments:
        for other, q, v, _ in filaments:
            if axis == other:
                gap = abs(u - v)
                total += mutual(p, q, max(gap, 0.2235 * (w + COPPER))) - mutual(p, q, math.hypot(gap, 2 * HEIGHT))
    return total / n ** 2


def leg(parts, n, through_r407=False):
    """through_r407: the bypass on GND, as before D-035. The image of the strips is then the return in the plane."""
    pad = lambda ref, num: [(p["x"], p["y"]) for p in parts[ref]["pads"] if p["num"] == num]
    mean = lambda points: tuple(sum(c) / len(points) for c in zip(*points))
    cap_bus, cap_com = pad(f"C4{n}2", "1")[0], pad(f"C4{n}2", "2")[0]
    drain_h, source_h = mean(pad(f"Q4{n}1", "5")), mean(pad(f"Q4{n}1", "2"))
    drain_l, source_l = mean(pad(f"Q4{n}2", "5")), mean(pad(f"Q4{n}2", "2"))
    com = pad(f"R40{n}", "2")[0]
    stops = [(cap_bus, WIDE), (drain_h, WIDE), (source_h, FET), (drain_l, WIDE), (source_l, FET), (com, WIDE)]
    if through_r407:
        bar, r407 = com[0] + WIDE, pad("R407", "2")[0]
        stops += [((bar, com[1]), WIDE), ((bar, r407[1]), WIDE), (r407, WIDE)]
    else:
        stops.append((cap_com, 1.6))
    strips = []
    for ((x1, y1), _), ((x2, y2), width) in zip(stops, stops[1:]):
        corner = (x1, y2)
        strips += [s for s in (((x1, y1), corner, width), (corner, (x2, y2), width)) if s[0] != s[1]]
    return inductance(strips) + (2 * VIAS if through_r407 else 0)


def main():
    """--check compares the board with the stored result and writes nothing."""
    parts = boardgeo.Board(BOARD).by_ref()
    limit = 1e9 * (max(a("l_loop")) + a("l_shunt") + a("esl_0603"))
    legs = {phase: leg(parts, n) for n, phase in ((1, "A"), (2, "B"), (3, "C"))}
    if "--check" in sys.argv:
        print(", ".join(f"{k} {v:.1f} nH" for k, v in legs.items()), f"limit {limit:.1f} nH")
        stored = (common.RESULTS / "s5_loop.md").read_text(encoding="utf-8")
        stale = [k for k, v in legs.items() if f"| {k} | {v:.1f} |" not in stored]
        if stale:
            print("the report is stale: run loop.py and sizing.py --write")
        return not stale and max(legs.values()) <= limit
    old = {phase: leg(parts, n, True) for n, phase in ((1, "A"), (2, "B"), (3, "C"))}
    old_limit = limit + 1e9 * a("l_shunt")
    return common.report("s5_loop", "S5: the half-bridge loops as placed", [{"leg": k, "loop nH": f"{v:.1f}", "with the bypass on GND": f"{old[k]:.1f}"} for k, v in legs.items()],
                         [("Each loop within S2's 8 nH plus one shunt and the 100 nF (D-031, D-035)", max(legs.values()) <= limit,
                           f"{max(legs.values()):.1f} nH; limit {limit:.1f} nH")],
                         [f"With the bypass on GND, R407 is in the loop too: the limit was {old_limit:.1f} nH. This is the reason for D-035.",
                          "Strips over a plane, from the pads alone: about 20 % accurate. Run it again after a move in the power stage."])


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
