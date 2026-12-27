#!/usr/bin/env python3
"""S3: rails and current sensing: settling at the sampling instant, amplifier stability, bucks in a short, output capacitors.

Amplifier: TLV9064 as gain 1e5, GBW 10 MHz, slew 6.5 V/us, open-loop output 100 ohm, and a second pole at 14.3 MHz that
gives the data sheet's 55 deg of phase margin at G = +1 (SBOS839). The rails are hand calculation from the data
sheets' own rules: neither buck has a model that ngspice can run.
"""
import sys

import numpy as np

import common
from common import a, get

VMID, VDDA = 1.65, 3.3
LATE = 0.7e-6 + 0.25e-6          # dead time (firmware 0.5 us, driver 0.2 us) and the gate's turn-on delay (S2)


def amplifier(channel):
    d = {"A": 510, "T": 540}[channel]
    r1, r2, r3, r4, r5 = (get(f"R{d + i}") for i in range(1, 6))
    c1, c2, c3 = (get(f"C{d + i}") for i in range(1, 4))
    return f"""
R1 SN FBN {r1}
R3 FBN OUT {r3}
C1 FBN OUT {c1}
R2 SP FBP {r2}
R4 FBP MID {r4}
C2 FBP MID {c2}
CIN FBN FBP 2p
VMID MID 0 {VMID}
RO OUT ADC {r5}
CO ADC 0 {c3}
"""


# G1 limits the slew: 6.5 V/us into 10 pF is 65 uA; gm / (2 pi 10 pF) = 10 MHz
MACRO = """
BG1 0 X1 I = 65u*tanh({gm}*V({plus},{minus})/65u)
RX1 X1 0 159meg
CX1 X1 0 10p
E2 X2 0 X1 0 1
R2P X2 X3 1k
C2P X3 0 11.1p
E3 X4 0 X3 0 1
RZO X4 OUT 100
"""


def settle(channel, amps=5.0):
    """The low side turns on at 1 us: the phase current moves from the high side to the shunts within 100 ns."""
    net = f"""
IS 0 SP0 PWL(0 0 1u 0 1.1u {amps})
R407 SP0 0 20m
""" if channel == "T" else f"""
IPH SN0 0 PWL(0 0 1u 0 1.1u {amps})
LSH SN0 SN1 {a('l_shunt')}
RSH SN1 SP0 20m
LCOM SP0 SP1 {a('l_shunt')}
R407 SP1 0 20m
"""
    net += "VP SP0 SP 0\n" + ("VN SN 0 0\n" if channel == "T" else "VN SN0 SN 0\n")
    net += amplifier(channel) + MACRO.format(gm=6.283e-4, plus="FBP", minus="FBN") + f".ic v(X1)={VMID}\n"
    r = common.run(f"s3_settle_{channel}", net, ["v(ADC)"], "tran 5n 14u 0 5n")
    t, v = r["x"] - 1e-6, r["v(ADC)"]
    return t, v, float(v[-1])


def loop(channel):
    """Loop gain: V at the amplifier's input, broken there; the feedback network returns v(FBN) - v(FBP)."""
    net = "VSN SN 0 0\nVSP SP 0 0\n" + amplifier(channel) + "VT T 0 AC 1\n" + MACRO.format(gm=6.283e-4, plus="T", minus="0")
    net = net.replace(f"VMID MID 0 {VMID}", "VMID MID 0 0")
    r = common.run(f"s3_loop_{channel}", net, ["v(FBN)", "v(FBP)"], "ac dec 50 1k 100meg")
    return common.SPICE.margins(r["x"].real, r["v(FBN)"] - r["v(FBP)"])


def short_circuit(vin, l0, limit_max, delay):
    """Peak inductor current in a shorted output: the highest limit plus what builds during the comparator's delay.
    L at 30 % of nominal: ASSUMPTION for a ferrite core driven to twice its saturation current."""
    return limit_max + vin * delay / (0.3 * l0)


def sequence(dt=1e-6, drop=1.3, awake=1.2):
    """Highest VDDA - VDD while VDD is below 1 V, in U202's 5 ms soft start (RM0440 6.1). U203 drops 1.3 V (AMS1117, most).
    ASSUMPTION: U204 starts at 1.2 V of input, then follows it through 2 Ohm and stays on. C224 at 80 %, C223 at 60 %."""
    vin, vdda_, vc, worst, on = 0.0, 0.0, 0.0, -9.0, False
    for t in np.arange(0, 5e-3, dt):
        v5 = 5.07 * t / 5e-3
        vdd = min(3.3, max(0.0, v5 - drop))
        if vdd >= 1.0:
            break
        on = on or vin >= awake
        i = min(0.045, max(0.0, (min(3.3, vin) - vdda_) / 2.0)) if on else 0.0
        damp = (vdda_ - vc) / get("R222")
        vdda_ += dt * (i - damp) / 2.3e-6
        vc += dt * damp / (0.6 * get("C223"))
        vin += dt * ((v5 - vin) / get("R221") - i) / (0.8 * get("C224"))
        worst = max(worst, vdda_ - vdd)
    return worst


