#!/usr/bin/env python3
"""Run S1 to S7 and rebuild REPORT.md. About 4 min on 4 cores: S2 and S6 are most of it, so each runs on its own. S6 uses its result.

Needs ngspice 42 and the Python packages in README.md, and once per clone fetch_models.py.
"""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent


def main():
    failed = []
    quick = {n: subprocess.Popen([sys.executable, ROOT / f"{n}.py"]) for n in ("power_entry", "sensing", "braking", "loop", "copper_drop")}
    failed += [n for n, p in quick.items() if p.wait()]
    failed += [n for n in ("bridge", "thermal") if subprocess.run([sys.executable, ROOT / f"{n}.py"]).returncode]
    failed += ["sizing"] if subprocess.run([sys.executable, ROOT / "sizing.py", "--write"]).returncode else []
    print("FAILED: " + ", ".join(failed) if failed else "S0 to S7 pass")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
