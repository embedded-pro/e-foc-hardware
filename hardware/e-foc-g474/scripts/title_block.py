#!/usr/bin/env python3
"""title_block.py: the board's title block on F.SilkS: the logo, the name, the revision and the date (D-057).

    title_block.py footprint            write Logo_e-foc.kicad_mod into the project library
    title_block.py apply [--at X,Y]     put the block on the board, centred at board mm X,Y (default: where it is)
    title_block.py check                exit 1 if the library or the board differs from what this script writes

The logo is the icon of e-foc's virtual motor (tools/virtual_motor/app/resources/e-foc-virtual-motor.svg at 05d67d1), in
one colour: the stator teeth and the three phase windings on their hub.

The footprint holds the logo, the frame, the name and the date (${ISSUE_DATE}). The revision is the board text
'Rev ${REVISION}', which the kit's silk.py checks. KiCad takes both from the board's title block: `apply` writes REV
from scripts/schgen/config.py and DATE from here. A group, TITLE_BLOCK, keeps the two together when the owner moves them.

Made from embedded-pro/e-inverted-pendulum-hardware's scripts/title_block.py. It edits S-expression text, as the kit's
scripts do; it does not use pcbnew. Needs shapely.
"""
import argparse
import math
import re
import sys
import uuid
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import split, unary_union

KICAD = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KICAD.parents[1] / ".claude/skills/pcb-design-rules/scripts"))
import silk as KS  # noqa: E402  (the kit's text measure, KiCad 10 stroke font)

BOARD = KICAD / "e-foc-g474.kicad_pcb"
NAME, LIB = "Logo_e-foc", "e-foc-g474"
LIBRARY = KICAD / "e-foc-g474.pretty" / f"{NAME}.kicad_mod"
NS = uuid.UUID("8a4f0c52-1d0e-4c0b-9a55-5b0f4d1c9e74")
DATE = "2026-12-27"            # of the layout
REV = re.search(r'DATE, REV, COMPANY = "[^"]*", "([^"]*)"', (KICAD / "scripts/schgen/config.py").read_text()).group(1)

TITLE = "e-foc-g474"
LOGO_H = 9.0                  # mm, the logo's height
PAD = 1.0                     # mm, frame to content and logo to divider
NAME_FONT = (2.0, 0.3)        # mm, height and stroke: above JLCPCB's 1.0 / 0.15 mm (pcb-design-rules profile)
LINE_FONT = (1.2, 0.18)
FRAME = 0.15                  # mm, frame and divider stroke: JLCPCB's minimum silk line
CORNER = 1.5                  # mm, frame corner radius

# The icon, SVG units, y down
HUB, HUB_R = (128.0, 128.0), 16.0
TEETH, TOOTH, RING_R, STROKE = 12, 18.0, 75.0, 18.0          # tooth: degrees of arc (23.56 of 39.27 units)
WINDINGS = ((128.0, 68.0), (179.96, 158.0), (76.04, 158.0))
GAP = 6.0                     # SVG units between the windings and what they cross: 0.32 mm at LOGO_H
SEAM = 0.5                    # SVG units the split pieces overlap


def mark():
    """The logo as shapely polygons, SVG units: gaps do what the colours do in the icon."""
    cx, cy = HUB
    at = lambda deg: (cx + RING_R * math.cos(math.radians(deg)), cy + RING_R * math.sin(math.radians(deg)))
    teeth = unary_union([LineString([at(-90 + 360 / TEETH * k + TOOTH * i / 12) for i in range(13)])
                         .buffer(STROKE / 2, cap_style="flat") for k in range(TEETH)])
    windings = unary_union([LineString([HUB, p]).buffer(STROKE / 2, quad_segs=16) for p in WINDINGS])
    hub = Point(HUB).buffer(HUB_R, quad_segs=32)
    return unary_union([teeth.difference(windings.buffer(GAP)), windings.difference(hub.buffer(GAP)), hub])


