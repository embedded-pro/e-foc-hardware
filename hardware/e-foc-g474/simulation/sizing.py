#!/usr/bin/env python3
"""S0: the numbers the e-foc-g474 architecture rests on. Hand calculations from datasheet values, no measurement.

REPORT.md holds S0 and the results of S1 to S6 (results/, run_all.py). A result made with values that the schematic no
longer has fails here.

    python3 sizing.py            print the report
    python3 sizing.py --write    write it to REPORT.md, next to this file
    python3 sizing.py --check    exit 1 when REPORT.md is not what this script prints

Exit 1 also when a check fails. Values marked ASSUMPTION are not from a datasheet or a requirement.
"""
import itertools
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / ".claude" / "skills" / "circuit-simulation" / "scripts"))
import kicad_values  # noqa: E402

# Requirements (README R1, R2, R4)
VBUS = 50.0
IPH = 5.0            # phase current amplitude, see "Meaning of 5 A"
FSW = 40e3           # HW-DRV-001
TA = 40.0            # HW-ENV-001
TJ_LIMIT = 125.0     # docs/foc-hardware-design-guide.md section 8

lines, failed = [], []


def out(text=""):
    lines.append(text)


def check(name, ok, detail):
    lines.append(f"| {name} | {detail} | {'PASS' if ok else 'FAIL'} |")
    if not ok:
        failed.append(name)


# --- 1 Bus current. SVM at full modulation, unity power factor: Idc = 3/2 * (1/sqrt(3)) * Iph
idc = 1.5 / math.sqrt(3) * IPH

# --- 2 Half-bridge FET loss. Worst device: high side at a duty of 95 % (firmware maxDutyPercent), hard switched
VDRV = 12.0
HOT = 1.6            # ASSUMPTION: R_DS(on) at 125 C over 25 C
R_SRC = VDRV / 0.75  # TI's DRV8300D, the slower of the two drivers (D-036): pull-up and pull-down from the typical currents
R_SNK = VDRV / 1.5
DUTY = 0.95


def fet(rds, qsw, vpl, rgi, qoss, qrr, rth, rg, fsw, package_pair, rg_off=None):
    """Worst package: (loss W, T_J, edge on ns, edge off ns). package_pair: both FETs of the leg in one package."""
    ton = qsw / ((VDRV - vpl) / (rg + rgi + R_SRC))
    toff = qsw / (vpl / ((rg_off or rg) + rgi + R_SNK))
    conduction = IPH ** 2 * rds * HOT * (1.0 if package_pair else DUTY)
    switching = 0.5 * VBUS * IPH * (ton + toff) * fsw
    other = (qoss + qrr) * VBUS * fsw
    dead = 1.0 * IPH * 2 * 200e-9 * fsw if package_pair else 0.0
    p = conduction + switching + other + dead
    return p, TA + p * rth, ton * 1e9, toff * 1e9


# CSD88537ND (SLPS455): max R_DS(on), typical charges, R_thJA 75 K/W. Q_sw = Q_gd + Q_gs - Q_g(th). Plateau ASSUMPTION 4 V
CSD = dict(rds=15e-3, qsw=2.3e-9 + 4.6e-9 - 3.4e-9, vpl=4.0, rgi=5.5, qoss=25e-9, qrr=50e-9, rth=75, package_pair=True)
# BSZ084N08NS5 (Rev 2.2): max R_DS(on), typical Q_sw, plateau and Q_rr, max Q_oss, R_thJA 60 K/W on 6 cm2 of 70 um
BSZ = dict(rds=8.4e-3, qsw=7.1e-9, vpl=4.7, rgi=1.2, qoss=33e-9, qrr=44e-9, rth=60, package_pair=False)
v1_40 = fet(**CSD, rg=200, fsw=40e3)
csd_40 = fet(**CSD, rg=47, fsw=40e3)
# Both FETs at 47 ohm, to compare them (D-005). S2 sets the real gate network and checks T_J with it (D-031)
RG_ON = RG_OFF = 47.0
bsz_40 = fet(**BSZ, rg=RG_ON, rg_off=RG_OFF, fsw=40e3)
v1_20 = fet(**CSD, rg=200, fsw=20e3)
csd_20 = fet(**CSD, rg=47, fsw=20e3)
bsz_20 = fet(**BSZ, rg=RG_ON, rg_off=RG_OFF, fsw=20e3)

# --- 3 TVS clamp on the bus, straight line from V_BR max at 1 mA to V_C at I_PP (SMDJ51A)
VBR_MIN, VBR_MAX, VC, IPP = 56.7, 62.7, 82.4, 36.4


