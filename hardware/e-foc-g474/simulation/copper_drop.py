#!/usr/bin/env python3
"""S7: voltage lost in the board's copper at full load, and the ground shift between the current amplifiers and the MCU.

Each net is a sheet of resistors on a grid, on both layers as drawn (tracks, pads, fills), joined by the vias and plated holes.
A track too thin for the grid is one resistor from end to end.
Steady current only: no skin effect and no inductance (S5 has the switching loops). Run it again after a change of the power copper.
--check compares the board with the stored result and writes nothing.
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve

import common
from common import ROOT

sys.path[:0] = [str(ROOT.parents[2] / ".claude" / "skills" / s / "scripts") for s in ("pcb-placement", "pcb-design-rules")]
import boardgeo  # noqa: E402
import copper  # noqa: E402
import pcb_rules as R  # noqa: E402

BOARD = ROOT.parent / "e-foc-g474.kicad_pcb"
CELL = 0.15                                             # mm
RHO = 1.72e-8 * 1.25                                    # Ohm m: copper at about 85 °C
T_CU, T_BOARD, PLATING = 35e-6, 1.6e-3, 18e-6           # m: JLCPCB, 2 layers, 1 oz (as S6)
SHEET = RHO / T_CU
IPH = 5.0                                               # HW-DRV-001
IBUS = 1.5 / math.sqrt(3) * IPH                         # S0: highest bus current
I_ENC, I_IO, I_REF, I_3V3 = 0.115, 0.05, 0.017, 0.25    # A: S0
GND_PROBES = {"U501.11": 0, "U502.4": 0, "U601.27": 0, "U301.8": 0}
# name: (net, pads the current enters, {pad or pads: A it takes}); 0 A only reads the voltage
CASES = {
    "supply terminal to F101": ("VIN", ["J101.1"], {"F101.1": IBUS}),
    "F101 to the input FETs": ("VIN_F", ["F101.2"], {"Q101.2 Q102.2": IBUS}),
    "input FETs to leg A": ("VBUS", ["Q101.3", "Q102.3"], {"Q411.5": IBUS}),
    "C101 to leg A": ("VBUS", ["C101.1"], {"Q411.5": IBUS}),
    "leg A's shunt to R407": ("SHUNT_COM", ["R407.1"], {"R401.2": IPH}),
    "leg A to the motor": ("PH_A", ["J401.1"], {"Q412.5": IPH}),
    "leg B to the motor": ("PH_B", ["J401.2"], {"Q422.5": IPH}),
    "leg C to the motor": ("PH_C", ["J401.3"], {"Q432.5": IPH}),
    "R407 to the supply terminal": ("GND", ["J101.2"], {"R407.2": IBUS, **GND_PROBES}),
    "5 V converter to F801": ("+5V", ["C215.1", "C216.1"], {"F801.1": I_ENC, "F1001.1": I_IO, "R221.1": I_REF, "U203.3": I_3V3 + 0.01}),
    "F801 to the encoder terminal": ("ENC_5V", ["F801.2"], {"J801.4": I_ENC}),
}


def net_of(item):
    node = R.child(item, "net")
    return str(node[-1]).split("/")[-1] if node else ""


def raster(net):
    """(copper on F.Cu and B.Cu as a boolean array, {pad: [its cells]}, vias and plated holes, thin tracks) of one net."""
    root = R.parse_sexpr(BOARD.read_text(encoding="utf-8"))
    x0, y0, x1, y1 = boardgeo.bbox(boardgeo.Board(BOARD).outline)
    shape = (int((y1 - y0) / CELL) + 1, int((x1 - x0) / CELL) + 1)
    images = [Image.new("1", shape[::-1]) for _ in range(2)]
    at = lambda points: [((x - x0) / CELL - 0.5, (y - y0) / CELL - 0.5) for x, y in points]

    def draw(layers, geometry, onto=images):
        for k, layer in enumerate(("F.Cu", "B.Cu")):
            if layer in layers or "*.Cu" in layers:
                for piece in copper.pieces(geometry):
                    ImageDraw.Draw(onto[k]).polygon(at(piece.exterior.coords), fill=1)

    cell = lambda x, y: (int((y - y0) / CELL), int((x - x0) / CELL))
    holes, pads, thin = [], {}, []
    for item in (i for i in R.children(root, "segment") if net_of(i) == net):
        a, b = (boardgeo._xy(R.child(item, k)) for k in ("start", "end"))
        layer, width = R.child(item, "layer")[1], float(R.child(item, "width")[1])
        if width < 3 * CELL:
            thin.append((("F.Cu", "B.Cu").index(layer), cell(*a), cell(*b), max(math.dist(a, b), 0.01) / width))
        else:
            draw([layer], copper.LineString([a, b]).buffer(width / 2))
    for item in (i for i in R.children(root, "via") if net_of(i) == net):
        x, y = boardgeo._xy(R.child(item, "at"))
        draw(["*.Cu"], copper.Point(x, y).buffer(float(R.child(item, "size")[1]) / 2))
        holes.append((x, y, float(R.child(item, "drill")[1])))
    for fp in R.children(root, "footprint"):
        fx, fy, rot = R.footprint_place(fp)
        ref = next((p[2] for p in R.children(fp, "property") if p[1] == "Reference"), "")
        for pad in (p for p in R.children(fp, "pad") if net_of(p) == net):
            place = R.child(pad, "at")
            x, y = boardgeo.to_board(fx, fy, rot, *boardgeo._xy(place))
            w, h = boardgeo._xy(R.child(pad, "size"))
            geometry = copper.pad_geom({"x": x, "y": y, "rot": float(place[3]) if len(place) > 3 else 0.0, "w": w, "h": h, "shape": pad[3]})
            layers = R.child(pad, "layers")[1:]
            draw(layers, geometry)
            own = [Image.new("1", shape[::-1]) for _ in range(2)]
            draw(layers, geometry, own)
            pads.setdefault(f"{ref}.{pad[1]}", []).append(np.stack([np.array(i) for i in own]).nonzero())
            if pad[2] == "thru_hole":
                holes.append((x, y, float(next(v for v in R.child(pad, "drill")[1:] if v != "oval"))))
    for zone in (z for z in R.children(root, "zone") if net_of(z) == net):
        for fill in R.children(zone, "filled_polygon"):
            points = [boardgeo._xy(p) for p in R.children(R.child(fill, "pts"), "xy")]
            if len(points) > 2:                          # as drawn: KiCad's holes are slits in the outline
                ImageDraw.Draw(images[0 if R.child(fill, "layer")[1] == "F.Cu" else 1]).polygon(at(points), fill=1)
    on = np.stack([np.array(i) for i in images])
    for k, a, b, _ in thin:
        on[(k, *a)] = on[(k, *b)] = True
    return on, pads, [(*cell(x, y), d) for x, y, d in holes], thin


def drops(net, enter, loads):
    """{load: V below the entry pads}. Each pad is one node: its part's terminal is far better than the copper."""
    on, pads, holes, thin = raster(net)
    index = -np.ones(on.shape, int)
    index[on] = np.arange(on.sum())
    groups = [enter] + [k.split() for k in loads]
    n = on.sum() + len(groups)
    rows, cols, vals = [], [], []

    def join(p, q, siemens):
        rows.append(np.atleast_1d(p)), cols.append(np.atleast_1d(q)), vals.append(np.full(np.size(p), siemens))

    for p, q in ((index[:, :, :-1], index[:, :, 1:]), (index[:, :-1], index[:, 1:])):
        both = (p >= 0) & (q >= 0)
        join(p[both], q[both], 1 / SHEET)
    for i, j, drill in holes:
        if on[0, i, j] and on[1, i, j]:
            join(index[0, i, j], index[1, i, j], math.pi * drill * 1e-3 * PLATING / (RHO * T_BOARD))
    for k, start, end, squares in thin:
        if start != end:
            join(index[(k, *start)], index[(k, *end)], 1 / (SHEET * squares))
    for g, names in enumerate(groups):
        for name in names:
            for where in pads[name]:
                nodes = index[where]
                join(nodes[nodes >= 0], np.full((nodes >= 0).sum(), on.sum() + g), 1e4)
    i, j, g = (np.concatenate(v) for v in (rows, cols, vals))
    matrix = coo_matrix((np.r_[g, g, -g, -g], (np.r_[i, j, i, j], np.r_[i, j, j, i])), shape=(n, n)).tocsr()
    piece = connected_components(matrix, False)[1]
    apart = [k for q, k in enumerate(loads) if piece[on.sum() + 1 + q] != piece[on.sum()]]
    if apart:
        raise SystemExit(f"{net}: {', '.join(apart)} not connected to {', '.join(enter)}")
    current = np.zeros(n)
    current[on.sum() + 1:] = [-a for a in loads.values()]
    keep = np.flatnonzero(piece == piece[on.sum()])
    keep = keep[keep != on.sum()]                        # the entry is 0 V
    volts = np.zeros(n)
    volts[keep] = spsolve(matrix[keep][:, keep].tocsc(), current[keep])
    return {k: -volts[on.sum() + 1 + q] for q, k in enumerate(loads)}