def no_holes(geom):
    """Polygons without holes (a KiCad fp_poly has one outline): each split through its holes, the pieces grown
    SEAM into each other so no seam shows between them."""
    out = []
    for poly in getattr(geom, "geoms", [geom]):
        pieces, todo = [], [poly]
        while todo:
            p = todo.pop()
            if p.is_empty or not isinstance(p, Polygon):
                continue
            if not p.interiors:
                pieces.append(p)
                continue
            cx = Polygon(p.interiors[0]).centroid.x
            _, y0, _, y1 = p.bounds
            todo += list(split(p, LineString([(cx, y0 - 1), (cx, y1 + 1)])).geoms)
        if len(pieces) > 1:
            grown = [q.buffer(SEAM, join_style="mitre").intersection(poly) for q in pieces]
            pieces = [g for q in grown for g in getattr(q, "geoms", [q]) if isinstance(g, Polygon) and g.area > 1e-6]
        out += pieces
    return out


def logo_polys(cx, cy):
    """The logo in footprint mm, centred at (cx, cy), LOGO_H high: [[(x, y), ...], ...] and its width."""
    g = mark()
    x0, y0, x1, y1 = g.bounds
    s = LOGO_H / (y1 - y0)
    polys = []
    for p in no_holes(g):
        pts = [(round(cx + (x - (x0 + x1) / 2) * s, 4), round(cy + (y - (y0 + y1) / 2) * s, 4))
               for x, y in p.exterior.coords[:-1]]
        polys.append(pts)
    return sorted(polys), (x1 - x0) * s


def layout():
    """Footprint-relative positions (mm, origin at the frame's centre)."""
    def span(s, f):
        b = KS.text_box(0, 0, s, f[0], f[1])
        return b[2] - b[0], b[3] - b[1]

    _, logo_w = logo_polys(0, 0)
    name_w, _ = span(TITLE, NAME_FONT)
    rev_w, _ = span(f"Rev {REV}", LINE_FONT)
    date_w, _ = span(DATE, LINE_FONT)
    text_w = max(name_w, rev_w + 2.0 + date_w)
    w = PAD + logo_w + PAD + PAD + text_w + PAD
    h = LOGO_H + 2 * PAD
    left, top = -w / 2, -h / 2
    divider = left + PAD + logo_w + PAD
    t0 = divider + PAD
    return {
        "frame": (w, h), "logo": (left + PAD + logo_w / 2, 0.0), "divider": divider,
        "name": (t0 + name_w / 2, -1.6), "rev": (t0 + rev_w / 2, 2.1), "date": (t0 + text_w - date_w / 2, 2.1),
        "top": top,
    }


def uid(key):
    return str(uuid.uuid5(NS, key))


def effects(font, hide=False):
    h = "\n\t\t(hide yes)" if hide else ""
    return (f"{h}\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {font[0]} {font[0]})\n\t\t\t\t(thickness {font[1]})"
            f"\n\t\t\t)\n\t\t)")


