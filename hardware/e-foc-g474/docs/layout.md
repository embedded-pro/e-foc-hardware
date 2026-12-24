# Layout: e-foc-g474

The board file is the source for positions. This page gives the reasons, the owner's work and the open items.

## Floorplan

- Outline, holes and connectors are v1's (D-016). The two controller headers of v1 are gone.
- Power runs along the left and the bottom edge. The amplifiers are at the top. The MCU, the logic and CAN are on the right.
- The legs are stacked in the order of the motor terminal, C to A. Leg B is mirrored, so SHUNT_COM and VBUS each join two legs.
- PHx leaves each leg to the left, straight to its terminal, on the top layer.
- U301 is turned so its outputs face the legs in the same order. The MCU is turned so its PWM pins face U301.
- R407 is at the top, next to its amplifier.

## Owner's work

1. Check the anchors, move what is wrong, then lock them. The other parts wait below the outline.
2. Run `simulation/loop.py` and `simulation/sizing.py --write` after a move in the power stage. S5 fails above its limit.
3. Route these nets:

| Nets | Rule |
|---|---|
| VIN, VIN_F, VBUS, PHx, SRCx, SHUNT_COM | Pours on the top layer. PHx also cools the low-side FET: use the area. |
| SHUNT_COM between the legs | One bar on the top layer, to the right of the bypass capacitors. |
| VBUS to legs B and C | It must cross the SHUNT_COM bar: one short jump on the bottom layer, vias for 5 A at each end. |
| GHG_x, GLG_x, PHx to U301 | Short, straight and horizontal on the bottom layer, under the VBUS and SHUNT_COM bars. Each GHG_x next to its PHx. |
| ISx_P, ISx_N, IST_P, IST_N | Pairs from the net ties under the shunts. No other current in them. |
| BUCK12_SW, BUCK5_SW | Small top-layer areas, away from the amplifiers. |
| HSE_IN, HSE_XTAL | Short, ground below, nothing across. |

All other cuts in the bottom ground need a reason.

## Design rules

`e-foc-g474.kicad_dru`: JLCPCB's limits, then this board's rules for the pads inside the FETs and U301, and for nets that float on a phase.

## Open items

| Item | State |
|---|---|
| FET land | Covers every lead of Infineon's outline drawing. Infineon's land drawing could not be downloaded. |
| Motor current in the ground plane | R407's ground end is at the top left, the input's at the bottom left. The current stays left of the amplifiers. Check it on the routed board. |
| Fit of the other parts | A trial placement held every part without an overlap. It is not the final placement. |
| Fiducials | None on the board: order edge rails with fiducials, or add three. |
