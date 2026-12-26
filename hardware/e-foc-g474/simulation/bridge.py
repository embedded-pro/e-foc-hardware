#!/usr/bin/env python3
"""S2: one half-bridge with Infineon's BSZ084N08NS5 model: edges, ringing, the held-off FET, losses.

One cycle at 50 V, from both gates off: high side on, load on, high side off, 0.7 us of dead time (0.5 us firmware, 0.2 us driver), low side on, off, dead time, high
side on. The load is a constant current: +5 A (out of the phase) makes the high side switch hard, -5 A the low side.
The driver is a 5 ns conductance ramp to its supply and one to its return, each 12 V / peak current.
U301 is JSMSEMI's DRV8300DPWR-JSM or TI's DRV8300DPWR (D-036): the corners cover both.
The gate capacitors stand with the gate parts, at the driver's end of the gate track.
The low side's return is U301's GND pin, so both shunts are in that gate loop. Bootstrap supply: 11.3 V.
RLOOP and R?GD are for convergence: far above the inductors' impedance at the ringing frequency.
Phase slew: 30 % to 70 % of 50 V, against TI's 2 V/ns (SLVSFG5D 7.3); JSMSEMI's allows 50 V/ns (its section 2). 10 % to 90 % hides the fast part: the loop
inductance first takes 10 V, then the other FET's diode snaps off.
Held-off gate: the voltage on the die, against the lowest threshold: 2.2 V at 25 degC less 3.5 mV/K (the model's).
"""
import math
import sys

import numpy as np

import common
from common import a, get

V_BOOT, R_DIODE = 1.25, 2.0         # D311: 1.25 V at 150 mA (JLCPCB's listing of C2128). ASSUMPTION: 2 Ohm above that
R_INNER = 300.0                     # U301's own bootstrap diode, highest: JSMSEMI DRV8300D section 5.6 (TI: 25 Ohm)
VBUS, IPH, TA, RTH = 50.0, 5.0, 40.0, 60.0          # R_thJA: BSZ084N08NS5 on 6 cm2 of 70 um (S0)
# Source, sink A. Typical: JSMSEMI section 5.6, which gives no limits. Weak: TI's lowest (SLVSFG5D 7.5).
# Strong: ASSUMPTION, JSMSEMI's typical with TI's spread (1.2 / 0.75 and 2.1 / 1.5). TI's highest is 1.2 A, 2.1 A.
DRIVER = {"weak": (0.40, 0.85), "typical": (1.2, 1.5), "strong": (1.92, 2.1)}
TOL = " reltol=2e-3 abstol=1e-9 vntol=1e-5 chgtol=1e-13 itl4=100"
SOLVER = (("method=gear" + TOL, "0.5n"), ("method=gear" + TOL, "0.4n"), ("method=trap" + TOL, "0.5n"), ("method=gear gmin=1e-10" + TOL, "0.5n"),
          ("method=gear" + TOL, "0.25n"), ("method=trap" + TOL, "0.3n"))         # settings and step, tried in this order until one converges
# Die spread, Infineon's own model parameters: dVth -1 is the lowest threshold (2.2 V), +1 the highest; dC 1 the largest C
DIE = {"typical": "", "low Vth": " PARAMS: dVth=-1", "high Vth, high C": " PARAMS: dVth=1 dC=1"}
CORNERS = (("strong", "low Vth"), ("weak", "high Vth, high C"))        # fastest and slowest
T_OFF, T_LON, T_LOFF, T_ON, T_END = 1.4e-6, 2.1e-6, 3.3e-6, 4.0e-6, 4.6e-6