def footprint(ref="REF**", at=None, key="lib"):
    """The footprint's S-expression: the library's (at None) or the board's copy at board mm `at`."""
    L = layout()
    w, h = L["frame"]
    x0, y0, x1, y1, r = -w / 2, -h / 2, w / 2, h / 2, CORNER
    head = f'(footprint "{NAME}"' if at is None else f'(footprint "{LIB}:{NAME}"'
    out = [head]
    if at is None:
        out += ["\t(version 20260206)", '\t(generator "pcbnew")', '\t(generator_version "10.0")']
    out += ['\t(layer "F.Cu")']
    if at is not None:
        out += [f'\t(uuid "{uid(key + ":footprint")}")', f"\t(at {at[0]:.4f} {at[1]:.4f})"]
    out += [('\t(descr "Title block (D-057): the logo of e-foc\'s virtual motor, the name and '
             'the date (${ISSUE_DATE}); the board text Rev ${REVISION} goes in its slot. scripts/title_block.py")'),
            '\t(tags "logo title block")']
    for prop, val, layer in (("Reference", ref, "F.Fab"), ("Value", NAME, "F.Fab"), ("Datasheet", "", "F.Fab"),
                             ("Description", "", "F.Fab")):
        out.append(f'\t(property "{prop}" "{val}"\n\t\t(at 0 {y1 + 1.0:.4f} 0)\n\t\t(layer "{layer}")'
                   f'\n\t\t(uuid "{uid(key + ":" + prop)}"){effects((1.0, 0.15), hide=True)}\n\t)')
    out.append("\t(attr board_only exclude_from_pos_files exclude_from_bom)")
    for k, s, f in (("name", TITLE, NAME_FONT), ("date", "${ISSUE_DATE}", LINE_FONT)):
        x, y = L[k]
        out.append(f'\t(fp_text user "{s}"\n\t\t(at {x:.4f} {y:.4f} 0)\n\t\t(unlocked yes)\n\t\t(layer "F.SilkS")'
                   f'\n\t\t(uuid "{uid(key + ":" + k)}"){effects(f)}\n\t)')
    stroke = f"\n\t\t(stroke\n\t\t\t(width {FRAME})\n\t\t\t(type solid)\n\t\t)\n\t\t(layer \"F.SilkS\")"
    lines = [((x0 + r, y0), (x1 - r, y0)), ((x1, y0 + r), (x1, y1 - r)), ((x1 - r, y1), (x0 + r, y1)),
             ((x0, y1 - r), (x0, y0 + r)), ((L["divider"], y0 + PAD), (L["divider"], y1 - PAD))]
    for i, (a, b) in enumerate(lines):
        out.append(f"\t(fp_line\n\t\t(start {a[0]:.4f} {a[1]:.4f})\n\t\t(end {b[0]:.4f} {b[1]:.4f}){stroke}"
                   f'\n\t\t(uuid "{uid(key + f":line{i}")}")\n\t)')
    m = r * (1 - math.sqrt(0.5))
    arcs = [((x0, y0 + r), (x0 + m, y0 + m), (x0 + r, y0)), ((x1 - r, y0), (x1 - m, y0 + m), (x1, y0 + r)),
            ((x1, y1 - r), (x1 - m, y1 - m), (x1 - r, y1)), ((x0 + r, y1), (x0 + m, y1 - m), (x0, y1 - r))]
    for i, (a, c, b) in enumerate(arcs):
        out.append(f"\t(fp_arc\n\t\t(start {a[0]:.4f} {a[1]:.4f})\n\t\t(mid {c[0]:.4f} {c[1]:.4f})"
                   f"\n\t\t(end {b[0]:.4f} {b[1]:.4f}){stroke}\n\t\t(uuid \"{uid(key + f':arc{i}')}\")\n\t)")
    polys, _ = logo_polys(*L["logo"])
    for i, pts in enumerate(polys):
        xy = " ".join(f"(xy {x} {y})" for x, y in pts)
        out.append(f"\t(fp_poly\n\t\t(pts {xy})\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type solid)\n\t\t)"
                   f'\n\t\t(fill yes)\n\t\t(layer "F.SilkS")\n\t\t(uuid "{uid(key + f":poly{i}")}")\n\t)')
    out += ["\t(embedded_fonts no)", ")"]
    return "\n".join(out) + "\n"


def board_items(at):
    """The footprint, the revision text and the group, for the board at board mm `at`, one tab deeper."""
    L = layout()
    fp = footprint("LOGO1", at, "board")
    rx, ry = at[0] + L["rev"][0], at[1] + L["rev"][1]
    rev = (f'(gr_text "Rev ${{REVISION}}"\n\t(at {rx:.4f} {ry:.4f} 0)\n\t(layer "F.SilkS")\n\t(uuid "{uid("rev")}")'
           f"{effects(LINE_FONT).replace(chr(10) + chr(9) + chr(9), chr(10) + chr(9))}\n)\n")
    members = " ".join(f'"{u}"' for u in sorted((uid("board:footprint"), uid("rev"))))   # KiCad saves them sorted
    group = f'(group "TITLE_BLOCK"\n\t(uuid "{uid("group")}")\n\t(members {members})\n)\n'
    def indent(s):
        return "".join("\t" + ln + "\n" for ln in s.rstrip("\n").split("\n"))

    return indent(fp), indent(rev), indent(group)


def _end(text, start):
    """Index just past the ')' closing the '(' at start."""
    depth, quoted, i = 0, False, start
    while i < len(text):
        c = text[i]
        if quoted:
            if c == "\\":
                i += 1
            elif c == '"':
                quoted = False
        elif c == '"':
            quoted = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced parentheses")


def find(text, pattern):
    """(start, end) of each top-level item whose head matches pattern, line start included."""
    out = []
    for m in re.finditer(pattern, text):
        s = text.rfind("\n", 0, m.start()) + 1
        e = _end(text, m.start())
        e += 1 if text[e:e + 1] == "\n" else 0
        out.append((s, e))
    return out


