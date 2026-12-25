"""Sheet 4: three half-bridges, shunts with Kelvin taps, motor connector (D-004, D-012, HW-DRV-005)."""
from parts import C, R, active, classes, net_tie, test_points
from sch import Sheet

FET = ("BSZ084N08NS5", "Transistor_FET:BSC026N08NS5", "e-foc-g474:Infineon_TSDSON-8FL_3.3x3.3mm_P0.65mm")
TOP, NODE, SOURCE, COMMON = 40.64, 78.74, 109.22, 137.16


def half_bridge(sh, phase, i, x):
    """High side over low side, gate resistor and pull-down on the left, bypass and snubber on the right."""
    d = 10 * (i + 1)
    out = f"PH_{phase}"
    hs = active(sh, f"Q{401 + d}", FET[0], FET[1], FET[2], x, 63.5, f"Phase {phase} high side (D-004)")
    ls = active(sh, f"Q{402 + d}", FET[0], FET[1], FET[2], x, 93.98, f"Phase {phase} low side (D-004)")
    for fet, side, node, n in ((hs, "H", out, 1), (ls, "L", f"SRC_{phase}", 3)):
        fet.fpos = (5.08, -2.54, "left")
        y = fet["4"].y
        gate = f"G{side}G_{phase}"
        drive = f"G{side}_{phase}"
        rg = R(sh, f"R{400 + d + n}", "150", x - 27.94, y, drive, gate, "Turn-on gate resistor: holds PHx under 2 V/ns (D-031)", rot=90)
        ro = R(sh, f"R{404 + d + (n + 1) // 2}", "22", x - 20.32, y - 10.16, f"{gate}_OFF", gate,
               "Turn-off gate resistor, in parallel with the turn-on one (D-031)", rot=90)
        do = active(sh, f"D{d + 401 + n // 2}", "1N5819WS", "Device:D_Schottky", "Diode_SMD:D_SOD-323", x - 30.48, y - 10.16,
                    "Lets the turn-off resistor conduct at turn-off only (D-031)")
        do.fpos = (-3.81, 3.81, "left")
        do.hide_value = True
        sh.path(f"{gate}_OFF", [do["2"], (x - 25.4, y - 10.16), ro["1"]])
        sh.path(f"{gate}_OFF", [(x - 25.4, y - 10.16), (x - 25.4, y - 15.24)])
        sh.label(f"{gate}_OFF", (x - 25.4, y - 15.24), (-1, 0))
        sh.path(drive, [rg["1"], (x - 35.56, y)])
        sh.path(drive, [do["1"], (x - 35.56, y - 10.16), (x - 35.56, y)])
        sh.label(drive, (x - 35.56, y), (-1, 0))
        sh.path(gate, [ro["2"], (x - 15.24, y - 10.16), (x - 15.24, y)])
        rp = R(sh, f"R{401 + d + n}", "100k", x - 15.24, y + 7.62, gate, node, "Gate pull-down: off without the driver")
        rp.fpos = (1.27, -1.27, "left")
        cg = C(sh, f"C{402 + d + (n + 1) // 2}", "1n_0603_50V_X7R", x - 21.59, y + 7.62, gate, node,
               "Holds the gate down while PHx moves (D-031)")
        cg.fpos = (-2.54, 0.0, "right")
        sh.rail(gate, y, [rg["2"], cg["1"], rp["1"], fet["4"]])
        sh.label(gate, (x - 15.24, y), (1, 0))
        sh.rail(node, NODE if side == "H" else SOURCE, [cg["2"], rp["2"], fet["1"]])
    dx = hs["5"].x
    bulk = C(sh, f"C{401 + d}", "2.2u_1206_100V_X7R", x + 24.13, 53.34, "VBUS", "SHUNT_COM", f"Phase {phase} loop bypass (D-035)")
    hf = C(sh, f"C{402 + d}", "100n_0603_100V_X7R", x + 41.91, 53.34, "VBUS", "SHUNT_COM",
           f"Phase {phase} loop bypass, HF: from the high-side drain to the shunt's common side (D-035)")
    sh.rail("VBUS", TOP, [hs["5"], bulk["1"], hf["1"]])
    sh.rail("SHUNT_COM", 62.23, [bulk["2"], hf["2"]])
    sh.label("SHUNT_COM", (x + 33.02, 62.23), (0, 1))
    rs = R(sh, f"R45{i + 1}", "10", x + 24.13, 87.63, out, f"SNUB_{phase}", "Snubber: slows the snap of the other FET's diode (D-031)")
    cs = C(sh, f"C45{i + 1}", "470p_0603_100V_C0G", x + 24.13, 100.33, f"SNUB_{phase}", f"SRC_{phase}",
           "Snubber: slows the snap of the other FET's diode (D-031)")
    sh.link(rs["2"], cs["1"], f"SNUB_{phase}")
    sh.label(f"SNUB_{phase}", (x + 24.13, 93.98), (1, 0))
    sh.rail(out, NODE, [ls["5"], rs["1"], (dx, NODE)], label="right", ext=17.78)
    shunt = active(sh, f"R40{i + 1}", "FMF25FPJR020-LH", "Device:R", "Resistor_SMD:R_2512_6332Metric", dx, 123.19,
                   f"Phase {phase} current shunt, 0.5 W at 5 A in a 2 W part (D-012)", value="20m 2W")
    shunt.fpos = (-2.54, -1.27, "right")
    tie_n = net_tie(sh, f"NT40{2 * i + 1}", x + 38.1, SOURCE, f"SRC_{phase}", f"IS{phase}_N", f"Kelvin tap on R40{i + 1}, FET side")
    tie_p = net_tie(sh, f"NT40{2 * i + 2}", x + 38.1, 127.0, "SHUNT_COM", f"IS{phase}_P", f"Kelvin tap on R40{i + 1}, common side")
    sh.rail(f"SRC_{phase}", SOURCE, [cs["2"], shunt["1"], tie_n["1"], (dx, SOURCE)])
    sh.label(f"SRC_{phase}", (x + 7.62, SOURCE), (1, 0))
    sh.path("SHUNT_COM", [shunt["2"], (dx, 127.0), tie_p["1"]])
    sh.path("SHUNT_COM", [(dx, 127.0), (dx, COMMON)])
    return dx


