"""Shared by S1 to S4: schematic values, ngspice runs, results and plots.

Every R and C value comes from the drawn schematic (get). What a schematic does not say is in ASSUMPTIONS, with its source.
PROPOSED holds candidate changes ({ref: value}) that get() applies on top of the schematic; empty when none is open.
"""
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent
RESULTS, PLOTS, WORK, MODELS = ROOT / "results", ROOT / "plots", ROOT / "work", ROOT / "models"
sys.path.insert(0, str(ROOT.parents[2] / ".claude" / "skills" / "circuit-simulation" / "scripts"))
import kicad_values as KV  # noqa: E402
import spice as SPICE  # noqa: E402

DESIGN = KV.Design(ROOT.parent)
PROPOSED = DESIGN.proposed

ASSUMPTIONS = {
    "c_2u2_at_50v": (1.1e-6, "CC1206KKX7R0BB225 (2.2 uF 100 V X7R 1206) at 50 V: -50 %, no maker's curve at hand"),
    "esl_1206": (1.0e-9, "1206 MLCC with its pads and vias"),
    "esl_0603": (0.6e-9, "0603 MLCC with its pads and vias"),
    "l_shunt": (1.5e-9, "2512 shunt with its pads"),
    "l_loop": ((4e-9, 8e-9), "Best case and layout limit (D-031) of the half-bridge loop on two layers, without the FET packages, the shunts and the capacitors"),
    "l_common": (12e-9, "SHUNT_COM from the farthest leg to R407, and its return in the plane (D-035): copper of the Phase 3 placement"),
    "l_gate": (20e-9, "Gate track and return from the FET to the gate parts right of SHUNT_COM, up to 18 mm, and on to U301"),
    "esr_c101": (20e-3, "PA80V220M12X17 data sheet, 100 kHz: the maximum"),
    "esl_c101": (10e-9, "12.5 x 17 mm radial capacitor"),
}


def a(name):
    return ASSUMPTIONS[name][0]


USED = {}


def get(ref):
    USED[ref] = DESIGN.get(ref)
    return USED[ref]


def run(name, netlist, vectors, analysis, pspice=False, timeout=120):
    return SPICE.run(name, netlist, vectors, analysis, work=WORK, pspice=pspice, timeout=timeout)


def include(*names):
    return SPICE.include(MODELS, *names)


def parallel(function, cases, workers=4):
    """[function(*case)] in order; ngspice runs in its own process, so threads are enough."""
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(lambda case: function(*case), cases))


def save(name, payload):
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps(payload, indent=2, default=float) + "\n", encoding="utf-8")


def finish(fig, name):
    PLOTS.mkdir(exist_ok=True)
    fig.tight_layout()
    fig.savefig(PLOTS / f"{name}.png", dpi=110)
    plt.close(fig)


def report(name, title, rows, checks, notes=()):
    """results/<name>.json and results/<name>.md. The JSON keeps the schematic values used: sizing.py --check compares them. checks: [(text, passed, detail)]. Returns True when all pass."""
    save(name, {"title": title, "values": dict(sorted(USED.items())), "rows": rows, "checks": [{"check": c, "pass": bool(p), "detail": d} for c, p, d in checks]})
    lines = [f"## {title}", ""]
    if rows:
        heads = list(rows[0])
        lines += ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
        lines += ["| " + " | ".join(str(r[h]) for h in heads) + " |" for r in rows] + [""]
    lines += ["| Check | Result | |", "|---|---|---|"]
    lines += [f"| {c} | {d} | {'PASS' if p else '**FAIL**'} |" for c, p, d in checks] + [""]
    lines += [f"- {n}" for n in notes]
    (RESULTS / f"{name}.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print("\n".join(lines))
    return all(p for _, p, _ in checks)
