"""Sheet 2: 12 V, 5 V, 3.3 V and the analog supply (D-005, D-006, D-024)."""
from parts import C, R, active, classes, test_points
from sch import Sheet


def buck12(sh):
    sh.box(15.24, 20.32, 208.28, 134.62, "VBUS to 12 V, 1 A (LMR38010, 400 kHz)")
    u = active(sh, "U201", "LMR38010SDDAR", "e-foc-g474:LMR38010SDDA",
               "e-foc-g474:HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm_ThermalVias0.3mm", 101.6, 63.5,
               "50 V to 12 V buck, 85 V abs. max. (D-005)")
    u.fpos = (-10.16, -15.24, "left")
    top = 43.18
    c1 = C(sh, "C201", "2.2u_1206_100V_X7R", 25.4, 53.34, "VBUS", "GND", "Input, with C202 and C203 (4.7 uF minimum)")
    c2 = C(sh, "C202", "2.2u_1206_100V_X7R", 41.91, 53.34, "VBUS", "GND", "Input, with C201 and C203")
    c3 = C(sh, "C203", "2.2u_1206_100V_X7R", 58.42, 53.34, "VBUS", "GND", "Input, with C201 and C202")
    c4 = C(sh, "C204", "100n_0603_100V_X7R", 25.4, 78.74, "VBUS", "GND", "Input HF bypass, at the VIN and GND pins")
    r1 = R(sh, "R201", "200k", 74.93, 53.34, "VBUS", "BUCK12_EN", "Start threshold, top")
    r2 = R(sh, "R202", "18k", 74.93, 73.66, "BUCK12_EN", "GND", "Start threshold, bottom: 15.1 V typical")
    sh.rail("VBUS", top, [c1["1"], c2["1"], c3["1"], r1["1"], u["3"]], tap=(25.4, (0, -1)))
    sh.rail("GND", 62.23, [c1["2"], c2["2"], c3["2"]], tap=(41.91, (0, 1)))
    sh.rail("BUCK12_EN", 63.5, [r1["2"], r2["1"], u["2"]])
    sh.label("BUCK12_EN", (76.2, 63.5), (1, 0))
    r3 = R(sh, "R203", "68k", 88.9, 90.17, "BUCK12_RT", "GND", "388 kHz by the data sheet's equation 2 (64.9k gives 400 kHz)")
    sh.path("BUCK12_RT", [u["4"], r3["1"]])
    sh.label("BUCK12_RT", (88.9, 82.55), (-1, 0))
    sh.rail("GND", 82.55, [u["1"], u["9"]], tap=(101.6, (0, 1)))
    boot = C(sh, "C205", "100n_0603_50V_X7R", 132.08, 59.69, "BUCK12_BOOT", "BUCK12_SW", "Bootstrap")
    boot.fpos = (3.05, -2.54, "left")
    ind = active(sh, "L201", "FNR8040S680MT", "Device:L", "Inductor_SMD:L_Changjiang_FNR8040S", 153.67, 63.5,
                 "12 V buck inductor: 1.5 A saturation, 0.35 A peak in use", rot=90, value="68u 1.4A")
    ind.fpos = (-5.08, -7.62, "left")
    sh.rail("BUCK12_BOOT", 55.88, [u["7"], boot["1"]])
    sh.label("BUCK12_BOOT", (115.57, 55.88), (1, 0))
    sh.rail("BUCK12_SW", 63.5, [u["8"], boot["2"], ind["1"]])
    sh.label("BUCK12_SW", (138.43, 63.5), (1, 0))
    r4 = R(sh, "R204", "100k", 165.1, 72.39, "+12V", "BUCK12_FB", "Feedback, top")
    r5 = R(sh, "R205", "9.1k", 165.1, 90.17, "BUCK12_FB", "GND", "Feedback, bottom: 12.0 V from a 1.0 V reference")
    fb = 81.28
    sh.path("BUCK12_FB", [u["5"], (134.62, 68.58), (134.62, fb), (165.1, fb)])
    sh.path("BUCK12_FB", [r4["2"], (165.1, fb), r5["1"]])
    sh.label("BUCK12_FB", (137.16, fb), (1, 0))
    c6 = C(sh, "C206", "22u_1206_25V_X5R", 179.07, 72.39, "+12V", "GND", "Output (22 uF nominal in the data sheet)")
    c7 = C(sh, "C207", "22u_1206_25V_X5R", 194.31, 72.39, "+12V", "GND", "Output, for the capacitance lost at 12 V bias")
    sh.rail("+12V", 63.5, [ind["2"], r4["1"], c6["1"], c7["1"]], tap=(194.31, (0, -1)))
    sh.rail("GND", 81.28, [c6["2"], c7["2"]], tap=(186.69, (0, 1)))
    sh.net(u["6"], "PGOOD_12V")
    R(sh, "R206", "10k", 180.34, 97.79, "+3V3", "PGOOD_12V", "Pull-up: the power-good output is an open drain (D-029)")
    sh.note(20.32, 105.41, [
        "Values: TI SNVSC73B Table 9-1, 48 V to 12 V row. Load: S0.",
        "R201, R202: starts between 13.3 V and 17.0 V, so before the firmware's 18 V limit (HW-PWR-006).",
        "L201: Isat 1.5 A max. drop 30 % (FNR series data sheet). The switch limits at 1.3 A to 1.9 A, so it can saturate",
        "in a short. S3 checks that fault. PGOOD_12V low, under about 11 V: TIM1 break on PB12 (D-029).",
        "Layout: C204 at pins 3 and 1; the SW copper small; the pad's vias to the bottom ground."])


