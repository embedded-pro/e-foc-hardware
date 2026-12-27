#!/usr/bin/env python3
"""pin_labels.py: each connector's pin names on F.SilkS (D-062).

    pin_labels.py apply [board]     put the labels on the board: next to each pin, or in a table next to the connector
    pin_labels.py check [board]     exit 1 if they differ from this script, a name does not fit its net, or a label touches a
                                    pad, a via hole, a silkscreen line, a reference, another label or the heatsink's outline

The group PIN_LABELS holds them. The positions follow the connectors, so run `apply` again after one moves.
It edits S-expression text, as title_block.py does. Text size: silk.py (D-040).
"""
import re
import sys
import uuid
from pathlib import Path

import title_block as TB

KS = TB.KS
HEIGHT, STROKE, LINE = 0.8, 0.13, 0.15          # mm: silk.py's text; the table's line
NS = uuid.UUID("5d0c3f0e-9a39-4a51-8a0c-6c1b7a1f2f10")
GROUP = "PIN_LABELS"
TO_PAD, TO_SILK, TO_HOLE = 0.15, 0.15, 0.05     # mm: JLCPCB silk to pad; KiCad's silk clearance; ink to a tented via's hole

# Connector: distance from the pins' centres to the label's ink (mm), {pin: (name, net, shift along the row)}
SIDE = {
    "J701": (3.435, {"1": ("CANL", "CANL", -0.55), "2": ("GND", "GND", 0), "3": ("CANH", "CANH", 0.55)}),
    "J801": (3.435, {"1": ("Z", "ENC_Z_C", 0), "2": ("B", "ENC_B_C", 0), "3": ("A", "ENC_A_C", 0),
                      "4": ("5V", "ENC_5V", 0), "5": ("GND", "GND", 0)}),
    "J1001": (3.435, {"1": ("IO1", "DIO1_T", 0), "2": ("IO2", "DIO2_T", 0), "3": ("IO3", "DIO3_T", 0),
                         "4": ("IO4", "DIO4_T", 0), "5": ("GND", "GND", 0), "6": ("5V", "IO_5V", 0)}),
    "J1002": (3.435, {"1": ("1+", "AI1_P", 0), "2": ("1-", "AI1_N", 0), "3": ("2+", "AI2_P", 0),
                         "4": ("2-", "AI2_N", 0), "5": ("GND", "GND", 0)}),
}
HEADS = {"J1002": ("AI", "1", -1.9)}            # a word before the names: beside this pin, shifted along the row
# The heatsink covers the place next to these pins: a box between the two connectors, in the order of the pins.
# {connector: (box's left edge and first row, from pin 1 in mm, names)}
BOX = {"J401": (-4.7, 16.25, {"1": ("PHA", "PH_A"), "2": ("PHB", "PH_B"), "3": ("PHC", "PH_C")}),
       "J101": (0.5, -6.5, {"1": ("+VM", "VIN"), "2": ("GND", "GND")})}
COVER = "HS401"                                  # nothing may stand under it
# SW701 has no name for its positions: this end, at pins 3 and 6, leaves the CAN termination off
SWITCH = ("SW701", "TERM OFF", {"1": "TERM_H", "4": "TERM_L", "2": "CANH", "5": "CANL"}, 2.75, 4.55)
# J601's pitch is too small for labels at the pins: a table below it, in the order of its pads
TABLE = ("J601", {"1": ("NC", None), "2": ("NC", None), "3": ("3V3", "+3V3"), "4": ("SWDIO", "SWDIO"), "5": ("GND", "GND"),
                  "6": ("SWCLK", "SWCLK"), "7": ("GND", "GND"), "8": ("SWO", "SWO"), "9": ("NC", None), "10": ("NC", None),
                  "11": ("GND", "GND"), "12": ("NRST", "NRST"), "13": ("RX", "UART_RX_C"), "14": ("TX", "UART_TX_C")})
TABLE_DOWN, ROW, COL = 4.2, 1.25, 0.45           # mm: lowest pad to first row, row pitch, divider to text


def pins(text):
    """{ref: {pin: (x, y, net)}} of the connectors, board mm."""
    out = {}
    for f in KS.PR.children(KS.PR.parse_sexpr(text), "footprint"):
        ref = next((p[2] for p in KS.PR.children(f, "property") if p[1] == "Reference"), "")
        if ref in (*SIDE, *BOX, TABLE[0], SWITCH[0]):
            at = [float(v) for v in KS.PR.child(f, "at")[1:]] + [0.0]
            out[ref] = {}
            for p in KS.PR.children(f, "pad"):
                a, net = KS.PR.child(p, "at"), KS.PR.child(p, "net")
                x, y = KS.to_board(at[0], at[1], at[2], float(a[1]), float(a[2]))
                out[ref][p[1]] = (x, y, net[-1].split("/")[-1] if net else "")
    return out


