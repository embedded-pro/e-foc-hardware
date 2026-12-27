"""Sheet 6: STM32G474RET6, clock, reset, boot, debug (D-002). Pins come from pin-data/pinmap.csv."""
import csv

from parts import ROOT, C, R, active, classes, test_points
from sch import Sheet

with open(ROOT / "pin-data" / "pinmap.csv", encoding="utf-8") as handle:
    PINMAP = {row["net"]: row["pin"] for row in csv.DictReader(handle)}


def build(project, values):
    sh = Sheet(project, 6, "mcu", "MCU: STM32G474")
    sh.global_all = True
    sh.desc = ["STM32G474RET6 on the NUCLEO-G474RE's pins", "24 MHz crystal, SWD with SWO", "Pins from pin-data/pinmap.csv"]
    sh.box(15.24, 20.32, 170.18, 200.66, "STM32G474RET6")
    u = active(sh, "U601", "STM32G474RET6", "MCU_ST_STM32G4:STM32G474RETx", "Package_QFP:LQFP-64_10x10mm_P0.5mm", 91.44, 109.22,
               "Motor-control MCU, 170 MHz, 512 KB (D-002)")
    u.fpos = (12.7, -52.07, "left")
    for net, pin in PINMAP.items():
        sh.net(u[pin], net)
    sh.nets(u, {"28": "VDDA", "29": "VDDA", "27": "GND"})
    sh.rail("+3V3", 45.72, [u[p] for p in ("1", "16", "32", "48", "64")], tap=(91.44, (0, -1)))
    for p in ("15", "31", "47", "63"):
        sh.net(u[p], "GND")
    sh.nc_unused(u)
    sh.note(20.32, 175.26, [
        "Pins: the firmware's own (pin-data/pinmap.csv; scripts/check_pinmap.py checks it against the firmware).",
        "PA0, PA1, PA3, PB0, PB10 and PC1 are 3.3 V-only pins (TT_a, DS12288). No 5 V signal reaches them.",
        "Unused pins are open: the firmware sets them to analog.",
        "PB4 has a pull-up in reset (NJTRST). It only feeds a test pad: the board has no warning LED (D-044)."])

    sh.box(175.26, 20.32, 405.13, 81.28, "Supply bypass (AN5093): one 100 nF at each VDD pin")
    v = [C(sh, f"C{601 + i}", "100n_0603_50V_X7R", 187.96 + 17.78 * i, 50.8, "+3V3", "GND", f"VDD bypass at pin {pin}")
         for i, pin in enumerate((16, 32, 48, 64))]
    v.append(C(sh, "C605", "100n_0603_50V_X7R", 259.08, 50.8, "+3V3", "GND", "VBAT bypass at pin 1"))
    v.append(C(sh, "C606", "10u_0603_10V_X5R", 276.86, 50.8, "+3V3", "GND", "VDD bulk"))
    sh.rail("+3V3", 40.64, [c["1"] for c in v], tap=(232.41, (0, -1)))
    sh.rail("GND", 60.96, [c["2"] for c in v], tap=(232.41, (0, 1)))
    a = [C(sh, "C611", "1u_0603_50V_X5R", 317.5, 50.8, "VDDA", "GND", "VDDA bypass at pins 29 and 27"),
         C(sh, "C612", "10n_0603_50V_X7R", 335.28, 50.8, "VDDA", "GND", "VDDA bypass at pins 29 and 27"),
         C(sh, "C613", "1u_0603_50V_X5R", 353.06, 50.8, "VDDA", "GND", "VREF+ bypass at pin 28"),
         C(sh, "C614", "100n_0603_50V_X7R", 370.84, 50.8, "VDDA", "GND", "VREF+ bypass at pin 28")]
    sh.rail("VDDA", 40.64, [c["1"] for c in a], tap=(344.17, (0, -1)))
    sh.rail("GND", 60.96, [c["2"] for c in a], tap=(344.17, (0, 1)))

    sh.box(175.26, 86.36, 287.02, 147.32, "Clock: 24 MHz")
    y = active(sh, "Y601", "X322524MMB4SI", "Device:Crystal_GND24", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", 220.98, 106.68,
               "HSE, the firmware's hse_value", value="24 MHz 10 pF")
    y.fpos = (-6.35, -8.89, "left")
    sh.net(y["2"], "GND")
    sh.net(y["4"], "GND", label=False)
    c1 = C(sh, "C621", "12p_0603_50V_C0G", 200.66, 118.11, "HSE_IN", "GND", "Load capacitor")
    c2 = C(sh, "C622", "12p_0603_50V_C0G", 241.3, 118.11, "HSE_XTAL", "GND", "Load capacitor")
    r = R(sh, "R621", "0", 261.62, 106.68, "HSE_XTAL", "HSE_OUT", "Limits the crystal's drive level if bring-up needs it", rot=90)
    sh.rail("HSE_IN", 106.68, [c1["1"], y["1"]], label="left", ext=2.54)
    sh.rail("HSE_XTAL", 106.68, [y["3"], c2["1"], r["1"]], tap=(246.38, (0, -1)))
    sh.note(180.34, 130.81, [
        "Load: 12 pF each and about 4 pF of copper give 10 pF, the crystal's CL.",
        "Start-up: 0.77 mA/V needed, 1.5 mA/V allowed (DS12288 Table 41)."])

    sh.box(292.1, 86.36, 405.13, 147.32, "Debug and UART: ST-LINK, STDC14 (D-043, D-056)")
    j = active(sh, "J601", "HX PZ1.27-2x7P TP", "Connector:Conn_ST_STDC14",
               "Connector_PinHeader_1.27mm:PinHeader_2x07_P1.27mm_Vertical_SMD", 317.5, 116.84,
               "SWD, SWO and UART for an ST-LINK V3 (HW-IF-003, HW-IF-004)", value="STDC14")
    j.fpos = (-10.16, -19.05, "left")
    sh.nets(j, {"1": None, "2": None, "3": "+3V3", "4": "SWDIO", "5": "GND", "6": "SWCLK", "7": "GND", "8": "SWO", "9": None,
                "10": None, "11": "GND", "12": "NRST", "13": "UART_RX_C", "14": "UART_TX_C"})
    d = active(sh, "D601", "SRV05-4-P-T7", "Power_Protection:SRV05-4", "Package_TO_SOT_SMD:SOT-23-6", 372.11, 116.84,
               "SWD ESD clamp (D-043)", value="SRV05-4")
    d.fpos = (2.54, -16.51, "left")
    sh.nets(d, {"1": "SWDIO", "3": "SWCLK", "4": "SWO", "6": "NRST", "5": "+3V3", "2": "GND"})
    C(sh, "C641", "100n_0603_50V_X7R", 391.16, 133.35, "+3V3", "GND", "D601 clamp rail bypass")

    sh.box(175.26, 152.4, 287.02, 200.66, "Reset and boot")
    c = C(sh, "C631", "100n_0603_50V_X7R", 200.66, 176.53, "NRST", "GND", "Holds reset against noise; the pull-up is in the MCU")
    r2 = R(sh, "R631", "10k", 241.3, 176.53, "BOOT0", "GND", "Start from flash")
    sh.note(180.34, 189.23, ["BOOT0 low: start from flash. Program through SWD only. ST's ROM bootloader",
                           "drives PB14 (PWM_B_L) high and turns Q422 on (AN2606 Table 118): never start",
                           "it with a motor connected."])

    sh.box(15.24, 205.74, 287.02, 246.38, "Test points")
    test_points(sh, 27.94, 231.14, 601, ["NRST", "BOOT0", "SWDIO", "SWCLK", "SWO", "+3V3", "GND"], pitch=22.86)
    classes(sh, 292.1, 154.94, 9, {"CLK": ["HSE_IN", "HSE_OUT", "HSE_XTAL"],
                                   "SIGNAL": ["NRST", "BOOT0", "SWDIO", "SWCLK", "SWO"]})
    return sh