def buck5(sh):
    sh.box(213.36, 20.32, 405.13, 134.62, "12 V to 5 V, 2 A (TPS54202, 500 kHz)")
    u = active(sh, "U202", "TPS54202DDCR", "Regulator_Switching:TPS54202DDC", "Package_TO_SOT_SMD:SOT-23-6", 279.4, 63.5,
               "12 V to 5 V buck (D-006)")
    u.fpos = (-10.16, -10.16, "left")
    ytop = 60.96
    c1 = C(sh, "C211", "10u_0805_25V_X5R", 226.06, 71.12, "+12V", "GND", "Input")
    c2 = C(sh, "C212", "100n_0603_50V_X7R", 243.84, 71.12, "+12V", "GND", "Input HF bypass, at the pins")
    sh.rail("+12V", ytop, [c1["1"], c2["1"], u["3"]], tap=(226.06, (0, -1)))
    sh.rail("GND", 80.01, [c1["2"], c2["2"]], tap=(234.95, (0, 1)))
    sh.net(u["1"], "GND")
    sh.nc(u["5"])
    boot = C(sh, "C213", "100n_0603_50V_X7R", 304.8, 59.69, "BUCK5_BOOT", "BUCK5_SW", "Bootstrap")
    boot.fpos = (3.05, -2.54, "left")
    sh.path("BUCK5_BOOT", [u["6"], (292.1, 60.96), (292.1, 53.34), (304.8, 53.34), boot["1"]])
    sh.label("BUCK5_BOOT", (292.1, 53.34), (1, 0))
    ind = active(sh, "L202", "FNR5040S150MT", "Device:L", "Inductor_SMD:L_Changjiang_FNR5040S", 330.2, 63.5,
                 "5 V buck inductor", rot=90, value="15u 2A")
    ind.fpos = (-5.08, -5.08, "left")
    sh.rail("BUCK5_SW", 63.5, [u["2"], boot["2"], ind["1"]])
    sh.label("BUCK5_SW", (312.42, 63.5), (1, 0))
    fb = 81.28
    r1 = R(sh, "R211", "75k", 342.9, 72.39, "+5V", "BUCK5_FB", "Feedback, top")
    r2 = R(sh, "R212", "10k", 342.9, 90.17, "BUCK5_FB", "GND", "Feedback, bottom: 5.07 V from a 0.596 V reference")
    cf = C(sh, "C214", "100p_0603_50V_C0G", 356.87, 72.39, "+5V", "BUCK5_FB", "Feed-forward, in parallel with R211")
    sh.path("BUCK5_FB", [u["4"], (292.1, 66.04), (292.1, fb), (356.87, fb), cf["2"]])
    sh.path("BUCK5_FB", [r1["2"], (342.9, fb), r2["1"]])
    sh.label("BUCK5_FB", (293.37, fb), (1, 0))
    c3 = C(sh, "C215", "22u_1206_25V_X5R", 373.38, 72.39, "+5V", "GND", "Output")
    c4 = C(sh, "C216", "22u_1206_25V_X5R", 388.62, 72.39, "+5V", "GND", "Output")
    sh.rail("+5V", 63.5, [ind["2"], r1["1"], cf["1"], c3["1"], c4["1"]], tap=(388.62, (0, -1)))
    sh.rail("GND", 81.28, [c3["2"], c4["2"]], tap=(381.0, (0, 1)))
    sh.note(218.44, 105.41, [
        "Values: TI TPS54202 data sheet, 5 V design. Load: S0. EN is open: the internal pull-up starts U202 with +12V.",
        "L202: Isat 2.0 A max. The switch limits at 2.5 A to 3.9 A, so it can saturate in a short. S3 checks that fault.",
        "R211, R212: 5.07 V keeps the encoder and U203 supplied after the drops of F801 and the copper."])


