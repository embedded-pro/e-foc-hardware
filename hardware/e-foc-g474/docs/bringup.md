# Bring-up: e-foc-g474

Do the steps in order. Do not start a step before the previous one passes. Each step closes the requirements in *Closes*
(`docs/requirements.md`). Write the measured value, the date and the board's serial number in *Result*.

On a failure, stop. Record the failure in `docs/changes.md` (Errata) before the next board gets power.

S0 to S7 are the sections of `simulation/REPORT.md`. **ASSUMPTION** marks a limit without a source.

## Before you start

**Instruments:** bench supply 0 V to 60 V with a current limit, multimeter, 4-channel oscilloscope, two isolated
differential probes, current probe (10 A), ST-LINK V3 with an STDC14 cable, USB-CAN adapter, thermocouples with polyimide tape. For the motor steps
above 24 V: a diode (100 V, 10 A) and a resistor (100 Ω, 50 W).

**Safety rules**

- Never set the supply above 55.0 V. The bus TVS can conduct from 56.7 V (S0).
- Never power a board without C101 (D-067).
- Before you touch or solder the board, switch the supply off and check that VBUS (TP103) is below 5 V.
- The board is not isolated. Put a USB isolator at the ST-LINK, and one at the CAN adapter unless it is isolated.
- Connect the supply while it is off, then switch it on. Connect a live supply only through 0.25 Ω or more (D-033).
- Connect no motor before B25 passes. A blank MCU can run its ROM bootloader, which turns Q422 on (D-030).
- Never run 5 A without HS401 (D-068). The NTC does not find a missing or loose heatsink (D-064).
- Use a differential probe for each high-side gate and each phase. The ground clip of a normal probe shorts them.
- Above 24 V with a motor, keep braking energy out of the supply: the bus can reach 66 V (S4), more than a 60 V supply allows. Put
  the diode in the supply's plus lead, cathode to the board, and the resistor across J101 on the board's side. B42 says when not to.
- Lock or guard the rotor's coupling before each step with a motor.

**Firmware** (`embedded-pro/e-foc`, preset `E-FOC-G474`, RelWithDebInfo)

| Name here | Images | Use |
|---|---|---|
| Test image | `hardware_test` | B11 to B31. Terminal at 921,600 baud on J601. It replaces the bootloader. |
| Motor image | `bootloader` with the development keys injected, then `sync_foc_sensored` | From B32. CAN at 1 Mbps, no terminal commands. |

- **DI1 is the enable input.** Link J1001 pin 1 to pin 6 (+5 V). Without the link, both images cut the PWM.
- **The test image's first `duty` after a reset, `pwm` or `adc` runs for 100 samples only.** It then stops the PWM and
  prints the currents. Send `duty` again for a continuous output.
- After a trip, send `stop`, then `duty`. The test image does not print the reason of a trip.

## Part 1: no power

Test points are on the bottom.

| # | Step | Closes | Instrument | Pass criterion | Result (date, serial) |
|---|---|---|---|---|---|
| B1 | Inspect the board: orientation of C101, the TVS, the ICs and the diodes; no solder bridges. Measure VBUS (TP103), +12V (TP201), +5V (TP202), +3V3 (TP203) and VDDA (TP204) to GND. Diode test of the bridge: red on GND, black on each phase; then red on each phase, black on VBUS; then both the other way round | | microscope, multimeter | no short; compare the readings of all boards. Diode test: 0.3 V to 0.8 V, the same on the three phases; the other way round the reading rises above 1 V while C101 charges (ASSUMPTION) | |
| B2 | Fix a thin thermocouple to the drain copper of Q411, Q421 and Q431: the bar covers them later. **This copper is at the bus voltage and the bar is on GND:** insulate each junction and wire with polyimide tape. Then fit HS401 as `docs/heatsink-bar.svg` shows | HW-DRV-006 | ohmmeter | bar to GND below 1 Ω; no short from the bar to J401 pins 1 to 3 or to VBUS (drawing, step 5); each thermocouple open to VBUS and to GND | |
| B3 | Measure J701 CANH to CANL with SW701 at each end. The end marked TERM OFF must be off: if not, the label is wrong | | ohmmeter | on: 120 Ω ± 2 %; off: above 1 kΩ (ASSUMPTION) | |
| B4 | With no supply, put 24 V on J1001 pins 1 to 4 together, limit 20 mA. Measure +3V3 (TP203) | | supply, multimeter | +3V3 at most 3.6 V (MCU operating limit, DS12288; D-049) | |

## Part 2: supplies

No motor. The MCU stays blank.