def frame(key, x0, y0, x1, y1):
    return [(key + "top", (x0, y0), (x1, y0)), (key + "right", (x1, y0), (x1, y1)),
            (key + "bottom", (x1, y1), (x0, y1)), (key + "left", (x0, y1), (x0, y0))]


def covered(text):
    """The outline of COVER on F.Fab, board mm."""
    for f in KS.PR.children(KS.PR.parse_sexpr(text), "footprint"):
        if any(p[1:3] == ["Reference", COVER] for p in KS.PR.children(f, "property")):
            at = [float(v) for v in KS.PR.child(f, "at")[1:]] + [0.0]
            ends = [KS.to_board(at[0], at[1], at[2], float(e[1]), float(e[2])) for kind in ("fp_rect", "fp_line")
                    for g in KS.PR.children(f, kind) if KS.PR.child(g, "layer")[1] == "F.Fab"
                    for e in (KS.PR.child(g, "start"), KS.PR.child(g, "end"))]
            return [(min(x for x, _ in ends), min(y for _, y in ends), max(x for x, _ in ends), max(y for _, y in ends))]
    return []


def labels(text):
    """[(key, name, x, y, angle)] and the table's lines [(key, (x0, y0), (x1, y1))]."""
    where, out, lines, errors = pins(text), [], [], []
    for ref, (off, names) in SIDE.items():
        for pin, (name, net, shift) in names.items():
            x, y, have = where[ref][pin]
            if have != net:
                errors.append(f"{ref}.{pin} is {have}, not {net}: label '{name}'")
            b = KS.text_box(0, 0, name, HEIGHT, STROKE, 90)
            out.append((f"{ref}.{pin}", name, x + off - b[0], y + shift - (b[1] + b[3]) / 2, 90))
        if ref in HEADS:
            name, pin, shift = HEADS[ref]
            x, y, _ = where[ref][pin]
            b = KS.text_box(0, 0, name, HEIGHT, STROKE, 90)
            out.append((f"{ref}.head", name, x + off - b[0], y + shift - (b[1] + b[3]) / 2, 90))
    for ref, (dx, dy, names) in BOX.items():
        px, py, _ = where[ref]["1"]
        wide = 0.0
        for row, (pin, (name, net)) in enumerate(names.items()):
            if where[ref][pin][2] != net:
                errors.append(f"{ref}.{pin} is {where[ref][pin][2]}, not {net}: label '{name}'")
            b = KS.text_box(0, 0, name, HEIGHT, STROKE, 0)
            wide = max(wide, b[2] - b[0])
            out.append((f"{ref}.{pin}", name, px + dx + COL - b[0], py + dy + row * ROW - (b[1] + b[3]) / 2, 0))
        lines += frame(f"{ref}.", px + dx, py + dy - ROW * 0.75, px + dx + wide + 2 * COL, py + dy + (len(names) - 0.25) * ROW)
    ref, name, nets, dx, dy = SWITCH
    errors += [f"{ref}.{pin} is {where[ref][pin][2]}, not {net}: label '{name}'" for pin, net in nets.items() if where[ref][pin][2] != net]
    x, y = ((where[ref]["2"][k] + where[ref]["5"][k]) / 2 for k in (0, 1))
    b = KS.text_box(0, 0, name, HEIGHT, STROKE, 0)
    out.append((f"{ref}.off", name, x + dx - b[0], y + dy - (b[1] + b[3]) / 2, 0))
    ref, names = TABLE
    rows = sorted({y for _, y, _ in where[ref].values()})
    xs = [x for x, _, _ in where[ref].values()]
    mid, top = (min(xs) + max(xs)) / 2, rows[-1] + TABLE_DOWN
    left = right = 0.0
    for pin, (name, net) in names.items():
        x, y, have = where[ref][pin]
        if (net or "unconnected") not in have:
            errors.append(f"{ref}.{pin} is {have}, not {net}: label '{name}'")
        b = KS.text_box(0, 0, name, HEIGHT, STROKE, 0)
        is_left = x < mid
        cx = mid - COL - b[2] if is_left else mid + COL - b[0]
        left, right = (max(left, b[2] - b[0]), right) if is_left else (left, max(right, b[2] - b[0]))
        out.append((f"{ref}.{pin}", name, cx, top + rows.index(y) * ROW - (b[1] + b[3]) / 2, 0))
    x0, x1 = mid - 2 * COL - left, mid + 2 * COL + right
    y0, y1 = top - ROW * 0.75, top + (len(rows) - 1) * ROW + ROW * 0.75
    lines += frame("", x0, y0, x1, y1) + [("divider", (mid, y0), (mid, y1))]
    return out, lines, errors


def uid(key):
    return str(uuid.uuid5(NS, key))


