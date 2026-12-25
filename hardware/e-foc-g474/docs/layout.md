# Layout: e-foc-g474

The board file is the source for positions. This page gives the reasons, the owner's work and the open items.

## Floorplan

- The outline is larger than v1's (D-050). The connectors follow maxon's ESCON 50/5 (D-046). The two controller headers of v1 are gone.
- CAN runs in line from J701 through D701 to U701. D601 stands between J601 and the MCU (D-043).
- Power runs along the left and the bottom edge. The amplifiers are above the bridge. The MCU and the logic are on the right. The area above the amplifiers is free.
- The legs are stacked in the order of the motor terminal, C to A. Leg B is mirrored, so SHUNT_COM and VBUS each join two legs.
- PHx leaves each leg to the left, through its link to the terminal, on the top layer. The optional choke stands below the link, on the bottom (D-047).
- U301 is turned so its outputs face the legs in the same order. The MCU is turned so its PWM pins face U301.
- All terminals are on the left edge (D-050). The parts of each one stand next to it, clamps first.
- The LEDs are on the short edge, at its terminal end, as on maxon's ESCON 50/5 (rel9042, Fig. 3-21).
- R407 is at the top of the bridge, next to its amplifier.
- Support parts sit at the pin they serve. No other part is in the bridge or under the bars. Test points and the optional chokes are on the bottom (D-037, D-047).

## Owner's work

1. Place the unlocked parts (`docs/plan.md`). Only the connectors and the LEDs are locked, as the owner asked (2026-12-25).
2. Run `simulation/loop.py` and `simulation/sizing.py --write` after a move in the power stage. S5 fails above its limit.
3. Route these nets:

| Nets | Rule |
|---|---|
| VIN, VIN_F, VBUS, PHx, SRCx, SHUNT_COM | Pours on the top layer. PHx also cools the low-side FET: use the area. |
| PHx and MOT_x to the chokes | Vias for 5 A next to each choke pad, on both sides. The choke pads end left of the bridge loops: do not enlarge them to the right. |
| MOT_x | Pours on the top layer, from the links to J401. |
| SHUNT_COM between the legs | One bar on the top layer, to the right of the bypass capacitors. |
| VBUS to legs B and C | It must cross the SHUNT_COM bar: one short jump on the bottom layer, vias for 5 A at each end. |
| GHG_x, GLG_x, PHx to U301 | Short, straight and horizontal on the bottom layer, under the VBUS and SHUNT_COM bars. Each GHG_x next to its PHx. |
| ISx_P, ISx_N, IST_P, IST_N | Pairs from the net ties under the shunts. No other current in them. |
| BUCK12_SW, BUCK5_SW | Small top-layer areas, away from the amplifiers. |
| HSE_IN, HSE_XTAL | Short, ground below, nothing across. |
| CANH, CANL | A pair from J701 through D701 to U701, top layer. |
| AI1_P, AI1_N, AI2_P, AI2_N | Pairs from J1002 through D1051 and D1052 to the gain resistors, top layer. |
| CAN_TX, CAN_RX, ENC_A, ENC_B, ENC_Z | Top layer, in the free lane between the amplifiers and the top edge. |

All other cuts in the bottom ground need a reason.

## Design rules

`e-foc-g474.kicad_dru`: JLCPCB's limits, then this board's rules for the pads inside the FETs and U301, and for nets that float on a phase.

## Open items

| Item | State |
|---|---|
| FET land | Covers every lead of Infineon's outline drawing. Infineon's land drawing could not be downloaded. |
| Motor current in the ground plane | R407's ground end is at the top left, the input's at the bottom left. The current stays left of the amplifiers. Check it on the routed board. |
| References | Provisional. Some are under a chip or far from their part. Place them after routing. |
| Fiducials | None on the board: order edge rails with fiducials, or add three. |