def surge_current(v):
    return (v - VBR_MAX) / (VC - VBR_MAX) * IPP


# --- 4 Reverse polarity: P-FETs in parallel (KIA35P10AD: 55 mOhm max, 62 K/W)
def pfet(n):
    p = (idc / n) ** 2 * 55e-3 * HOT
    return p, TA + p * 62


# --- 5 Bus sensing and over-voltage trip
CBUS = 220e-6        # C101 (D-020)
R_TOP, R_BOT, C_F = 200e3, 10e3, 1e-9
slope = IPH / CBUS   # ASSUMPTION: all of 5 A returns to a bus whose supply takes none


def bus_at_trip(tau, vtrip, vstart=VBUS):
    """Bus voltage when a first-order filtered reading reaches vtrip on a ramp from vstart."""
    v = m = vstart
    dt = tau / 2000
    while m < vtrip:
        v += slope * dt
        m += (v - m) * dt / tau
    return v


ratio = (R_TOP + R_BOT) / R_BOT
tau_v1 = 2e6 * 100e3 / 2.1e6 * 100e-9
tau_v2 = R_TOP * R_BOT / (R_TOP + R_BOT) * C_F
VTRIP = 54.0
# U204 (REF3033, SBVS032F): initial, 65 ppm/K box over -40 to 85 C, hysteresis, 100 uV/mA of load regulation
I_VDDA = {"5 ADCs at 4 MSPS, VDDA and VREF+ (DS12288 Table 66)": 5 * (730e-6 + 140e-6),
          "DAC3, two channels (DS12288 Table 76)": 2 * 955e-6,
          "COMP3 and COMP4 (DS12288 Table 79)": 2 * 720e-6,
          "6 op-amps (SBOS839), and 1.65 V across 11 kOhm in each of the 4 gains": 6 * 800e-6 + 4 * 1.65 / 11e3,
          "Analog inputs: 4 op-amps (SBOS839), divider and gains (D-049)": 4 * 800e-6 + 3.3 / 20e3 + 0.2e-3,
          "NTC and mid-supply divider": 3.3 / 10e3 + 3.3 / 200e3}
i_vdda = sum(I_VDDA.values())
R_REF = 68.0         # R221 (D-066)
REF_TOL = 0.002 + 65e-6 * 125 + 100e-6 + 100e-6 * i_vdda * 1e3 / 3.3
LDO_TOL = 0.03       # +3V3: AMS1117-3.3 over temperature, 3.201 to 3.399 V
R_TOL = 0.001        # current-sense gain and bus divider resistors (D-038)
DIV_TOL = 2 * R_TOL * R_TOP / (R_TOP + R_BOT)       # worst case of the ratio
COMP_OFFSET = 0.010 * ratio
trip_lo = VTRIP * (1 - REF_TOL - DIV_TOL) - COMP_OFFSET
trip_hi = VTRIP * (1 + REF_TOL + DIV_TOL) + COMP_OFFSET

# Ripple current of the bus capacitor, worst modulation index, unity power factor, all of it in C101 (Kolar and Round,
# "Analytical calculation of the RMS current stress on the DC-link capacitor of voltage-PWM converter systems", 2006)
def ripple(m):
    return IPH / math.sqrt(2) * math.sqrt(2 * m * (math.sqrt(3) / (4 * math.pi) + math.sqrt(3) / math.pi - 9 / 16 * m))


M_WORST = max((i / 1000 for i in range(1, 1155)), key=ripple)
RIPPLE_RATING = 4.1 * 0.7   # PA80V220M12X17: 4.1 A at 100 kHz, factor 0.7 from 10 kHz to 100 kHz

# --- 6 Rails
I3V3 = {"MCU, 170 MHz from flash, peripherals off, 125 C max (DS12288 Table 21)": 42e-3,
        "MCU peripherals (ASSUMPTION)": 40e-3,
        "CAN transceiver, dominant into 50 ohm, max, and its I/O supply (SLLSFS8A 5.6)": 60.3e-3,
        "SPI flash": 5e-3,
        "EEPROM, buffers, pull-ups, LEDs (ASSUMPTION)": 25e-3}
