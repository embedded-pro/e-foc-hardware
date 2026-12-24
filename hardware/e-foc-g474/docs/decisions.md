# Design decisions: e-foc-g474

Each row: the decision, the alternatives rejected, and why, in 80 words or fewer. A changed decision gets a new row;
the old row stays, marked **Superseded by D-xxx (date)**. Prices are JLCPCB's for one unit, 2026-12-24.

| ID | Decision | Rejected | Rationale |
|---|---|---|---|
| D-001 | **New board in `hardware/e-foc-g474/`.** The v1 board stays as it is. | Changing v1 in place | v1 still works with plug-in controllers. Owner's choice (2026-12-24). |
| D-002 | **MCU: STM32G474RET6** (512 KB, LQFP64) on the NUCLEO-G474RE's pins. | G474RBT6 (128 KB, $6.56 less); 48-pin packages | The G474 motor image is 326,016 bytes and its slot is 320 KB, so 128 KB cannot hold it. The 48-pin parts lack pins the firmware uses (PC0, PC1, PC8, PC9, PC12, PD2). Keeping the pins lets today's firmware run. |
| D-003 | **Gate driver: DRV8300D** (TSSOP-20). | FAN7888 (v1) | $0.62 against $1.89 plus three bootstrap diodes, which it has inside. JLCPCB has 11 FAN7888 left. The driver adds a fixed 200 ns dead time, so the firmware's dead-time figures must be measured again. |
| D-004 | **FETs: six BSZ084N08NS5** (80 V, 8.4 mΩ, 3.3 × 3.3 mm). | CSD88537ND (v1: 60 V, 15 mΩ, dual SO-8); 100 V parts | $2.94 a board against $3.42. The bus is 62 % of the rating, not 83 % (the guide's limit is 80 %), and the TVS can now protect the FETs. Calculated junction at 50 V, 5 A, 50 kHz: 103 °C against 145 °C. |
| D-005 | **50 V to 12 V buck: LMR38010.** The gate-drive rail goes from 15 V to 12 V. | LM5164 ($5.96); LM5017 ($1.73) | $0.82. Its 85 V absolute maximum is above the TVS's 82.4 V clamp. 12 V is in the datasheet's component table, cuts gate loss, and stays in regulation at a lower bus voltage than 15 V. |
| D-006 | **12 V to 5 V buck: TPS54202; 5 V to 3V3: AMS1117-3.3.** | LM317 (v1); TPS62933F; a second buck for 3V3 | Replaces the LM317, as the owner asked. $0.17, 28 V, 2 A. The LDO drops 0.3 W, gives the ADC a quiet supply, and is a basic part. |
| D-007 | **Bus TVS: SMDJ51A** (3 kW), after the reverse-polarity FETs. No Zener, no varistor. | SMCJ51A (1.5 kW) plus Zener and varistor (v1) | Same footprint, twice the power. With 80 V FETs it clamps in time up to a 32 A surge. The Zener and varistor add nothing below that. |
| D-008 | **Reverse polarity: two KIA35P10AD P-FETs in parallel** (100 V) in the positive line. | One P-FET; an N-FET in the ground line; an ideal-diode controller; a series diode | One P-FET alone would reach 142 °C. A ground-side FET is bypassed through the CAN connector's ground. A diode or ideal-diode controller blocks braking current. |
| D-009 | **Bus sensing: 200 kΩ / 10 kΩ (0.5 %) and 1 nF, unbuffered, on PB0. 54 V trip through COMP4.** | v1's 2 MΩ / 100 kΩ with 100 nF; a 58 V trip | v1's filter lags 9.5 ms while 5 A of braking current adds 25 V per ms. The new one lags 9.5 µs. 54 V keeps the trip below the TVS's lowest breakdown (56.7 V). Needs a firmware change. |
| D-010 | **Fuse: 10 A, 63 V, fast, 1206 (Littelfuse 0458010).** | v1's unspecified 1812 | 7.5 A after derating, against a 4.3 A bus current. It breaks 50 A at 63 V DC. |
| D-011 | **Flash: ZD25WQ80C (1 MB) on SPI1, PA4 to PA7. EEPROM: BL24C04F (512 bytes).** | W25Q32; 24LC04; QUADSPI | $0.26 against $1.77 for the pair. 1 MB holds the 320 KB staging slot and its journal. QUADSPI needs pins used for the UART, current and bus sensing. |
| D-012 | **Current sensing keeps v1's circuit:** 20 mΩ shunts, gain 10, TLV9064 and TLV9062, in smaller packages. | Cheaper 1 MHz op-amps; inline or high-side sensing | The firmware's scaling and over-current trip rest on it. A slower op-amp would not settle in the sampling window. High-side sensing would also see a phase shorted to ground, at a cost not judged worth it. |
| D-013 | **CAN: SN65HVD230 and NUP2105L, as in v1.** Termination becomes switchable. | TJA1051T/3 | The other parts save nothing. v1's fixed termination is wrong for a node in the middle of a bus. |
| D-014 | **Connector protection:** SRV05-4 arrays on encoder and UART, a 200 mA resettable fuse on the encoder's 5 V. | None (v1) | $0.52 in total. A shorted encoder cable no longer takes 5 V down with it. |
| D-015 | **A 10 kΩ NTC between the half-bridges, on PC4.** | None (v1) | $0.02. Two layers leave little thermal margin. The firmware has to read it. |
| D-016 | **Same outline and mounting holes as v1.** The owner places the main parts and routes the critical nets. | A smaller board; full automatic layout | Owner's choice (2026-12-24). |
| D-017 | **JLCPCB, two layers, KiCad 10, hardware-agent-kit 0.4.0.** 0603 passives by default. | Four layers | R8 and owner's choice (2026-12-24). |
| D-018 | **No brake chopper.** | A switched brake resistor | The bus capacitors take only 42 mJ between 50 V and the trip, so the supply must absorb braking energy or the drive trips. Open for the owner: see `plan.md`. |
