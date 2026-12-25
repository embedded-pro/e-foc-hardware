#!/usr/bin/env python3
"""Write the e-foc-g474 project library: the parts KiCad 10's standard libraries lack.

    python3 scripts/make_library.py            write
    python3 scripts/make_library.py --check    exit 1 when a file differs from what this script writes

Sources:
    DRV8300D     TI SLVSFG5D Table 6-2, PW package (TSSOP-20). The footprint is KiCad's.
    LMR38010     TI SNVSC73B Table 6-1, DDA package (HSOIC-8, thermal pad = pin 9). The footprint is KiCad's,
                 with its thermal vias at 0.3/0.7 mm: 0.2/0.5 mm leaves 0.15 mm of ring, and JLCPCB wants 0.18 mm.
    TCAN3413     TI SLLSFS8A Table 4-1, D package (SOIC-8). The footprint is KiCad's.
    TSDSON-8FL   Pad positions from the EasyEDA land for C534680. The pads cover every lead in Infineon's outline
                 drawing (BSZ084N08NS5 data sheet Rev. 2.2, figure 1), nominal size, gate at the right corner.
                 ASSUMPTION: Infineon's own land drawing could not be downloaded; check the land against it.
    K3-2380S-E1  Land pattern in the switch's drawing (C145837). Pad numbers are ours: 1-2-3 is the left column and
                 4-5-6 the right one, top to bottom; 2 and 5 are the commons, 1 and 4 close at the same end.
    TMPC1265     Land in TAI-TECH's TMPC1265HP data sheet (C2880059): L 14.2, G 8.0, H 5.0 mm. The pads are longer on the
                 outside, L 15.2 mm, so that a soldering iron reaches them (D-047).
"""
import os
import pathlib
import sys

OUT = pathlib.Path(__file__).resolve().parent.parent
LIB = "e-foc-g474"

DRV8300D = dict(
    name="DRV8300DPW", ref="U", footprint="Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
    datasheet="https://www.ti.com/lit/ds/symlink/drv8300d.pdf",
    description="Three-phase gate driver, 100 V, bootstrap diodes inside, TSSOP-20 (pins: TI SLVSFG5D Table 6-2)",
    body=(-12.7, -30.48, 12.7, 30.48),
    pins=[("7", "GVDD", "power_in", 0.0, 33.02, 270), ("8", "GND", "power_in", 0.0, -33.02, 90)]
    + [(n, name, "input", -15.24, y, 0) for n, name, y in (
        ("1", "INHA", 22.86), ("4", "INLA", 17.78), ("2", "INHB", 2.54), ("5", "INLB", -2.54),
        ("3", "INHC", -17.78), ("6", "INLC", -22.86))]
    + [(n, name, kind, 15.24, y, 180) for phase, top in ((("20", "18", "19", "11", "A"), 27.94),
                                                         (("17", "15", "16", "10", "B"), 7.62),
                                                         (("14", "12", "13", "9", "C"), -12.7))
       for n, name, kind, y in ((phase[0], "BST" + phase[4], "passive", top),
                                (phase[1], "SH" + phase[4], "passive", top - 7.62),
                                (phase[2], "GH" + phase[4], "output", top - 10.16),
                                (phase[3], "GL" + phase[4], "output", top - 12.7))],
    hide_names=False,
)
LMR38010 = dict(
    name="LMR38010SDDA", ref="U",
    footprint="e-foc-g474:HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm_ThermalVias0.3mm",
    datasheet="https://www.ti.com/lit/ds/symlink/lmr38010.pdf",
    description="4.2 V to 80 V, 1 A buck converter, HSOIC-8 PowerPAD (pins: TI SNVSC73B Table 6-1)",
    body=(-10.16, -12.7, 10.16, 10.16),
    pins=[("3", "VIN", "power_in", -12.7, 7.62, 0), ("2", "EN", "input", -12.7, 0.0, 0),
          ("4", "RT/SYNC", "passive", -12.7, -7.62, 0),
          ("7", "BOOT", "passive", 12.7, 7.62, 180), ("8", "SW", "power_out", 12.7, 0.0, 180),
          ("5", "FB", "input", 12.7, -5.08, 180), ("6", "PG", "open_collector", 12.7, -10.16, 180),
          ("1", "GND", "power_in", -2.54, -15.24, 90), ("9", "EP", "power_in", 2.54, -15.24, 90)],
    hide_names=False,
)
TCAN3413 = dict(
    name="TCAN3413D", ref="U", footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    datasheet="https://www.ti.com/lit/ds/symlink/tcan3413.pdf",
    description="CAN FD transceiver, 3.3 V, 58 V bus fault protection, SOIC-8 (pins: TI SLLSFS8A Table 4-1)",
    body=(-7.62, -7.62, 7.62, 5.08),
    pins=[("1", "TXD", "input", -10.16, 2.54, 0), ("4", "RXD", "output", -10.16, 0.0, 0),
          ("5", "VIO", "power_in", -10.16, -2.54, 0), ("8", "STB", "input", -10.16, -5.08, 0),
          ("3", "VCC", "power_in", 0.0, 7.62, 270), ("2", "GND", "power_in", 0.0, -10.16, 90),
          ("7", "CANH", "bidirectional", 10.16, 0.0, 180), ("6", "CANL", "bidirectional", 10.16, -2.54, 180)],
    hide_names=False,
)