| # | Step | Closes | Instrument | Pass criterion | Result (date, serial) |
|---|---|---|---|---|---|
| B5 | First power: 12 V, limit 100 mA. Then 24 V, limit 500 mA: the 12 V converter's start takes more than 200 mA for some milliseconds (S3) | | supply, multimeter | 12 V: input below 5 mA (ASSUMPTION), VBUS within 0.1 V of the input, +12V still off. 24 V, after the start: input at most 110 mA (S0: 2.6 W at full load); no part warm | |
| B6 | Each rail at 24 V | HW-PWR-005 | multimeter | +12V 11.59 V to 12.39 V; +5V 4.85 V to 5.29 V (S3); +3V3 3.20 V to 3.40 V (ASSUMPTION); VDDA 3.26 V to 3.34 V (S0: 1.1 %) | |
| B7 | Power-up: +3V3 (TP203) and VDDA (TP204) together, supply switched on, then raised slowly | | oscilloscope | VDDA at most 0.3 V above +3V3 while +3V3 is below 1 V (D-066) | |
| B8 | Raise the supply from 0 V to 18 V. Watch +12V (TP201) and PGOOD_12V (TP209) | HW-PWR-006 | supply, oscilloscope | +12V starts below 17.5 V; in B6's range at 18 V; PGOOD_12V goes high above about 11 V (D-029) | |
| B9 | Raise the supply from 18 V to 50 V in steps of 8 V. Measure each rail | HW-PWR-001 | multimeter | each rail as in B6; no part hot | |
| B10 | Reversed supply. Wait until VBUS is below 1 V. Connect −24 V, then −50 V, limit 100 mA, for 5 s at most each | HW-PWR-002 | supply, oscilloscope | VBUS (TP103) settles at about −0.4 V and not below −0.7 V, input below 1 mA (S1, D-069); after it, B5 and B6 pass again | |

## Part 3: MCU and peripherals

Supply 24 V, limit 500 mA, no motor.

| # | Step | Closes | Instrument | Pass criterion | Result (date, serial) |
|---|---|---|---|---|---|
| B11 | Connect the ST-LINK to J601. Hold NRST low. Measure each driver output: TP307, TP309, TP311 to its phase (TP401, TP402, TP403); TP308, TP310, TP312 to its source (TP404, TP405, TP406). Release NRST and measure TP310 again: the MCU is blank | HW-DRV-004 | multimeter | NRST low: each 0 V ± 0.1 V (ASSUMPTION). Blank MCU: record TP310, see D-030 | |
| B12 | Read the MCU's ID, then program the test image. Reset it from the debugger | HW-IF-004 | debug probe | the device ID is 0x469; the image verifies; the reset restarts it | |
| B13 | Read the banner at each reset | HW-IF-003 | terminal | product, 170 MHz clock, supply voltage within 2 % of the multimeter (ASSUMPTION) | |
| B14 | Green LED D921 with the test image | | eye | one short flash every 2 s | |
| B15 | Temperature input TEMP_FET (TP507), board at room temperature | HW-SNS-006 | multimeter, thermometer | 1.81 V at 20 °C, 1.65 V at 25 °C, 1.49 V at 30 °C; within 0.06 V, 2 K | |
| B16 | EEPROM: `eeprom_write 0 255 170`, reset, `eeprom_read 0 2`, then `eeprom_erase` | HW-IF-005 | terminal | the same bytes after the reset | |
| B17 | CAN: `can_start 1000000`, `can_listen`, `can_send 256 1 2 3`, with SW701 on at one end | | CAN adapter | frames pass in both directions; no error frame in 1 minute | |
| B18 | CAN fault: SW701 **off**. Put 24 V, limit 100 mA, on CANH, then on CANL, 10 s each. Then do B17 again. With SW701 on, this burns the termination | HW-IF-001 | supply, CAN adapter | B17 passes again | |
| B19 | Encoder: `enc` at the start and after each quarter turn by hand, one turn each way, with a 1000-line encoder. Load pin 4 of J801 with 100 mA | HW-SNS-003 | terminal, multimeter | each quarter turn changes the angle by 1.57 rad ± 0.1 rad (ASSUMPTION), sign as the direction. The angle jumps by 6.28 rad once a turn, so a full turn reads the same again; J801 pin 4 at least 4.5 V (S0) | |
| B20 | Short J801 pin 4 to GND for 5 s. Remove the short | | wire, oscilloscope | the MCU may reset; it restarts, and pin 4 returns to its B19 value in 1 minute (ASSUMPTION) | |
| B21 | Hall inputs: pull J801 pins 1 to 3 to GND one at a time, open collector, then drive each with 5 V. Measure TP804, TP803, TP802 | HW-SNS-004 | multimeter | below 0.8 V when low; above 2.4 V when open or at 5 V | |
| B22 | Digital inputs: 0.8 V, 2.4 V, 24 V, then open, on J1001 pins 1 to 4. Read PC6, PC7, PA15 and PB9 in the debugger. Set PA15 and PB9 as inputs there first | HW-IF-008 | supply, debug probe | low at 0.8 V and open; high at 2.4 V and 24 V | |
| B23 | Digital outputs: load J1001 pin 3, then 4, with 47 Ω, 15 W or more, to an external 24 V. Make PB1, then PC5, an output in the debugger and set it high. Then replace the load with a short for 5 s | HW-IF-009 | supply, oscilloscope | off while NRST is low; about 0.5 A when on; the output works again after the short | |
| B24 | I/O supply: load J1001 pin 6 with 50 mA, then short it for 5 s. Analog inputs: −10 V, 0 V and +10 V between the pins of each pair of J1002, then 24 V for 10 s, then again. Measure TP1002 and TP1003 | HW-IF-010, HW-IF-011 | multimeter, supply | pin 6 at least 4.3 V, and again after the short; 0.65 V, 1.65 V and 2.65 V within 30 mV (S0) | |

