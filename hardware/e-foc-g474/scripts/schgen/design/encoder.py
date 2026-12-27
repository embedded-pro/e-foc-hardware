"""Sheet 8: encoder or Hall input (D-014, HW-SNS-003, HW-SNS-004)."""
from parts import C, R, active, classes, test_points
from sch import Sheet

INV = ("74LVC14APW,118", "74xx:74HC14", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm")


def build(project, values):
    sh = Sheet(project, 8, "encoder", "Encoder and Hall input")
    sh.desc = ["A, B, Z or three Halls, 5 V or open collector", "Resettable fuse, ESD clamp, RC filter", "74LVC14 Schmitt buffer to 3.3 V"]
    sh.box(15.24, 20.32, 405.13, 165.1, "Encoder input")
    j = active(sh, "J801", "XY308-2.54-5P", "Connector:Screw_Terminal_01x05", "TerminalBlock:TerminalBlock_Xinya_XY308-2.54-5P_1x05_P2.54mm_Horizontal",
               30.48, 88.9, "Encoder: 1 Z, 2 B, 3 A, 4 +5 V, 5 GND (D-048)", value="Encoder", rot=180)
    j.fpos = (-5.08, -11.43, "left")
    sh.path("GND", [j["5"], (50.8, 83.82), (50.8, 99.06)])
    sh.label("GND", (50.8, 99.06), (0, 1))
    sh.nets(j, {"4": "ENC_5V", "3": "ENC_A_C", "2": "ENC_B_C", "1": "ENC_Z_C"})

    f = active(sh, "F801", "SMD0603P035TF", "Device:Polyfuse", "Fuse:Fuse_0603_1608Metric", 60.96, 43.18,
               "Encoder supply: holds 350 mA at 25 C, 200 mA at 70 C beside the bridge (D-065)", rot=90, value="350 mA")
    f.fpos = (-5.08, -6.35, "left")
    c1 = C(sh, "C801", "10u_0805_25V_X5R", 81.28, 53.34, "ENC_5V", "GND", "Encoder supply bulk")
    c2 = C(sh, "C802", "100n_0603_50V_X7R", 99.06, 53.34, "ENC_5V", "GND", "D801 clamp rail bypass")
    sh.net(f["1"], "+5V")
    sh.rail("GND", 60.96, [c1["2"], c2["2"]], tap=(90.17, (0, 1)))
    esd = active(sh, "D801", "SRV05-4-P-T7", "Power_Protection:SRV05-4", "Package_TO_SOT_SMD:SOT-23-6", 81.28, 101.6,
                 "Encoder ESD clamp (D-014)", value="SRV05-4")
    esd.fpos = (2.54, -16.51, "left")
    sh.nets(esd, {"1": "ENC_Z_C", "3": None, "4": "ENC_A_C", "6": "ENC_B_C", "5": "ENC_5V", "2": "GND"})

    pulls = []
    for i, (ch, y, g1, g2) in enumerate((("A", 78.74, ("1", "2", 1), ("3", "4", 2)), ("B", 106.68, ("5", "6", 3), ("9", "8", 4)),
                                         ("Z", 134.62, ("11", "10", 5), ("13", "12", 6)))):
        d = 811 + 10 * i
        raw, flt, inv = f"ENC_{ch}_C", f"ENC_{ch}_F", f"ENC_{ch}_N"
        rp = R(sh, f"R{d}", "1k", 144.78, y - 10.16, "ENC_5V", raw, "Pull-up for open-collector outputs")
        rs = R(sh, f"R{d + 1}", "100", 172.72, y, raw, flt, "Filter and series protection", rot=90)
        cf = C(sh, f"C{d}", "100p_0603_50V_C0G", 194.31, y + 7.62, flt, "GND", "Filter, 10 ns")
        sh.rail(raw, y, [rp["2"], rs["1"]], label="left", ext=2.54)
        a = active(sh, "U801", INV[0], INV[1], INV[2], 233.68, y, "Schmitt buffer, 5 V-tolerant inputs", unit=g1[2], value="74LVC14A")
        b = active(sh, "U801", INV[0], INV[1], INV[2], 281.94, y, "Schmitt buffer, 5 V-tolerant inputs", unit=g2[2], value="74LVC14A")
        a.fpos = b.fpos = (-3.81, -7.62, "left")
        sh.rail(flt, y, [rs["2"], cf["1"], a[g1[0]]])
        sh.label(flt, (200.66, y), (1, 0))
        sh.rail(inv, y, [a[g1[1]], b[g2[0]]])
        sh.label(inv, (250.19, y), (1, 0))
        sh.rail(f"ENC_{ch}", y, [b[g2[1]]], label="right", ext=5.08)
        pulls.append(rp)
    sh.rail("ENC_5V", 43.18, [f["2"], c1["1"], c2["1"]], label="right", ext=5.08)
    p = active(sh, "U801", INV[0], INV[1], INV[2], 345.44, 101.6, "Supply pins", unit=7, value="74LVC14A")
    p.fpos = (6.35, -1.27, "left")
    c3 = C(sh, "C803", "100n_0603_50V_X7R", 375.92, 101.6, "+3V3", "GND", "U801 supply bypass, at pins 14 and 7")
    sh.rail("+3V3", 83.82, [p["14"], c3["1"]], tap=(360.68, (0, -1)))
    sh.rail("GND", 119.38, [p["7"], c3["2"]], tap=(360.68, (0, 1)))
    sh.flag("ENC_5V", (124.46, 43.18))
    sh.note(20.32, 148.59, [
        "F801: S0 checks its hold current and drop when hot (D-065). A hard short still dips +5V, so the MCU resets and the FETs go off.",
        "D801 clamps to ENC_5V, after the fuse, so a surge cannot reach +5V.",
        "Two inversions per channel keep the signal's polarity. U801 runs from +3V3 and takes 5 V inputs. Hall sensors use the same three inputs."])
    sh.box(15.24, 170.18, 205.74, 213.36, "Test points")
    test_points(sh, 27.94, 198.12, 801, ["ENC_5V", "ENC_A", "ENC_B", "ENC_Z", "GND"], pitch=22.86)
    classes(sh, 220.98, 175.26, 8, {
        "PWR_0p5A": ["ENC_5V"],
        "SIGNAL": [f"ENC_{c}{s}" for c in "ABZ" for s in ("_C", "_F", "_N", "")]})
    return sh
