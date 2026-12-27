#!/usr/bin/env python3
"""pcb-design-rules' silk.py with this board's text size (D-040) and pin labels (D-062):
scripts/silk.py apply|check <board.kicad_pcb> [...]

The kit allows no text but the references, the revision and the logo. `check` hands it the board without the pin labels,
and pin_labels.py checks those.

JLCPCB's high-precision legend: height >= 0.8 mm, stroke >= 0.10 mm, preferred stroke:height 1:6, so 0.13 mm.
https://jlcpcb.com/blog/technical-guidance-character-design-specifications (read 2026-12-25)
"""
import importlib.util
import os
import sys

SKILL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../.claude/skills/pcb-design-rules/scripts")
HEIGHT, STROKE = 0.8, 0.13   # mm

sys.path.insert(0, SKILL)
spec = importlib.util.spec_from_file_location("skill_silk", os.path.join(SKILL, "silk.py"))
silk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(silk)
fab_silk = silk.fab_silk
import pin_labels  # noqa: E402

silk.fab_silk = lambda fabs, board: (HEIGHT, STROKE, fab_silk(fabs, board)[2])

kit_check = silk.check


def check(text, *args, **kwargs):
    rows = kit_check(pin_labels.without(text), *args, **kwargs)
    rows["pin_labels"] = pin_labels.check(text)
    return rows


silk.check = check

if __name__ == "__main__":
    sys.exit(silk.main())