def gate(side, drv, gate_node, ret, supply, on, r_on, r_off, src, snk):
    return f"""
V{side}S {side}V {ret} {supply}
V{side}C {side}C 0 {on}
B{side}U {side}V {drv} I=V({side}V,{drv})*V({side}C)/{12 / src}
B{side}D {drv} {ret} I=V({drv},{ret})*(1-V({side}C))/{12 / snk}
R{side}D {drv} {ret} 1meg
R{side}ON {drv} {side}G1 {r_on}
""" + (f"R{side}OF {side}G1 {side}G2 {r_off}\nD{side}OF {side}G2 {drv} DSCH\n" if r_off else "") + f"""
L{side}G {side}G1 {gate_node} {a('l_gate')}
R{side}GD {side}G1 {gate_node} 200
"""


def netlist(loop, driver, die, current, temp, r_on, r_off, snubber, vbus, options):
    src, snk = DRIVER[driver]
    high = f"PWL(0 0 20n 0 40n 1 {T_OFF} 1 {T_OFF + 5e-9} 0 {T_ON} 0 {T_ON + 5e-9} 1)"
    low = f"PWL(0 0 {T_LON} 0 {T_LON + 5e-9} 1 {T_LOFF} 1 {T_LOFF + 5e-9} 0)"
    extra = snubber or {}
    snub = f"RSN PH SN {extra['rs']}\nCSN SN SRC {extra['cs']}\n" if "cs" in extra else ""
    if "cgs" in extra:
        snub += f"CGSH HG1 PH {extra['cgs']}\nCGSL LG1 SRC {extra['cgs']}\n"
    if "cgd" in extra:
        snub += f"CGDH GH DH {extra['cgd']}\nCGDL GL PH {extra['cgd']}\n"
    return common.include("infineon/bsz084n08ns5.lib") + f"""
.temp {temp}
.options {options}
.model DSCH D (Is=1u N=1.05 Rs=0.15 Cjo=110p M=0.45 Vj=0.4)
VB VS 0 {vbus}
LB VS VBUS 50n
RB VS VBUS 1
C1 VBUS C1A {a('c_2u2_at_50v')} IC={vbus}
L1 C1A C1B {a('esl_1206')}
R1 C1B COM 5m
C2 VBUS C2A {get('C412')} IC={vbus}
L2 C2A C2B {a('esl_0603')}
R2 C2B COM 15m
LLOOP VBUS DH {loop}
RLOOP VBUS DH 100
VHD DH DHX 0
XH DHX GH PH BSZ084N08NS5_L1{DIE[die]}
XL PHL GL SRC BSZ084N08NS5_L1{DIE[die]}
VLD PH PHL 0
RGH GH PH {get('R412')}
RGL GL SRC {get('R414')}
LS1 SRC S1 {a('l_shunt')}
RS1 S1 COM 20m
LS2 COM S2 {a('l_shunt') + a('l_common')}
RS2 S2 0 20m
IL PH 0 PWL(0 0 0.2u 0 0.3u {current})
{snub}""" + gate("H", "DRH", "GH", "PH", 11.3, high, r_on, r_off, src, snk) \
        + gate("L", "DRL", "GL", "0", 12.0, low, r_on, r_off, src, snk)


