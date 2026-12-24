"""Sheet 9: flash, EEPROM, node ID switch, LEDs, mounting holes (D-011, D-016, D-021)."""
from parts import C, R, active, classes, test_points
from sch import Sheet

SO8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
LED = "LED_SMD:LED_0603_1608Metric"


def build(project, values):
    sh = Sheet(project, 9, "storage_ui", "Storage, switches, LEDs, mechanics")
    sh.global_all = True
    sh.desc = ["1 MB SPI flash for the firmware staging slot", "512-byte I2C EEPROM for parameters", "Node ID switch, four LEDs, M3 holes"]

    sh.box(15.24, 20.32, 205.74, 91.44, "SPI flash: firmware staging and journal (HW-IF-006)")
    u = active(sh, "U901", "ZD25WQ80CTIGT", "Memory_Flash:W25Q32JVSS", SO8, 91.44, 58.42, "8 Mbit serial NOR (D-011)")
    u.fpos = (3.81, -15.24, "left")
    sh.nets(u, {"1": "FLASH_CS", "6": "FLASH_SCK", "5": "FLASH_MOSI", "2": "FLASH_MISO", "3": "FLASH_WP", "7": "FLASH_HOLD", "8": "+3V3",
                "4": "GND"})
    R(sh, "R901", "10k", 38.1, 53.34, "+3V3", "FLASH_CS", "Deselects the flash while the MCU is in reset")
    R(sh, "R902", "10k", 160.02, 53.34, "+3V3", "FLASH_WP", "/WP pull-up: a resistor, because the pin is an output in quad mode")
    R(sh, "R903", "10k", 182.88, 53.34, "+3V3", "FLASH_HOLD", "/HOLD pull-up: a resistor, because the pin is an output in quad mode")
    C(sh, "C901", "100n_0603_50V_X7R", 127.0, 58.42, "+3V3", "GND", "U901 supply bypass")
    sh.note(20.32, 81.28, ["/WP and /HOLD are pulled high: single SPI on SPI1 (D-011)."])

    sh.box(210.82, 20.32, 405.13, 91.44, "EEPROM: parameters, calibration, faults (HW-IF-005)")
    e = active(sh, "U911", "BL24C04F-PARC", "Memory_EEPROM:24LC04", SO8, 276.86, 55.88, "4 kbit I2C EEPROM (D-011)")
    e.fpos = (3.81, -10.16, "left")
    sh.nets(e, {"1": "GND", "2": "GND", "3": "GND", "4": "GND", "7": "GND", "8": "+3V3"})
    r1 = R(sh, "R911", "2.2k", 316.23, 41.91, "+3V3", "I2C_SDA", "I2C pull-up, 400 kHz")
    r2 = R(sh, "R912", "2.2k", 335.28, 41.91, "+3V3", "I2C_SCL", "I2C pull-up, 400 kHz")
    sh.rail("I2C_SDA", 53.34, [e["5"], r1["2"]], label="right", ext=33.02)
    sh.rail("I2C_SCL", 55.88, [e["6"], r2["2"]], label="right", ext=13.97)
    C(sh, "C911", "100n_0603_50V_X7R", 382.27, 45.72, "+3V3", "GND", "U911 supply bypass")
    sh.note(215.9, 81.28, ["WP is low: the firmware may write. Bus address 0x50 and 0x51 (two 256-byte blocks)."])

    sh.box(15.24, 96.52, 205.74, 160.02, "CAN node ID offset (HW-IF-002)")
    s = active(sh, "SW901", "DSHP03TSGER", "Switch:SW_DIP_x03",
               "Button_Switch_SMD:SW_DIP_SPSTx03_Slide_KingTek_DSHP03TS_W7.62mm_P1.27mm", 91.44, 124.46,
               "Node ID offset: closed reads 0", value="Node ID")
    s.fpos = (-5.08, -8.89, "left")
    sh.nets(s, {"1": "BOARD_ID0", "2": "BOARD_ID1", "3": "BOARD_ID2"})
    sh.vrail("GND", 104.14, [s["6"], s["5"], s["4"]], label="bottom", ext=5.08)
    sh.note(20.32, 144.78, ["The MCU's internal pull-ups set the open state (firmware ReadBoardIdPins). Closed is low."])

    sh.box(210.82, 96.52, 405.13, 160.02, "LEDs (D-021)")
    for i, (net, mpn, text) in enumerate((("LED_OPERATIONAL", "KT-0603YG", "Operational"), ("LED_WARNING", "KT-0603Y", "Warning"),
                                          ("LED_FAILURE", "KT-0603R", "Failure"), ("+3V3", "KT-0603YG", "Power"))):
        x = 238.76 + 43.18 * i
        r = R(sh, f"R{921 + i}", "1k" if net == "LED_WARNING" else "470", x, 127.0, net, f"LED{i + 1}_A",
              f"{text} LED current: " + ("1.3 mA, for PB4's 2 mA (DS12288 Table 55)" if net == "LED_WARNING" else "2.8 mA at 2 V"))
        d = active(sh, f"D{921 + i}", mpn, "Device:LED", LED, x, 142.24, f"{text} LED", rot=90, value=text)
        d.fpos = (3.81, -1.27, "left")
        sh.link(r["2"], d["2"], f"LED{i + 1}_A")
        sh.label(f"LED{i + 1}_A", (x, 134.62), (1, 0))
        sh.net(d["1"], "GND")

    sh.box(15.24, 165.1, 205.74, 205.74, "Mounting holes, M3, at v1's positions (D-016)")
    for i in range(4):
        h = sh.part("Mechanical:MountingHole_Pad", f"H{901 + i}", "M3", (38.1 + 40.64 * i, 185.42), 0,
                    fp="MountingHole:MountingHole_3.2mm_M3_DIN965_Pad_TopBottom", in_bom=False, Purpose="Mounting hole, on GND")
        sh.net(h["1"], "GND")
    sh.box(15.24, 210.82, 205.74, 254.0, "Test points")
    test_points(sh, 27.94, 238.76, 901, ["I2C_SCL", "I2C_SDA", "FLASH_CS", "FLASH_SCK", "FLASH_MISO", "FLASH_MOSI", "GND"], pitch=22.86)
    classes(sh, 220.98, 170.18, 9, {
        "CLK": ["FLASH_SCK"], "SIGNAL": ["FLASH_CS", "FLASH_WP", "FLASH_HOLD", "FLASH_MOSI", "FLASH_MISO", "I2C_SCL", "I2C_SDA", "BOARD_ID0", "BOARD_ID1",
                                         "BOARD_ID2", "LED_OPERATIONAL", "LED_WARNING", "LED_FAILURE", "LED1_A", "LED2_A", "LED3_A",
                                         "LED4_A"]})
    return sh
