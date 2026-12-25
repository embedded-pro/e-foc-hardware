"""Part helpers for the sheets: passives from bom/passives.json, the other parts from bom/key-parts.csv.

Each helper places the symbol and labels its pins with the given nets. A later `rail`, `link` or `path` on the same pin
draws the wire instead, and fails if the nets disagree.
"""
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[3]
PASSIVES = json.loads((ROOT / "bom" / "passives.json").read_text(encoding="utf-8"))
with open(ROOT / "bom" / "key-parts.csv", encoding="utf-8") as handle:
    ACTIVE = {row["mpn"]: row for row in csv.DictReader(handle)}

FOOTPRINT = {"R0603": "Resistor_SMD:R_0603_1608Metric", "C0603": "Capacitor_SMD:C_0603_1608Metric",
             "C0805": "Capacitor_SMD:C_0805_2012Metric", "C1206": "Capacitor_SMD:C_1206_3216Metric"}
RAILS = {"VBUS", "+12V", "+5V", "+3V3", "VDDA", "GND"}


def _beside(p, rot):
    """Reference and value to the right of a vertical part, above a horizontal one."""
    p.fpos = (2.54, -1.27, "left") if rot % 180 == 0 else None


def R(sh, ref, value, x, y, n1, n2, purpose, rot=0, dnp=False):
    """0603 resistor. rot 0: vertical, pin 1 on top. rot 90: horizontal, pin 1 on the left."""
    entry = PASSIVES[f"R_{value}_0603"]
    shown = value.replace("k0.1", "k 0.1%")
    p = sh.part("Device:R", ref, shown, (x, y), rot, fp=FOOTPRINT["R0603"], lcsc=entry["lcsc"], mpn=entry["mpn"],
                dnp=dnp, Purpose=purpose)
    _beside(p, rot)
    sh.net(p["1"], n1)
    sh.net(p["2"], n2)
    return p


def C(sh, ref, key, x, y, n1, n2, purpose, rot=0, dnp=False):
    """Ceramic capacitor from its catalogue key: value_package_voltage_dielectric."""
    entry = PASSIVES[f"C_{key}"]
    value, package, voltage = key.split("_")[:3]
    p = sh.part("Device:C", ref, f"{value} {voltage}", (x, y), rot, fp=FOOTPRINT[f"C{package}"], lcsc=entry["lcsc"],
                mpn=entry["mpn"], dnp=dnp, Purpose=purpose)
    _beside(p, rot)
    if rot % 180 == 0:
        p.fpos = (3.05, -1.27, "left")
    sh.net(p["1"], n1)
    sh.net(p["2"], n2)
    return p


def active(sh, ref, mpn, lib_id, fp, x, y, purpose, rot=0, value=None, unit=1, mirror=None):
    row = ACTIVE[mpn]
    hand = {"hand": {"in_bom": False, "Assembly": "hand"}, "option": {"dnp": True}}.get(row["assembly"], {})   # D-045, D-047
    return sh.part(lib_id, ref, value or mpn, (x, y), rot, unit=unit, fp=fp, lcsc=row["lcsc"], mpn=row["mpn"],
                   mirror=mirror, Purpose=purpose, **hand)


def net_tie(sh, ref, x, y, n1, n2, purpose, rot=0):
    """Kelvin tap: pin 1 on the shunt pad, pin 2 to the amplifier. No BOM line."""
    p = sh.part("Device:NetTie_2", ref, "Kelvin", (x, y), rot, fp="NetTie:NetTie-2_SMD_Pad0.5mm", in_bom=False,
                Purpose=purpose)
    p.fpos = (-2.54, -3.81, "left")
    p.hide_value = True
    sh.net(p["1"], n1)
    sh.net(p["2"], n2)
    return p


def test_points(sh, x0, y, first, nets, pitch=11.43):
    """Probe pads in a row (HW-MFG-003): 1.5 mm for rails and ground, 1.0 mm for signals. The label is the value."""
    for i, net in enumerate(nets):
        ground = net == "GND"
        tp = sh.part("Connector:TestPoint", f"TP{first + i}", net, (x0 + pitch * i, y), 0 if ground else 180,
                     fp=f"TestPoint:TestPoint_Pad_D{'1.5' if net in RAILS else '1.0'}mm", in_bom=False,
                     Purpose="probe point")
        tp.hide_value = True
        tp.fpos = (1.27, -3.81, "left") if ground else (1.27, 3.81, "left")
        sh.net(tp["1"], net)


def classes(sh, x, y, rows, table, col_w=60.96):
    """Net-class table of the sheet: {class: [nets]}."""
    for cls, nets in table.items():
        for net in nets:
            sh.netclass(net, cls)
    sh.class_table(x, y, rows=rows, col_w=col_w)