def ldo(sh):
    sh.box(15.24, 139.7, 208.28, 210.82, "5 V to 3.3 V (AMS1117) and the analog supply")
    u = active(sh, "U203", "AMS1117-3.3", "Regulator_Linear:AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", 63.5,
               160.02, "5 V to 3.3 V LDO (D-006)")
    u.fpos = (-7.62, -7.62, "left")
    c1 = C(sh, "C221", "10u_0805_25V_X5R", 38.1, 168.91, "+5V", "GND", "Input")
    c2 = active(sh, "C222", "TAJA226K010RNJ", "Device:C_Polarized", "Capacitor_Tantalum_SMD:CP_EIA-3216-18_Kemet-A", 88.9, 168.91,
                "Output: U203's data sheet asks for 22 uF of tantalum; its ESR keeps the loop stable (D-034)", value="22u 10V Ta")
    c2.fpos = (3.05, -1.27, "left")
    sh.rail("+5V", 160.02, [c1["1"], u["3"]], tap=(38.1, (0, -1)))
    sh.rail("+3V3", 160.02, [u["2"], c2["1"]], tap=(99.06, (0, -1)))
    sh.rail("GND", 177.8, [c1["2"], u["1"], c2["2"]], tap=(63.5, (0, 1)))
    r1 = R(sh, "R221", "10", 121.92, 160.02, "+5V", "REF_IN", "With C224, keeps U202's ripple out of U204, which passes it (D-039)", rot=90)
    c4 = C(sh, "C224", "10u_0603_10V_X5R", 134.62, 168.91, "REF_IN", "GND", "Input filter with R221")
    v = active(sh, "U204", "REF3033AIDBZR", "Reference_Voltage:REF3033", "Package_TO_SOT_SMD:SOT-23", 152.4, 167.64,
               "3.3 V reference: supplies VDDA and VREF+ (D-039)")
    v.fpos = (2.54, 7.62, "left")
    r2 = R(sh, "R222", "10", 172.72, 171.45, "VDDA", "REF_DAMP", "Damps U204's output with its ceramics (S3)")
    c3 = C(sh, "C223", "10u_0603_10V_X5R", 172.72, 184.15, "REF_DAMP", "GND", "Analog supply bulk, behind R222")
    sh.rail("+5V", 160.02, [r1["1"]], tap=(111.76, (0, -1)))
    sh.rail("REF_IN", 160.02, [r1["2"], c4["1"], v["1"]])
    sh.label("REF_IN", (137.16, 160.02), (1, 0))
    sh.rail("VDDA", 167.64, [v["2"], r2["1"]], tap=(165.1, (0, -1)))
    sh.path("REF_DAMP", [r2["2"], c3["1"]])
    sh.label("REF_DAMP", (172.72, 177.8), (1, 0))
    sh.rail("GND", 177.8, [c4["2"], v["3"]], tap=(149.86, (0, 1)))
    for net, x in (("+12V", 180.34), ("+5V", 191.77), ("REF_IN", 203.2)):
        sh.flag(net, (x, 160.02))
    sh.note(20.32, 191.77, [
        "U203: loss in S0. C222 is tantalum, as its data sheet asks (D-034).",
        "VDDA is also VREF+ and the reference of the current sensing, so ADC readings track it. U204 sets both.",
        "U204 gives 25 mA at most (SBVS032F); S0 adds up the load. VDDA and +3V3 may rise in any order (DS12288 3.11.1).",
        "Ceramics straight on VDDA: 2.3 uF. More of them need R222's damping again (S3)."])


def build(project, values):
    sh = Sheet(project, 2, "rails", "Supplies: 12 V, 5 V, 3.3 V, VDDA")
    sh.desc = ["VBUS to 12 V: LMR38010 buck", "12 V to 5 V: TPS54202 buck", "5 V to 3.3 V: AMS1117; VDDA from a REF3033 reference"]
    buck12(sh)
    buck5(sh)
    ldo(sh)
    sh.box(15.24, 215.9, 208.28, 251.46, "Test points")
    test_points(sh, 27.94, 238.76, 201, ["+12V", "+5V", "+3V3", "VDDA", "BUCK12_SW", "BUCK5_SW", "GND", "GND", "PGOOD_12V"], pitch=20.32)
    classes(sh, 220.98, 149.86, 9, {
        "PWR_1A": ["+12V", "+5V", "+3V3", "BUCK5_SW"], "PWR_1A_90V": ["BUCK12_SW"], "PWR_0p5A": ["VDDA"],
        "SIGNAL_90V": ["BUCK12_BOOT", "BUCK12_EN"], "SIGNAL": ["BUCK5_BOOT", "PGOOD_12V", "REF_IN", "REF_DAMP"],
        "ANALOG": ["BUCK12_FB", "BUCK12_RT", "BUCK5_FB"]})
    return sh