## Part 4: power stage, test image

Supply 24 V. Link DI1 to +5 V. Current limit 500 mA with no load.

| # | Step | Closes | Instrument | Pass criterion | Result (date, serial) |
|---|---|---|---|---|---|
| B25 | PWM with no motor: `pwm 500 10000`, then `duty 20 40 60` twice, and measure the DC voltage of PHA, PHB and PHC. Then `duty 50 50 50`. Measure the gap of each leg, both edges: first at the driver outputs (TP307 to TP312), then at the FETs' gate pins. The gate resistors stand between them | HW-IF-007 | oscilloscope, two differential probes | PHA, PHB, PHC at about 20 %, 40 % and 60 % of the bus, in this order; 10.000 kHz ± 0.01 % (ASSUMPTION, checks the crystal); the two gates of a leg are never on together; gap at least 500 ns. Record both: the driver adds 100 ns to 300 ns (D-036) | |
| B26 | **12 V trip.** With the PWM on, connect PGOOD_12V (TP209) to GND through 100 Ω. Remove it. Send `duty`, then `stop`, then `duty` | | oscilloscope | PWM off in 10 µs (ASSUMPTION); it stays off until `stop`, then starts | |
| B27 | **Over-voltage trip.** With the PWM on, raise the supply slowly. Stop at 55.0 V | HW-SNS-005 | supply, multimeter, oscilloscope | PWM off between 53.1 V and 54.9 V (S0); below 52.5 V it starts again after `stop` (ASSUMPTION) | |
| B28 | Under-voltage trip. With the PWM on, lower the supply slowly from 20 V | | supply, multimeter | PWM off between 17.6 V and 18.4 V (18 V ± 2 %, ASSUMPTION) | |
| B29 | Enable input: with the PWM on, open the DI1 link. Trigger on J1001 pin 1 and watch TP301 | | oscilloscope | PWM off in 1 ms (e-foc `drive-interlock-inputs.md`; about 0.2 ms calculated); `[ILK]` on the terminal; it stays off when the link is back, until `stop` | |
| B30 | Current sense, supply limit 2 A: 0.2 mH or more in series with 0.6 Ω to 1 Ω, from phase A to phase B, then B to C, then C to A. Read the zero at CUR_A, CUR_B, CUR_C (TP501 to TP503) and CUR_TOTAL (TP504). Then raise one duty in steps of 1 % from `duty 50 50 50`, up to 1 A, 3 A and 5 A | HW-SNS-001 | current probe, oscilloscope | zero 1.65 V within 10 mV (50 mA, S0); 0.2 V/A within 2 % on each phase, at the middle of the low-side pulse | |
| B31 | **Over-current trip.** The load of B30, `duty` up in steps of 1 %. Choose the resistance so that 6.6 A needs 15 % or more between the duties: shorter pulses do not reach the comparator (S3: 3.9 µs). Do not stay above 5 A for more than 5 s | HW-SNS-002 | current probe, oscilloscope | the peak of CUR_TOTAL (TP504) at the trip is 2.97 V ± 0.07 V: 6.6 A ± 5 % (ASSUMPTION); PWM off in 10 µs, inside the pulse. A trip in software comes at the middle of the period | |

## Part 5: motor image

Program the bootloader with its keys, then the motor image. Connect the motor and its encoder. Use CAN Commander from
the same e-foc commit: the CAN contract must match. Start at 24 V, limit 2 A. Raise the limit for the current of the step.

