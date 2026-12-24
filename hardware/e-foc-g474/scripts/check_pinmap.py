#!/usr/bin/env python3
"""Check pin-data/pinmap.csv against the package and, with --firmware, against the firmware's pins.

  1. every pin is bonded in the LQFP64 (pin-data/stm32g474r_lqfp64.csv, from KiCad's symbol);
  2. every alternate function or analog input exists on its pin;
  3. no pin and no net is used twice;
  4. with --firmware: every pin in NUCLEO-G474RE/PinsAndPeripherals.cpp is mapped, on the same pin.

Usage: check_pinmap.py [--firmware <path to the e-foc repo>]      Exit code 0 when every check passes.
"""
import argparse
import csv
import pathlib
import re
import sys

PIN_DATA = pathlib.Path(__file__).resolve().parent.parent / "pin-data"
SOURCE = pathlib.Path("targets/platform_implementations/st/NUCLEO-G474RE/PinsAndPeripherals.cpp")
FIRMWARE_PIN = re.compile(r"GpioPinStm\s+(\w+)\{\s*hal::Port::([A-H]),\s*(\d+)")


def read(name):
    with open(PIN_DATA / name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--firmware", type=pathlib.Path)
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
    print(f"{len(rows)} signals; free: {' '.join(p for p in package if re.match(r'P[A-G][0-9]', p) and p not in seen)}")
    for error in errors:
        print("ERROR", error)
    print("FAIL" if errors else "PASS")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