def vdda():
    """U204's output with VDDA's capacitors, from SBVS032F's typical curves. The output impedance rises as 0.4 ohm at
    1 kHz (64 uH). 14 ohm across it gives the ringing of the 1 uF load transient. PSRR falls from 45 dB at 1 kHz to 0 dB."""
    lout, rp = 0.4 / (2 * np.pi * 1e3), 14.0

    def damping(c, rd=0.0, cd=0.0):
        """Lowest damping ratio of L || Rp, C and Rd + Cd in parallel."""
        poly = np.polymul([rd * cd, 1], [lout * c, lout / rp, 1])
        poles = np.roots(np.polyadd(poly, [lout * cd, 0, 0]))
        return min(-p.real / abs(p) for p in poles)

    direct = sum(get(r) for r in ("C611", "C612", "C613", "C614", "C502", "C503"))
    cd, rd = get("C223"), get("R222")
    zetas = [damping(direct, rd, k * cd) for k in (1.0, 0.6)]        # 40 % lost to DC bias: ASSUMPTION

    def passed(f, volts):
        w = 2j * np.pi * f
        rc = abs(1 / (1 + w * get("R221") * 0.6 * get("C224")))
        psrr = min(1.0, 10 ** (-(45 - 20 * np.log10(f / 1e3)) / 20))
        return volts * rc * psrr

    ripple = 5 * (1 - 5 / 12) / (get("L202") * 500e3) / (8 * 500e3 * 0.6 * (get("C215") + get("C216")))
    return {"reference": damping(1e-6), "bare": damping(direct + cd), "zeta": min(zetas), "ripple": ripple,
            "ccm": passed(500e3, ripple), "skip": passed(20e3, 50e-3)}


