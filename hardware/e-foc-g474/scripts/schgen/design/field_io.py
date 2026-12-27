"""Sheet 10: digital inputs and outputs, analog inputs (D-049)."""
from parts import C, R, active, classes, test_points
from sch import Sheet

QUAD = ("TLV9064IPWR", "Amplifier_Operational:TLV9064", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm")
TERMINAL = "TerminalBlock:TerminalBlock_Xinya_XY308-2.54-{0}P_1x0{0}_P2.54mm_Horizontal"


def digital_input(sh, i, x, y):
    """Terminal at DIO<i>_T, MCU pin at DIN<i>: clamp, pull-down, series resistor, filter."""
    raw, pin, n = f"DIO{i}_T", f"DIN{i}", 1000 + 10 * i
    tvs = active(sh, f"D{n + 1}", "SMF36A", "Device:D_Zener", "Diode_SMD:D_SOD-123F", x, y + 7.62, "ESD and surge clamp at the terminal", rot=270)
    tvs.fpos = (2.54, -1.27, "left")
    pull = R(sh, f"R{n + 1}", "100k", x + 20.32, y + 7.62, raw, "GND", "An open input reads 0")
    ser = R(sh, f"R{n + 2}", "18k", x + 38.1, y, raw, pin, "Limits the current into D1001: 1.8 mA at 36 V", rot=90)
    cap = C(sh, f"C{n + 1}", "1n_0603_50V_X7R", x + 53.34, y + 7.62, pin, "GND", "Filter, 18 us")
    sh.net(tvs["2"], "GND")
    sh.rail(raw, y, [tvs["1"], pull["1"], ser["1"]], label="left", ext=5.08)
    sh.rail(pin, y, [ser["2"], cap["1"]], label="right", ext=12.7)


def analog_input(sh, i, x, y, unit, pins):
    """Difference amplifier, gain 0.1 around VMID_IO: -10 V to +10 V gives 0.65 V to 2.65 V."""
    plus, minus, output = pins
    n = 1050 + 10 * i
    inn, inp, fbn, fbp, midn, midp, raw, out = (f"AI{i}_N", f"AI{i}_P", f"AI{i}_FBN", f"AI{i}_FBP", f"AI{i}_MIDN", f"AI{i}_MIDP", f"AI{i}_OUT", f"AIN{i}")
    u = active(sh, "U1001", QUAD[0], QUAD[1], QUAD[2], x, y, f"Analog input {i}: gain 0.1", unit=unit, mirror="x")
    u.fpos = (0, 6.35, "left")
    r1 = R(sh, f"R{n + 1}", "200k0.1", x - 25.4, y - 2.54, inn, fbn, "Gain; limits a fault to 0.2 mA at 36 V", rot=90)
    r2 = R(sh, f"R{n + 2}", "200k0.1", x - 25.4, y + 10.16, inp, fbp, "Gain; limits a fault to 0.2 mA at 36 V", rot=90)
    r3 = R(sh, f"R{n + 3}", "10k0.1", x - 7.62, y - 15.24, fbn, midn, "Gain: 20k from two of the same part", rot=90)
    r4 = R(sh, f"R{n + 4}", "10k0.1", x + 7.62, y - 15.24, midn, raw, "Gain: 20k from two of the same part", rot=90)
    c1 = C(sh, f"C{n + 1}", "470p_0603_100V_C0G", x, y - 27.94, fbn, raw, "Bandwidth: 17 kHz", rot=90)
    r5 = R(sh, f"R{n + 5}", "10k0.1", x - 12.7, y + 19.05, fbp, midp, "Offset to mid-supply")
    r6 = R(sh, f"R{n + 6}", "10k0.1", x - 12.7, y + 31.75, midp, "VMID_IO", "Offset to mid-supply")
    c2 = C(sh, f"C{n + 2}", "470p_0603_100V_C0G", x + 7.62, y + 24.13, fbp, "VMID_IO", "Matches the feedback capacitor")
    left, right = x - 15.24, x + 15.24
    sh.path(fbn, [r1["2"], (left, y - 2.54), u[minus]])
    sh.path(fbn, [(left, y - 2.54), (left, y - 15.24), r3["1"]])
    sh.path(fbn, [(left, y - 15.24), (left, y - 27.94), c1["1"]])
    sh.label(fbn, (x - 20.32, y - 2.54), (1, 0))
    sh.link(r3["2"], r4["1"], midn)
    sh.label(midn, (x, y - 15.24), (0, 1))
    sh.rail(fbp, y + 10.16, [r2["2"], r5["1"], c2["1"]])
    sh.path(fbp, [u[plus], (x - 10.16, y + 2.54), (x - 10.16, y + 10.16)])
    sh.label(fbp, (x - 8.89, y + 10.16), (1, 0))
    sh.link(r5["2"], r6["1"], midp)
    sh.label(midp, (x - 12.7, y + 25.4), (-1, 0))
    sh.rail("VMID_IO", y + 38.1, [r6["2"], c2["2"]], label="right", ext=5.08)
    ro = R(sh, f"R{n + 7}", "100", x + 27.94, y, raw, out, "Isolates the op-amp from the ADC's sampling capacitor", rot=90)
    co = C(sh, f"C{n + 3}", "470p_0603_100V_C0G", x + 38.1, y + 7.62, out, "GND", "ADC charge reservoir, at the MCU")
    sh.path(raw, [u[output], (right, y), ro["1"]])
    sh.path(raw, [(right, y), (right, y - 15.24), r4["2"]])
    sh.path(raw, [(right, y - 15.24), (right, y - 27.94), c1["2"]])
    sh.label(raw, (x + 15.875, y), (1, 0))
    sh.rail(out, y, [ro["2"], co["1"]], label="right", ext=7.62)


def build(project, values):
    sh = Sheet(project, 10, "field_io", "Field inputs and outputs")
    sh.desc = ["2 digital inputs, 2 inputs/outputs, up to 36 V", "Self-protected low-side switches", "2 differential analog inputs, +-10 V"]

    sh.box(12.7, 15.24, 226.06, 148.59, "Digital inputs: high from 2.4 V, up to 36 V")
    j = active(sh, "J1001", "XY308-2.54-6P", "Connector:Screw_Terminal_01x06", TERMINAL.format(6), 30.48, 78.74,
               "Digital I/O: 1 DI1, 2 DI2, 3 DIO3, 4 DIO4, 5 GND, 6 +5 V out (D-049)", value="Digital I/O", mirror="y")
    j.fpos = (-5.08, -13.97, "left")
    sh.nets(j, {"1": "DIO1_T", "2": "DIO2_T", "3": "DIO3_T", "4": "DIO4_T", "5": "GND"})
    sh.path("IO_5V", [j["6"], (50.8, 86.36)])
    sh.label("IO_5V", (50.8, 86.36), (1, 0))
    for i in range(4):
        digital_input(sh, i + 1, 76.2, 30.48 + 27.94 * i)
    d = active(sh, "D1001", "SRV05-4-P-T7", "Power_Protection:SRV05-4", "Package_TO_SOT_SMD:SOT-23-6", 187.96, 73.66,
               "Clamps the four MCU pins to +3V3", value="SRV05-4")
    d.fpos = (2.54, -16.51, "left")
    sh.nets(d, {"1": "DIN1", "3": "DIN2", "4": "DIN3", "6": "DIN4", "5": "+3V3", "2": "GND"})
    C(sh, "C1001", "100n_0603_50V_X7R", 187.96, 111.76, "+3V3", "GND", "D1001 clamp rail bypass")

    sh.box(231.14, 15.24, 405.13, 63.5, "Digital outputs: open drain, 0.5 A, up to 36 V")
    for i, x, unit, (gate, drain, source, second) in ((3, 271.78, 1, "2718"), (4, 351.79, 2, "4536")):
        q = active(sh, "Q1001", "NCV8402ADDR2G", "Transistor_FET:Q_Dual_NMOS_S1G1S2G2D2D2D1D1", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", x, 40.64,
                   f"Output {i}: limits its current and its temperature, clamps at 42 V", value="NCV8402AD", unit=unit)
        q.fpos = (6.35, 0, "left")
        r = R(sh, f"R{1000 + i}", "100k", x - 15.24, 48.26, f"DOUT{i}", "GND", "Off while the MCU is in reset")
        sh.rail(f"DOUT{i}", 40.64, [r["1"], q[gate]], label="left", ext=2.54)
        sh.net(q[source], "GND")
        sh.rail(f"DIO{i}_T", 33.02, [q[drain], q[second]], label="right", ext=5.08)

    sh.box(231.14, 67.31, 405.13, 95.25, "5 V for switches and sensors: 50 mA")
    f = active(sh, "F1001", "SMD0603P035TF", "Device:Polyfuse", "Fuse:Fuse_0603_1608Metric", 309.88, 78.74, "Opens on a short in the cable (D-065)", rot=90, value="350 mA")
    f.fpos = (-5.08, -6.35, "left")
    s = active(sh, "D1002", "1N5819WS", "Device:D_Schottky", "Diode_SMD:D_SOD-323", 337.82, 78.74, "Blocks a higher voltage on the terminal", rot=180)
    s.fpos = (-5.08, -6.35, "left")
    c = C(sh, "C1002", "100n_0603_50V_X7R", 363.22, 83.82, "IO_5V", "GND", "Bypass and ESD at the terminal")
    sh.net(f["1"], "+5V")
    sh.link(f["2"], s["2"], "IO_5V_F")
    sh.label("IO_5V_F", (320.04, 78.74), (0, 1))
    sh.rail("IO_5V", 78.74, [s["1"], c["1"]], label="right", ext=10.16)

    sh.box(12.7, 153.67, 294.64, 251.46, "Analog inputs: differential, -10 V to +10 V")
    k = active(sh, "J1002", "XY308-2.54-5P", "Connector:Screw_Terminal_01x05", TERMINAL.format(5), 30.48, 185.42,
               "Analog inputs: 1 AI1+, 2 AI1-, 3 AI2+, 4 AI2-, 5 GND (D-049)", value="Analog in", mirror="y")
    k.fpos = (-5.08, -11.43, "left")
    sh.nets(k, {"1": "AI1_P", "2": "AI1_N", "3": "AI2_P", "4": "AI2_N", "5": "GND"})
    for i, y in ((1, 205.74), (2, 236.22)):
        e = active(sh, f"D{1050 + i}", "NUP2105LT1G", "Power_Protection:NUP2105L", "Package_TO_SOT_SMD:SOT-23", 38.1, y,
                   f"ESD clamp of analog input {i}, 24 V stand-off", value="NUP2105L")
        e.fpos = (7.62, -1.27, "left")
        sh.nets(e, {"1": f"AI{i}_P", "2": f"AI{i}_N", "3": "GND"})
    analog_input(sh, 1, 109.22, 195.58, 2, ("5", "6", "7"))
    analog_input(sh, 2, 218.44, 195.58, 3, ("10", "9", "8"))

    sh.box(299.72, 153.67, 405.13, 251.46, "Mid-supply and op-amp supply")
    r1 = R(sh, "R1005", "10k0.1", 309.88, 171.45, "VDDA", "VMID_IO_DIV", "Mid-supply divider")
    r2 = R(sh, "R1006", "10k0.1", 309.88, 190.5, "VMID_IO_DIV", "GND", "Mid-supply divider")
    c1 = C(sh, "C1003", "1u_0603_50V_X5R", 327.66, 190.5, "VMID_IO_DIV", "GND", "Mid-supply filter")
    b = active(sh, "U1001", QUAD[0], QUAD[1], QUAD[2], 350.52, 182.88, "Mid-supply buffer: drives VMID_IO", unit=1)
    b.fpos = (0, -10.16, "left")
    sh.rail("VMID_IO_DIV", 180.34, [r1["2"], r2["1"], c1["1"], b["3"]])
    sh.label("VMID_IO_DIV", (312.42, 180.34), (1, 0))
    sh.path("VMID_IO", [b["2"], (340.36, 185.42), (340.36, 194.31), (360.68, 194.31), (360.68, 182.88), b["1"]])
    sh.path("VMID_IO", [(360.68, 182.88), (363.22, 182.88)])
    sh.label("VMID_IO", (363.22, 182.88), (1, 0))
    a = active(sh, "U1001", QUAD[0], QUAD[1], QUAD[2], 388.62, 182.88, "Spare: follower at mid-supply, so it stays in its linear range", unit=4)
    a.fpos = (0, -10.16, "left")
    sh.net(a["12"], "VMID_IO")
    sh.path("SPARE_IO", [a["13"], (378.46, 185.42), (378.46, 194.31), (398.78, 194.31), (398.78, 182.88), a["14"]])
    sh.label("SPARE_IO", (381.0, 194.31), (1, 0))
    p = active(sh, "U1001", QUAD[0], QUAD[1], QUAD[2], 330.2, 226.06, "Supply pins", unit=5)
    p.fpos = (-1.27, 0, "left")
    p.hide_value = True
    c2 = C(sh, "C1004", "100n_0603_50V_X7R", 347.98, 226.06, "VDDA", "GND", "U1001 supply bypass, at the pins")
    sh.rail("VDDA", 217.17, [p["4"], c2["1"]], tap=(337.82, (0, -1)))
    sh.rail("GND", 234.95, [p["11"], c2["2"]], tap=(337.82, (0, 1)))

    sh.box(12.7, 256.54, 134.62, 284.48, "Test points")
    test_points(sh, 24.13, 274.32, 1001, ["IO_5V", "AIN1", "AIN2", "VMID_IO", "GND"], pitch=22.86)
    sh.note(139.7, 262.89, ["Input: V = 1.65 V + 0.1 x (AIx+ - AIx-). An open input reads 0 V. Full scale is +-16 V.",
                            "A 24 V miswire on an analog input or a 36 V one on a digital input does no damage.",
                            "To switch an output off, the firmware drives DOUTx low. An output that is on reads 0 on its DINx.",
                            "DIN1 and DIN2 are on TIM3 channels 1 and 2: they also take a PWM or step signal up to 10 kHz."])
    classes(sh, 231.14, 99.06, 8, {
        "PWR_0p5A": ["DIO3_T", "DIO4_T", "IO_5V", "IO_5V_F"],
        "SIGNAL": ["DIO1_T", "DIO2_T"] + [f"DIN{i}" for i in range(1, 5)] + ["DOUT3", "DOUT4"],
        "ANALOG": [f"AI{i}_{s}" for i in (1, 2) for s in ("P", "N", "FBP", "FBN", "MIDP", "MIDN", "OUT")] + ["AIN1", "AIN2", "VMID_IO", "VMID_IO_DIV", "SPARE_IO"]},
        col_w=43.18)
    return sh
