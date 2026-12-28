#!/usr/bin/env python3
"""S1: power entry: hot plug, reversed supply (cold, and soon after switch-off), surge.

The source is a stiff voltage behind R and L: a supply's output capacitor, not its DC current limit, feeds the first
100 us. R is the total outside the board: capacitor ESR, leads and contacts. 1 uH is about 1 m of cable pair.
"""
import sys

import numpy as np

import common
from common import a, get

I_DM = 100.0            # KIA35P10AD, each
I2T = 15.0              # 0458010.DR, nominal melting
E_AS = 0.345             # KIA35P10AD, single pulse
BUCK_STOP = 13.3         # V: the 12 V buck empties C101 to here in 0.3 s (S0); after that only dividers do


def board(tvs="SMDJ51HI", blocker=True, fet="KIA35P10"):
    text = f"""
VF VIN VINA 0
RFUSE VINA VINF 4.65m
M1 VINF PFET_G VB1 {fet}
M2 VINF PFET_G VB2 {fet}
VM1 VB1 VBUS 0
VM2 VB2 VBUS 0
D102 PFET_G VBUS BZT52C12
R101 PFET_G 0 {get('R101')}
D101 0 VBUS {tvs}
C101 VBUS C1A {get('C101')}
R1 C1A C1B {a('esr_c101')}
L1 C1B 0 {a('esl_c101')}
CCER VBUS 0 {7 * a('c_2u2_at_50v')}
REN VBUS 0 {get('R201') + get('R202')}
RSNS VBUS 0 {get('R551') + get('R552')}
BLOAD VBUS 0 I = 2.2/max(V(VBUS),5)*0.5*(1+tanh((V(VBUS)-13.3)*20))
DLA 0 LEG DLEG
DLB LEG VBUS DLEG
"""
    if blocker:
        text += f"""Q103 QC QB VBUS MMBT5401
R104 QC PFET_G {get('R104')}
R102 QB VINF {get('R102')}
R103 QB QS {get('R103')}
C103 QS VINF {get('C103')}
"""
    return common.include("devices.lib") + text


def go(name, source, extra, t_end, step, **k):
    vec = ["v(VBUS)", "v(PFET_G)", "i(VF)", "i(VM1)", "i(VM2)", "v(VINF)", "i(VTVS)"]
    net = board(**k).replace("D101 0 VBUS", "VTVS TV 0 0\nD101 TV VBUS")
    r = common.run(f"s1_{name}", ".options method=gear reltol=1e-3\n" + net + source + extra, vec, f"tran {step} {t_end} 0 {step} uic" if ".ic" in extra else f"tran {step} {t_end} 0 {step}")
    i, t = r["i(VF)"], r["x"]
    each = np.maximum(np.abs(r["i(VM1)"]), np.abs(r["i(VM2)"]))
    vgs = r["v(PFET_G)"] - r["v(VBUS)"]
    return {"i": float(np.abs(i).max()), "each": float(each.max()), "i2t": float(np.trapezoid(i ** 2, t)), "vbus": float(r["v(VBUS)"].max()),
            "vbus_min": float(r["v(VBUS)"].min()), "vgs": float(np.abs(vgs).max()), "itvs": float(np.abs(r["i(VTVS)"]).max()), "vend": float(r["v(VBUS)"][-1]), "vds": float((r["v(VBUS)"] - r["v(VINF)"]).max()), "r": r}


def hot_plug(rs, ls, tvs="SMDJ51LO"):
    return go(f"plug_{rs}_{ls}", f"VS S0 0 PWL(0 0 10u 0 10.1u 50)\nRS S0 S1 {rs}\nLS S1 VIN {ls}\n", "", "1.5m", "0.2u", tvs=tvs)