| # | Step | Closes | Instrument | Pass criterion | Result (date, serial) |
|---|---|---|---|---|---|
| B32 | Start with SW901 all open, then with each switch closed, one at a time. Reset after each change | HW-IF-002 | CAN Commander | node 1; then 2, 3 and 5: a closed switch adds 1, 2 or 4 | |
| B33 | Indications: no calibration; calibrating; ready; enabled. Red: with the fault of B35 | HW-UI-001 | eye | green double flash; fast blink; heartbeat; steady (e-foc `service-leds.md`) | |
| B34 | Calibrate. Then run in torque, speed and position mode at low current, both directions | | CAN Commander | the calibration passes; resistance and inductance within 20 % of the motor's data (ASSUMPTION); no fault in 10 minutes | |
| B35 | External fault input: set it to *used*, enable the motor, open DI2 (J1001 pin 2). Clear with DI2 open, then at +5 V | | CAN Commander | the motor coasts; red 9 flashes; the clear is refused while DI2 is open | |
| B36 | Enable input with the motor on at 1 A: open DI1, then link it again | | oscilloscope, CAN Commander | PWM off in 1 ms; no fault; the motor stays off until a new Enable command | |
| B37 | Temperature limits, room at 20 °C to 30 °C, torque mode with the rotor locked. Connect 2.4 kΩ from TEMP_FET (TP507) to GND, then 2.0 kΩ, then a short. Command 5 A for each | | CAN Commander, current probe | 2.4 kΩ (73 °C to 76 °C): the current stays at 5 A × (77 °C − T) / 6 K, T from TP507; 2.0 kΩ (79 °C to 81 °C) and the short: fault, red 4 flashes | |
| B38 | Firmware update over CAN, with a pack signed with the development keys. Interrupt the supply once during the download, then do it again | HW-IF-006 | CAN Commander | the old firmware starts after the interruption; the new version starts after the update | |
| B39 | The automatic hardware scenarios of e-foc: `@hil` with the test image, then `@hil_motor` with the motor image | | e-foc's bridge and runner | all pass | |

## Part 6: full load

Supply 50 V. HS401 fitted. Thermocouples on HS401, C101 and the high-side FETs (B2). Keep the diode and the resistor in place, except where a
step says otherwise.

| # | Step | Closes | Instrument | Pass criterion | Result (date, serial) |
|---|---|---|---|---|---|
| B40 | Switching at 50 V and 5 A: V_DS of each FET and the slew of each phase | HW-DRV-005 | oscilloscope, short ground spring or differential probe | peak below 64 V, expected 56 V; slew at most 2 V/ns (S2) | |
| B41 | 5 A for 30 minutes at 20 kHz: held in each leg in turn, then turning. Record T_FET, TP507 and HS401 | HW-DRV-001, HW-DRV-003, HW-PWR-007 | thermocouples, current probe | FET case plus the calculated junction rise at most 125 °C at 40 °C ambient; HS401 at most 75 °C; the FET at most 48 K above the NTC (S6); C101 within its ripple rating (S0) | |
| B42 | Braking. Stop the motor from its highest speed: first with a supply that takes current back and is rated for 70 V, without the diode and the resistor. Skip this part without such a supply. Then with the diode, but without the resistor | HW-PWR-002 | current probe, oscilloscope | first: the current returns to the supply, no trip; then: the over-voltage trip acts; VBUS at most 66 V (S4); red 3 flashes | |
| B43 | Live connection at 50 V through 0.25 Ω | HW-PWR-009 | current probe, oscilloscope | peak at most 163 A (S1); the fuse is whole; B6 passes again | |

## Limits of this bring-up

- **40 kHz is not tested.** The firmware runs the PWM at 20 kHz, and the test image ends at 20 kHz. HW-DRV-001,
  HW-DRV-003 and HW-PWR-007 also ask for 40 kHz: B41 closes them for 20 kHz only.
- **The Hall inputs, the digital outputs and the analog inputs have no firmware.** B21 to B24 test the circuit only.
- **HW-DRV-004 may fail on a blank MCU.** D-030 says that the ROM bootloader turns Q422 on. B11 measures it. Program each board
  before a motor is connected.
- The bucks' loops are not simulated (S3). Watch +12V and +5V for oscillation in B19, B25 and B41.

## Values the firmware needs

e-foc `BoardCharacteristics.hpp` for this board. Do not release this board's firmware before they are in.

| From | Value | Now |
|---|---|---|
| B25 and a sweep | Dead band, effective dead time and knee. Make the sweep as in e-foc `service-dead-time-compensation.md` Part C | 0: no compensation |
| B41 | Start and end of the temperature derating | 71 °C and 77 °C, from S6 |
| B30 | Gain of the current sense, if it is out of 2 % | 5 A/V |