def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def font(hide=False, justify=None):
    j = f" (justify {justify})" if justify else ""
    h = " (hide yes)" if hide else ""
    return f"(effects (font (size 1.27 1.27)){j}{h})"


def symbol(d):
    x0, y0, x1, y1 = d["body"]
    lines = [f"\t(symbol {q(d['name'])}",
             "\t\t(exclude_from_sim no) (in_bom yes) (on_board yes)",
             *(["\t\t(pin_names (hide yes))"] if d["hide_names"] else []),
             f"\t\t(property \"Reference\" {q(d['ref'])} (at {x0} {y1 + 1.27} 0) {font(justify='left')})",
             f"\t\t(property \"Value\" {q(d['name'])} (at {x0} {y0 - 1.27} 0) {font(justify='left')})",
             f"\t\t(property \"Footprint\" {q(d['footprint'])} (at 0 0 0) {font(hide=True)})",
             f"\t\t(property \"Datasheet\" {q(d['datasheet'])} (at 0 0 0) {font(hide=True)})",
             f"\t\t(property \"Description\" {q(d['description'])} (at 0 0 0) {font(hide=True)})",
             f"\t\t(symbol {q(d['name'] + '_0_1')}",
             f"\t\t\t(rectangle (start {x0} {y1}) (end {x1} {y0}) (stroke (width 0.254) (type default)) "
             f"(fill (type background)))",
             "\t\t)",
             f"\t\t(symbol {q(d['name'] + '_1_1')}"]
    for num, name, kind, x, y, ang in d["pins"]:
        lines.append(f"\t\t\t(pin {kind} line (at {x} {y} {ang}) (length 2.54) (name {q(name)} {font()}) "
                     f"(number {q(num)} {font()}))")
    lines += ["\t\t)", "\t\t(embedded_fonts no)", "\t)"]
    return "\n".join(lines)


def symbol_library():
    return ("(kicad_symbol_lib\n\t(version 20251024)\n\t(generator \"e_foc_g474_make_library\")\n"
            "\t(generator_version \"10.0\")\n" + symbol(DRV8300D) + "\n" + symbol(LMR38010) + "\n"
            + symbol(TCAN3413) + "\n)\n")


def pad(number, x, y, w, h):
    return (f'\t(pad "{number}" smd roundrect (at {x} {y}) (size {w} {h}) (layers "F.Cu" "F.Mask" "F.Paste") '
            f'(roundrect_rratio {round(min(0.25, 0.05 / min(w, h)), 3)}))')


def footprint(name, descr, tags, datasheet, body, courtyard, text_y, pads, silk):
    """A top-side footprint: fab outline `body` (w, h), `courtyard` (x0, y0, x1, y1), `silk` line list."""
    w, h = body
    x0, y0, x1, y1 = courtyard

    def prop(key, value, y, layer, hide=False, size=1):
        return (f'\t(property "{key}" "{value}" (at 0 {y} 0) (layer "{layer}"){" (hide yes)" if hide else ""} '
                f'(effects (font (size {size} {size}) (thickness 0.15))))')

    lines = [f'(footprint "{name}"', "\t(version 20260206)", '\t(generator "e_foc_g474_make_library")', '\t(layer "F.Cu")',
             f'\t(descr "{descr}")', f'\t(tags "{tags}")', prop("Reference", "REF**", -text_y, "F.SilkS"),
             prop("Value", name, text_y, "F.Fab"), prop("Datasheet", datasheet, 0, "F.Fab", True),
             prop("Description", "", 0, "F.Fab", True), "\t(attr smd)",
             f'\t(fp_rect (start {-w / 2} {-h / 2}) (end {w / 2} {h / 2}) (stroke (width 0.1) (type solid)) (fill no) '
             '(layer "F.Fab"))',
             f'\t(fp_rect (start {x0} {y0}) (end {x1} {y1}) (stroke (width 0.05) (type solid)) (fill no) '
             '(layer "F.CrtYd"))']
    lines += [f'\t(fp_line (start {a} {b}) (end {c} {d}) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))'
              for a, b, c, d in silk]
    return "\n".join(lines + pads + ["\t(embedded_fonts no)", ")"]) + "\n"