def simulate(loop, driver, die, current, temp, r_on, r_off, snubber=None, vbus=VBUS):
    name = f"s2_{loop * 1e9:.0f}n_{driver}_{die[:4].strip()}_{current:+.1f}_{temp}_{r_on:.0f}_{r_off or 0:.0f}_{'_'.join(f'{k}{v:.3g}' for k, v in (snubber or {}).items()) or 'n'}_{vbus:.0f}"
    vectors = ["v(PH)", "v(DHX)", "v(SRC)", "i(VHD)", "i(VLD)", "v(xh.g)", "v(xh.s)", "v(xl.g)", "v(xl.s)", "v(PHL)"]
    for options, step in SOLVER:
        try:
            r = common.run(name, netlist(loop, driver, die, current, temp, r_on, r_off, snubber, vbus, options), vectors,
                           f"tran {step} {T_END} 0 {step}", pspice=True)
            break
        except RuntimeError as error:
            failure = error
    else:
        raise failure
    t, ph = r["x"], r["v(PH)"]
    grid = np.arange(1.2e-6, T_END, 0.25e-9)
    p = {k: np.interp(grid, t, v) for k, v in r.items() if k != "x"}
    ph = p["v(PH)"]

    def slew(low, high):
        """|V/ns| between 30 % and 70 % of the bus for the edge inside [low, high]."""
        sel = (grid >= low) & (grid < high)
        v, x = ph[sel], grid[sel]
        rising = v[-1] > v[0]
        first, last = (0.3, 0.7) if rising else (0.7, 0.3)
        hit = lambda level: x[np.argmax(v >= level * vbus if rising else v <= level * vbus)]
        dt = hit(last) - hit(first)
        return 0.4 * vbus / (dt * 1e9) if dt > 0 else 0.0

    fall, rise = slew(T_OFF - 20e-9, T_LON + 0.6e-6), slew(T_LOFF - 20e-9, T_END)
    vdsh, vdsl = p["v(DHX)"] - ph, p["v(PHL)"] - p["v(SRC)"]
    vgh, vgl = p["v(xh.g)"] - p["v(xh.s)"], p["v(xl.g)"] - p["v(xl.s)"]
    low_window = (grid > T_LON - 10e-9) & (grid < T_LOFF - 10e-9)      # the high side is held off here
    high_window = grid > T_ON - 10e-9                                   # the low side is held off here
    edges = ((grid > T_OFF - 20e-9) & (grid < T_LON + 0.4e-6)) | ((grid > T_LOFF - 20e-9) & (grid < T_END))
    step = grid[1] - grid[0]
    energy = [float(np.sum((v * i)[edges]) * step) for v, i in ((vdsh, p["i(VHD)"]), (vdsl, p["i(VLD)"]))]
    # conduction inside the edge windows is counted again in the conduction loss: a small upper-bound error
    return {"slew": max(fall, rise), "fall": fall, "rise": rise, "vds": float(max(vdsh.max(), vdsl.max())),
            "vg_off": float(max(vgh[low_window].max(), vgl[high_window].max())), "vg_max": float(max(vgh.max(), vgl.max())),
            "vg_min": float(min(vgh.min(), vgl.min())), "energy": energy, "ph_min": float(ph.min()),
            "trace": (grid, ph, vgh, vgl)}


