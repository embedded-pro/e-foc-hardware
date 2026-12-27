#!/usr/bin/env python3
"""S4: braking with a supply that takes nothing back: the 54 V trip, then the motor's inductance empties into the bus.

The motor is its line-to-line inductance and back-EMF. Until the trip the firmware regenerates a constant current into
C101. At the trip all FETs go off and the current runs on through the body diodes, against bus minus back-EMF.
"""
import sys

import common
from common import a, get

TRIP = (51.6, 54.0, 56.4)       # S0: divider, reference and COMP4 offset
DELAY = 1.5e-6                  # COMP4, TIM1 break, driver 0.2 us and gate turn-off (S2)


def brake(l_motor, amps, trip, emf):
    r1, r2 = get("R551"), get("R552")
    k = r2 / (r1 + r2)
    net = common.include("devices.lib") + f"""
.options method=gear reltol=1e-3
C101 VBUS C1A {0.8 * get('C101')} IC=50
R1 C1A 0 {a('esr_c101')}
D101 0 VBUS SMDJ51HI
R551 VBUS SENSE {r1}
R552 SENSE 0 {r2}
C551 SENSE 0 {get('C551')} IC={50 * k}
BTRIP SET 0 V = V(SENSE) > {trip * k} ? 5 : 0
DLATCH SET HOLD DI
CH HOLD 0 1n IC=0
RH HOLD 0 1e9
RDEL HOLD OFFD 1k
CDEL OFFD 0 {DELAY / 1e3 / 0.6:.4g} IC=0
* FETs on: the drive holds the current. FETs off: it falls through two body diodes against bus - EMF
LM E1 E2 {l_motor} IC={amps}
VE E1 0 {emf}
BDRV E2 0 V = V(OFFD) > 2 ? V(VBUS) + 1.5 : {emf}
BBUS 0 VBUS I = i(LM) > 0 ? i(LM) : 0
.model DI D (Is=1e-12 N=0.1)
"""
    r = common.run(f"s4_{l_motor:.4g}_{amps}_{trip}_{emf}", net, ["v(VBUS)", "i(LM)", "v(OFFD)"], "tran 0.5u 8m 0 0.5u uic")
    off = r["x"][r["v(OFFD)"] > 2]
    return {"bus": float(r["v(VBUS)"].max()), "off": float(off[0]) if len(off) else None, "r": r}


def main():
    cases = [(l, i, TRIP[2], 50.0) for l in (0.2e-3, 1e-3, 5e-3, 10e-3) for i in (5.0, 6.6)]
    cases += [(1e-3, 5.0, trip, 50.0) for trip in TRIP[:2]]
    runs = common.parallel(brake, cases)
    rows = [{"motor, line to line": f"{l * 1e3:.1f} mH", "current": f"{i} A", "trip": f"{t} V", "FETs off at": f"{r['off'] * 1e6:.0f} µs" if r["off"] else "never", "bus max V": f"{r['bus']:.1f}"}
            for (l, i, t, _), r in zip(cases, runs)]
    worst = max(r["bus"] for r in runs)
    ok = common.report("s4_braking", "S4: braking and the over-voltage trip", rows, [
        ("The trip acts in every case", all(r["off"] for r in runs), "50 V bus, supply takes nothing back"),
        ("Bus below 80 V, the FETs' rating (HW-SNS-005)", worst < 80, f"{worst:.1f} V at worst, 10 mH and 6.6 A or less"),
        ("Bus below the driver's and buck's limits, 85 V", worst < 85, f"{worst:.1f} V"),
    ], ["C101 at 80 % of nominal, the TVS with the highest breakdown, back-EMF of 50 V line to line: motor at the top of its speed.",
        "A motor driven faster than that charges the bus through the body diodes with the FETs off. Only D101 then limits it, and not for long.",
        "These are the hardware's thresholds. The firmware still trips at 58 V in software (`docs/firmware-interface.md`)."])
    fig, ax = common.plt.subplots(figsize=(7, 3.4))
    for (l, i, t, _), r in zip(cases, runs):
        if i == 6.6:
            ax.plot(r["r"]["x"] * 1e3, r["r"]["v(VBUS)"], label=f"{l * 1e3:.1f} mH", lw=1.2)
    ax.axhline(TRIP[2], color="k", ls=":", lw=0.8)
    ax.set(title="S4: 6.6 A of braking into an unloaded bus, highest trip (dotted)", xlabel="time (ms)", ylabel="bus (V)", xlim=(0, 3))
    ax.legend(fontsize=7)
    ax.grid(alpha=0.3)
    common.finish(fig, "s4_braking")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