def reverse(residual, ls, blocker=True, volts=-50, rs=0.1):
    """`volts` applied while VBUS still holds `residual` volts and the P-FET gates follow it."""
    vg = max(residual - 11.9, 0)
    ic = f".ic v(VBUS)={residual} v(C1A)=0 v(C1B)=0 v(PFET_G)={vg} v(VINF)={residual} v(VIN)={residual} v(VINA)={residual} v(VB1)={residual} v(VB2)={residual} v(LEG)={residual / 2} v(QB)={residual} v(QS)={residual}\n"
    return go(f"rev_{residual}_{ls * 1e9:.0f}_{volts}_{blocker:d}", f"SW S1 VIN CT 0 SWR\n.model SWR SW (Ron=1m Roff=10meg Vt=0.5 Vh=0.1)\nVC CT 0 PWL(0 0 20u 0 21u 1)\n"
              f"VS S0 0 {volts}\nRS S0 S2 {rs}\nLS S2 S1 {ls}\nRD S2 S1 50\n", ic, "2m", "0.5u", blocker=blocker)


def stays_reversed(volts=-50):
    """A reversed supply that nobody switches off: R102 draws its current out of the empty bus through Q103's emitter and base."""
    return go("rev_stays", f"VS S0 0 PWL(0 0 10m {volts})\nRS S0 VIN 1\n", "", "1.5", "1m")


START = ".nodeset v(VBUS)=50 v(VINF)=50 v(PFET_G)=38\n"         # P-FETs on; without it the solver can start with them off


def surge(peak):
    """10/1000 us current into a 50 V bus whose supply takes none of it, highest-voltage TVS."""
    return go("surge", "VS S0 0 50\nRS S0 VIN 100\n", f"IS 0 VBUS PWL(0 0 0.1m 0 0.11m {peak} 1.1m {peak / 2} 2.1m {peak / 4})\n" + START, "2.2m", "0.5u")


def brake(amps):
    """Regeneration current, hot FETs at their maximum on-resistance, 125 degC: the blocker must stay off."""
    return go("brake", "VS S0 0 50\nRS S0 VIN 0.1\n", f".temp 125\nIB 0 VBUS PWL(0 0 0.1m 0 0.11m {amps})\n" + START, "20m", "10u", fet="KIA35P10HOT")


