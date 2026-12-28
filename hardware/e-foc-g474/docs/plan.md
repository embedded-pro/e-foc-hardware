# Plan: e-foc-g474

The v1 power board with an STM32G474 on it, on two layers. Firmware: `embedded-pro/e-foc`. Each phase ends at a gate the
**owner** signs off; the next phase does not start before.

The scripts named here come from hardware-agent-kit (`.claude/skills/`, D-019) unless they are in this folder.

## Phase 0: requirements, sizing, mechanics

- [x] `docs/requirements.md` and `docs/decisions.md`; `trace.py --root hardware/e-foc-g474 --firmware <e-foc>` passes.
- [x] `simulation/sizing.py`: every check passes; `simulation/REPORT.md` is current.
- [x] `scripts/check_pinmap.py --firmware <e-foc>` passes.
- [x] `jlc_stock.py bom/key-parts.csv --boards 5`: every key part in stock (2026-12-24).
- [x] **Gate: owner sign-off** (2026-12-24), with every proposal below accepted.

| Open item | Proposed |
|---|---|
| O1: Ambient temperature (HW-ENV-001) | 0 °C to 40 °C, no fan |
| O2: Connectors (HW-MEC-002) | v1's types and positions |
| O3: Encoder supply current (HW-SNS-003) | 100 mA |
| O4: Brake chopper (D-018) | none; the supply takes the braking energy |

## Phase 1: schematic

- [x] Kit in the repo; schematic as code, one sheet per block (`scripts/schgen/`).
- [x] `scripts/check.sh` passes: library, schematic build, netlist, ERC, pin map, footprints, sizing, traceability.
- [x] `jlc_stock.py` on the schematic's BOM: every line in stock for 5 boards (2026-12-24).
- [ ] CI runs `scripts/check.sh` (`e-foc-g474.yml`): written, first run on the pull request.
- [x] `board-reviewer` (2026-12-24): NO-GO on F801, from a misread table column (its I_max is 40 A, not 1 A). The four MAJOR
  findings are closed: D-027, D-028, the bootloader note on sheet 6, and S1's P-FET criterion. The smaller ones: D-029, D-030, S1, S3.
- [x] **Gate: owner sign-off** (2026-12-24), after the review.

This board joined the matrices in `kicad-bot.yml`, `kicad-diff.yml` and `release.yml` in Phase 3.

| Open item | State |
|---|---|
| FET second source | BSZ075N08NS5 (C534679), same package, by its listing. Read its data sheet before the order. |
| P-FET second source | None. The data sheets of C41408089 and C41408040 are not available. KIA35P10AD's stock is enough for 5 boards. |
| FET land pattern | From EasyEDA, consistent with Infineon's package outline. It covers every lead (`docs/layout.md`). Infineon's land drawing could not be downloaded: accepted at Phase 3's gate. |
| Firmware changes | 54 V trip on COMP4 (D-009), 12 V fault on PB12 (D-029), NTC (D-015), flash on SPI1 (D-011): see `firmware-interface.md`. |

## Phase 2: simulation

| ID | Question | Pass criterion |
|---|---|---|
| S1 | Power entry: hot plug; reversed supply, also soon after switch-off; surge | bus below 80 V; P-FET gate within ±20 V and current within I_DM (100 A each); fuse intact |
| S2 | Half-bridge: ringing, edges, losses, bootstrap; ripple current in the bus capacitors | HW-DRV-005, HW-PWR-007; PHx at or below 2 V/ns (D-031); the held-off FET stays off |
| S3 | Rails and current sensing: start-up, stability, settling | rails within tolerance; sense settled at the sampling instant |
| S4 | Braking and the over-voltage trip | bus below 80 V with the firmware's thresholds |
| S6 | FET temperature on the board's own copper (added in Phase 3, D-059) | HW-DRV-003 |
| S7 | Voltage lost in the copper, ground shift at the amplifiers (added in Phase 3) | see the script |

S1 also checks the hot-plug surge of C101 against the fuse's melting I²t. S3 also checks U203 with a ceramic output
capacitor, L201 and L202 in a short, a shorted encoder cable, and the current amplifiers with their output filters.

- [x] S1 to S4 pass (`simulation/REPORT.md`). They changed the schematic: D-031, D-032 and D-034.
- [x] **Gate: owner sign-off** (2026-12-24), with two points accepted:
  - D-031 fits the snubbers. HW-DRV-005 said "provided, not fitted" when Phase 0 was signed off.
  - D-033 leaves out a soft start. A live supply then needs 0.25 Ω in its path, or its switch closed last (HW-PWR-009).

## Phase 3: layout