i3v3 = sum(I3V3.values())
# F801 and F1001 (SMD0603P035TF, SP-PTC-004): R1max, hold current at 70 C (S6 puts F801's copper below that)
PTC_R, PTC_HOLD_70 = 1.4, 0.20
V5_LOW = 0.581 * (1 + 75e3 * 0.99 / (10e3 * 1.01))       # as S3
V_COPPER = 0.06                                          # +5V and ENC_5V tracks: ASSUMPTION, above a copper solve of the layout
i_enc = 100e-3 + 3 * V5_LOW / 1e3                        # HW-SNS-003 and the three pull-ups with their lines low
v_enc = V5_LOW - V_COPPER - PTC_R * i_enc
v_io = V5_LOW - V_COPPER - PTC_R * 50e-3 - 0.30          # D1002: 0.27 V at 50 mA (its data sheet, typical), rounded up
i5v = i3v3 + i_vdda + 100e-3 + 50e-3     # encoder: HW-SNS-003; I/O terminal: HW-IF-010
QG12 = 25e-9 * 1.2
i12 = i5v * 5 / 12 / 0.88 + 6 * QG12 * FSW + 5e-3
ibus = i12 * 12 / VBUS / 0.80            # ASSUMPTION: buck efficiency at light load
p_ldo = (5 - 3.3) * i3v3
UV_TOP, UV_BOT = 200e3, 18e3             # R201, R202
start = [v * (UV_TOP + UV_BOT) / UV_BOT for v in (1.10, 1.25, 1.40)]   # LMR38010 V_EN-H min, typ, max
stop = [v * (UV_TOP + UV_BOT) / UV_BOT for v in (0.95, 1.10, 1.22)]    # V_EN-L

# --- 7 Current sense
RSH, GAIN = 20e-3, 10
span = 1.65 / (RSH * GAIN)
SHUNT_TOL = 0.01


def sense_error(tol):
    """Worst case over all corners: gain error, and zero error in A, of the difference amplifier around 1.65 V."""
    def vout(r, amps, shunt):
        plus = (amps * shunt / r[1] + 1.65 / r[3]) / (1 / r[1] + 1 / r[3])
        return plus * (1 + r[2] / r[0])

    gains, zeros = [], []
    for signs in itertools.product((-1, 1), repeat=5):
        r = [v * (1 + s * tol) for v, s in zip((1e3, 1e3, 10e3, 10e3), signs)]
        zero = vout(r, 0, RSH)
        zeros.append(abs(zero - 1.65) / (RSH * GAIN))
        gains.append(abs((vout(r, 1, RSH * (1 + signs[4] * SHUNT_TOL)) - zero) / (RSH * GAIN) - 1))
    return max(gains), max(zeros)


sense_gain, sense_zero = sense_error(R_TOL)

out("# Simulation report")
out()
out("Generated by `run_all.py`. Do not edit. S0 is hand calculation from datasheet values. S1 to S5 are simulations")
out("with the schematic's values. Nothing here is measured: bring-up comes in Phase 4.")
# --- 7 Digital and analog I/O (D-049)
R_IN, V_IN = 18e3, 36.0
v33_lo, v33_hi = 3.3 * (1 - LDO_TOL), 3.3 * (1 + LDO_TOL)
I_LEAK = 100e-9 + 100e-9        # pin (DS12288 Table 54) and D1001 (ASSUMPTION)
din_high = 0.7 * v33_hi + R_IN * I_LEAK
din_low = 0.3 * v33_lo - R_IN * I_LEAK
din_fault = (V_IN - v33_lo) / R_IN
G_AI, V_AI, VOS = 20e3 / 200e3, 10.0, 2e-3       # TLV9064 offset over temperature (SBOS839)
ai_lo, ai_hi = 3.3 / 2 - G_AI * V_AI, 3.3 / 2 + G_AI * V_AI
ai_zero = (VOS * (1 + G_AI) + VOS + 3.3 / 2 * R_TOL) / G_AI     # amplifier, buffer, divider; referred to the input
ai_cm = V_AI * 4 * R_TOL / (1 + G_AI)                           # 10 V of common mode, worst resistors
ai_gain = 2 * R_TOL + REF_TOL
out()
out("## S0: sizing")
out()
out("**Meaning of 5 A.** R2 is read as 5 A of phase current *amplitude* (or DC at standstill). The sense range is "
    f"±{span:.2f} A and the firmware trips at 6.6 A, so 5 A RMS (7.07 A peak) could never run.")
out()
out(f"- DC bus current at full modulation: {idc:.2f} A.")
out(f"- 3V3 load {i3v3 * 1e3:.0f} mA; 5 V load {i5v * 1e3:.0f} mA (100 mA of it for the encoder, 50 mA for the I/O terminal); 12 V load {i12 * 1e3:.0f} mA; "
    f"{ibus * 1e3:.0f} mA from a 50 V bus.")
