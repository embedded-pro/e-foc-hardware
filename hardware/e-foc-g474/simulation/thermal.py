#!/usr/bin/env python3
"""S6: temperature of the FETs on this board's own copper, with and without the heatsink HS401 (HW-DRV-003, D-059, D-060).

Finite elements, in Elmer FEM (elmerfem.org). This script reads the copper from the KiCad board, writes the mesh and Elmer's input,
runs ElmerSolver and reads the result. The model: both copper layers as drawn (tracks, pads, fills), the laminate, the vias, the FET
packages, the thermal pad and the heatsink's base. The air takes heat from both sides through one coefficient. That coefficient is
set so the same model gives the FET data sheet's R_thJA on the data sheet's board.
Losses: S0's conduction and S2's worst switching energies. Run it again after a change of the bridge's copper.
Not covered: the heatsink shades the board under it, and no other source of heat or draught is in the model. Bring-up measures T_J.

    python3 thermal.py                run every case, write results/s6_thermal.* and docs/thermal.png
    work/thermal/<case>/mesh/*.vtu    the 3D temperature field: open it in ParaView
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import matplotlib
import numpy as np
from PIL import Image, ImageDraw

import common
from common import ROOT

sys.path[:0] = [str(ROOT.parents[2] / ".claude" / "skills" / s / "scripts") for s in ("pcb-placement", "pcb-design-rules")]
import boardgeo  # noqa: E402
import copper  # noqa: E402
import pcb_rules as R  # noqa: E402

BOARD = ROOT.parent / "e-foc-g474.kicad_pcb"
PICTURE = ROOT.parent / "docs" / "thermal.png"
H, COARSE = 0.125, 8                        # mm: half of the narrowest gap in the pours, in the bridge; eight times that elsewhere (0.5 K off the finer mesh)
FINE = 4                                    # drawing resolution inside a cell
TA, IPH, FSW = 40.0, 5.0, 40e3              # HW-ENV-001, HW-DRV-001
R_HOT = 8.4e-3 * 1.6                        # S0: maximum R_DS(on), hot
RTH_JC = 2.0                                # K/W: BSZ084N08NS5 maximum, junction to drain pad
RTH_TOP = 20.0                              # K/W, junction to package top: ASSUMPTION, from BSC085N10NS5 in the same family
K_CU, K_FR4, K_FR4_Z = 390.0, 0.8, 0.3      # W/mK: copper; FR4 in the plane (ASSUMPTION) and through it
T_CU, T_BOARD, PLATING = 35e-6, 1.6e-3, 18e-6   # m: JLCPCB, 2 layers, 1 oz
LAMINATE = (0.06, 0.14, 0.6, 0.14, 0.06)    # element heights in the laminate: thin at the copper, where heat crosses the gaps between pours
TOP = len(LAMINATE) + 1                     # the top copper's layer of elements; the bottom copper is layer 0
H_AIR = 9.2                                 # W/m2K, each side: gives the 60 K/W of the data sheet's board within 5 %
K_MOLD = 0.9                                # W/mK, the FET package sideways: ASSUMPTION, epoxy mould compound
PAD_K, PAD_T, SINK_RTH = 3.0, 3e-3, 20.0    # HW-DRV-006: pad W/mK and m, heatsink K/W
PACKAGE_T, BASE_T, K_AL = 1e-3, 3e-3, 200.0 # m: FET package height, heatsink base; W/mK: aluminium
PAD_FET_T, PAD_COVER, PAD_CONTACT = PAD_T - PACKAGE_T, 0.6, 1e-4   # over a FET, m; share of the copper it touches; m2K/W (ASSUMPTION)
OTHER = {"U201": 0.15, "U202": 0.20, "U203": 0.29, "L201": 0.10, "L202": 0.10, "U301": 0.20, "U601": 0.35}   # W: ASSUMPTION from S0's loads
R_PFET = 55e-3 * 1.6                        # Q101 and Q102 share the bus current


def parse():
    board = boardgeo.Board(BOARD)
    x0, y0, x1, y1 = boardgeo.bbox(board.outline)
    return board, (x0, y0), (int(round((y1 - y0) / H)), int(round((x1 - x0) / H)))


def raster(origin, shape):
    """Copper share of each cell on both layers, and the vias and plated holes as (x, y, drill)."""
    root = R.parse_sexpr(BOARD.read_text(encoding="utf-8"))
    images = {layer: Image.new("L", (shape[1] * FINE, shape[0] * FINE), 0) for layer in ("F.Cu", "B.Cu")}
    draw = {layer: ImageDraw.Draw(im) for layer, im in images.items()}
    at = lambda points: [((x - origin[0]) / H * FINE, (y - origin[1]) / H * FINE) for x, y in points]

    def shape_on(layers, geometry):
        for layer in draw:
            if layer in layers or "*.Cu" in layers:
                for piece in copper.pieces(geometry):
                    draw[layer].polygon(at(piece.exterior.coords), fill=255)

    holes = []
    for item in R.children(root, "segment"):
        (ax, ay), (bx, by) = (boardgeo._xy(R.child(item, k)) for k in ("start", "end"))
        shape_on([R.child(item, "layer")[1]], copper.LineString([(ax, ay), (bx, by)]).buffer(float(R.child(item, "width")[1]) / 2))
    for item in R.children(root, "via"):
        x, y = boardgeo._xy(R.child(item, "at"))
        shape_on(["*.Cu"], copper.Point(x, y).buffer(float(R.child(item, "size")[1]) / 2))
        holes.append((x, y, float(R.child(item, "drill")[1])))
    for fp in R.children(root, "footprint"):
        fx, fy, rot = R.footprint_place(fp)
        for pad in R.children(fp, "pad"):
            place = R.child(pad, "at")
            x, y = boardgeo.to_board(fx, fy, rot, *boardgeo._xy(place))
            w, h = boardgeo._xy(R.child(pad, "size"))
            turn = float(place[3]) if len(place) > 3 else 0.0           # KiCad stores the pad's angle on the board
            shape_on(R.child(pad, "layers")[1:], copper.pad_geom({"x": x, "y": y, "rot": turn, "w": w, "h": h, "shape": pad[3]}))
            if pad[2] == "thru_hole":
                holes.append((x, y, float(next(v for v in R.child(pad, "drill")[1:] if v != "oval"))))
    for zone in R.children(root, "zone"):
        if R.child(zone, "keepout"):
            continue
        for fill in R.children(zone, "filled_polygon"):
            points = [boardgeo._xy(p) for p in R.children(R.child(fill, "pts"), "xy")]
            if len(points) > 2:                                          # as drawn: KiCad's holes are slits in the outline
                draw[R.child(fill, "layer")[1]].polygon(at(points), fill=255)
    return [np.asarray(images[k].resize((shape[1], shape[0]), Image.BOX), float) / 255 for k in ("F.Cu", "B.Cu")], holes


class Model:
    """A board as hexahedra on a grid: fine in `focus` (x0, y0, x1, y1), coarse elsewhere. All in mm from the board's corner."""

    def __init__(self, cover, holes, focus, thickness=T_CU, board_t=T_BOARD):
        self.x, self.y = (self.lines(n, a, b) for n, a, b in ((cover[0].shape[1], focus[0], focus[2]), (cover[0].shape[0], focus[1], focus[3])))
        ix, iy = (np.round(v / H).astype(int) for v in (self.x, self.y))
        area = np.outer(np.diff(iy), np.diff(ix))
        shares = [np.add.reduceat(np.add.reduceat(c, iy[:-1], 0), ix[:-1], 1) / area for c in cover]
        core = [(board_t - 2 * thickness) * share for share in LAMINATE]
        self.z = np.cumsum([0, thickness, *core, thickness, PACKAGE_T, PAD_FET_T, BASE_T]) * 1e3   # mm, from the bottom
        shape = (len(self.z) - 1, len(self.y) - 1, len(self.x) - 1)
        self.k = np.zeros(shape + (2,))                                  # W/mK in the plane and through it; 0 is no element
        for layer, share in ((0, shares[1]), (TOP, shares[0])):
            self.k[layer] = (np.round(share * 20) / 20 * (K_CU - K_FR4) + K_FR4)[..., None]
        self.k[1:TOP] = K_FR4, K_FR4_Z
        size = area * (H * 1e-3) ** 2
        for x, y, drill in holes:                                        # the plating, spread over its cell
            i, j = self.cell(x, y)
            self.k[1:TOP, i, j, 1] += K_CU * math.pi * drill * 1e-3 * PLATING / size[i, j]
        self.k[1:TOP, :, :, 1] = np.round(self.k[1:TOP, :, :, 1], 1)
        self.heat = np.zeros(shape[1:])                                  # W/m3 in the top copper
        self.volume = size * thickness

    @staticmethod
    def lines(cells, a, b):
        """Grid lines, on multiples of H."""
        a, b = (int(round(v / H / COARSE)) * COARSE for v in (a, b))
        n = sorted({*range(0, a, COARSE), *range(max(a, 0), min(b, cells)), *range(b, cells, COARSE), cells})
        return np.array(n) * H

    def cell(self, x, y):
        return min(np.searchsorted(self.y, y, "right") - 1, len(self.y) - 2), min(np.searchsorted(self.x, x, "right") - 1, len(self.x) - 2)

    def window(self, q):
        (a, b), (c, d) = ((np.abs(v[:, None] - np.array(e)).argmin(0)) for v, e in ((self.x, (q[0], q[2])), (self.y, (q[1], q[3]))))
        return slice(c, max(d, c + 1)), slice(a, max(b, a + 1))

    def add_heat(self, q, watts):
        at = self.window(q)
        self.heat[at] += watts / self.volume[at].sum()

    def run(self, name, h_sink=0.0):
        """Mesh, input file and run. Returns the temperature rise on the grid's nodes, layer by layer from the bottom."""
        folder = common.WORK / "thermal" / name
        shutil.rmtree(folder, ignore_errors=True)
        (folder / "mesh").mkdir(parents=True)
        solid = self.k[..., 0] > 0
        nz, ny, nx = solid.shape
        number = np.arange((nz + 1) * (ny + 1) * (nx + 1)).reshape(nz + 1, ny + 1, nx + 1)
        corner = lambda dz, dy, dx: number[dz:nz + dz, dy:ny + dy, dx:nx + dx]
        ring = ((0, 0), (0, 1), (1, 1), (1, 0))
        cube = np.stack([corner(dz, dy, dx) for dz in (0, 1) for dy, dx in ring], -1)
        used = np.unique(cube[solid])
        node = np.zeros(number.size, int)
        node[used] = np.arange(1, len(used) + 1)
        element = np.zeros(solid.shape, int)
        element[solid] = np.arange(1, solid.sum() + 1)
        heat = np.zeros(solid.shape)
        heat[TOP] = self.heat
        kinds, body = np.unique(np.column_stack([self.k[solid], heat[solid]]), axis=0, return_inverse=True)
        body = body.ravel() + 1
        # faces to the air: the bottom, the top copper with nothing on it, the top of the heatsink's base
        faces = [(1, 0, 0, np.ones((ny, nx), bool)), (1, TOP, 4, ~solid[TOP + 1]), (2, TOP + 3, 4, solid[TOP + 3])]
        rows = [np.column_stack([np.full(m.sum(), bc), element[z][m], node[cube[z][m][:, top:top + 4]]]) for bc, z, top, m in faces]
        faces = np.concatenate(rows)
        z, y, x = np.unravel_index(used, number.shape)
        n = np.arange(1, len(used) + 1)
        write = lambda file, columns, form: (folder / "mesh" / f"mesh.{file}").write_text(form * len(columns) % tuple(columns.ravel().tolist()))
        write("nodes", np.column_stack([n, np.full(len(n), -1), self.x[x] * 1e-3, self.y[y] * 1e-3, self.z[z] * 1e-3]), "%d %d %.7g %.7g %.7g\n")
        write("elements", np.column_stack([element[solid], body, np.full(len(body), 808), node[cube[solid]]]), "%d " * 10 + "%d\n")
        m = np.arange(1, len(faces) + 1)
        write("boundary", np.column_stack([m, faces[:, 0], faces[:, 1], m * 0, m * 0 + 404, faces[:, 2:]]), "%d " * 8 + "%d\n")
        (folder / "mesh" / "mesh.header").write_text(f"{len(n)} {len(body)} {len(faces)}\n2\n808 {len(body)}\n404 {len(faces)}\n")
        parts = ['Header\n  Mesh DB "." "mesh"\nEnd', SIMULATION]
        for i, (plane, through, q) in enumerate(kinds, 1):
            parts += [f"Body {i}\n  Equation = 1\n  Material = {i}\n" + (f"  Body Force = {i}\n" if q else "") + "End",
                      f"Material {i}\n  Density = 1\n  Heat Conductivity(3,3) = {plane:g} 0 0 0 {plane:g} 0 0 0 {through:g}\nEnd"]
            if q:
                parts.append(f"Body Force {i}\n  Heat Source = {q:g}\nEnd")   # W/kg, at 1 kg/m3
        for i, h in ((1, H_AIR), (2, h_sink)):
            parts.append(f"Boundary Condition {i}\n  Target Boundaries(1) = {i}\n  Heat Transfer Coefficient = {h:g}\n  External Temperature = 0\nEnd")
        (folder / "case.sif").write_text("\n\n".join(parts) + "\n", encoding="utf-8")
        log = subprocess.run(["ElmerSolver", "case.sif"], cwd=folder, capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS="1")).stdout
        (folder / "elmer.log").write_text(log, encoding="utf-8")
        if "ALL DONE" not in log or "Failed convergence" in log:
            sys.exit(f"ElmerSolver failed, see {folder / 'elmer.log'}")
        lines = (folder / "mesh" / "case.result").read_text().split("\n")
        start = max(i for i, line in enumerate(lines) if line.strip().lower() == "temperature")
        table = [line for line in lines[start + 1:start + 2 + 2 * len(n)] if line]
        size, count = (int(v) for v in table[0].replace("Perm:", " ").split()[:2])
        order = np.array(" ".join(table[1:1 + count]).split(), int).reshape(-1, 2)
        values = np.array(table[1 + count:1 + count + size], float)
        rise = np.full(number.size, np.nan)
        rise[used[order[:, 0] - 1]] = values                               # Elmer writes the values in the order of the nodes
        flat = lambda bc: faces[faces[:, 0] == bc][:, 2:]
        lost = 0.0
        for bc, h in ((1, H_AIR), (2, h_sink)):
            corners = used[flat(bc) - 1]
            _, y, x = np.unravel_index(corners, number.shape)
            size = (self.x[x[:, 2]] - self.x[x[:, 0]]) * (self.y[y[:, 2]] - self.y[y[:, 0]]) * 1e-6
            lost += h * float((rise[corners].mean(1) * size).sum())
        given = float((self.heat * self.volume).sum())
        if abs(lost - given) > 0.005 * given:
            sys.exit(f"{name}: {given:.3f} W go in and {lost:.3f} W come out")
        return rise.reshape(number.shape)

    def at(self, rise, x, y):
        """Interpolated temperature rise on the top copper."""
        i, j = self.cell(x, y)
        u, v = (x - self.x[j]) / (self.x[j + 1] - self.x[j]), (y - self.y[i]) / (self.y[i + 1] - self.y[i])
        f = rise[TOP + 1, i:i + 2, j:j + 2]
        return float(np.array([1 - v, v]) @ f @ np.array([1 - u, u]))