def main():
    r_on, r_off, extra = get("R411"), get("R415"), {"cgs": get("C413"), "rs": get("R451"), "cs": get("C451")}
    cases = [(loop, *corner, i, t) for loop in a("l_loop") for corner in CORNERS for i in (IPH, -IPH) for t in (25, 100)
             if t == 100 or corner[0] == "strong"]       # the slow corner only sets the loss, which T_J takes at 100 degC
    before = [(8e-9, "strong", "low Vth", i, 25) for i in (IPH, -IPH)]
    shown = [(8e-9, "typical", "typical", i, 25) for i in (IPH, -IPH)]
    network = (r_on, r_off, extra)
    done = common.parallel(simulate, [c + network for c in cases + shown] + [c + (47.0, 47.0) for c in before])
    runs, plots, old = done[:len(cases)], done[len(cases):-2], done[-2:]
    rows = [{"loop nH": f"{loop * 1e9:.0f}", "driver": driver, "FET": die, "I A": f"{current:+.0f}", "°C": temp,
             "fall V/ns": f"{r['fall']:.2f}", "rise V/ns": f"{r['rise']:.2f}", "V_DS peak V": f"{r['vds']:.1f}",
             "held-off gate V": f"{r['vg_off']:.2f}", "E_HS µJ": f"{r['energy'][0] * 1e6:.1f}", "E_LS µJ": f"{r['energy'][1] * 1e6:.1f}"}
            for (loop, driver, die, current, temp), r in zip(cases, runs)]
    worst = lambda key: max(r[key] for r in runs)
    margin = min(2.2 - 3.5e-3 * (c[4] - 25) - r["vg_off"] for c, r in zip(cases, runs))
    hot = max(max(r["energy"]) for c, r in zip(cases, runs) if c[4] == 100)
    r_hot = 8.4e-3 * 1.6                                                # S0: maximum R_DS(on), hot
    tj = {f: TA + RTH * (IPH ** 2 * r_hot * 0.95 + hot * f) for f in (20e3, 50e3)}
    # bootstrap at 95 % duty: what the high side's gate network takes in a cycle comes back while the low side is on
    charge, c_boot = 25e-9 + 11.3 * get("C413") + 11.3 / get("R412") / 20e3, 0.85 * get("C311")
    low = {f: 0.05 / f - 0.7e-6 for f in (20e3, 50e3)}
    supply = lambda v, r: {f: 12 - v - charge / c_boot / (1 - math.exp(-t / (r * c_boot))) for f, t in low.items()}
    boot = supply(V_BOOT, 2 * get("R307") + R_DIODE)                    # two legs can recharge through R307 at once
    inner = supply(0.0, R_INNER)                                        # the inner diode alone, even without its drop
    ok = common.report("s2_bridge", "S2: half-bridge", rows, [
        ("PHx slew within TI's 2 V/ns, the lower limit of the two drivers (D-031)", worst("slew") <= 2.0,
         f"{worst('slew'):.2f} V/ns at worst; with 47 Ω (D-027) {max(r['slew'] for r in old):.1f} V/ns"),
        ("Drain-source peak at 50 V, 5 A below 64 V (HW-DRV-005)", worst("vds") <= 64,
         f"{worst('vds'):.1f} V; with 47 Ω {max(r['vds'] for r in old):.1f} V"),
        ("The held-off FET stays below its lowest threshold", margin > 0, f"{margin:.2f} V of margin at worst"),
        ("Gate voltage on the die within ±20 V", worst("vg_max") < 20 and min(r["vg_min"] for r in runs) > -20,
         f"{min(r['vg_min'] for r in runs):.1f} V to {worst('vg_max'):.1f} V"),
        ("High-side gate supply at 95 % duty above 6 V, where the FET's on-resistance is specified", min(boot.values()) > 6,
         f"{boot[20e3]:.1f} V at 20 kHz, {boot[50e3]:.1f} V at 50 kHz; without D311 to D313 at most {inner[20e3]:.1f} V and {max(inner[50e3], 0):.1f} V"),
        ("FET T_J at 50 V, 5 A, 50 kHz, 40 °C at or below 125 °C (HW-DRV-003)", tj[50e3] <= 125,
         f"{tj[50e3]:.0f} °C; {tj[20e3]:.0f} °C at 20 kHz; {hot * 1e6:.0f} µJ a cycle in the worst FET"),
    ], ["R_thJA is the data sheet's 60 K/W on 6 cm² of 70 µm copper. This board has 35 µm on two layers: bring-up decides.",
        "5 A is held for the whole cycle: the standstill case. A turning motor spreads it over six FETs."])
    fig, axes = common.plt.subplots(2, 1, figsize=(8, 5.4), sharex=True)
    for case, r in zip(shown, plots):
        grid, ph, vgh, vgl = r["trace"]
        axes[0].plot(grid * 1e6, ph, label=f"{case[3]:+.0f} A", lw=1)
        axes[1].plot(grid * 1e6, vgh, label=f"high side, {case[3]:+.0f} A", lw=1)
        axes[1].plot(grid * 1e6, vgl, label=f"low side, {case[3]:+.0f} A", lw=1, ls="--")
    axes[0].set(ylabel="phase (V)", title="S2: one switching cycle, typical parts, 8 nH loop, 25 °C")
    axes[1].set(ylabel="gate on the die (V)", xlabel="time (µs)")
    for ax in axes:
        ax.legend(fontsize=7, ncol=2)
        ax.grid(alpha=0.3)
    common.finish(fig, "s2_bridge")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
