# Hardware requirements: e-foc-g474

Every requirement traces to a board requirement (`R1` to `R9` in the repo's `README.md`), a firmware requirement
(`REQ-*` in `embedded-pro/e-foc`), a firmware fact, a section of `docs/foc-hardware-design-guide.md` ("guide"), or a
decision in `decisions.md`. The kit's `trace.py` checks the tables.

Verification: **R** design review, **S** simulation or sizing (`simulation/REPORT.md`), **B** bring-up, **T** a later test.
The owner confirmed the ambient temperature, connectors and encoder current at the Phase 0 gate (2026-12-24).

## Power

| ID | Requirement | Source | Verify |
|---|---|---|---|
| HW-PWR-001 | The board shall run from an 18 V to 50 V DC bus. | R1, `BoardCharacteristics.hpp` (18 V under-voltage limit) | R, S0, B |
| HW-PWR-002 | A reversed supply, up to 50 V, shall cause no damage and blow no fuse. Braking current shall still return to the supply. | guide §2.3, D-008, D-069 | S1, B |
| HW-PWR-003 | Every part on the bus shall survive the bus TVS's clamp voltage at the surge it is sized for. | guide §7.1, D-004, D-007 | S0, S1 |
| HW-PWR-004 | The bus fuse shall carry the full bus current after derating and be rated for at least 60 V DC. The source shall not be able to deliver more than 50 A into a short, the fuse's breaking capacity; a battery needs its own fuse. | guide §7.2, D-010 | R, S0 |
| HW-PWR-009 | A live supply shall reach the board through 0.25 Ω or more, or be switched on after it is connected. | D-033 | S1, B |
| HW-PWR-005 | Each rail shall come from a DC-DC converter, except 3V3 (an LDO from 5 V) and VDDA (a reference from 5 V). | owner's request, D-005, D-006, D-039 | R, B |
| HW-PWR-006 | The gate-drive rail shall start below a 17.5 V bus and be in regulation at 18 V. | HW-PWR-001, D-005 | S0, B |
| HW-PWR-007 | The bus capacitors shall carry the inverter's ripple current within their ratings at 5 A, for 20 kHz and 40 kHz PWM. Each half-bridge shall have its own ceramic bypass. | guide §2.2 | S2, B |
| HW-PWR-008 | The 3V3 regulator shall have the output capacitor its datasheet asks for (22 µF tantalum). | D-006, D-034 | R |

## Motor drive

| ID | Requirement | Source | Verify |
|---|---|---|---|
| HW-DRV-001 | Three half-bridges shall drive a BLDC or PMSM motor with 5 A of continuous phase current amplitude (or DC at standstill), up to 40 kHz PWM. | R2, R3, D-059 | S0, S2, B |
| HW-DRV-002 | The six PWM signals shall be TIM1 channels 1 to 3 and their complements, on the firmware's pins. | `PinsAndPeripherals.cpp`, D-002 | R |
| HW-DRV-003 | FET junctions shall stay at or below 125 °C at 50 V, 5 A, 40 kHz and the maximum ambient, with the heatsink of HW-DRV-006. | guide §8, D-059 | S2, S6, B |
| HW-DRV-004 | With the MCU in reset, unpowered or not programmed, all six FETs shall be off: pull-downs on the six PWM inputs and on the six gates. | REQ-PLT-001, REQ-PLT-002, guide §7.5 | R, B |
| HW-DRV-005 | Drain-source ringing shall stay below 80 % of the FET rating at 50 V and 5 A. Each phase shall have an RC snubber. | guide §2.1, §7.1; D-031 | S2, B |
| HW-DRV-006 | A heatsink of 20 K/W or less shall cover the six FETs, over an insulating pad of 3 W/mK or more. Its two screws shall connect it to GND. | D-059, D-068 | R, S6, B |

## Sensing and protection

| ID | Requirement | Source | Verify |
|---|---|---|---|
| HW-SNS-001 | Three phase currents and the total bridge current shall be sensed at 5 A/V around mid-supply, for ±8.25 A. | `BoardCharacteristics.hpp`, D-012 | R, S3, B |
| HW-SNS-002 | The total-current signal shall reach COMP3, so an over-current turns the bridge off without software. | `PinsAndPeripherals.hpp`, REQ-PRO-001 | R, B |
| HW-SNS-003 | The encoder supply shall give 5 V at up to 100 mA and survive a short in the cable. | R9, D-014 | R, B |
| HW-SNS-004 | The position input shall take an A/B/Z encoder or three Hall signals, 5 V or open-collector. | R9 | R, B |
| HW-SNS-005 | The bus voltage shall reach COMP4 through a filter faster than 20 µs. A 54 V trip shall act before the TVS conducts. | REQ-PRO-003, D-009 | S0, B |
| HW-SNS-006 | A temperature sensor shall sit next to leg A. | guide §7.3, D-064 | R, B |

## Interfaces, storage, clock

| ID | Requirement | Source | Verify |
|---|---|---|---|
| HW-IF-001 | CAN at up to 1 Mbps, with GND in the connector and ESD protection. The bus pins shall survive 24 V. The split termination shall be switchable, both halves together. | R7, D-013, D-042 | R, B |
| HW-IF-002 | Three switches shall set the CAN node ID offset, read as in the firmware. | `PlatformFactoryImpl.cpp` `ReadBoardIdPins` | R, B |
| HW-IF-003 | The UART shall leave through the ST-LINK connector, with ESD protection and series resistors. | guide §7.4, D-014, D-056 | R, B |
| HW-IF-004 | An STDC14 connector shall allow programming and debugging with an ST-LINK V3, with reset and SWO, and with ESD protection. | D-002, D-043, D-056 | R, B |
| HW-IF-005 | An EEPROM of at least 512 bytes on I2C3 shall hold parameters, calibration and faults. | R5, REQ-CMS-004, REQ-PRO-006 | R, B |
| HW-IF-006 | A serial NOR flash of at least 328 KB shall hold the staged firmware pack and its journal. | R6, REQ-FWU-002, `bootloader.md` Part A | R, S0, B |
| HW-IF-007 | A 24 MHz crystal shall clock the MCU, within the CAN bit-timing tolerance. | `PinsAndPeripherals.cpp` (`hse_value`), R7 | R, B |
| HW-IF-008 | Two digital inputs and two digital inputs/outputs shall read high from 2.4 V and low up to 0.8 V, and take 36 V. An open input shall read low. | D-049 | R, S0, B |
| HW-IF-009 | The two outputs shall be open drain, for 36 V and 0.5 A. A shorted load shall not damage them. They shall be off in reset. | D-049 | R, B |
| HW-IF-010 | The digital terminal shall give 5 V (4.3 V at the least) at up to 50 mA and survive a short in the cable. | D-049 | R, B |
| HW-IF-011 | Two differential analog inputs shall take −10 V to +10 V into the ADC, and survive 24 V. | D-049 | R, S0, B |

## Mechanics

| ID | Requirement | Source | Verify |
|---|---|---|---|
| HW-MEC-001 | The outline shall be 85 × 115 mm. Four M3 holes shall stand 5 mm from the edges, 75 × 105 mm apart. | D-050 | R |
| HW-MEC-002 | The supply, motor, encoder, digital I/O, analog I/O and CAN connectors shall stand on one 115 mm edge in this order, with their openings outwards and level with the edge. The LEDs and the node ID switch shall stand on the next edge. | D-046, D-048, D-050, D-056 | R |

## Indicators

| ID | Requirement | Source | Verify |
|---|---|---|---|
| HW-UI-001 | A green LED shall show operation and a red LED failure. | D-044 | R, B |

## Environment

| ID | Requirement | Source | Verify |
|---|---|---|---|
| HW-ENV-001 | 0 °C to 40 °C ambient in operation, indoors, non-condensing, no forced air. Every part is rated for at least −20 °C to 70 °C. | D-019 | R, T |

## Manufacturing

| ID | Requirement | Source | Verify |
|---|---|---|---|
| HW-MFG-001 | Two copper layers, 1.6 mm, 1 oz, made and assembled at JLCPCB. IPC Class 2. The assembler fits parts on the top side only. | R8, D-019 | R |
| HW-MFG-002 | Resistors and capacitors shall be 0603, except where voltage, capacitance or power needs a larger part. | owner's request, D-019 | R |
| HW-MFG-003 | Every supply, ground, reset, debug and protection signal shall have a test point. | kit's `hardware-project` skill | R |
| HW-MFG-004 | The connectors, the node ID switch and every through-hole part shall be hand-soldered, after assembly. The heatsink is fitted last. | D-045, D-059, D-067 | R |
