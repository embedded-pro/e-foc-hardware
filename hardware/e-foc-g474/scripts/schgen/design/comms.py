"""Sheet 7: CAN and UART with their protection (D-013, D-014, D-023)."""
from parts import C, R, active, classes, test_points
from sch import Sheet


def build(project, values):
    sh = Sheet(project, 7, "comms", "CAN and UART")
    sh.desc = ["CAN 1 Mbps: SN65HVD230, NUP2105L", "Split termination on a slide switch", "3.3 V UART with SRV05-4 and series resistors"]

    sh.box(15.24, 20.32, 205.74, 129.54, "CAN transceiver and connector")
    u = active(sh, "U701", "SN65HVD230DR", "Interface_CAN_LIN:SN65HVD230", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", 71.12, 63.5,
               "CAN transceiver, 3.3 V (D-013)")
    u.fpos = (3.81, -10.16, "left")
    sh.nets(u, {"1": "CAN_TX", "4": "CAN_RX", "3": "+3V3", "2": "GND"})
    c1 = C(sh, "C701", "100n_0603_50V_X7R", 25.4, 50.8, "+3V3", "GND", "U701 supply bypass, at pin 3")
    c1b = C(sh, "C702", "10u_0603_10V_X5R", 40.64, 50.8, "+3V3", "GND", "U701 supply bulk: 70 mA while dominant")
    sh.rail("+3V3", 43.18, [c1["1"], c1b["1"]], tap=(25.4, (0, -1)))
    sh.rail("GND", 58.42, [c1["2"], c1b["2"]], tap=(25.4, (0, 1)))
    c2 = C(sh, "C703", "100n_0603_50V_X7R", 34.29, 87.63, "CAN_VREF", "GND", "Vref bypass, as in v1")
    sh.path("CAN_VREF", [u["5"], (34.29, 66.04), c2["1"]])
    sh.label("CAN_VREF", (36.83, 66.04), (1, 0))
    r1 = R(sh, "R701", "0", 55.88, 87.63, "CAN_RS", "GND", "Slope control: 0 ohm is full speed; 10k limits the edges to 15 V/us")
    sh.path("CAN_RS", [u["8"], (55.88, 68.58), r1["1"]])
    sh.label("CAN_RS", (55.88, 76.2), (1, 0))
    d = active(sh, "D701", "NUP2105LT1G", "Power_Protection:NUP2105L", "Package_TO_SOT_SMD:SOT-23", 119.38, 83.82,
               "CAN ESD and surge clamp, 24 V (D-013)")
    d.fpos = (7.62, -1.27, "left")
    sh.net(d["3"], "GND")
    j = active(sh, "J701", "XY308-2.54-3P", "Connector:Screw_Terminal_01x03",
               "TerminalBlock:TerminalBlock_Xinya_XY308-2.54-3P_1x03_P2.54mm_Horizontal", 185.42, 66.04, "CAN: 1 CANH, 2 GND, 3 CANL (v1's order)",
               value="CAN")
    j.fpos = (-1.27, -8.89, "left")
    sh.path("CANH", [u["7"], j["1"]])
    sh.path("CANL", [u["6"], (149.86, 66.04), (149.86, 68.58), j["3"]])
    sh.path("CANH", [d["1"], (116.84, 63.5)])
    sh.path("CANL", [d["2"], (121.92, 66.04)])
    sh.label("CANH", (88.9, 63.5), (1, 0))
    sh.label("CANL", (99.06, 66.04), (1, 0))
    sh.path("GND", [j["2"], (175.26, 66.04), (175.26, 81.28)])
    sh.label("GND", (175.26, 81.28), (0, 1))
    sh.note(20.32, 110.49, [
        "D701 stands at the connector: CANH and CANL pass its pads before U701. It clamps ESD. It does not protect U701 (-4 V to 16 V) from a 24 V miswire.",
        "J701 carries GND: the nodes' grounds must meet in the cable, or the bus leaves the transceiver's common-mode range."])

    sh.box(210.82, 20.32, 405.13, 129.54, "Switchable split termination (HW-IF-001)")
    fp = ("Switch:SW_DPDT_x2", "e-foc-g474:SW_DPDT_Slide_K3-2380S-E1")
    ends = []
    for unit, net, y, com, on, off, ra, rb, inner in ((1, "CANH", 50.8, "2", "1", "3", 711, 712, "TERM_H"),
                                                      (2, "CANL", 86.36, "5", "4", "6", 713, 714, "TERM_L")):
        s = active(sh, "SW701", "K3-2380S-E1", fp[0], fp[1], 248.92, y, "CAN termination on or off, both halves (D-023)", unit=unit)
        s.fpos = (-6.35, -8.89, "left")
        sh.net(s[com], net)
        sh.nc(s[off])
        yr = s[on].y
        a = R(sh, f"R{ra}", "120", 294.64, yr, inner, "TERM_MID", "Half of the termination: 60 ohm with its twin", rot=90)
        b = R(sh, f"R{rb}", "120", 294.64, yr + 11.43, inner, "TERM_MID", "Half of the termination: 60 ohm with its twin", rot=90)
        sh.path(inner, [s[on], (279.4, yr), a["1"]])
        sh.path(inner, [(279.4, yr), (279.4, yr + 11.43), b["1"]])
        sh.label(inner, (261.62, yr), (1, 0))
        sh.path("TERM_MID", [a["2"], (309.88, yr)])
        sh.path("TERM_MID", [b["2"], (309.88, yr + 11.43)])
        ends.append(yr)
    sh.path("TERM_MID", [(309.88, ends[0]), (309.88, ends[0] + 11.43), (309.88, 71.12), (309.88, ends[1]), (309.88, ends[1] + 11.43)])
    c3 = C(sh, "C711", "4.7n_0603_50V_X7R", 340.36, 78.74, "TERM_MID", "GND", "Common-mode filter")
    sh.path("TERM_MID", [(309.88, 71.12), (340.36, 71.12), c3["1"]])
    sh.label("TERM_MID", (314.96, 71.12), (1, 0))
    sh.note(215.9, 110.49, [
        "Set SW701 on at the two ends of the bus only. The same slider moves both halves, so the bus stays balanced.",
        "Four 120 ohm basic parts replace two 60.4 ohm ones: same value, twice the power, no extended-part fee."])

    sh.box(15.24, 134.62, 205.74, 228.6, "UART, 3.3 V only (HW-IF-003)")
    j2 = active(sh, "J702", "2.54-1*3PPin", "Connector_Generic:Conn_01x03", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
                185.42, 165.1, "UART: 1 GND, 2 RX (into the board), 3 TX (out of the board), v1's order", value="UART")
    j2.fpos = (-1.27, -8.89, "left")
    ra = R(sh, "R721", "100", 68.58, 160.02, "UART_TX", "UART_TX_C", "Series protection", rot=90)
    rb = R(sh, "R722", "100", 68.58, 175.26, "UART_RX", "UART_RX_C", "Series protection", rot=90)
    rc = R(sh, "R723", "10k", 38.1, 162.56, "+3V3", "UART_RX", "Idle level with nothing connected", rot=0)
    sh.rail("UART_RX", 175.26, [rc["2"], rb["1"]], label="left", ext=2.54)
    sh.net(ra["1"], "UART_TX")
    e = active(sh, "D721", "SRV05-4-P-T7", "Power_Protection:SRV05-4", "Package_TO_SOT_SMD:SOT-23-6", 114.3, 167.64,
               "UART ESD clamp (D-014)", value="SRV05-4")
    e.fpos = (2.54, -16.51, "left")
    sh.path("UART_TX_C", [ra["2"], (91.44, 160.02), (91.44, 165.1), e["1"]])
    sh.path("UART_RX_C", [rb["2"], (91.44, 175.26), (91.44, 170.18), e["3"]])
    sh.label("UART_TX_C", (76.2, 160.02), (1, 0))
    sh.label("UART_RX_C", (76.2, 175.26), (1, 0))
    sh.nets(e, {"4": None, "6": None, "5": "+3V3", "2": "GND"})
    sh.path("GND", [j2["1"], (160.02, 162.56), (160.02, 175.26)])
    sh.label("GND", (160.02, 175.26), (0, 1))
    sh.nets(j2, {"2": "UART_RX_C", "3": "UART_TX_C"})
    C(sh, "C721", "100n_0603_50V_X7R", 152.4, 195.58, "+3V3", "GND", "D721 clamp rail bypass")
    sh.note(20.32, 212.09, [
        "D721 clamps to +3V3, because PA3 is a 3.3 V-only pin. It also feeds +3V3 from the adapter: connect a 3.3 V one only, after VBUS.",
        "J702 keeps v1's order: pin 2 goes into the MCU, pin 3 comes out of it (v1 J5 to the TM4C's PC4 U7RX and PC5 U7TX)."])

    sh.box(15.24, 233.68, 205.74, 276.86, "Test points")
    test_points(sh, 27.94, 261.62, 701, ["CAN_TX", "CAN_RX", "CANH", "CANL", "UART_TX", "UART_RX", "GND"], pitch=22.86)
    classes(sh, 220.98, 142.24, 8, {
        "SIGNAL": ["CANH", "CANL", "TERM_H", "TERM_L", "TERM_MID", "CAN_TX", "CAN_RX", "CAN_VREF", "CAN_RS", "UART_TX", "UART_RX",
                   "UART_TX_C", "UART_RX_C"]})
    return sh