out(f"- LDO loss {p_ldo:.2f} W.")
out(f"- Shunt loss at 5 A: {IPH ** 2 * RSH:.2f} W in a 2 W part.")
out()
out("### Half-bridge FETs at 50 V and 5 A, worst package, 40 °C ambient")
out()
out("| FET | R_G | f_PWM | Edges on / off | Loss | T_J |")
out("|---|---|---|---|---|---|")
for name, rg, f, r in (("v1: CSD88537ND, 60 V dual SO-8", 200, 20, v1_20), ("v1: CSD88537ND", 200, 40, v1_40),
                       ("CSD88537ND", 47, 20, csd_20), ("CSD88537ND", 47, 40, csd_40),
                       ("v2: BSZ084N08NS5, 80 V single 3.3 × 3.3", 47, 20, bsz_20), ("v2: BSZ084N08NS5", 47, 40, bsz_40)):
    out(f"| {name} | {rg} Ω | {f} kHz | {r[2]:.0f} / {r[3]:.0f} ns | {r[0]:.2f} W | {r[1]:.0f} °C |")
out()
out("The v1 rows use v2's driver currents and 12 V gate drive, so they are only indicative. R_thJA is the datasheets', on")
out("6 cm² (one square inch) of 70 µm copper. S6 uses this board's copper.")
out()
out("### Checks")
out()
out("| Check | Result | |")
out("|---|---|---|")
check("FET voltage margin: bus ≤ 80 % of V_DS (design guide §2.1)", VBUS / 80 <= 0.8,
      f"{VBUS / 80 * 100:.0f} % of 80 V (v1: {VBUS / 60 * 100:.0f} % of 60 V)")
check("TVS keeps the bus under the FETs' 80 V", surge_current(80) > 20,
      f"up to a {surge_current(80):.0f} A surge (60 V FETs: never, the part may only start to conduct at {VBR_MAX} V)")
check("TVS clamp under the buck's 85 V absolute maximum", VC < 85, f"{VC} V at {IPP} A")
check("Reverse-polarity FETs T_J ≤ 125 °C", pfet(2)[1] <= TJ_LIMIT,
      f"two in parallel: {pfet(2)[0]:.2f} W each, {pfet(2)[1]:.0f} °C (one alone: {pfet(1)[0]:.2f} W, {pfet(1)[1]:.0f} °C)")
check("Fuse ≥ bus current after 25 % derating", 10 * 0.75 >= idc, f"10 A part: {10 * 0.75:.1f} A against {idc:.2f} A")
check("Over-voltage trip above the 50 V bus and below the TVS's lowest breakdown", trip_lo > VBUS and trip_hi < VBR_MIN,
      f"{VTRIP:.0f} V nominal, {trip_lo:.1f} to {trip_hi:.1f} V; TVS from {VBR_MIN} V")
check("Bus at the trip instant, 5 A regeneration", bus_at_trip(tau_v2, trip_hi) < 80,
      f"{bus_at_trip(tau_v2, VTRIP):.1f} V nominal with a {tau_v2 * 1e6:.1f} µs filter "
      f"(v1: {bus_at_trip(tau_v1, 58.0):.0f} V on paper with {tau_v1 * 1e3:.1f} ms and 58 V)")
check("Bus capacitor's ripple current within its rating (HW-PWR-007)", ripple(M_WORST) <= RIPPLE_RATING,
      f"{ripple(M_WORST):.2f} A at a modulation index of {M_WORST:.2f}, against {RIPPLE_RATING:.2f} A at 20 kHz and 40 kHz; "
      "the ceramics' share is not counted")
check("50 V buck starts before the firmware's 18 V under-voltage limit", start[2] < 17.5,
      f"starts at {start[0]:.1f} / {start[1]:.1f} / {start[2]:.1f} V, stops at {stop[0]:.1f} / {stop[1]:.1f} / {stop[2]:.1f} V")
check("12 V buck load within 1 A, 5 V buck within 2 A", i12 < 1 and i5v < 2, f"{i12 * 1e3:.0f} mA and {i5v * 1e3:.0f} mA")
check("F801 holds the encoder's current at 70 °C with 25 % margin (HW-SNS-003)", PTC_HOLD_70 >= 1.25 * i_enc, f"{PTC_HOLD_70 * 1e3:.0f} mA against {i_enc * 1e3:.0f} mA")
check("Encoder supply at J801 at least 4.5 V at 100 mA", v_enc >= 4.5, f"{v_enc:.2f} V")
check("I/O terminal's 5 V at least 4.3 V at 50 mA (HW-IF-010)", v_io >= 4.3, f"{v_io:.2f} V")
check("U204's load within its 25 mA, and its input above 3.35 V (SBVS032F)", i_vdda < 25e-3 and 4.75 - R_REF * i_vdda > 3.35,
      f"{i_vdda * 1e3:.1f} mA; at least {4.75 - R_REF * i_vdda:.2f} V behind R221")