def main():
    plugs = [(rs, ls) for rs in (0.05, 0.1, 0.25, 0.5, 1.0) for ls in (0.5e-6, 2e-6)]
    plug = common.parallel(hot_plug, plugs)
    backs = [(res, ls) for res in (0, 2, 5, BUCK_STOP) for ls in (0.3e-6, 1e-6)]
    back = common.parallel(reverse, backs)
    bare = common.parallel(reverse, [(BUCK_STOP, ls, False) for ls in (0.3e-6, 1e-6)])
    short = common.parallel(reverse, [(50.0, ls, True, 0) for ls in (0.3e-6, 1e-6)])
    hit, regen, stays = surge(32), brake(6.6), stays_reversed()
    row = lambda case, m: {"case": case, "input A": f"{m['i']:.0f}", "A in each P-FET": f"{m['each']:.0f}", "I²t A²s": f"{m['i2t']:.2f}",
                           "bus max V": f"{m['vbus']:.1f}", "V_GS max V": f"{m['vgs']:.1f}"}
    rows = [row(f"hot plug, {rs * 1e3:.0f} mΩ, {ls * 1e6:.1f} µH", m) for (rs, ls), m in zip(plugs, plug)]
    rows += [row(f"−50 V on a bus at {res} V, {ls * 1e6:.1f} µH", m) for (res, ls), m in zip(backs, back)]
    rows += [row(f"the same at 13.3 V without Q103, {ls * 1e6:.1f} µH", m) for ls, m in zip((0.3e-6, 1e-6), bare)]
    rows += [row(f"input shorted at 50 V, {ls * 1e6:.1f} µH", m) for ls, m in zip((0.3e-6, 1e-6), short)]
    rows += [row("surge, 32 A 10/1000 µs", hit), row("6.6 A of braking, hot", regen)]
    allowed = [m for (rs, _), m in zip(plugs, plug) if rs >= 0.25]
    every = plug + back + short + [hit, regen]
    worst = lambda ms, key: max(m[key] for m in ms)
    energy = max(0.5 * ls * m["i"] ** 2 for (_, ls), m in zip(backs + [(0, 0.3e-6), (0, 1e-6)], back + short))
    end = regen["r"]
    started = all(m["r"]["v(VBUS)"][0] - m["r"]["v(PFET_G)"][0] > 10 for m in (hit, regen))
    vgs_brake = float(end["v(VBUS)"][-1] - end["v(PFET_G)"][-1])
    ok = common.report("s1_power_entry", "S1: power entry", rows, [
        ("Hot plug through 0.25 Ω or more: each P-FET within its 100 A pulse rating (HW-PWR-009)", worst(allowed, "each") <= I_DM, f"{worst(allowed, 'each'):.0f} A; {worst(plug, 'each'):.0f} A through 50 mΩ"),
        ("Reversed supply on a bus of 0 V to 13.3 V: each P-FET within 100 A (HW-PWR-002)", worst(back, "each") <= I_DM, f"{worst(back, 'each'):.0f} A; {worst(bare, 'each'):.0f} A without Q103"),
        ("Reversed supply, the first 2 ms: the bus does not go below −0.3 V", min(m["vbus_min"] for m in back) >= -0.3, f"{min(m['vbus_min'] for m in back):.2f} V; {min(m['vbus_min'] for m in bare):.1f} V without Q103"),
        ("Reversed supply that stays on: the bus settles above −0.7 V, at less than 1 mA (D-069)", stays["vend"] >= -0.7 and abs(stays["r"]["i(VF)"][-1]) < 1e-3,
         f"{stays['vend']:.2f} V and {abs(stays['r']['i(VF)'][-1]) * 1e3:.2f} mA after 1.5 s; U201 allows −0.3 V (SNVSC73B 7.1)"),
        ("Input shorted at 50 V: each P-FET within 100 A", worst(short, "each") <= I_DM, f"{worst(short, 'each'):.0f} A"),
        ("Fuse whole in every case: I²t below 15 A²s", worst([m for m in every if m is not regen], "i2t") < I2T, f"{worst([m for m in every if m is not regen], 'i2t'):.1f} A²s; {worst(bare, 'i2t'):.0f} A²s without Q103"),
        ("Bus below 80 V (HW-PWR-003)", worst(every, "vbus") < 80, f"{worst(every, 'vbus'):.1f} V"),
        ("P-FET gate within ±20 V", worst(every, "vgs") < 20, f"{worst(every, 'vgs'):.1f} V"),
        ("Avalanche energy when the blocker opens below a tenth of the 345 mJ rating", energy < E_AS / 10, f"{energy * 1e3:.1f} mJ"),
        ("Braking at the 6.6 A trip leaves the P-FETs on", vgs_brake > 10, f"V_GS {vgs_brake:.1f} V at the end"),
        ("The surge and braking cases start with the P-FETs on", started, "V_GS above 10 V at time zero"),
    ], ["When the blocker opens, the leads' inductance puts the P-FETs in avalanche for under 1 µs, at more than the 28 A of the data sheet's avalanche test. The energy is small, but the current is outside what the maker tested.",
        "The P-FET and TVS models come from data sheet values. The P-FETs share the current evenly in the model."])
    fig, axes = common.plt.subplots(1, 2, figsize=(9, 3.6))
    for (rs, ls), m in zip(plugs, plug):
        if ls == 2e-6:
            axes[0].plot(m["r"]["x"] * 1e6, m["r"]["i(VF)"], label=f"{rs * 1e3:.0f} mΩ", lw=1)
    axes[0].axhline(2 * I_DM, color="k", ls=":", lw=1, label="both P-FETs' rating")
    axes[0].set(title="S1: hot plug at 50 V, 2 µH", xlabel="time (µs)", ylabel="input current (A)", xlim=(0, 250))
    for label, m in (("without Q103", bare[1]), ("with Q103", back[-1])):
        axes[1].plot(m["r"]["x"] * 1e6, -m["r"]["i(VF)"], label=label, lw=1)
    axes[1].axhline(2 * I_DM, color="k", ls=":", lw=1, label="both P-FETs' rating")
    axes[1].set(title="S1: −50 V on a bus still at 13.3 V, 1 µH", xlabel="time (µs)", ylabel="reverse current (A)", xlim=(0, 400))
    for ax in axes:
        ax.legend(fontsize=7)
        ax.grid(alpha=0.3)
    common.finish(fig, "s1_power_entry")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
