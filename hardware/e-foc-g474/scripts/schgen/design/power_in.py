"""Sheet 1: bus input, fuse, reverse polarity, surge clamp, bulk (D-007, D-008, D-010, D-020)."""
from parts import C, R, active, classes, test_points
from sch import Sheet


def build(project, values):
    sh = Sheet(project, 1, "power_in", "Power entry and protection")
    sh.desc = ["18 V to 50 V input, 10 A fuse", "Reverse polarity: two P-FETs in parallel", "SMDJ51A clamp, 220 uF polymer bulk"]

    sh.box(15.24, 20.32, 251.46, 129.54, "Bus input: fuse, reverse polarity, clamp, bulk")
    y = 53.34
    j = active(sh, "J101", "DB128V-5.08-2P-GN-S", "Connector:Screw_Terminal_01x02",
               "TerminalBlock_CUI:TerminalBlock_CUI_TB007-508-02_1x02_P5.08mm_Horizontal", 27.94, y,
               "Bus input: pin 1 +18 V to +50 V, pin 2 GND (maxon's order, D-048)", rot=180, mirror="x", value="18-50 V in")
    j.fpos = (-5.08, 5.08, "left")
    f = active(sh, "F101", "0458010.DR", "Device:Fuse", "Fuse:Fuse_1206_3216Metric", 48.26, y,
               "Bus fuse, fast, breaks 50 A at 63 V DC (D-010)", rot=90, value="10 A 63 V")
    f.fpos = (-5.08, -5.08, "left")
    sh.path("VIN", [j["1"], f["1"]])
    sh.label("VIN", (35.56, y), (1, 0))
    sh.net(j["2"], "GND")

    q1 = active(sh, "Q101", "KIA35P10AD", "Transistor_FET:Q_PMOS_GDS", "Package_TO_SOT_SMD:TO-252-2", 78.74, y + 2.54,
                "Reverse polarity, high side: drain to the input, source to VBUS (D-008)", rot=90)
    q2 = active(sh, "Q102", "KIA35P10AD", "Transistor_FET:Q_PMOS_GDS", "Package_TO_SOT_SMD:TO-252-2", 78.74, y + 27.94,
                "In parallel with Q101 (D-008)", rot=90)
    q1.fpos = (-7.62, -10.16, "left")
    q2.fpos = (-7.62, -10.16, "left")
    sh.path("VIN_F", [f["2"], (68.58, y), q1["2"]])
    sh.path("VIN_F", [(68.58, y), (68.58, y + 25.4), q2["2"]])
    sh.label("VIN_F", (55.88, y), (1, 0))
    gate = y + 15.24
    sh.path("PFET_G", [q1["1"], (78.74, gate), (109.22, gate)])
    sh.path("PFET_G", [q2["1"], (78.74, y + 38.1), (96.52, y + 38.1), (96.52, gate)])
    sh.label("PFET_G", (81.28, gate), (1, 0))
    z = active(sh, "D102", "BZT52C12", "Device:D_Zener", "Diode_SMD:D_SOD-123", 109.22, y + 7.62,
               "Holds the P-FETs' gate-source voltage at 12 V (abs. max. 20 V)", rot=270, value="12 V")
    r = R(sh, "R101", "47k", 109.22, y + 24.13, "PFET_G", "GND", "Gate pull-down: 0.8 mA through D102 at 50 V")
    z.fpos = (2.54, -1.27, "left")
    sh.path("VBUS", [q2["3"], (88.9, y + 25.4), (88.9, y)])

    sh.box(256.54, 121.92, 406.4, 213.36, "Reverse-current blocker (D-032)")
    b = active(sh, "Q103", "MMBT5401(RANGE:200-300)", "Transistor_BJT:MMBT3906", "Package_TO_SOT_SMD:SOT-23", 340.36, 152.4,
               "Shorts the P-FETs' gate to source when VBUS drives a strong current back into the input (D-032)", mirror="x", value="MMBT5401")
    b.fpos = (5.08, -1.27, "left")
    sh.net(b["2"], "VBUS")
    sh.net(b["1"], "BLK_B")
    rc = R(sh, "R104", "22", 342.9, 170.18, "BLK_C", "PFET_G", "Holds Q103's current under 0.6 A")
    sh.link(b["3"], rc["1"], "BLK_C")
    sh.label("BLK_C", (342.9, 161.29), (1, 0))
    R(sh, "R102", "100k", 279.4, 152.4, "VIN_F", "BLK_B", "Q103's base: 0.5 mA from a reversed 50 V supply")
    cs = C(sh, "C103", "1n_0603_200V_X7R", 304.8, 147.32, "VIN_F", "BLK_S", "Makes Q103 act in under 1 us; sees 100 V")
    rs = R(sh, "R103", "100", 304.8, 162.56, "BLK_S", "BLK_B", "Limits the base current from C103")
    sh.link(cs["2"], rs["1"], "BLK_S")
    sh.label("BLK_S", (304.8, 154.94), (1, 0))
    sh.note(261.62, 190.5, [
        "After switch-off VBUS keeps the P-FETs' gates charged for up to 15 s. A supply",
        "connected backwards in that time would drive 350 A through them (S1).",
        "Q103 sees VIN_F fall 0.6 V below VBUS, about 30 A, and turns both FETs off.",
        "Braking current stays far below that."])

    tvs = active(sh, "D101", "SMDJ51A", "Device:D_Zener", "Diode_SMD:D_SMC", 135.89, y + 12.7,
                 "Bus clamp, 3 kW: 82.4 V at 36.4 A (D-007)", rot=270)
    tvs.fpos = (2.54, -1.27, "left")
    bulk = active(sh, "C101", "PA80V220M12X17", "Device:C_Polarized", "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm", 161.29,
                  y + 12.7, "Bus bulk, polymer: 20 mOhm, 4.1 A at 100 kHz (D-020)", value="220u 80V")
    bulk.fpos = (3.05, -1.27, "left")
    hf = C(sh, "C102", "2.2u_1206_100V_X7R", 186.69, y + 12.7, "VBUS", "GND", "Bus HF bypass at the bulk capacitor")
    sh.rail("VBUS", y, [q1["3"], (88.9, y), z["1"], tvs["1"], bulk["1"], hf["1"]], tap=(204.47, (0, -1)))
    sh.path("PFET_G", [z["2"], (109.22, gate), r["1"]])
    sh.rail("GND", y + 27.94, [r["2"], tvs["2"], bulk["2"], hf["2"]], tap=(204.47, (0, 1)))
    sh.flag("VBUS", (223.52, y))
    sh.flag("GND", (238.76, y))

    sh.note(20.32, 102.87, [
        "F101: 7.5 A after 25 % derating, against 4.3 A of bus current (S0). The source must not deliver more than 50 A into a short.",
        "Q101, Q102: a reversed supply leaves the gates at the sources' potential, so both FETs block. Q103 covers a bus that is still charged.",
        "They pass current both ways, so braking current returns to the supply. 0.41 W each at 4.3 A, hot (S0).",
        "D101 stands after the FETs: a reversed supply does not see it. 56.7 V to 62.7 V breakdown; every part on VBUS is rated for its clamp.",
        "C101: 2.87 A ripple rating at 10 kHz to 100 kHz (0.7 x 4.1 A, data sheet). C102 and the bridge's ceramics carry the edges.",
        "Do not connect a live supply through less than 0.25 ohm: C101 then draws more than the P-FETs' 100 A each (S1, D-033)."])

    sh.box(15.24, 137.16, 251.46, 173.99, "Test points")
    test_points(sh, 30.48, 160.02, 101, ["VIN", "VIN_F", "VBUS", "PFET_G", "GND", "GND"], pitch=20.32)
    classes(sh, 270.51, 33.02, 12, {"PWR_5A_90V": ["VIN", "VIN_F", "VBUS"], "SIGNAL_90V": ["PFET_G", "BLK_B", "BLK_C", "BLK_S"], "GND": ["GND"]})
    return sh