def ours(text):
    """The board's current title-block items: [(start, end)], sorted."""
    spans = find(text, r'(?m)^\t\(footprint "' + LIB + ':' + NAME + '"')
    spans += find(text, r'(?m)^\t\(gr_text "Rev \$\{REVISION\}"')
    spans += find(text, r'(?m)^\t\(group "TITLE_BLOCK"')
    return sorted(spans)


def current_at(text):
    for s, e in find(text, r'(?m)^\t\(footprint "' + LIB + ':' + NAME + '"'):
        m = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)", text[s:e])
        if m:
            return float(m.group(1)), float(m.group(2))
    return None


def titled(text):
    """The board text with its title block: KiCad fills ${REVISION} and ${ISSUE_DATE} from it."""
    for s, e in reversed(find(text, r"(?m)^\t\(title_block")):
        text = text[:s] + text[e:]
    return re.sub(r'(?m)^(\t\(paper [^\n]*\n)', lambda m: m.group(1) + f'\t(title_block\n\t\t(title "{TITLE}")\n'
                  f'\t\t(date "{DATE}")\n\t\t(rev "{REV}")\n\t\t(company "embedded-pro")\n\t)\n', text, count=1)


def apply(at=None):
    text = BOARD.read_text(encoding="utf-8")
    at = at or current_at(text)
    if at is None:
        sys.exit("no title block on the board yet: give --at X,Y")
    for s, e in reversed(ours(text)):
        text = text[:s] + text[e:]
    fp, rev, group = board_items(at)
    text = titled(text)
    end = text.rstrip().rfind(")")
    text = text[:end] + fp + rev + group + text[end:]
    BOARD.write_text(text, encoding="utf-8")
    return at


# Nodes KiCad writes with their default value when it saves; the script leaves them out.
KICAD_DEFAULTS = {"duplicate_pad_numbers_are_jumpers", "embedded_fonts"}
TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+')


def tree(text):
    """S-expression text as nested lists of atoms."""
    stack = [[]]
    for tok in TOKEN.findall(text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(tok)
    return stack[0]


def canon(node):
    """A form that KiCad's save does not change: numbers rounded to 1 nm, sub-lists in sorted order, KiCad's default
    nodes left out. Point order in a polygon is not compared."""
    if isinstance(node, str):
        try:
            return f"{round(float(node), 6):g}"
        except ValueError:
            return node
    atoms = [canon(n) for n in node if isinstance(n, str)]
    if atoms and atoms[0] in KICAD_DEFAULTS:
        return None
    lists = sorted(c for c in (canon(n) for n in node if isinstance(n, list)) if c is not None)
    return "(" + " ".join(atoms + lists) + ")"


def same(a, b):
    return [canon(n) for n in tree(a)] == [canon(n) for n in tree(b)]


def check():
    errors = []
    if not LIBRARY.exists() or not same(LIBRARY.read_text(encoding="utf-8"), footprint()):
        errors.append(f"{LIBRARY.name} differs from title_block.py (run: title_block.py footprint)")
    text = BOARD.read_text(encoding="utf-8")
    at = current_at(text)
    if at is None:
        errors.append(f"{BOARD.name}: no title block (run: title_block.py apply)")
    else:
        if [text[s:e] for s, e in find(text, r"(?m)^\t\(title_block")] != \
           [titled(text)[s:e] for s, e in find(titled(text), r"(?m)^\t\(title_block")]:
            errors.append(f"{BOARD.name}: the revision or the date differs (run: title_block.py apply)")
        have = "".join(text[s:e] for s, e in ours(text))
        want = "".join(board_items(at))
        if not same(have, want):
            errors.append(f"{BOARD.name}: the title block differs from title_block.py at {at} (run: title_block.py "
                          "apply; moved by hand? move the group, not its members)")
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["footprint", "apply", "check"])
    ap.add_argument("--at", help="apply: block centre, board mm X,Y")
    a = ap.parse_args(argv)
    if a.cmd == "footprint":
        LIBRARY.write_text(footprint(), encoding="utf-8")
        print(f"wrote {LIBRARY.relative_to(KICAD)}")
    elif a.cmd == "apply":
        at = apply(tuple(float(v) for v in a.at.split(",")) if a.at else None)
        print(f"title block at ({at[0]:.2f}, {at[1]:.2f}); size {layout()['frame'][0]:.1f} x {layout()['frame'][1]:.1f} mm")
    else:
        errors = check()
        print("\n".join(errors) if errors else "PASS title block")
        sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