SIMULATION = """Simulation
  Coordinate System = Cartesian 3D
  Simulation Type = Steady State
  Steady State Max Iterations = 1
  Output File = "case.result"
  Post File = "case.vtu"
  Max Output Level = 5
End

Equation 1
  Active Solvers(1) = 1
End

Solver 1
  Equation = Heat Equation
  Procedure = "HeatSolve" "HeatSolver"
  Variable = Temperature
  Linear System Solver = Iterative
  Linear System Iterative Method = CG
  Linear System Preconditioning = ILU0
  Linear System Max Iterations = 5000
  Linear System Convergence Tolerance = 1e-8
  Linear System Residual Output = 100
  Nonlinear System Max Iterations = 1
End"""


def data_sheet_board():
    """K/W, junction to air, of a FET on the data sheet's board: 40 x 40 x 1.5 mm, 6 cm2 of 70 um copper on one side."""
    n, side = int(40 / H), int(24.5 / H)
    cover = np.zeros((n, n))
    edge = (n - side) // 2
    cover[edge:edge + side, edge:edge + side] = 1
    model = Model([cover, cover * 0], [], (14, 14, 26, 26), thickness=70e-6, board_t=1.5e-3)
    model.add_heat((18.85, 19.15, 21.15, 20.85), 1.0)
    return RTH_JC + model.at(model.run("data_sheet_board"), 20, 20)


