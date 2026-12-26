#!/usr/bin/env python3
"""Run S1 to S5 and rebuild REPORT.md. About 70 s on 4 cores; S2 is nearly all of it, so it runs last, on its own.

Needs ngspice 42, numpy, matplotlib, and once per clone fetch_models.py.
"""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent


def main():
    failed = []
    quick = {n: subprocess.Popen([sys.executable, ROOT / f"{n}.py"]) for n in ("power_entry", "sensing", "braking", "loop")}
    failed += [n for n, p in quick.items() if p.wait()]
    failed += [n for n in ("bridge",) if subprocess.run([sys.executable, ROOT / f"{n}.py"]).returncode]
    failed += ["sizing"] if subprocess.run([sys.executable, ROOT / "sizing.py", "--write"]).returncode else []
    print("FAILED: " + ", ".join(failed) if failed else "S0 to S5 pass")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