check("VDDA at most 0.3 V above +3V3, for the MCU's 3.3 V-only pins (DS12288 Table 17)", 3.3 * (1 + REF_TOL) - 3.3 * (1 - LDO_TOL) < 0.3,
      f"{(3.3 * (1 + REF_TOL) - 3.3 * (1 - LDO_TOL)) * 1e3:.0f} mV")
check("Current sense covers the 6.6 A trip", span > 6.6, f"±{span:.2f} A")
check("Current sense, worst case of the resistors and the shunt: gain within 2 %, zero within 50 mA (limits: ASSUMPTION)",
      sense_gain < 0.02 and sense_zero < 0.05,
      f"{sense_gain * 100:.1f} % and {sense_zero * 1e3:.0f} mA; with 1 % resistors {sense_error(0.01)[0] * 100:.1f} % and "
      f"{sense_error(0.01)[1] * 1e3:.0f} mA. The 3.3 V reference adds up to {REF_TOL * 100:.1f} % to the gain")
check("Digital inputs: high at 2.4 V, low at 0.8 V (HW-IF-008)", din_high <= 2.4 and din_low >= 0.8,
      f"high from {din_high:.2f} V, low up to {din_low:.2f} V, at the worst +3V3")
check("Digital inputs at 36 V: at most 5 mA into the clamp, R within 0.1 W", din_fault < 5e-3 and din_fault ** 2 * R_IN < 0.1,
      f"{din_fault * 1e3:.1f} mA and {din_fault ** 2 * R_IN * 1e3:.0f} mW each")
check("Analog inputs: -10 V to +10 V inside the ADC's range (HW-IF-011)", ai_lo > 0.1 and ai_hi < 3.2,
      f"{ai_lo:.2f} V to {ai_hi:.2f} V; one 12-bit step is {3.3 / 4096 / G_AI * 1e3:.1f} mV")
check("Analog inputs, worst case: gain within 2 %, zero within 0.1 V (limits: ASSUMPTION)", ai_gain < 0.02 and ai_zero < 0.1,
      f"{ai_gain * 100:.1f} % and {ai_zero * 1e3:.0f} mV; 10 V of common mode adds up to {ai_cm * 1e3:.0f} mV")
check("Staging slot and journal fit the external flash", 320 + 8 <= 1024, "320 KB + 2 × 4 KB of 1024 KB")
out()
out("### Not covered")
out()
out(f"- From 50 V to the trip, the bus capacitors take only {0.5 * CBUS * (VTRIP ** 2 - VBUS ** 2) * 1e3:.0f} mJ. "
    "The supply must sink braking energy; without one, a hard stop trips.")
out("- A phase shorted to ground is not seen by low-side shunts.")
out("- After an over-voltage trip the motor's back-EMF can still charge the bus through the body diodes when its")
out("  line-to-line peak is above the bus voltage.")

design = kicad_values.Design(HERE.parent)
for name in ("s1_power_entry", "s2_bridge", "s3_rails_sensing", "s4_braking", "s5_loop", "s6_thermal"):
    result = json.loads((HERE / "results" / f"{name}.json").read_text(encoding="utf-8"))
    stale = []
    for ref, value in result["values"].items():
        try:
            same = math.isclose(design.get(ref), value, rel_tol=1e-6)
        except (KeyError, ValueError):
            same = False
        if not same:
            stale.append(ref)
    if stale:
        failed.append(f"{name} is stale, run run_all.py: {', '.join(stale)} changed")
    failed += [f"{name}: {c['check']}" for c in result["checks"] if not c["pass"]]
    out()
    lines += (HERE / "results" / f"{name}.md").read_text(encoding="utf-8").rstrip().split("\n")

report = "\n".join(lines) + "\n"
path = HERE / "REPORT.md"
if "--write" in sys.argv:
    path.write_text(report, encoding="utf-8")
elif "--check" in sys.argv:
    if not path.exists() or path.read_text(encoding="utf-8") != report:
        print("REPORT.md is stale: run sizing.py --write")
        sys.exit(1)
else:
    print(report)
if failed:
    print("FAILED: " + "; ".join(failed), file=sys.stderr)
sys.exit(1 if failed else 0)