def losses(case):
    """{part: W}. held_x: +5 A stands in leg x at 95 % duty, the design's worst package.
    turning: sine currents, half the duty in each FET."""
    rows = [r for r in json.loads((common.RESULTS / "s2_bridge.json").read_text(encoding="utf-8"))["rows"] if r["°C"] == 100]
    hard, soft = max((float(r[a]), float(r[b])) for r in rows for a, b in (("E_HS µJ", "E_LS µJ"), ("E_LS µJ", "E_HS µJ")))
    switched = lambda i: (soft + (hard - soft) * abs(i) / IPH) * 1e-6     # J, straight line down to the soft FET's energy at no current
    watts = dict(OTHER)
    if case != "turning":
        for leg in "123":
            current, duty = (IPH, 0.95) if leg == case[-1] else (-IPH / 2, 0.5)
            high, low = (switched(current), soft * 1e-6) if current > 0 else (soft * 1e-6, switched(current))
            watts[f"Q4{leg}1"] = current ** 2 * R_HOT * duty + high * FSW
            watts[f"Q4{leg}2"] = current ** 2 * R_HOT * (1 - duty) + low * FSW
            watts[f"R40{leg}"] = current ** 2 * common.get("R401") * (1 - duty)
        bus = 0.0
    else:
        mean = np.mean([switched(IPH * math.sin(a)) for a in np.linspace(0, math.pi, 91)])
        for leg in "123":
            watts[f"Q4{leg}1"] = watts[f"Q4{leg}2"] = (IPH ** 2 / 2 * R_HOT + (mean + soft * 1e-6) * FSW) / 2
            watts[f"R40{leg}"] = IPH ** 2 / 2 * common.get("R401") / 2
        bus = 1.5 / math.sqrt(3) * IPH
    watts["R407"] = bus ** 2 * common.get("R407")
    watts["Q101"] = watts["Q102"] = (bus / 2) ** 2 * R_PFET
    return watts


