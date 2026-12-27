"""Sheet 3: DRV8300D gate driver, bootstrap circuit, safe-state pull-downs (D-036, HW-DRV-004)."""
from parts import C, R, active, classes, test_points
from sch import Sheet

PWM = ["PWM_A_H", "PWM_A_L", "PWM_B_H", "PWM_B_L", "PWM_C_H", "PWM_C_L"]


def build(project, values):
    sh = Sheet(project, 3, "driver", "Gate driver")
    sh.desc = ["DRV8300D three-phase driver, 12 V gate drive", "Fits JSMSEMI's and TI's DRV8300DPWR",
               "PWM inputs pulled down: FETs off in reset"]

    sh.box(15.24, 20.32, 251.46, 144.78, "Three-phase gate driver")
    u = active(sh, "U301", "DRV8300DPWR-JSM", "e-foc-g474:DRV8300DPW", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm", 134.62, 81.28,
               "Gate driver: 1.2 A source, 1.5 A sink, shoot-through lock-out (D-036)")
    u.fpos = (-26.67, 34.29, "left")
    # Leg A is on the driver's channel C and leg C on its channel A: the outputs then stand in the order of the legs (D-054)
    sh.nets(u, dict(zip(("3", "6", "2", "5", "1", "4"), PWM)))
    c1 = C(sh, "C301", "22u_1206_25V_X5R", 31.75, 58.42, "+12V", "GND", "GVDD bulk: recharges the bootstrap capacitors")
    c2 = C(sh, "C302", "1u_0603_50V_X5R", 50.8, 58.42, "+12V", "GND", "GVDD bypass, at pins 7 and 8")
    rb = R(sh, "R307", "10", 213.36, 46.99, "+12V", "VBOOT", "Limits the first charge of the bootstrap capacitors (D-036)")
    sh.rail("+12V", 40.64, [c1["1"], c2["1"], u["7"], rb["1"]], tap=(31.75, (0, -1)))
    anodes = []
    sh.rail("GND", 68.58, [c1["2"], c2["2"]], tap=(41.91, (0, 1)))
    sh.net(u["8"], "GND")
    for i, (phase, bst, sw, gh, gl) in enumerate((("A", "14", "12", "13", "9"), ("B", "17", "15", "16", "10"),
                                                 ("C", "20", "18", "19", "11"))):
        b, s = u[bst], u[sw]
        cap = C(sh, f"C{311 + i}", "100n_0603_50V_X7R", 177.8, b.y + 3.81, f"BST_{phase}", f"PH_{phase}",
                f"Phase {phase} bootstrap: 37 nC of gate charge moves it by 0.4 V")
        db = active(sh, f"D{311 + i}", "1N4148WS", "Device:D", "Diode_SMD:D_SOD-323", 200.66, b.y,
                    f"Phase {phase} bootstrap diode: the one in U301 can have 300 Ohm (D-036)")
        db.fpos = (-3.81, -2.54, "left")
        db.hide_value = True
        anodes.append(db["2"])
        sh.rail(f"BST_{phase}", b.y, [b, cap["1"], db["1"]])
        sh.label(f"BST_{phase}", (152.4, b.y), (1, 0))
        sh.rail(f"PH_{phase}", s.y, [s, cap["2"]], label="right", ext=15.24)
        sh.nets(u, {gh: f"GH_{phase}", gl: f"GL_{phase}"})
    sh.vrail("VBOOT", 213.36, [rb["2"], *anodes])
    sh.path("VBOOT", [(213.36, 68.58), (215.9, 68.58)])
    sh.label("VBOOT", (215.9, 68.58), (1, 0))
    sh.note(20.32, 123.19, [
        "Leg A is on the driver's channel C and leg C on channel A: the outputs stand in the order of the legs (D-054).",
        "Dead time: the driver adds 200 ns of its own to the firmware's. Measure the total again at bring-up (D-036).",
        "Bootstrap: 100 nF, above the data sheet's minimum for 37 nC (FET and its 1 nF). The high side cannot stay on at 100 %: the firmware's 95 % limit recharges it.",
        "D311 to D313 and R307 recharge the capacitors in the 0.55 us that 95 % at 40 kHz leaves. JSMSEMI's inner diodes cannot; TI's can, and the parts do no harm there.",
        "PHx slew: 50 V/ns maximum for JSMSEMI's driver, 2 V/ns for TI's. The gate networks on sheet 4 set it (D-031); S2 checks it."])

    sh.box(15.24, 152.4, 251.46, 198.12, "Safe state: all six FETs off while the MCU is in reset, unpowered or not programmed (HW-DRV-004)")
    pulls = [R(sh, f"R{301 + i}", "10k", 36.83 + 33.02 * i, 176.53, net, "GND", f"{net} pull-down") for i, net in enumerate(PWM)]
    sh.rail("GND", 184.15, [p["2"] for p in pulls], tap=(119.38, (0, 1)))

    sh.box(15.24, 205.74, 251.46, 243.84, "Test points")
    test_points(sh, 27.94, 229.87, 301, PWM + ["GH_A", "GL_A", "GH_B", "GL_B", "GH_C", "GL_C", "BST_A", "GND"], pitch=15.24)
    classes(sh, 270.51, 33.02, 14, {
        "SIGNAL_90V": ["BST_A", "BST_B", "BST_C", "GH_A", "GH_B", "GH_C"], "SIGNAL": ["GL_A", "GL_B", "GL_C", "VBOOT"] + PWM})
    return sh