def main():
    rows, errors, traces = [], {}, {}
    for channel in ("A", "T"):
        t, v, end = settle(channel)
        traces[channel] = (t, v)
        if channel == "A":
            for f, duty in ((20e3, 0.70), (40e3, 0.57), (40e3, 0.70)):
                window = (1 - duty) / f / 2 - LATE
                error = 100 * abs(np.interp(window, t, v) - end) / abs(end - VMID)
                errors[(f, duty)] = error
                rows.append({"PWM": f"{f / 1e3:.0f} kHz, {duty * 100:.0f} %", "time to settle": f"{window * 1e6:.2f} µs", "error at the sample": f"{error:.2f} %"})
        else:
            trip = 1e6 * float(np.interp(0.9, (v - VMID)[t > 0] / (end - VMID), t[t > 0]))
    gain = abs(traces["A"][1][-1] - VMID) / 5.0
    margins = {c: loop(c)["phase_margin_deg"] for c in ("A", "T")}
    v12 = [vr * (1 + get("R204") * (1 + s * 0.01) / (get("R205") * (1 - s * 0.01))) for vr, s in ((0.985, -1), (1.0, 0), (1.015, 1))]
    v5 = [vr * (1 + get("R211") * (1 + s * 0.01) / (get("R212") * (1 - s * 0.01))) for vr, s in ((0.581, -1), (0.596, 0), (0.611, 1))]
    c12 = get("C206") + get("C207") + get("C211") + get("C301")
    c5 = get("C215") + get("C216")
    f5 = [3.95 / (v5[1] * c) for c in (c5, 0.6 * c5)]                   # TPS54202 equation 14; 40 % lost to DC bias: ASSUMPTION
    i12, i5 = short_circuit(54, get("L201"), 1.9, 131e-9), short_circuit(12.4, get("L202"), 3.9, 110e-9)
    start = c12 * v12[1] / 4e-3
    ref, lsb, lead = vdda(), 3.3 / 4096, sequence()
    ok = common.report("s3_rails_sensing", "S3: rails and current sensing", rows, [
        ("Phase current settled to 0.5 % at the sample, 20 kHz and 70 % duty (D-028)", errors[(20e3, 0.70)] < 0.5, f"{errors[(20e3, 0.70)]:.2f} %"),
        ("The same at 40 kHz and 57 % duty", errors[(40e3, 0.57)] < 0.5, f"{errors[(40e3, 0.57)]:.2f} %"),
        ("Sensing slope 0.2 V/A within 1 % (HW-SNS-001)", abs(gain - 0.2) < 0.002, f"{gain:.4f} V/A"),
        ("Total-current signal reaches 90 % within 5 µs, for the COMP3 trip", trip < 5, f"{trip:.1f} µs"),
        ("Amplifiers' phase margin at least 45°", min(margins.values()) >= 45, f"{margins['A']:.0f}° on the phases, {margins['T']:.0f}° on the total"),
        ("12 V rail within the driver's 5 V to 20 V, and above 11 V (HW-PWR-006)", 11 < v12[0] and v12[2] < 13, f"{v12[0]:.2f} / {v12[1]:.2f} / {v12[2]:.2f} V"),
        ("5 V rail within 4.75 V to 5.5 V", 4.75 <= v5[0] and v5[2] < 5.5, f"{v5[0]:.2f} / {v5[1]:.2f} / {v5[2]:.2f} V"),
        ("U201's output capacitance: 15 µF at 60 % loss, at most 220 µF (SNVSC73B 9.2.2.5)", 0.4 * c12 >= 15e-6 and c12 <= 220e-6, f"{c12 * 1e6:.0f} µF nominal, all parts on +12V"),
        ("U201 charges +12V in its 4 ms soft start within its 1 A", start + 0.154 < 1.0, f"{start * 1e3:.0f} mA and 154 mA of load (S0)"),
        ("U202's crossover below 40 kHz (SLVSD26A equation 14)", max(f5) < 40e3, f"{f5[0] / 1e3:.0f} kHz, {f5[1] / 1e3:.0f} kHz with 40 % of the capacitance lost"),
        ("+12V shorted: L201's peak within 1.5 times the highest limit", i12 < 1.5 * 1.9, f"{i12:.2f} A; limit 1.3 A to 1.9 A, L201 at 30 % of its value"),
        ("+5V shorted: L202's peak within 1.5 times the highest limit", i5 < 1.5 * 3.9, f"{i5:.2f} A; limit 2.5 A to 3.9 A, L202 at 30 % of its value"),
        ("VDDA rings no more than U204's own 1 µF test (SBVS032F)", ref["zeta"] >= ref["reference"],
         f"damping {ref['zeta']:.2f} against {ref['reference']:.2f}; {ref['bare']:.2f} without R222"),
        ("Power-up: VDDA at most 0.3 V above VDD while VDD is below 1 V (RM0440 6.1)", lead <= 0.3, f"{lead:.2f} V at the most, if U204 starts at 1.2 V (ASSUMPTION)"),
        ("U202's ripple on VDDA below 1 LSB at 500 kHz", ref["ccm"] < lsb, f"{ref['ccm'] * 1e6:.0f} µV from {ref['ripple'] * 1e3:.1f} mV; 1 LSB is {lsb * 1e6:.0f} µV"),
        ("The same when U202 skips pulses: 50 mV at 20 kHz (ASSUMPTION), below 2 LSB", ref["skip"] < 2 * lsb, f"{ref['skip'] * 1e6:.0f} µV"),
    ], ["At 40 kHz and 70 % duty the first phase needs two ADCs sampling in parallel, whatever the filter.",
        "A shorted encoder cable takes U202 into its current limit until F801 opens. The MCU resets and the FETs go off (D-030).",
        "The bucks' loops and U203's loop are not simulated: no usable models. Bring-up steps their loads."])
    fig, ax = common.plt.subplots(figsize=(7, 3.4))
    for channel, label in (("A", "phase, 33 pF"), ("T", "total, 150 pF")):
        t, v = traces[channel]
        ax.plot(t * 1e6, 100 * (v - VMID) / (v[-1] - VMID), label=label, lw=1.2)
    for (f, duty), _ in errors.items():
        ax.axvline(((1 - duty) / f / 2 - LATE) * 1e6, color="k", ls=":", lw=0.8)
        ax.annotate(f"{f / 1e3:.0f} kHz\n{duty * 100:.0f} %", (((1 - duty) / f / 2 - LATE) * 1e6 + 0.05, 25), fontsize=7)
    ax.set(title="S3: 5 A step at the ADC pin; dotted: sampling instants", xlabel="time after the low side turns on (µs)", ylabel="% of the final value", xlim=(-0.2, 8))
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3)
    common.finish(fig, "s3_sensing")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
