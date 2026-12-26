"""Sheet 5: phase and total current, bus voltage, FET temperature (D-009, D-012, D-015, D-024, D-026)."""
from parts import C, R, active, classes, test_points
from sch import Sheet

QUAD = ("TLV9064IPWR", "Amplifier_Operational:TLV9064", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm")
DUAL = ("TLV9062IDGKR", "Amplifier_Operational:TLV9062", "Package_SO:VSSOP-8_3x3mm_P0.65mm")


def opamp(sh, ref, part, unit, x, y, purpose, mirror="x"):
    u = active(sh, ref, part[0], part[1], part[2], x, y, purpose, unit=unit, mirror=mirror)
    u.fpos = (0, 6.35, "left")
    return u


def difference_amp(sh, x, y, d, ref, part, unit, pins, name, out, what, cap="33p_0603_50V_C0G", band="482 kHz: settles at 50 kHz PWM (D-028)"):
    """Gain 10 around VMID, out = VMID + 10 x (ISx_P - ISx_N). Sheet 4 says which shunt pad is P."""
    plus, minus, output = pins
    u = opamp(sh, ref, part, unit, x, y, f"{what}: gain 10")
    inn, inp, fbn, fbp, raw = f"IS{name}_N", f"IS{name}_P", f"AMP{name}_N", f"AMP{name}_P", f"AMP{name}_OUT"
    r1 = R(sh, f"R{d + 1}", "1k0.1", x - 25.4, y - 2.54, inn, fbn, "Gain", rot=90)
    r2 = R(sh, f"R{d + 2}", "1k0.1", x - 25.4, y + 10.16, inp, fbp, "Gain", rot=90)
    r3 = R(sh, f"R{d + 3}", "10k0.1", x, y - 11.43, fbn, raw, "Gain", rot=90)
    c1 = C(sh, f"C{d + 1}", cap, x, y - 20.32, fbn, raw, f"Bandwidth: {band}", rot=90)
    r4 = R(sh, f"R{d + 4}", "10k0.1", x - 12.7, y + 19.05, fbp, "VMID", "Offset to mid-supply")
    c2 = C(sh, f"C{d + 2}", cap, x + 7.62, y + 19.05, fbp, "VMID", "Matches the feedback capacitor")
    left, right = x - 12.7, x + 12.7
    sh.path(fbn, [r1["2"], (left, y - 2.54), u[minus]])
    sh.path(fbn, [(left, y - 2.54), (left, y - 11.43), r3["1"]])
    sh.path(fbn, [(left, y - 11.43), (left, y - 20.32), c1["1"]])
    sh.label(fbn, (x - 20.32, y - 2.54), (1, 0))
    sh.rail(fbp, y + 10.16, [r2["2"], r4["1"], c2["1"]])
    sh.path(fbp, [u[plus], (x - 10.16, y + 2.54), (x - 10.16, y + 10.16)])
    sh.label(fbp, (x - 8.89, y + 10.16), (1, 0))
    sh.rail("VMID", y + 27.94, [r4["2"], c2["2"]], label="right", ext=7.62)
    ro = R(sh, f"R{d + 5}", "100", x + 29.21, y, raw, out, "Isolates the op-amp from the ADC's sampling capacitor", rot=90)
    co = C(sh, f"C{d + 3}", "470p_0603_100V_C0G", x + 40.64, y + 7.62, out, "GND", "ADC charge reservoir")
    sh.path(raw, [u[output], (right, y), ro["1"]])
    sh.path(raw, [(right, y), (right, y - 11.43), r3["2"]])
    sh.path(raw, [(right, y - 11.43), (right, y - 20.32), c1["2"]])
    sh.label(raw, (x + 13.335, y), (1, 0))
    sh.rail(out, y, [ro["2"], co["1"]], label="right", ext=7.62)


def build(project, values):
    sh = Sheet(project, 5, "sensing", "Current, bus voltage and temperature sensing")
    sh.desc = ["Three phase currents and the total, 5 A/V", "Bus divider to COMP4: 54 V trip", "NTC between the half-bridges"]
    sh.box(12.7, 15.24, 259.08, 163.83, "Difference amplifiers: gain 10, 0.2 V/A, +-8.25 A around VMID (HW-SNS-001)")
    difference_amp(sh, 60.96, 48.26, 510, "U501", QUAD, 2, ("5", "6", "7"), "A", "CUR_A", "Phase A current")
    difference_amp(sh, 184.15, 48.26, 520, "U501", QUAD, 3, ("10", "9", "8"), "B", "CUR_B", "Phase B current")
    difference_amp(sh, 60.96, 121.92, 530, "U501", QUAD, 4, ("12", "13", "14"), "C", "CUR_C", "Phase C current")
    difference_amp(sh, 184.15, 121.92, 540, "U502", DUAL, 1, ("3", "2", "1"), "T", "CUR_TOTAL", "Total bridge current",
                   "150p_0603_50V_C0G", "106 kHz, against false over-current trips on COMP3")

    sh.box(12.7, 168.91, 144.78, 236.22, "Mid-supply reference and spare amplifier")
    r1 = R(sh, "R501", "100k", 25.4, 191.77, "VDDA", "VMID_DIV", "Mid-supply divider")
    r2 = R(sh, "R502", "100k", 25.4, 210.82, "VMID_DIV", "GND", "Mid-supply divider")
    c1 = C(sh, "C501", "1u_0603_50V_X5R", 40.64, 210.82, "VMID_DIV", "GND", "Mid-supply filter")
    u = opamp(sh, "U501", QUAD, 1, 71.12, 199.39, "Mid-supply buffer: drives VMID", mirror=None)
    u.fpos = (0, -10.16, "left")
    sh.rail("VMID_DIV", 201.93 - 5.08, [r1["2"], r2["1"], c1["1"], u["3"]])
    sh.label("VMID_DIV", (27.94, 196.85), (1, 0))
    sh.path("VMID", [u["2"], (60.96, 201.93), (60.96, 210.82), (81.28, 210.82), (81.28, 199.39), u["1"]])
    sh.path("VMID", [(81.28, 199.39), (83.82, 199.39)])
    sh.label("VMID", (83.82, 199.39), (1, 0))
    s = opamp(sh, "U502", DUAL, 2, 116.84, 199.39, "Spare: follower at mid-supply, so it stays in its linear range", mirror=None)
    s.fpos = (0, -10.16, "left")
    sh.net(s["5"], "VMID")
    sh.path("SPARE_OUT", [s["6"], (106.68, 201.93), (106.68, 210.82), (127.0, 210.82), (127.0, 199.39), s["7"]])
    sh.label("SPARE_OUT", (109.22, 210.82), (1, 0))
    sh.box(270.51, 81.28, 405.13, 121.92, "Op-amp supply")
    for ref, part, unit, x, vp, vm, n in (("U501", QUAD, 5, 292.1, "4", "11", 502), ("U502", DUAL, 3, 350.52, "8", "4", 503)):
        p = active(sh, ref, part[0], part[1], part[2], x, 102.87, "Supply pins", unit=unit)
        p.fpos = (-1.27, 0, "left")
        p.hide_value = True
        c = C(sh, f"C{n}", "100n_0603_50V_X7R", x + 17.78, 102.87, "VDDA", "GND", f"{ref} supply bypass, at the pins")
        sh.rail("VDDA", 93.98, [p[vp], c["1"]], tap=(x + 7.62, (0, -1)))
        sh.rail("GND", 111.76, [p[vm], c["2"]], tap=(x + 7.62, (0, 1)))

    sh.box(149.86, 168.91, 259.08, 236.22, "Bus voltage and FET temperature")
    r3 = R(sh, "R551", "200k0.1", 162.56, 189.23, "VBUS", "VBUS_SENSE", "Bus divider, top (D-009, D-038)")
    r4 = R(sh, "R552", "10k0.1", 162.56, 208.28, "VBUS_SENSE", "GND", "Bus divider, bottom (D-009, D-038)")
    c2 = C(sh, "C551", "1n_0603_50V_X7R", 184.15, 208.28, "VBUS_SENSE", "GND", "Filter, 9.5 us: fast enough for COMP4 (HW-SNS-005)")
    sh.rail("VBUS_SENSE", 198.12, [r3["2"], r4["1"], c2["1"]], label="right", ext=2.54)
    r5 = R(sh, "R561", "10k", 222.25, 189.23, "VDDA", "TEMP_FET", "NTC pull-up")
    nt = active(sh, "TH561", "SDNT1608X103F3435FTF", "Device:Thermistor_NTC", "Resistor_SMD:R_0603_1608Metric", 222.25,
                208.28, "FET temperature, between the half-bridges (D-015)", value="10k NTC")
    nt.fpos = (3.05, -1.27, "left")
    sh.net(nt["2"], "GND")
    c3 = C(sh, "C561", "100n_0603_50V_X7R", 241.3, 208.28, "TEMP_FET", "GND", "Filter and ADC charge reservoir")
    sh.rail("TEMP_FET", 198.12, [r5["2"], nt["1"], c3["1"]], label="right", ext=2.54)

    sh.box(12.7, 241.3, 259.08, 284.48, "Test points")
    test_points(sh, 24.13, 266.7, 501, ["CUR_A", "CUR_B", "CUR_C", "CUR_TOTAL", "VMID", "VBUS_SENSE", "TEMP_FET", "GND"], pitch=22.86)
    sh.note(270.51, 24.13, [
        "Transfer: V = VMID + 0.2 V/A x I. VMID is VDDA / 2 and VDDA is",
        "the ADC reference, so the zero does not move with the supply.",
        "",
        "Gain as v1 (D-012), 0.1 % resistors (D-038). Phases: 33 pF, to settle before the sample at",
        "50 kHz (D-028). Total: v1's 150 pF, for a quiet COMP3 trip.",
        "",
        "Phases: positive is current into the motor. The + input takes the",
        "SHUNT_COM side of the shunt.",
        "Total: positive is current out of VBUS. The + input takes the",
        "bridge side of R407. COMP3 trips on it without software.",
        "",
        "Bus: 1/21, so 54 V reads 2.571 V. At D101's 82.4 V clamp PB0 sees",
        "3.92 V (abs. max. 4.0 V, DS12288) through 200k: no clamp diode,",
        "whose leakage would shift the reading.",
        "",
        "NTC: 10k at 25 degC, B 3435. The firmware does not read it yet.",
        "",
        "Outputs: 100 ohm and 470 pF (D-026). S3 checks the op-amps'",
        "stability and the settling at the sampling instant.",
        "",
        "Layout: ISx_P and ISx_N as pairs from the net ties, away from PHx."])
    classes(sh, 270.51, 129.54, 15, {
        "SENSE": [f"IS{p}_{s}" for p in "ABCT" for s in "PN"],
        "ANALOG": [f"AMP{p}_{s}" for p in "ABCT" for s in ("P", "N", "OUT")]
        + ["CUR_A", "CUR_B", "CUR_C", "CUR_TOTAL", "VMID", "VMID_DIV", "SPARE_OUT", "VBUS_SENSE", "TEMP_FET"]})
    return sh