def tsdson():
    """Pin 1 bottom left, gate = pin 4 bottom right, drain on top (EasyEDA orientation)."""
    pads = [pad(n, x, 1.5, 0.35, 1.0) for n, x in ((1, -0.975), (2, -0.325), (3, 0.325), (4, 0.975))]
    pads.append(pad(2, -0.325, 1.25, 1.65, 0.5))       # source strip: joins pads 1 to 3
    pads += [pad(5, x, -1.5, 0.35, 0.9) for x in (-0.975, -0.325, 0.325, 0.975)]
    pads.append(pad(5, 0, -0.39, 2.3, 1.7))
    return footprint("Infineon_TSDSON-8FL_3.3x3.3mm_P0.65mm", "Infineon PG-TSDSON-8 FL, 3.3 x 3.3 mm, P0.65 mm; "
                     "sources in scripts/make_library.py", "TSDSON-8 FL MOSFET", "", (3.3, 3.3),
                     (-1.9, -2.2, 1.9, 2.25), 3.2, pads,
                     [(-1.77, -1.77, -1.77, 1.77), (1.77, -1.77, 1.77, 1.77), (-1.77, 1.77, -1.45, 1.77)])


def slide_switch():
    pads = [pad(n, x, y, *SW_PAD) for n, x, y in ((1, -SW_X, -2.0), (2, -SW_X, 0.0), (3, -SW_X, 2.0),
                                                  (4, SW_X, -2.0), (5, SW_X, 0.0), (6, SW_X, 2.0))]
    pads += [f'\t(pad "" np_thru_hole circle (at 0 {y}) (size 0.9 0.9) (drill 0.9) (layers "*.Cu" "*.Mask"))'
             for y in (-2.25, 2.25)]
    return footprint("SW_DPDT_Slide_K3-2380S-E1", "DPDT slide switch K3-2380S-E1, 7.2 x 4 mm; sources in "
                     "scripts/make_library.py", "DPDT slide switch", "", (4.0, 7.2), (-3.75, -3.9, 3.75, 3.9), 5.0, pads,
                     [(-2.12, -3.72, 2.12, -3.72), (-2.12, 3.72, 2.12, 3.72), (-2.12, -3.72, -2.12, -2.8)])


def choke():
    pads = [pad(n, x, 0, 3.6, 5.0) for n, x in ((1, -5.8), (2, 5.8))]
    return footprint(CHOKE, "TAI-TECH TMPC1265HP moulded inductor, 13.5 x 12.5 x 6.2 mm, longer pads for hand soldering; sources in "
                     "scripts/make_library.py", "power inductor", "", (13.5, 12.5), (-7.85, -6.6, 7.85, 6.6), 7.6, pads,
                     [(x, y, x, 2.8 if y > 0 else -2.8) for x in (-6.86, 6.86) for y in (-6.36, 6.36)]
                     + [(-6.86, y, 6.86, y) for y in (-6.36, 6.36)])


def hsop():
    """KiCad's HSOP-8 with larger thermal vias."""
    share = pathlib.Path(os.environ.get("KICAD10_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
    name = "HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm_ThermalVias"
    text = (share / "Package_SO.pretty" / f"{name}.kicad_mod").read_text(encoding="utf-8")
    old, new = "(size 0.5 0.5)\n\t\t(drill 0.2)", "(size 0.7 0.7)\n\t\t(drill 0.3)"
    assert text.count(old) == 6, "KiCad changed its HSOP-8 footprint"
    return text.replace(old, new).replace(name, HSOP)


HSOP = "HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm_ThermalVias0.3mm"
CHOKE = "L_TAI-TECH_TMPC1265_HandSolder"
SW_X, SW_PAD = 2.5, (2.0, 0.8)
SYM_TABLE = f"""(sym_lib_table
\t(version 7)
\t(lib (name "{LIB}") (type "KiCad") (uri "${{KIPRJMOD}}/{LIB}.kicad_sym") (options "") (descr "project library"))
)
"""
FP_TABLE = f"""(fp_lib_table
\t(version 7)
\t(lib (name "{LIB}") (type "KiCad") (uri "${{KIPRJMOD}}/{LIB}.pretty") (options "") (descr "project library"))
)
"""


def main():
    pretty = OUT / f"{LIB}.pretty"
    files = {OUT / f"{LIB}.kicad_sym": symbol_library(),
             pretty / "Infineon_TSDSON-8FL_3.3x3.3mm_P0.65mm.kicad_mod": tsdson(),
             pretty / f"{HSOP}.kicad_mod": hsop(),
             pretty / "SW_DPDT_Slide_K3-2380S-E1.kicad_mod": slide_switch(),
             pretty / f"{CHOKE}.kicad_mod": choke(),
             OUT / "sym-lib-table": SYM_TABLE, OUT / "fp-lib-table": FP_TABLE}
    stale = [p for p, text in files.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
    if "--check" in sys.argv:
        for p in stale:
            print("stale:", p.relative_to(OUT))
        return 1 if stale else 0
    for p in stale:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(files[p], encoding="utf-8")
        print("wrote", p.relative_to(OUT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
