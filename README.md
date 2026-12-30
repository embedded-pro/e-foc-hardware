# e-foc — Hardware

[![kicad-bot](https://github.com/embedded-pro/e-foc-hardware/actions/workflows/kicad-bot.yml/badge.svg)](https://github.com/embedded-pro/e-foc-hardware/actions/workflows/kicad-bot.yml)
[![KiCad](https://img.shields.io/badge/KiCad-10-blue.svg)](https://www.kicad.org/)
[![License](https://img.shields.io/badge/license-Non--Commercial-orange.svg)](LICENSE)

Three-phase brushless (BLDC / PMSM) motor drives for the
[**e-foc** Field-Oriented Control firmware](https://github.com/embedded-pro/e-foc), as **KiCad 10** projects.

| Board | What it is | State |
|---|---|---|
| [`e-foc-g474`](hardware/e-foc-g474/) | **v2:** the drive with an STM32G474 on the board | Layout signed off (2026-12-28), ready for a prototype. No board has been built or tested yet: see the [plan](hardware/e-foc-g474/docs/plan.md). |
| [`e-foc`](hardware/e-foc/) | **v1:** the drive with a plug-in controller | Drawn and routed |
| [`tiva-80pin-adapter`](hardware/tiva-80pin-adapter/) | v1's adapter to TI's EK-TM4C1294XL | Drawn and routed |

> **Scope:** this repo is the *hardware*. For the control algorithms (Clarke/Park
> transforms, Space Vector Modulation, current/velocity PID loops, auto-tuning),
> see the [firmware repository](https://github.com/embedded-pro/e-foc).

---

## v2: e-foc-g474

<p align="center"><img src="hardware/e-foc-g474/docs/board.gif" alt="The e-foc-g474 board, turning" width="360"></p>

- **Power:** 18 V to 50 V supply, 5 A per phase, PWM up to 40 kHz. 80 V FETs and an RC snubber on each phase.
- **On one board:** STM32G474RET6, 85 × 115 mm, 2 layers, parts on the top side only. The terminals stand on one long edge,
  in the order of maxon's ESCON 50/5. Each pin has its name on the board.
- **Supplies:** a 12 V and a 5 V DC-DC converter, a 3.3 V regulator, and a 3.3 V reference for the analog parts.
- **Sensing:** three phase currents and the total current, bus voltage, FET temperature, and an encoder or Hall input.
- **Interfaces:** CAN with a switchable termination, digital I/O up to 36 V, two ±10 V analog inputs, and an ST-LINK V3
  connector for SWD and the UART. EEPROM and SPI flash for parameters and firmware updates.
- **Protection:** fuse, reverse polarity, surge clamp, over-voltage and over-current trips in hardware, and ESD parts at the
  connectors.

**It needs a heatsink over the power stage** at full load. The first picture leaves it out, to show the parts. The second shows what
it does at 50 V, 5 A and 40 kHz:

<p align="center"><img src="hardware/e-foc-g474/docs/thermal.png" alt="Simulated temperature of the board, without and with the heatsink" width="760"></p>

| Read | For |
|---|---|
| [`docs/plan.md`](hardware/e-foc-g474/docs/plan.md) | The state and the open items |
| [`docs/requirements.md`](hardware/e-foc-g474/docs/requirements.md) | What the board must do |
| [`docs/decisions.md`](hardware/e-foc-g474/docs/decisions.md) | Why it is built this way |
| [`docs/layout.md`](hardware/e-foc-g474/docs/layout.md) | The layout: reasons and rules |
| [`docs/bringup.md`](hardware/e-foc-g474/docs/bringup.md) | The test plan for a new board, from first power to full load |
| [`docs/heatsink-bar.svg`](hardware/e-foc-g474/docs/heatsink-bar.svg) | The heatsink: an aluminium bar to drill, true size on A4 |
| [`docs/firmware-interface.md`](hardware/e-foc-g474/docs/firmware-interface.md) | What differs from v1, and what the firmware supports |
| [`simulation/REPORT.md`](hardware/e-foc-g474/simulation/REPORT.md) | Results: ngspice, Elmer FEM and calculations. [How to run them](hardware/e-foc-g474/simulation/README.md) |

The schematic is Python code in `scripts/schgen/`: do not edit the `.kicad_sch` files. One script runs every check:

```bash
hardware/e-foc-g474/scripts/check.sh
```

`scripts/render.py` makes the first picture and `simulation/thermal.py` the second.

---

## v1: e-foc

The microcontroller lives on a pluggable module. This board provides the power stage, gate drive,
current sensing, protection and peripheral connectivity around it.

### Highlights

- **Three-phase inverter** built from three TI `CSD88537ND` 60 V dual NexFET™
  half-bridge power blocks (one per phase) — low R<sub>DS(on)</sub>, sized for a
  50 V bus at 5 A.
- **`FAN7888` 3-phase gate driver** with bootstrap high-side supply for clean,
  cross-conduction-protected switching.
- **Low-side shunt current sensing** (0.02 Ω) on each phase, amplified and
  filtered through a dedicated `TLV9062` / `TLV9064` analog conditioning stage
  for the controller's ADC.
- **Wide-input power supply** — `LM5164` 100 V synchronous buck for the gate-drive
  rail, `LM317` and `AMS1117` linear regulators for the logic rails, with TVS
  bus-clamp protection (`SMCJ51A`).
- **CAN connectivity** via an `SN65HVD230` transceiver for multi-axis /
  networked control.
- **Non-volatile storage** — `24LC04` I²C EEPROM (calibration / parameters) and
  `W25Q32` 32-Mbit SPI flash (logs / firmware assets).
- **MCU-agnostic carrier** — the controller plugs in over a 24-pin (2×12)
  header, matching the firmware's `PlatformFactory` abstraction (e.g. STM32F407
  or TI Tiva TM4C1294 modules).

---

### Board architecture

The design is organised as hierarchical schematic sheets, each a self-contained
functional block:

| Sheet | Function | Key parts |
|-------|----------|-----------|
| `e-foc.kicad_sch` | Top-level sheet wiring all blocks together | — |
| `power-supply` | Wide-input supply: gate-drive + logic rails, protection | `LM5164`, `LM317`, `AMS1117-3.3`, `SMCJ51A` (D1 bus TVS) |
| `driver` | Three-phase inverter, gate drive, phase shunts, motor terminals | `FAN7888`, 3× `CSD88537ND`, 0.02 Ω shunts |
| `adc-conditioner` | Current/voltage sense amplification & anti-alias filtering | `TLV9062`, `TLV9064` |
| `microcontroller-connector` | 2×12 header to the MCU module + signal break-out | `Conn_02x12` |
| `encoder` | Encoder / Hall input buffer | `74LVC14` |
| `can-bus` | CAN field-bus interface | `SN65HVD230` |
| `serial-com` | Serial / debug communications | — |
| `eeprom-mem` | I²C EEPROM for calibration & parameters | `24LC04` |
| `flash-mem` | SPI NOR flash for logging / assets | `W25Q32JVSS` |

---

### Design requirements (spec)

These are the **hard design targets** the board must meet — the authoritative
requirements used for design review and sign-off.

| # | Requirement | Target |
|---|-------------|--------|
| R1 | Input bus voltage | **50 V** max |
| R2 | Output current | **5 A** max continuous (DC) |
| R3 | Motor types | 3-phase brushless (BLDC) / PMSM, **FOC** control |
| R4 | PWM switching frequency | **50 kHz** max |
| R5 | Configuration storage | **EEPROM** available for parameters / calibration |
| R6 | Firmware-update storage | **External flash** for FW update |
| R7 | Field-bus | **CAN @ 1 Mbps** max, **GND present in the connector** |
| R8 | PCB stack-up | **2 layers** is sufficient |
| R9 | Position feedback | input for **encoder OR hall sensor** |

#### As-built component capability

| Parameter | Value |
|-----------|-------|
| Power topology | 3× half-bridge (1 dual FET per phase), low-side shunt sensing |
| Switching devices | TI `CSD88537ND`, 60 V dual N-channel NexFET™ half-bridge (Q1–Q3) — 10 V margin over the 50 V bus (R1) |
| Bus TVS clamp | D1 = `SMCJ51A`, 51 V standoff / 1500 W (see note below) |
| Gate driver | `FAN7888`, 3-phase, bootstrap high-side |
| Current sense | 0.02 Ω low-side shunt per phase + op-amp gain stage |
| Logic rails | +3.3 V logic + gate-drive rail (FAN7888 VDD) |
| Protection | TVS bus clamp (`SMCJ51A`), CAN ESD array, gate clamps |
| Comms | CAN (`SN65HVD230`, R7), serial / debug |
| Storage | I²C EEPROM (`24LC04`, R5), SPI flash (`W25Q32`, 32 Mbit, R6) |
| Controller | External 24-pin MCU module (STM32 / TI Tiva, via firmware abstraction) |

> **D1 TVS sizing.** The bus is 50 V max; the `CSD88537ND` is a 60 V FET. A
> standard TVS cannot both stand off 50 V *and* clamp below 60 V (clamp ratio
> ~1.5×), so `SMCJ51A` (Vrwm 51 V, Vbr ≥ 56.7 V, Vc ≈ 82 V) is chosen to absorb
> gross load-dump / inductive transients without conducting in normal operation.
> The 10 V FET margin against **switching ringing** must be held by layout —
> tight commutation loop, adequate bulk capacitance, and (if needed) an RC
> snubber — not by the TVS. Compliance with R1–R9 is confirmed during design
> review and bring-up.

---

## Repository layout

```
e-foc-hardware/
├── hardware/                            # KiCad projects — one folder per board
│   ├── e-foc/                           #   v1: board, components/ and schematic/ (sub-sheets)
│   ├── e-foc-g474/                      #   v2: STM32G474 on the board
│   │   ├── docs/                        #     plan, requirements, decisions, layout, firmware interface
│   │   ├── scripts/                     #     schematic as code (schgen/) and the checks
│   │   ├── simulation/                  #     ngspice and Elmer FEM suite, REPORT.md
│   │   ├── pin-data/ and bom/           #     MCU pin map; parts and passives
│   │   └── *.kicad_*                    #     board, project and generated sheets
│   └── tiva-80pin-adapter/              #   v1's EK-TM4C1294XL adapter
├── docs/foc-hardware-design-guide.md    # design guide of the v1 boards
├── scripts/                             # export helpers, used by the release
├── .claude/                             # hardware-agent-kit: skills and review agents
├── AGENTS.md                            # rules for people and agents
└── .github/workflows/                   # CI and release
```

> Each board is a self-contained KiCad project in its own `hardware/<board>/`
> folder — the `.kicad_pro`, root schematic and board share that folder (KiCad
> locates them by name and path). Hierarchical sub-sheets and project symbol libs
> are referenced by relative path within the board folder. Generated outputs are
> gitignored and land under `review_exports/<board>/` and `manufacturing/<board>/`.

---

## Getting started

The boards need [**KiCad 10**](https://www.kicad.org/).

1. Clone the repository:
   ```bash
   git clone https://github.com/embedded-pro/e-foc-hardware.git
   cd e-foc-hardware
   ```
2. Open `hardware/<board>/<board>.kicad_pro` in KiCad.
3. Open the schematic editor to browse the hierarchical sheets, or the PCB
   editor for the board layout.

### Headless checks (v1 boards)

With KiCad 10 installed you can run electrical / design-rule checks locally:

```bash
kicad-cli sch erc  --output erc.json --format json hardware/e-foc/e-foc.kicad_sch
kicad-cli pcb drc  --output drc.json --format json hardware/e-foc/e-foc.kicad_pcb
```

Or use the export helpers (any board): `python scripts/export_review.py` for the
e-foc board, `python scripts/export_review.py --name tiva-80pin-adapter` for the
adapter; `scripts/export_jlcpcb.py` likewise for the fab/assembly package.

---

## Continuous integration

| Workflow | What it does |
|---|---|
| [`kicad-bot.yml`](.github/workflows/kicad-bot.yml) | ERC and DRC of every board with [**kicad-bot**](https://github.com/embedded-pro/kicad-bot) |
| [`kicad-diff.yml`](.github/workflows/kicad-diff.yml) | Visual diff of every board on pull requests |
| [`e-foc-g474.yml`](.github/workflows/e-foc-g474.yml) | Every scripted check of v2 (`check.sh`) |
| [`agents.yml`](.github/workflows/agents.yml) | Checks `AGENTS.md` and the skills against hardware-agent-kit |

> CI is a guardrail, **not** a substitute for design review or sign-off.

All third-party actions are **pinned to a full commit SHA** (with the version in a
trailing comment) for supply-chain hardening.

## Releases

Releases are automated with [release-please](https://github.com/googleapis/release-please)
and driven by [Conventional Commits](https://www.conventionalcommits.org/)
(`feat:`, `fix:`, …). The flow ([`.github/workflows/release.yml`](.github/workflows/release.yml)):

1. Commits to `main` keep an open **release PR** with the next version bump and
   `CHANGELOG.md` entries.
2. Merging that PR cuts a **GitHub Release** and tag.
3. The release gets one zip for each board: `<board>-<tag>.zip`, with the PDFs, Gerbers, BOM, placement file and the list of hand-soldered parts.

Version state is tracked in [`.release-please-manifest.json`](.release-please-manifest.json);
behaviour is configured in [`release-please-config.json`](release-please-config.json).

---

## License

e-foc-hardware Non-Commercial License: commercial use needs written permission from the owner. See [LICENSE](LICENSE).