0. Keep each half-bridge's loop at or below 8 nH (D-031). S2 found 3 V/ns to 5 V/ns, not 2 V/ns, with longer loops.
   - [x] Board file, outline, fab rules and proposed anchors (`docs/layout.md`). The placement led to D-035, accepted by the owner (2026-12-24).
   - [x] Owner locked the anchors as proposed (2026-12-24). The other parts are placed; the driver changed (D-036, accepted by the owner 2026-12-24). U301 moved 2 mm to the right at the owner's request, so the bootstrap capacitors fit at its pins.
   - [x] Board enlarged at the owner's request (2026-12-25, D-041). The anchors moved to fit and are locked again; the bridge moved as one block. The CAN transceiver and the SWD clamp changed (D-042, D-043).
   - [x] Connectors flush with the edge and locked, encoder on a screw terminal, supply order reversed (D-048), as the owner asked (2026-12-25). The outline stays. The owner accepted the placement (2026-12-25).
   - [x] Digital and analog I/O (D-049), at the owner's request (2026-12-25). The outline is 85 × 115 mm with all terminals on the long edge, as the owner asked (D-050, 2026-12-25). The bridge, the supplies and the driver moved as one block. The owner accepted the placement (2026-12-25).
   - [x] Optional motor chokes and their links added (D-047). No other part on the top moved.
   - [x] Connectors moved to maxon's order and two LEDs removed (D-044 to D-046), after the owner accepted the earlier placement. The owner accepted the change (2026-12-25).
   - [x] The owner places the unlocked parts by hand (2026-12-25). They stand outside the outline, in groups by sheet; the bridge (4xx) stands left as one block, in its accepted arrangement. Only the connectors and the LEDs are on the board, locked. Commit `25ca753` holds the accepted placement.
   - [x] Motor chokes and links removed (D-051), J401's pins in the order of the legs (D-052), JLCPCB's smallest values (D-053), at the owner's request (2026-12-26). The bridge parts that the owner placed stand farther apart; each leg's snubber and bypass pair moved into the gaps.
   - [x] MCU, its support parts, U204 and J601 placed (D-055). The owner accepted the placement (2026-12-26). J601 is locked again.
   - [x] The MCU's lines routed at the owner's request (2026-12-26): PWM, current, encoder, debug, UART, supplies. J601 is now the STDC14 with the UART (D-056); it moved 0.8 mm and is locked. TEMP_FET and R561's VDDA stay open: they cross the area kept for the CAN, flash and EEPROM parts.
   - [x] CAN parts placed at J701, flash U901 above the MCU, EEPROM U911 to its left, at the owner's request (2026-12-26). Accepted and routed at the owner's request (2026-12-26). Space is kept for H901 at the top edge, and for the I/O parts at J1001 and J1002.
   - [x] I/O parts placed at J1001 and J1002, at the owner's request (2026-12-26). Accepted and routed at the owner's request (2026-12-27).
   - [x] C204, C206, C207, R921, R923 and SW901 placed at the owner's request (2026-12-27). SW901 moved next to the LEDs, as the owner asked (2026-12-27). Accepted and routed at the owner's request (2026-12-27).
   - [x] 5 V converter, U203, F801 and R206 moved up to free the place of H903. C215 and C216 now stand below L202. H903 placed. Accepted and routed at the owner's request (2026-12-27).
   - [x] H901, H902 and H904 placed at the owner's request (2026-12-27). 19 ground vias at H904 removed.
   - [x] The gate driver's 12 V runs on the top, at the owner's request (2026-12-27). The strip on the bottom cut the ground plane.
   - [x] Test points placed on the bottom. Accepted and connected at the owner's request (2026-12-27). TP304, TP705, TP803 and TP905 moved up to 2.3 mm after the acceptance, to meet the corner rule. The board has no open connection.
   - [x] 40 kHz and the heatsink HS401 with its two holes (D-059), at the owner's request (2026-12-27). No other part or track moved.
   - [x] Findings of the layout review fixed (D-061, D-063) and pin names on the silkscreen (D-062), at the owner's request (2026-12-27).
   - [x] Second `board-reviewer` round (2026-12-27): no BLOCKER, one MAJOR on F801. Its findings are fixed (D-065, D-066); fiducials added.
   - [x] Ground pour on the top (D-058) and title block with a logo (D-057), at the owner's request (2026-12-27).
1. [x] The critical nets are routed (`docs/layout.md`), by the owner or at the owner's request.
2. [x] The board is in the CI matrices (2026-12-27).
3. `pcb_rules.py apply --fab jlcpcb`, then `scripts/net_rules.py`; placement and routing of the rest, with renders at each step.

Main risk: a nearly unbroken bottom ground on two layers. If it cannot be held, stop and show the evidence; do not cut it.

Gate: `pcb_rules.py check`, DRC, `place.py gate`; the reviewer's verdict; owner review.

- [x] **Gate: owner sign-off** (2026-12-28), with the points in *Sign-offs* accepted.

## Phase 4: fab and bring-up

`export_jlcpcb.py`, `jlc_cost.py`, JLCPCB's DFM report, `docs/bringup.md`, order.

Bring-up also measures +3V3 with 24 V on the four digital inputs and no supply: their clamps feed that rail (D-049).
It measures VDDA and +3V3 at power-up (D-066), the voltage at J801 with the encoder (D-065), and which end of SW701 opens the termination.
C101 is soldered by hand (D-067): never power a board without it.
It measures the bar HS401 and a FET at 5 A (D-068): S6 depends on assumed values.

## Sign-offs

| Gate | Date | Conditions |
|---|---|---|
| Phase 0 | 2026-12-24 | O1 to O4 accepted as proposed. 5 A is the phase current's amplitude. |
| Phase 1 | 2026-12-24 | Review first, then Phase 2. D-028 and D-029 are the owner's choices. |
| Phase 2 | 2026-12-24 | Snubbers fitted (D-031) and no soft start (D-033) accepted. |
| Phase 3 | 2026-12-28 | Accepted: the FET land is not compared with Infineon's own land drawing; C721 and C214 are near the board edge. No board has run yet: simulation is the only evidence. Open before the order: part rotations in JLCPCB's placement preview. |
