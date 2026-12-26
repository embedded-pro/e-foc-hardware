#!/usr/bin/env python3
"""Write the net classes of e-foc-g474: JLCPCB's smallest values without a surcharge (D-053).

    python3 scripts/net_rules.py            write e-foc-g474.kicad_pro
    python3 scripts/net_rules.py --check    exit 1 when a class differs

The kit's netclasses.py sizes the width from the current. This script then sets the values below in place of the kit's
design values. `e-foc-g474.kicad_dru` holds the second half of the rule: 0.30 mm between copper under solder mask.

Sources:
    Track, space, via   jlcpcb.com/capabilities/pcb-capabilities, 1 oz, read 2026-12-26: track and space 0.10 mm.
                        A 0.15 mm hole costs more. So does a 0.20 or 0.25 mm hole with a via below 0.45 mm.
                        JLCPCB prefers a via 0.15 mm larger than its hole.
    High voltage        IPC-2221C Table 6-1, 51 V to 100 V, from the kit's power-pcb-layout 3.8 (a secondary transcription):
                        A7, bare terminations, 0.50 mm. B4, under solder mask, 0.30 mm.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent.parent / ".claude" / "skills" / "pcb-copper" / "scripts"))
import netclasses as NC  # noqa: E402

DESIGN = {"track": 0.10, "clearance": 0.10, "via_drill": 0.30, "via_diameter": 0.45}
HIGH_VOLTAGE_PAD = 0.50
PROJECT = ROOT / "e-foc-g474.kicad_pro"


def wanted(name):
    if name == "Default":
        return {"clearance": DESIGN["clearance"], "track_width": DESIGN["track"], "via_diameter": DESIGN["via_diameter"],
                "via_drill": DESIGN["via_drill"]}
    s = NC.spec(name, DESIGN, NC.OZ_MM, NC.OZ_MM, NC.DT)
    if s is None:
        raise SystemExit(f"{name}: not a class of the kit's standard set")
    volts = s["volts"] or 0
    if volts > 100:
        raise SystemExit(f"{name}: above 100 V, this script has no clearance")
    return {"clearance": HIGH_VOLTAGE_PAD if volts > 50 else s["clearance"], "track_width": s["track_width"],
            "via_diameter": s["via_diameter"], "via_drill": s["via_drill"]}


def main():
    project = json.loads(PROJECT.read_text(encoding="utf-8"))
    stale = []
    for c in project["net_settings"]["classes"]:
        want = wanted(c["name"])
        stale += [f"{c['name']}: {k} is {c.get(k)}, should be {v}" for k, v in want.items() if c.get(k) != v]
        c.update(want)
    if "--check" in sys.argv:
        print("\n".join(stale) or "net classes match")
        return 1 if stale else 0
    PROJECT.write_text(json.dumps(project, indent=2) + "\n", encoding="utf-8")
    print(f"{len(stale)} values changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