def bar_rth(size, emissivity, rise=33.0):
    """K/W of a plain bar, mm, in still air: textbook laminar air films on the top and three sides, and radiation. The side at the
    terminals is left out. ASSUMPTION, good to about 25 %: bring-up measures it."""
    length, width, height = (v * 1e-3 for v in size)
    radiation = 4 * emissivity * 5.67e-8 * (273 + TA + rise / 2) ** 3
    top, side = 1.32 * (rise / width) ** 0.25 + radiation, 1.42 * (rise / height) ** 0.25 + radiation
    return 1 / (length * width * top + (length + 2 * width) * height * side)


def simulate(case, cooling, board, origin, cover, holes, sink_rth=SINK_RTH):
    """({FET: T_J}, TH561, MCU, heatsink) and the top copper's temperature, for one load with or without the heatsink."""
    parts = board.by_ref()
    here = lambda q: (q[0] - origin[0], q[1] - origin[1], q[2] - origin[0], q[3] - origin[1])
    hull = lambda ref, pads=None: here(boardgeo.bbox([(p["x"], p["y"]) for p in parts[ref]["pads"] if pads is None or p["num"] in pads]))
    grow = lambda q, d: (q[0] - d, q[1] - d, q[2] + d, q[3] + d)
    middle = lambda q: ((q[0] + q[2]) / 2, (q[1] + q[3]) / 2)
    watts = losses(case)
    fets = [r for r in watts if r.startswith("Q4")]
    bridge = [hull(r) for r in fets]
    model = Model(cover, holes, (min(q[0] for q in bridge) - 3, min(q[1] for q in bridge) - 2, max(q[2] for q in bridge) + 9, max(q[3] for q in bridge) + 2))
    drain = {}
    for ref in fets:                                                     # the die stands over the drain pad's large part
        x, y, rot = (parts[ref][k] for k in ("x", "y", "rot"))
        cx, cy = boardgeo.to_board(x, y, rot, 0, -0.39)
        w, h = (2.3, 1.7) if rot % 180 == 0 else (1.7, 2.3)
        drain[ref] = here((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
        model.add_heat(drain[ref], watts[ref])
    for ref in (r for r in watts if r not in drain and watts[r]):
        ends = [[p] for p in ("1", "2")] if ref[0] == "R" else [None]
        for end in ends:
            model.add_heat(grow(hull(ref, end), 0.6 if ref[0] == "R" else 0.0), watts[ref] / len(ends))
    if cooling == "HS401":
        x, y = parts["HS401"]["x"], parts["HS401"]["y"]
        around = lambda q: here((x + q[0], y + q[1], x + q[2], y + q[3]))
        pad = (slice(TOP + 1, TOP + 3),) + model.window(around(PAD_AREA))
        model.k[pad] = PAD_COVER * PAD_T / (PAD_T / PAD_K + PAD_CONTACT)               # contact and cover as a poorer pad
        for ref in fets:
            fx, fy = parts[ref]["x"], parts[ref]["y"]
            body = model.window(here((fx - 1.65, fy - 1.65, fx + 1.65, fy + 1.65)))
            model.k[(TOP + 1,) + body] = K_MOLD, PACKAGE_T / (RTH_TOP * 3.3e-3 ** 2)
            model.k[(TOP + 2,) + body] = PAD_FET_T / (PAD_FET_T / PAD_K + PAD_CONTACT)
        model.k[(TOP + 3,) + model.window(around((-12.5, -25, 12.5, 25)))] = K_AL
    rise = model.run(f"{case}_{'bare' if cooling != 'HS401' else 'heatsink' if sink_rth == SINK_RTH else f'heatsink_{sink_rth:.0f}'}", 1 / (sink_rth * 25e-3 * 50e-3))
    junction = {r: TA + model.at(rise, *middle(q)) + RTH_JC * watts[r] for r, q in drain.items()}
    sink = TA + float(np.nanmean(rise[TOP + 4])) if cooling == "HS401" else None
    return (junction, TA + model.at(rise, *middle(hull("TH561"))), TA + model.at(rise, *middle(hull("U601"))), sink), (model.x, model.y, rise[TOP + 1] + TA)


def solutions(board, origin, shape, poor):
    """The data sheet's board, every load with and without the heatsink, and the poorer sinks. One ElmerSolver process each."""
    cover, holes = raster(origin, shape)
    holes = [(x - origin[0], y - origin[1], d) for x, y, d in holes]
    names = [(case, cooling) for case in CASES for cooling in ("no heatsink", "HS401")]
    with ThreadPoolExecutor(4) as pool:
        reference = pool.submit(data_sheet_board)
        jobs = {name: pool.submit(simulate, *name, board, origin, cover, holes) for name in names}
        worse = {rth: pool.submit(simulate, "held_2", "HS401", board, origin, cover, holes, rth) for rth in poor}
        done = {name: job.result() for name, job in jobs.items()}
    found, maps = ({case: {c: done[case, c][k] for c in ("no heatsink", "HS401")} for case in CASES} for k in (0, 1))
    return reference.result(), found, maps, {rth: job.result()[0] for rth, job in worse.items()}


def picture(board, origin, shape, maps, found):
    """docs/thermal.png: the top side of the board at the worst load, without and with the heatsink, on one scale."""
    plt = common.plt
    ink, quiet = "#0b0b0b", "#52514e"
    scale = matplotlib.colors.LinearSegmentedColormap.from_list("heat", HEAT)
    top = max(t.max() for _, _, t in maps.values())
    parts = board.by_ref()
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 6.0), sharey=True, layout="constrained", facecolor="#fcfcfb")
    for ax, (cooling, title) in zip(axes, (("no heatsink", "Without a heatsink"), ("HS401", "With the heatsink HS401"))):
        image = ax.pcolormesh(*maps[cooling], cmap=scale, vmin=TA, vmax=top, shading="gouraud", rasterized=True)
        ax.set(aspect="equal", xlim=(0, shape[1] * H), ylim=(shape[0] * H, 0))
        if cooling == "HS401":
            x, y = parts["HS401"]["x"] - origin[0], parts["HS401"]["y"] - origin[1]
            ax.add_patch(plt.Rectangle((x - 12.5, y - 25), 25, 50, fill=False, lw=1.2, ls="--", ec=ink))
        for part in (f for f in board.footprints if f["ref"] != "HS401"):
            for ring in (part["hulls"][k] for k in part["hulls"] if k == "F.CrtYd"):
                ax.add_patch(plt.Polygon([(x - origin[0], y - origin[1]) for x, y in ring], fill=False, lw=0.35, ec=ink, alpha=0.35))
        junction, ntc = found[cooling][0], found[cooling][1]
        hot = max(junction, key=junction.get)
        for ref, text, place in ((hot, f"{hot}: junction {junction[hot]:.0f} °C", (44, 50)), ("TH561", f"TH561 reads {ntc:.0f} °C", (44, 40)),
                                 ("U601", f"MCU {found[cooling][2]:.0f} °C", (58, 22))):
            ax.annotate(text, (parts[ref]["x"] - origin[0], parts[ref]["y"] - origin[1]), place, fontsize=8, color=ink, va="center",
                        bbox=dict(boxstyle="round,pad=0.25", fc="#fcfcfb", ec="none"), arrowprops=dict(arrowstyle="-", color=ink, lw=0.8))
        ax.set_title(title, fontsize=10, color=ink, loc="left")
        ax.set_xlabel("mm", fontsize=8, color=quiet)
        ax.tick_params(labelsize=7, colors=quiet, length=0)
        ax.spines[:].set_visible(False)
    bar = fig.colorbar(image, ax=axes, shrink=0.7, pad=0.02)
    bar.outline.set_visible(False)
    bar.ax.tick_params(labelsize=7, colors=quiet, length=0)
    bar.set_label("top copper, °C", fontsize=8, color=quiet)
    fig.suptitle(f"Elmer FEM simulation: 50 V, 40 kHz, {TA:.0f} °C ambient, 5 A held in phase A", fontsize=11, color=ink, x=0.01, ha="left")
    fig.savefig(PICTURE, dpi=130)
    plt.close(fig)