def build(project, values):
    sh = Sheet(project, 4, "bridge", "Three-phase bridge and shunts")
    sh.desc = ["Six BSZ084N08NS5, 80 V, 8.4 mOhm", "20 mOhm shunt per phase and one common", "Kelvin taps, ceramic bypass per leg"]
    sh.box(12.7, 20.32, 407.67, 147.32, "Half-bridges A, B and C")
    xs = [59.69, 187.96, 316.23]
    drops = [half_bridge(sh, p, i, x) for i, (p, x) in enumerate(zip("ABC", xs))]
    for a, b in zip(xs, xs[1:]):
        sh.path("VBUS", [(a + 41.91, TOP), (b + 2.54, TOP)])
    sh.path("VBUS", [(33.02, TOP), (xs[0] + 2.54, TOP)])
    sh.label("VBUS", (33.02, TOP), (0, -1))

    sh.box(12.7, 152.4, 119.38, 213.36, "Common shunt")
    shunt = active(sh, "R407", "FMF25FPJR020-LH", "Device:R", "Resistor_SMD:R_2512_6332Metric", drops[0], 180.34,
                   "Total bridge current shunt (D-012)", value="20m 2W")
    shunt.fpos = (-2.54, -1.27, "right")
    tp = net_tie(sh, "NT407", 88.9, 172.72, "SHUNT_COM", "IST_P", "Kelvin tap on R407, bridge side")
    tn = net_tie(sh, "NT408", 88.9, 187.96, "GND", "IST_N", "Kelvin tap on R407, ground side")
    sh.path("SHUNT_COM", [(drops[0], COMMON), (drops[2], COMMON)])
    sh.path("SHUNT_COM", [(drops[0], COMMON), (drops[0], 172.72), shunt["1"]])
    sh.path("SHUNT_COM", [(drops[0], 172.72), tp["1"]])
    sh.label("SHUNT_COM", (66.04, COMMON), (1, 0))
    sh.path("GND", [shunt["2"], (drops[0], 187.96), tn["1"]])
    sh.path("GND", [(drops[0], 187.96), (drops[0], 193.04)])
    sh.label("GND", (drops[0], 193.04), (0, 1))
    sh.note(17.78, 200.66, ["Each phase current crosses its own shunt, then R407. R407 lifts the", "phase amplifiers' common mode by 0.1 V at 5 A."])

    sh.box(124.46, 152.4, 251.46, 213.36, "Motor, with optional chokes")
    for i, phase in enumerate("CBA"):
        y = 167.64 + 17.78 * i
        left, right = (142.24, y), (172.72, y)
        link = active(sh, f"R{406 - i}", "HoT2512D-3W-0R", "Device:R", "Resistor_SMD:R_2512_6332Metric", 157.48, y,
                      f"Phase {phase} link. Remove it to fit L{403 - i} (D-047)", rot=90, value="0R 70A")
        link.fpos = (0, 2.54, None)
        choke = active(sh, f"L{403 - i}", "TMPC1265HP-330MG-D", "Device:L", "e-foc-g474:L_TAI-TECH_TMPC1265_HandSolder", 157.48, y - 5.08,
                       f"Phase {phase} choke for a motor with a low inductance (D-047)", rot=90, value="33u 8A")
        choke.fpos = (0, -5.08, None)
        a, b = (choke["1"], choke["2"]) if choke["1"].x < choke["2"].x else (choke["2"], choke["1"])
        c, d = (link["1"], link["2"]) if link["1"].x < link["2"].x else (link["2"], link["1"])
        sh.path(f"PH_{phase}", [left, (147.32, y), c])
        sh.path(f"PH_{phase}", [(147.32, y), (147.32, y - 5.08), a])
        sh.path(f"MOT_{phase}", [d, (167.64, y), right])
        sh.path(f"MOT_{phase}", [b, (167.64, y - 5.08), (167.64, y)])
        sh.label(f"PH_{phase}", left, (-1, 0))
        sh.label(f"MOT_{phase}", right, (1, 0))
    j = active(sh, "J401", "DB128V-5.08-3P-GN-S", "Connector:Screw_Terminal_01x03",
               "TerminalBlock_CUI:TerminalBlock_CUI_TB007-508-03_1x03_P5.08mm_Horizontal", 218.44, 182.88,
               "Motor phases; A is next to the supply terminal (D-046)", value="Motor")
    j.fpos = (-1.27, -8.89, "left")
    sh.nets(j, {"1": "MOT_C", "2": "MOT_B", "3": "MOT_A"})
    sh.note(182.88, 200.66, ["The links are fitted, the chokes are not. To use the", "chokes, remove all three links first. The chokes", "stand on the bottom (D-047)."])

    sh.box(12.7, 218.44, 251.46, 284.48, "Notes and test points")
    sh.note(17.78, 226.06, [
        "FETs: junction temperature from S2, on 6 cm2 of 70 um copper. This board has 35 um: bring-up decides.",
        "Gates (D-031): 150 ohm on, about 20 ohm off, 1 nF gate to source, snubber fitted. U301 allows 2 V/ns on PHx. S2 checks both edges and the held-off FET.",
        "Layout: at most 8 nH in each leg's loop, without the parts (S2). Its bypass pair closes the loop on SHUNT_COM, not GND: R407 is too far away (D-035). Gate loops return on the PHx or SRCx pin, not on GND."])
    test_points(sh, 27.94, 266.7, 401, ["PH_A", "PH_B", "PH_C", "SRC_A", "SRC_B", "SRC_C", "SHUNT_COM", "GND", "GND"], pitch=22.86)
    classes(sh, 262.89, 160.02, 13, {
        "PWR_5A_90V": ["PH_A", "PH_B", "PH_C", "MOT_A", "MOT_B", "MOT_C"], "PWR_5A": ["SRC_A", "SRC_B", "SRC_C", "SHUNT_COM"],
        "SIGNAL_90V": ["GHG_A", "GHG_B", "GHG_C", "GHG_A_OFF", "GHG_B_OFF", "GHG_C_OFF", "SNUB_A", "SNUB_B", "SNUB_C"], "SIGNAL": ["GLG_A", "GLG_B", "GLG_C", "GLG_A_OFF", "GLG_B_OFF", "GLG_C_OFF"]})
    return sh