def main():
    with ProcessPoolExecutor(4) as pool:
        jobs = {name: pool.submit(drops, *case) for name, case in CASES.items()}
        found = {name: job.result() for name, job in jobs.items()}
    if "--check" in sys.argv:
        stored = {r["path"]: float(r["mV"]) for r in json.loads((common.RESULTS / "s7_copper.json").read_text(encoding="utf-8"))["rows"]}
        now = {name: 1e3 * found[name][next(iter(case[2]))] for name, case in CASES.items()}
        stale = [k for k, v in now.items() if k not in stored or abs(v - stored[k]) > 0.2 + 0.05 * stored[k]]
        print("the report is stale, run copper_drop.py and sizing.py --write: " + ", ".join(stale) if stale else "as in the report")
        return not stale
    rows, first = [], {}
    for name, (net, _, loads) in CASES.items():
        load, amps = next(iter(loads.items()))
        first[name] = found[name][load]
        rows.append({"path": name, "net": net, "A": f"{amps:.2f}", "mV": f"{1e3 * first[name]:.1f}", "mΩ": f"{1e3 * first[name] / amps:.1f}"})
    ground = found["R407 to the supply terminal"]
    shift = max(ground["U501.11"], ground["U502.4"], ground["U601.27"]) - min(ground["U501.11"], ground["U502.4"], ground["U601.27"])
    leg = ("supply terminal to F101", "F101 to the input FETs", "input FETs to leg A", "R407 to the supply terminal")
    watts = IBUS * sum(first[k] for k in leg) + IPH * (first["leg A's shunt to R407"] + 2 * first["leg A to the motor"])
    encoder = first["5 V converter to F801"] + first["F801 to the encoder terminal"]
    slope = 0.2                                          # V/A: HW-SNS-001
    return common.report("s7_copper", "S7: voltage lost in the copper at full load", rows, [
        ("The copper of the longest power path takes less than 1 W (limit: ASSUMPTION)", watts < 1.0, f"{watts:.2f} W, every part of the path at its highest current"),
        ("Motor current in the ground moves the current reading by at most 10 mA (limit: ASSUMPTION)", shift / slope <= 10e-3,
         f"{1e3 * shift:.2f} mV between the amplifiers and the MCU's VSSA: {1e3 * shift / slope:.1f} mA"),
        ("+5V and ENC_5V lose at most the 80 mV that S0 uses", encoder <= 0.08, f"{1e3 * encoder:.0f} mV"),
    ], ["Copper at 85 °C, 35 µm. The solder joints, the terminals and the parts are not in it.",
        "Steady current only. Ground noise at the switching edges and radiated emissions are not simulated: bring-up measures them."])


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