def pad_area():
    """The thermal pad's rectangle in HS401's own frame, from the footprint: the drawing on Dwgs.User."""
    text = (ROOT.parent / "e-foc-g474.pretty" / "Heatsink_50x25mm_M2.kicad_mod").read_text(encoding="utf-8")
    box = next(g for g in R.children(R.parse_sexpr(text), "fp_rect") if R.child(g, "layer")[1] == "Dwgs.User")
    return boardgeo._xy(R.child(box, "start")) + boardgeo._xy(R.child(box, "end"))


PAD_AREA = pad_area()
HEAT = ("#fbe9df", "#f9c9ad", "#f69a6a", "#ec6a28", "#b8480f", "#7a2c05", "#451602")   # one hue, light to dark
CASES = {"held_1": "5 A held in phase A, 95 % duty", "held_2": "5 A held in phase B, 95 % duty",
         "held_3": "5 A held in phase C, 95 % duty", "turning": "5 A amplitude, turning"}


def main():
    place = parse()
    value = next(p[2] for f in R.children(R.parse_sexpr(BOARD.read_text(encoding="utf-8")), "footprint")
                 if any(p[1:3] == ["Reference", "HS401"] for p in R.children(f, "property")) for p in R.children(f, "property") if p[1] == "Value")
    size = tuple(float(v) for v in re.findall(r"[\d.]+", value)[:3])
    black, bare = (bar_rth(size, e) for e in (0.85, 0.08))               # emissivity: matt black or anodised; bare aluminium
    reference, cases, maps, worse = solutions(*place, (bare, 2 * SINK_RTH))
    picture(*place, maps["held_1"], cases["held_1"])
    rows, worst = [], {}
    for case, found in cases.items():
        for cooling, (junction, ntc, mcu, sink) in found.items():
            hot = max(junction, key=junction.get)
            worst[case, cooling] = junction[hot]
            rows.append({"load": CASES[case], "cooling": cooling, "hottest FET": f"{hot}, {junction[hot]:.0f} °C", "TH561": f"{ntc:.0f} °C",
                         "MCU": f"{mcu:.0f} °C", "heatsink": f"{sink:.0f} °C" if sink else "—"})
    for rth, (junction, ntc, mcu, sink) in worse.items():
        hot = max(junction, key=junction.get)
        rows.append({"load": CASES["held_2"], "cooling": f"HS401 at {rth:.0f} K/W" + (" (the bar, not black)" if rth == bare else ""),
                     "hottest FET": f"{hot}, {junction[hot]:.0f} °C", "TH561": f"{ntc:.0f} °C", "MCU": f"{mcu:.0f} °C", "heatsink": f"{sink:.0f} °C"})
    hottest = {rth: max(found[0].values()) for rth, found in worse.items()}
    with_sink, without = (max(v for (_, c), v in worst.items() if c == k) for k in ("HS401", "no heatsink"))
    gap = max(found["HS401"][0][max(found["HS401"][0], key=found["HS401"][0].get)] - found["HS401"][1] for found in cases.values())
    highest = max(found["HS401"][1] for found in cases.values())
    shift = [found["no heatsink"][1] - found["HS401"][1] for found in cases.values()]
    return common.report("s6_thermal", "S6: FET temperature on this board, 50 V, 40 kHz, 40 °C", rows, [
        ("The model gives the data sheet's R_thJA of 60 K/W on its board within 5 %", abs(reference - 60) <= 3, f"{reference:.1f} K/W"),
        ("FET T_J with HS401 at or below 125 °C (HW-DRV-003)", with_sink <= 125, f"{with_sink:.0f} °C; {without:.0f} °C without it: the board needs HS401 for 5 A at 40 kHz"),
        (f"The black bar of D-068 is at or below {SINK_RTH:.0f} K/W (HW-DRV-006)", black <= SINK_RTH, f"{black:.1f} K/W by hand calculation, good to about 25 %"),
        ("FET T_J at or below 125 °C with a sink twice as poor", hottest[2 * SINK_RTH] <= 125, f"{hottest[2 * SINK_RTH]:.0f} °C at {2 * SINK_RTH:.0f} K/W; {hottest[bare]:.0f} °C with the same bar not black, {bare:.0f} K/W"),
    ], [f"The hottest FET is up to {gap:.0f} K above TH561, whichever leg is hot. With HS401, TH561 reads at most {highest:.0f} °C at 40 °C ambient. "
        f"The firmware reduces the current above that and below {125 - gap:.0f} °C (125 °C less the difference).",
        f"Without HS401, TH561 reads only {min(shift):.0f} K to {max(shift):.0f} K more: it does not find a missing heatsink (D-064).",
        f"Heatsink {SINK_RTH:.0f} K/W, pad {PAD_K:.0f} W/mK and {PAD_T * 1e3:.0f} mm (HW-DRV-006). Maximum on-resistance and S2's slowest driver and FET.",
        "One loss coefficient for the whole board and the pad's contact are assumptions: bring-up measures T_J."])


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
