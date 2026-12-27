#!/usr/bin/env python3
"""Check pin-data/pinmap.csv against the package, the firmware's pins and the schematic.

  1. every pin is bonded in the LQFP64 (pin-data/stm32g474r_lqfp64.csv, from KiCad's symbol);
  2. every alternate function or analog input exists on its pin;
  3. no pin and no net is used twice;
  4. with --firmware: every pin in NUCLEO-G474RE/PinsAndPeripherals.cpp is mapped, on the same pin;
  5. with --schematic: in the netlist KiCad exports, each mapped pin of the MCU carries its net, and no other I/O pin
     is connected.

Usage: check_pinmap.py [--firmware <path to the e-foc repo>] [--schematic]      Exit code 0 when every check passes.
"""
import argparse
import csv
import pathlib
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

PIN_DATA = pathlib.Path(__file__).resolve().parent.parent / "pin-data"
SOURCE = pathlib.Path("targets/platform_implementations/st/NUCLEO-G474RE/PinsAndPeripherals.cpp")
FIRMWARE_PIN = re.compile(r"GpioPinStm\s+(\w+)\{\s*hal::Port::([A-H]),\s*(\d+)")


def read(name):
    with open(PIN_DATA / name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def schematic_nets(ref="U601"):
    """{pin name: net name without its sheet path} of the MCU, from KiCad's own netlist."""
    root = PIN_DATA.parent
    with tempfile.TemporaryDirectory() as tmp:
        out = pathlib.Path(tmp) / "board.xml"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", str(out),
                        str(root / f"{root.name}.kicad_sch")], check=True, capture_output=True)
        nets = ET.parse(out).getroot().find("nets")
    return {node.get("pinfunction").rsplit("_", 1)[0] if node.get("pinfunction") not in (None, "") else node.get("pin"):
            net.get("name").rsplit("/", 1)[-1]
            for net in nets for node in net if node.get("ref") == ref}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--firmware", type=pathlib.Path)
    parser.add_argument("--schematic", action="store_true")
    args = parser.parse_args()
    package = {row["name"]: set(row["alternates"].split()) for row in read("stm32g474r_lqfp64.csv")}
    rows, errors, seen = read("pinmap.csv"), [], {}
    for row in rows:
        if row["pin"] not in package:
            errors.append(f"{row['signal']}: {row['pin']} is not bonded in LQFP64")
        elif row["mode"] in ("af", "adc") and row["function"] not in package[row["pin"]]:
            errors.append(f"{row['signal']}: {row['function']} is not on {row['pin']}")
        for key in (row["pin"], row["net"]):
            if key in seen:
                errors.append(f"{key}: used by {seen[key]} and {row['signal']}")
            seen[key] = row["signal"]
    if args.firmware:
        declared = {n: f"P{p}{i}" for n, p, i in FIRMWARE_PIN.findall((args.firmware / SOURCE).read_text(encoding="utf-8"))}
        mapped = {row["firmware_symbol"]: row["pin"] for row in rows if row["firmware_symbol"]}
        if not declared:
            errors.append(f"no pins found in {SOURCE}")
        for name in sorted(declared.keys() | mapped.keys()):
            if declared.get(name) != mapped.get(name):
                errors.append(f"{name}: firmware {declared.get(name)}, pinmap {mapped.get(name)}")
        print(f"firmware: {len(declared)} pins compared")
    if args.schematic:
        drawn = {pin: net for pin, net in schematic_nets().items()
                 if re.fullmatch(r"P[A-G]\d+", pin) and not net.startswith("unconnected-")}
        mapped = {row["pin"]: row["net"] for row in rows}
        for pin in sorted(drawn.keys() | mapped.keys()):
            if drawn.get(pin) != mapped.get(pin):
                errors.append(f"{pin}: schematic {drawn.get(pin)}, pinmap {mapped.get(pin)}")
        print(f"schematic: {len(drawn)} connected I/O pins compared")
    print(f"{len(rows)} signals; free: {' '.join(p for p in package if re.match(r'P[A-G][0-9]', p) and p not in seen)}")
    for error in errors:
        print("ERROR", error)
    print("FAIL" if errors else "PASS")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
