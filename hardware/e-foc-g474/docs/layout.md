# Layout: e-foc-g474

The board file is the source for positions. This page gives the reasons, the owner's work and the open items.

## Floorplan

- The outline is larger than v1's (D-050). The connectors follow maxon's ESCON 50/5 (D-046). The two controller headers of v1 are gone.
- CAN runs in line from J701 through D701 to U701. The termination switch SW701 stands above it at the top edge, with its resistors on both sides. D601 stands between J601 and the MCU (D-043). D721 stands at J601's UART pins (D-056).
- Power runs along the left and the bottom edge. The gate parts stand between the bridge and the driver. The amplifiers are below the driver, each with its gain resistors at its pins. The MCU and the logic are on the right.
- The legs are stacked in the order of the motor terminal, A to C (D-052). All three have the same arrangement: low side, snubber, high side. The snubber stands between the FETs, so both gates can leave to the right.
- PHx leaves each leg to the left and goes straight to its terminal pin, on the top layer (D-051).
- Each leg's bypass pair stands between two shunts, from the high side's drain to SHUNT_COM.
- U301 is turned so its outputs face the legs in the same order (D-054). The MCU stands above and to the right of U301 and is turned 180° (D-055).
- The ADC filters, the crystal and the reference U204 stand at the MCU's pins. R551 stands at the VBUS copper, so no 50 V track crosses the logic.
- All terminals are on the left edge (D-050). The parts of each one stand next to it, clamps first.
- The digital inputs stand in one row for each channel, between J1001 and U1001. Q1001 stands at J1001's output pins.
- U1001 stands between the terminals and the MCU: the low-impedance AIx pairs cover the distance, and the gain resistors stay at its pins. Channel 1 is above it, channel 2 below. C1063 and C1073 stand at the MCU.
- D801 stands at the encoder's terminal (D-063). F801 stands at C801, where the 5 V rail arrives, under HS401 (D-065).
- The LEDs are on the short edge, at its terminal end, as on maxon's ESCON 50/5 (rel9042, Fig. 3-21).
- R407 is at the bottom of the bridge, next to the supply input. Its ground end faces the input.
- HS401 covers the bridge on the top (D-059). Its screws stand on a diagonal: one in a corner of PH_A's pour that carries little current, one below R407. Nothing taller than 2.5 mm may stand under it.
- Support parts sit at the pin they serve. No other part is in the bridge or under the bars. Test points are on the bottom (D-037).

## Owner's work

1. Place the unlocked parts (`docs/plan.md`). Only the connectors and the LEDs are locked, as the owner asked (2026-12-25).
2. Run `simulation/loop.py` and `simulation/sizing.py --write` after a move in the power stage. S5 fails above its limit.
3. Route these nets:

| Nets | Rule |
|---|---|
| VIN, VIN_F, VBUS, PHx, SRCx, SHUNT_COM | Pours on the top layer. PHx also cools the low-side FET: use the area. |
| SHUNT_COM between the legs | One bar on the top layer, to the right of the bypass capacitors. |
| GND | One plane on the bottom layer, the whole board (D-025). A pour fills the free area of the top, with vias to the plane (D-058). Each ground pad on the top has its own via, or shares the via next to it. R407's ground end has vias for 5 A. |
| VBUS to the legs | One bar on the bottom layer, below the shunts, with vias for 5 A at each high side. Do not make it wider: it cuts the ground. |
| GHG_x with PHx, GLG_x with SRCx | Pairs to the right of the bridge: over the VBUS bar on the top layer, under the SHUNT_COM bar on the bottom. Keep each pair together to its gate parts. GHG_x and PHx change sides at the right vias: U301 has PHx above GH_x. |
| GH_x with PHx, GL_x | GH_x and PHx on the top layer from the gate parts to U301. GL_x crosses them on the bottom layer. |
| ISx_P, ISx_N, IST_P, IST_N | Pairs from the net ties under the shunts, on the bottom layer, to the gain resistors. No other current in them. |
| BUCK12_SW, BUCK5_SW | Small top-layer areas, away from the amplifiers. BUCK5_SW runs under U202's body: pin 3 closes the direct way to L202. |
| +5V | Top layer. One strip on the bottom at the right edge joins its two parts. |
| HSE_IN, HSE_XTAL | Short, ground below, nothing across. |
| CANH, CANL | A pair from J701 through D701 to U701, top layer. |
| AI1_P, AI1_N, AI2_P, AI2_N | Pairs from J1002 through D1051 and D1052 to the gain resistors, top layer. |
| Encoder cable: ENC_x_C, ENC_5V | The signals run on the top layer from J801 to D801 with no via, then to the pull-up and filter. They stay off the phase copper. ENC_5V goes from F801 to J801 and to the pull-ups. |
| CAN_TX, CAN_RX, ENC_A, ENC_B, ENC_Z | Top layer, in the free lane between the amplifiers and the top edge. |

All other cuts in the bottom ground need a reason.

## Silkscreen and fiducials

FID1 to FID3 stand on the top, the assembled side. They are on the board only, not in the schematic.

References, pin names (D-062) and the title block (D-057). After a move, run `scripts/pin_labels.py apply`, place the references again, then run `scripts/silk.py check`.
The net ties have no reference on the silkscreen, so that check reports them as hidden.

## Design rules

`scripts/net_rules.py` sets the net classes (D-053). Run it again after `pcb_rules.py apply --netclasses` or `netclasses.py apply`: they write the kit's larger values.
`e-foc-g474.kicad_dru`: JLCPCB's limits, then this board's rules for the 90 V nets, the pads inside the FETs and U301, for nets that float on a phase, for the 36 V I/O lines and for thermal reliefs (D-061).

## Open items

| Item | State |
|---|---|
| FET land | Covers every lead of Infineon's outline drawing. Infineon's land drawing could not be downloaded. |
| Motor current in the ground plane | R407's ground end is above the input's, both at the left. The current stays there: little of it reaches the amplifiers (copper resistance of the plane, 2026-12-26). Check it again on the finished board. |
| Heatsink | No part number yet: 50 × 25 mm, flat, 20 K/W or less, two tapped or drilled M2 holes to match the board. On the board side, its spacers, washers and screw heads are 3.8 mm across at most: PH_A starts 0.5 mm outside the ring at the upper screw. A standard M2 washer is too wide. |
| Capacitors near the edge | C721 and C214 stand closer than JLCPCB's 3 mm. C721 must stand at D721, and it lies parallel to the edge. |
| DIO3_T at R1041 | It passes between the pads with less than 0.40 mm to one of them. The track is under solder mask, above the 0.30 mm for it. |
| SW701 | Check with an ohmmeter that the end marked TERM OFF opens the termination. Its drawing does not show the knob's position. |