def items(text):
    """The labels, the table and their group as S-expression text, one tab deep."""
    names, lines, _ = labels(text)
    out = []
    for key, name, x, y, ang in names:
        out.append(f'(gr_text "{name}"\n\t(at {x:.4f} {y:.4f} {ang})\n\t(layer "F.SilkS")\n\t(uuid "{uid(key)}")'
                   + TB.effects((HEIGHT, STROKE)).replace("\n\t\t", "\n\t") + "\n)")
    for key, a, b in lines:
        out.append(f"(gr_line\n\t(start {a[0]:.4f} {a[1]:.4f})\n\t(end {b[0]:.4f} {b[1]:.4f})\n\t(stroke\n\t\t(width {LINE})"
                   f'\n\t\t(type solid)\n\t)\n\t(layer "F.SilkS")\n\t(uuid "{uid(key)}")\n)')
    ids = sorted(uid(k[0]) for k in names + lines)
    out.append(f'(group "{GROUP}"\n\t(uuid "{uid("group")}")\n\t(members ' + " ".join(f'"{i}"' for i in ids) + ")\n)")
    return "".join("\t" + ln + "\n" for item in out for ln in item.split("\n"))


def ours(text):
    """The spans of the group and its members on the board, sorted."""
    group = TB.find(text, rf'(?m)^\t\(group "{GROUP}"')
    ids = {i for s, e in group for i in re.findall(r'"([0-9a-f-]{36})"', text[s:e])}
    spans = [(s, e) for s, e in TB.find(text, r"(?m)^\t\(gr_(?:text|line)\b")
             if re.search(r'\(uuid "([^"]+)"\)', text[s:e]).group(1) in ids]
    return sorted(group + spans)


def without(text):
    for s, e in reversed(ours(text)):
        text = text[:s] + text[e:]
    return text


def apply(board):
    text = without(board.read_text(encoding="utf-8"))
    end = text.rstrip().rfind(")")
    board.write_text(text[:end] + items(text) + text[end:], encoding="utf-8")


def check(text):
    """Findings: a label that differs from this script, names the wrong net, or touches something."""
    names, lines, out = labels(text)
    forms = lambda t: sorted(TB.canon(n) for n in TB.tree(t))                    # KiCad saves them in its own order
    if forms("".join(text[s:e] for s, e in ours(text))) != forms(items(text)):
        out.append("the pin labels differ from pin_labels.py (run: pin_labels.py apply)")
    fps, edge = KS.parse(text)
    pads = [(f["ref"], KS.grow(p, TO_PAD)) for f in fps if f["side"] == "F" for p in f["pads"]]
    silk = [(f["ref"], KS.grow(b, TO_SILK)) for f in fps if f["side"] == "F" for b in f["lines"]]
    for f in fps:
        if f["side"] == "F" and f["ref"] and not f["ref_hidden"] and not f["logo"]:
            x, y = KS.to_board(f["x"], f["y"], f["rot"], f["ref_at"][0], f["ref_at"][1])
            box = KS.text_box(x, y, f["ref"], f["ref_size"], f["ref_thick"], f["ref_at"][2] if len(f["ref_at"]) > 2 else 0)
            silk.append((f["ref"] + "'s reference", KS.grow(box, TO_SILK)))
    silk += [(COVER + "'s outline", b) for b in covered(text)]
    tree = KS.PR.parse_sexpr(text)
    for v in KS.PR.children(tree, "via"):
        x, y = (float(n) for n in KS.PR.child(v, "at")[1:3])
        r = float(KS.PR.child(v, "drill")[1]) / 2 + TO_HOLE
        pads.append((f"the via at ({x:.2f}, {y:.2f})", (x - r, y - r, x + r, y + r)))
    mine = [(k, KS.text_box(x, y, n, HEIGHT, STROKE, a)) for k, n, x, y, a in names]
    rule = [(k, (min(a[0], b[0]) - LINE / 2, min(a[1], b[1]) - LINE / 2, max(a[0], b[0]) + LINE / 2, max(a[1], b[1]) + LINE / 2))
            for k, a, b in lines]
    for i, (k, box) in enumerate(mine + rule):
        if edge and not (edge[0] <= box[0] and box[2] <= edge[2] and edge[1] <= box[1] and box[3] <= edge[3]):
            out.append(f"label {k} is outside the board")
        out += [f"label {k} is on {ref}" for ref, b in pads + silk if KS.hits(box, b)]
        if i < len(mine):
            out += [f"label {k} is on label {k2}" for k2, b in (mine + rule)[i + 1:] if KS.hits(box, KS.grow(b, TO_SILK))]
    return sorted(set(out))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("apply", "check"):
        sys.exit(__doc__)
    path = Path(sys.argv[2]) if len(sys.argv) > 2 else TB.BOARD
    if sys.argv[1] == "apply":
        apply(path)
    found = check(path.read_text(encoding="utf-8"))
    print("\n".join(found) if found else "PASS pin labels")
    sys.exit(1 if found else 0)
