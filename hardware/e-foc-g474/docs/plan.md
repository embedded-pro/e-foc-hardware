# Plan: e-foc-g474

The v1 power board with an STM32G474 on it, on two layers. Firmware: `embedded-pro/e-foc`. Each phase ends at a gate the
**owner** signs off; the next phase does not start before.

The scripts named here come from hardware-agent-kit 0.4.0 unless they are in this folder. The kit is not in this repo yet:
Phase 1 starts by adding it.

## Phase 0: requirements, sizing, mechanics

- [x] `docs/requirements.md` and `docs/decisions.md`; `trace.py --root hardware/e-foc-g474 --firmware <e-foc>` passes.
- [x] `simulation/sizing.py`: every check passes; `simulation/REPORT.md` is current.
- [x] `scripts/check_pinmap.py --firmware <e-foc>` passes.
- [x] `jlc_stock.py bom/key-parts.csv --boards 5`: every key part in stock (2026-12-24).
- [ ] **Gate: owner sign-off**, with an answer to each open item below.

| Open item | Proposed |
|---|---|
| O1: Ambient temperature (HW-ENV-001) | 0 °C to 40 °C, no fan |
| O2: Connectors (HW-MEC-002) | v1's types and positions |
| O3: Encoder supply current (HW-SNS-003) | 100 mA |
| O4: Brake chopper (D-018) | none; the supply takes the braking energy |

## Phase 1: schematic

1. Add the kit to the repo; schematic as code, one sheet per block.
2. Second source for the FET, and the datasheets of the P-FET's alternates.
3. Add the board to the matrices in `kicad-bot.yml` and `release.yml`.

Gate: `schgen.py build` and `check`, ERC, `library_check.py`, `trace.py`, `jlc_stock.py` clean; netlist against
`pin-data/pinmap.csv`; owner review.

## Phase 2: simulation

| ID | Question | Pass criterion |
|---|---|---|
| S1 | Power entry: hot plug, reversed supply, surge | bus below 80 V; P-FET gate within ±20 V; fuse intact |
| S2 | Half-bridge: ringing, edges, losses, bootstrap; ripple current in the bus capacitors | HW-DRV-003, HW-DRV-005, HW-PWR-007 |
| S3 | Rails and current sensing: start-up, stability, settling | rails within tolerance; sense settled at the sampling instant |
| S4 | Braking and the over-voltage trip | bus below 80 V with the firmware's thresholds |

Known risk for S2: the chosen electrolytics are rated 135 mA each at 120 Hz, while the guide puts the ripple near 2.5 A.
The ceramics must carry most of it, or the capacitors change.

Gate: every check passes, or the change is in the schematic; owner review.

## Phase 3: layout

1. Owner places and locks the connectors, FETs, shunts, driver, bucks and MCU, and routes the critical nets.
2. `pcb_rules.py apply --fab jlcpcb --netclasses`; placement and routing of the rest, with renders at each step.

Main risk: a nearly unbroken bottom ground on two layers. If it cannot be held, stop and show the evidence; do not cut it.

Gate: `pcb_rules.py check`, DRC, `place.py gate`; the reviewer's verdict; owner review.

## Phase 4: fab and bring-up

`export_jlcpcb.py`, `jlc_cost.py`, JLCPCB's DFM report, `docs/bringup.md`, order.

## Sign-offs

| Gate | Date | Conditions |
|---|---|---|
