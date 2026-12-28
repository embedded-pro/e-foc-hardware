# Bring-up: e-foc-g474

This plan takes a new board from no power to full load. Do the steps in order. Do not start a step before the previous one passes.

**On a failure, stop.** Switch the supply off. Record the failure in `docs/changes.md` (create it) before you power the next board.
Take one board through stage 5 before you solder the hand-fitted parts of the others.

Each limit names its source: S0 to S7 are sections of `simulation/REPORT.md`. A limit without a source is marked **ASSUMPTION**.
Write the result as value, date and board number.

## Safety

- 50 V DC can hurt you, and C101 can weld a probe tip. Wear eye protection when you apply more than 24 V for the first time.
- Before you touch or solder the board: switch the supply off, then check that TP103 is below 5 V.
- **Never power a board without C101** (D-067). Check its "+" before each first power-up.
- **Never connect a live supply to J101.** Connect it, then switch it on (HW-PWR-009, D-033).
- Set the current limit named at the start of each stage. At each switch-on the supply may be in the limit for up to 1 s, while C101 charges. If it stays there longer, switch it off and find the cause.
- The board is not isolated. Put a USB isolator between the ST-LINK and the computer, and another one at the CAN adapter unless the adapter is isolated: J701 has the board's GND. Use a supply with a floating output.
- Clip the oscilloscope's ground to a GND test point only, never to PHA, PHB, PHC or SRC_x. For a voltage between two other points, use a differential probe.
- Do not run more than 1 A before the bar HS401 is on (D-059). At 5 A without it, S6 finds 196 °C.
- Fix the motor to the bench. Keep hands and cables away from the shaft.

## Equipment

| Item | Used for |
|---|---|
| Bench supply, 0 to 60 V, 5 A, adjustable current limit | every stage |
| A second supply, floating, 0 to 30 V, 2 A | stage 4 |
| Multimeter with diode test; ohmmeter | every stage |
| Oscilloscope, 100 MHz or more, 4 channels; one differential probe for 100 V | stages 2, 5, 6, 7 |
| ST-LINK V3 with the 14-pin cable, USB isolator | stage 3 and later |
| CAN adapter with its own 120 Ω, one that the CAN Commander supports | B12, every step with a motor, B36 |
| Diode, 100 V, 10 A or more, in the supply's plus lead | stages 7, 8 |
| Resistors: 47 Ω 2 W, 100 Ω 2 W, 1 kΩ, 10 kΩ. Power resistors: 10 Ω 50 W, 47 Ω 25 W, 100 Ω 50 W | loads |
| Motor for FOC with an encoder; current clamp for DC | stages 6, 7 |
| Three thin thermocouples, polyimide tape, a battery-powered thermometer; a thermal camera helps | stages 5, 6, 7 |

## Firmware

`e_foc.hardware_test.main` of the firmware, preset `NUCLEO-G474RE`, runs stage 3, stage 5 and B26. The FOC firmware, `e_foc.sync_foc_sensored.main`, runs the steps with a motor and B36. The hardware test's terminal is the ST-LINK's serial port, 921600 baud, 8N1. The FOC firmware has no terminal: command it with the CAN Commander (`tools/can_commander`) through the CAN adapter.

- The first `duty` after a reset, `adc` or `pwm` stops by itself and prints the phase currents. The next `duty` runs until `stop`.
- The software trips below an 18 V bus and above 6.6 A. Its over-voltage trip is at 57.3 V on this board, above D101's lowest breakdown (56.7 V): only B28's new trip protects a braking motor. `stop` clears a trip.
- `pwm` accepts 10 kHz to 20 kHz.

These steps need code that the firmware does not have yet (`docs/firmware-interface.md`). Do the other steps first, and leave their results open. **Exception: B28 must pass before a motor runs above 24 V.**

| Function | Steps |
|---|---|
| Flash driver on SPI1 | B13 |
| DIN1 to DIN4, DOUT3 and DOUT4 | B17, B18 in part |
| Hall sensors through GPIO interrupts | B14 in part |
| Break input for the 12 V fault, PB12 | B32 |
| COMP4 trip at 54 V | B28 |
| 40 kHz PWM | B30 |
| `ratedCurrentAmps` from 3.0 to 5.0 (`BoardCharacteristics.hpp`): the firmware refuses more than 3 A | B29, B30 |
| Current limit from TH561 | B31 |

## Where to measure

All test points (TPxxx) are on the bottom, with their names. GND: TP105, TP106 and TP207 are at the supplies, TP408 and TP409 at the bridge, TP508 at the amplifiers, TP607 at the MCU.

## Stage 1: no power

| # | Step | Closes | Instrument | Pass criterion | Result |
|---|---|---|---|---|---|
| B1 | Look at each part under magnification. Compare pin 1 and polarity with the board: every IC, D101, C222, the LEDs. Look for solder bridges at U601, U301 and the FETs | | microscope | every part as on the drawing, no bridge | |
| B2 | Solder C101, the terminals, J601 and SW901. Check C101's "+" against the board. Leave the bar off. Measure each rail to GND, red on the rail: TP103, TP201, TP202, TP203, TP204 | | ohmmeter | TP103 above 10 kΩ, the others above 100 Ω, once the capacitors are charged (**ASSUMPTION**) | |
| B3 | Diode test of the bridge. Red on GND, black on PHA, PHB, PHC. Then red on PHA, PHB, PHC, black on TP103. Then both the other way round | | multimeter, diode test | first two: 0.3 V to 0.8 V, the same on the three phases within 0.05 V. Other way round: the reading rises above 1 V within some seconds, while C101 charges, and stays there (**ASSUMPTION**) | |
| B4 | CAN termination: measure CANH to CANL at J701 with SW701 at each end | HW-IF-001 | ohmmeter | 120 Ω ± 5 % at one end, above 10 kΩ at the end marked TERM OFF. If they are swapped, record it: the label is wrong | |

## Stage 2: first power, no firmware

Supply limit 100 mA for B5 and B6, then 500 mA: the 12 V converter's start takes more than 200 mA for some milliseconds. Nothing else connected.

| # | Step | Closes | Instrument | Pass criterion | Result |
|---|---|---|---|---|---|
| B5 | Apply **12 V**. The converters do not start yet | | multimeter | supply current below 5 mA (**ASSUMPTION**); TP103 within 0.1 V of the input; TP201 below 1 V | |
| B6 | Switch off, and wait until TP103 is below 1 V. Swap the wires at J101. Apply −12 V, then in steps to −50 V, each for 5 s at most. Switch off, and swap the wires back | HW-PWR-002 | multimeter | supply current below 1 mA; TP103 between 0 V and −0.7 V; fuse whole. R102 pulls the bus down until D101 conducts, at about −0.4 V. S1 covers only the first 2 ms. The owner's decision on this is open: see `plan.md`. A reversal just after switch-off is not tested: S1 covers it | |
| B7 | Raise the supply slowly from 12 V to 20 V, then back to 11 V, and note where +12V starts and stops. Then set 18 V and measure each rail | HW-PWR-001, HW-PWR-005, HW-PWR-006 | multimeter | starts at 13.3 V to 17.0 V, stops at 11.5 V to 14.8 V (S0). At 18 V: TP201 11.6 V to 12.4 V, TP202 4.85 V to 5.29 V (S3), TP203 3.20 V to 3.40 V, TP204 3.26 V to 3.34 V (S0), TP209 as TP203 | |
| B8 | Set 24 V. Switch the supply on and record TP203 and TP204 on one screen, both against GND. Then record the ripple of TP201 and TP202 | | oscilloscope | while TP203 is below 1 V, TP204 is at most 0.3 V above it (D-066). Each rail rises without a dip. Ripple below 100 mV (**ASSUMPTION**) | |
| B9 | At 24 V with an empty MCU: measure each driver output to its return: TP307 to PHA, TP309 to PHB, TP311 to PHC; TP308, TP310, TP312 to GND. Then TP301 to TP306 to GND. Repeat with a wire from TP601 (NRST) to GND | HW-DRV-004 | multimeter | each below 0.3 V (**ASSUMPTION**), so all six FETs are off | |
| B10 | Load steps: connect 47 Ω from J801 pin 4 (5V) to pin 5 (GND), and separately 100 Ω from TP201 to GND. Measure at TP202 and at TP201, not at J801 | | oscilloscope | the rail dips less than 5 % and rings for less than three cycles (**ASSUMPTION**: the converters' loops are not simulated) | |

## Stage 3: MCU, at 24 V, limit 500 mA, PWM off

| # | Step | Closes | Instrument | Pass criterion | Result |
|---|---|---|---|---|---|
| B11 | Connect the ST-LINK to J601, through the isolator. Read the device ID, program the hardware test, press reset in the tool, open the terminal | HW-IF-003, HW-IF-004, HW-UI-001 | ST-LINK | device ID 0x469 (RM0440, DBGMCU_IDCODE). The green LED D921 flashes every 2 s. `reset_cause` answers. The red LED D923: see B33 | |
| B12 | CAN: `can_start 1000000 test`, then `can_send 256 1 2 3`. Then connect the CAN adapter to J701, switch the termination on, `can_start 1000000`, `can_listen`, and send both ways for 1 min | HW-IF-001 | CAN adapter | no error at 1 Mbps. 24 V on the bus pins is not tested: the data sheets of U701 and D701 cover it | |
| B13 | EEPROM: `eeprom_write 0 255 170`, switch the power off and on, `eeprom_read 0 2`. Flash: read the JEDEC ID, write and read back 4 KB | HW-IF-005, HW-IF-006 | terminal | the same bytes. The flash part waits for firmware | |
| B14 | Encoder: connect it to J801. Use `enc` at the start and after each quarter turn, one turn each way. Watch TP804 for the index. Then without the encoder, connect Z, B and A to GND one after another | HW-SNS-004 | terminal, oscilloscope | each quarter turn changes the position by 1.57 rad, with the sign of the direction, and it jumps by 6.28 rad once a turn. This is for 1000 lines, 4000 counts: for another encoder multiply by its counts / 4000. TP802, TP803 and TP804 are 3.3 V with the pin open and 0 V with it at GND. Hall sensors wait for firmware | |

## Stage 4: sensing and terminals, at 24 V, limit 500 mA, PWM off

| # | Step | Closes | Instrument | Pass criterion | Result |
|---|---|---|---|---|---|
| B15 | Current sensing. First without current: TP501 to TP504 and TP505. Then the second supply: **plus to GND (J101), minus to PHA (J401)**, set to 3 V and a limit of 1.00 A. Repeat with PHB and PHC. The current flows as it does towards a motor | HW-SNS-001 | second supply, multimeter | without current: each 1.65 V ± 0.03 V, and within 6 mV of TP505 (S0). With 1.00 A: only that phase's test point rises, by 0.200 V ± 0.005 V (S0). TP504 falls by the same amount, because the current returns through R407 | |
| B16 | Bus voltage and temperature: TP506 and TP507 to GND. Then warm TH561 with a hair dryer | HW-SNS-006 | multimeter | TP506 is TP103 divided by 21.0, ± 0.5 %. TP507 is about 1.65 V at 25 °C and falls when TH561 gets warm | |
| B17 | Digital inputs: with firmware, apply 0.8 V, 2.4 V and 24 V to IO1 to IO4, and leave them open. Then switch the board off and apply 24 V to all four: measure TP203 | HW-IF-008 | second supply, limit 50 mA | reads low at 0.8 V and open, high at 2.4 V and 24 V. With the board off, TP203 stays below 3.6 V (D-049; DS12288, highest VDD) | |
| B18 | Digital outputs, second supply minus to J1001 GND: 10 kΩ from IO3 to 24 V, NRST at GND, then the same with IO4. With firmware: 47 Ω 25 W (0.5 A) from IO3 to 24 V for 2 s at most, output on; then a wire in place of the resistor for 1 s, supply limit 2 A | HW-IF-009 | second supply | in reset the pin is at 15 V to 17 V, because the input loads the 10 kΩ. Near 0 V means that the output is on. On with 0.5 A: below 0.5 V (**ASSUMPTION**). After the short the output still works | |
| B19 | Analog inputs, no firmware needed: connect 1− and 2− to GND. Apply 0 V, +10 V and −10 V to 1+, then to 2+. Measure TP1002 and TP1003. Then apply 24 V | HW-IF-011 | second supply, multimeter | 1.65 V, 2.65 V and 0.65 V, each ± 0.05 V (S0 and the reference). After 24 V, the same readings again | |
| B20 | Supplies at the terminals: 47 Ω from J801 5V to GND, and 100 Ω from J1001 5V to GND. Then short each to GND for 2 s | HW-SNS-003, HW-IF-010 | multimeter | J801 at least 4.5 V, J1001 at least 4.3 V (S0). With a short the MCU may reset (D-030), and the FETs stay off. After it, both supplies come back within a minute | |

## Stage 5: PWM without a motor

The supply limit is 300 mA. Nothing is connected to J401. Start at 24 V.

| # | Step | Closes | Instrument | Pass criterion | Result |
|---|---|---|---|---|---|
| B21 | `pwm 500 10000`, then `duty 20 40 60` twice. Measure PHA, PHB and PHC with the multimeter in DC volts, then with the oscilloscope. `stop` | | multimeter, oscilloscope | about 20 %, 40 % and 60 % of the bus, in that order on PHA, PHB, PHC. A different order means swapped phases. The supply current rises by less than 50 mA (**ASSUMPTION**) | |
| B22 | Clock: `duty 50 50 50`, and measure the frequency at TP301. `stop` | HW-IF-007 | frequency counter or oscilloscope | 10 kHz ± 0.1 % (**ASSUMPTION**, inside the CAN bit-timing tolerance) | |
| B23 | Dead time: `duty 50 50 50`. Measure TP308 to GND, and TP307 to PHA with the differential probe, on one screen. Repeat for B and C | | oscilloscope, differential probe | both driver outputs are below 1 V together for at least 300 ns at each edge (**ASSUMPTION**). The FETs' gates follow about 0.1 µs later. Write the value into `docs/firmware-interface.md` | |
| B24 | Reset while the PWM runs (`duty 50 50 50`): connect TP601 to GND | HW-DRV-004 | oscilloscope | all gates go low and stay low | |
| B25 | Raise the supply to 36 V, then 50 V. At each, repeat B7's rail readings and B21. Then `pwm 500 20000`, `duty 50 50 50` twice, and `stop` after 5 min | HW-PWR-001 | multimeter, thermal camera | the rails as in B7. No part above 60 °C (**ASSUMPTION**) | |

## Stage 6: first current, 24 V, limit 1.5 A

Switch off, and check that TP103 is below 5 V. Fix a thin thermocouple to the drain copper of Q411, Q421 and Q431. **This copper is at the bus voltage, and the bar is on GND:** insulate each junction and its wire with polyimide tape, and keep them clear of the bar. Measure each thermocouple to TP103 and to GND: open.

Then fit the bar HS401 (`heatsink-bar.svg`). Measure the bar to GND: below 1 Ω. Measure it to PHA, PHB, PHC and TP103: no short.

| # | Step | Closes | Instrument | Pass criterion | Result |
|---|---|---|---|---|---|
| B26 | Over-current trip. Build the hardware test with `overcurrentThresholdAmps` at 1.0, `ratedCurrentAmps` at 0.9, and 2295 in place of 3685 in the over-current `static_assert`. Connect 10 Ω 50 W from +VM to PHA, and run `duty 50 50 50`. Then put the three values back, build and program again | HW-SNS-002 | oscilloscope on TP308 and TP504 | the gates go off within 10 µs after TP504 passes 1.85 V (S3: 5 µs for the signal; **ASSUMPTION** for the rest) | |
| B27 | Connect the motor, the encoder and the CAN adapter. Set the encoder's resolution, then run the calibration: the shaft turns, and the current can pass 3 A for a short time. Then run at 0.5 A, then 1 A, both directions | HW-DRV-001 | current clamp, oscilloscope | the phase currents are sine waves of equal size, and the firmware's value agrees with the clamp within 5 % (**ASSUMPTION**). No trip | |

## Stage 7: full load

Supply limit 300 mA for B28, 1.5 A up to 1 A of motor current, then 5 A (S0: 4.33 A at full load).

**Do not run a motor above 24 V before B28 passes.** For each step with a motor above 24 V, put the diode in the supply's plus lead, cathode to the board, and 100 Ω 50 W across J101 on the board's side of it. Then the braking energy goes into the resistor, and the supply never sees more than its own voltage. Stop the motor with a slow ramp.

Raise one thing at a time: first voltage, then current, then frequency. Stop if the FET copper passes 110 °C, or another part 100 °C.

| # | Step | Closes | Instrument | Pass criterion | Result |
|---|---|---|---|---|---|
| B28 | Over-voltage: no motor, PWM at 50 %, limit 300 mA. Raise the supply slowly from 50 V. **Do not pass 55.5 V** | HW-SNS-005 | multimeter, oscilloscope | the PWM stops between 53.1 V and 54.9 V (S0). The filter's 9.5 µs is a calculation | |
| B29 | Switching edges at 50 V and 1 A, 3 A, 5 A: PHA to TP409 with a short ground spring. Repeat for B and C | HW-DRV-005 | oscilloscope | peak below 64 V, and edges at or below 2 V/ns (HW-DRV-005, D-031) | |
| B30 | 5 A at 50 V: 20 kHz for 30 min, then 40 kHz with firmware for it. Hold 5 A at standstill in each phase, then turn the motor. Measure the bar, the copper at each high-side FET (the thermocouples of stage 6), C101 and TH561. Add 40 °C minus the room's temperature to each | HW-DRV-001, HW-DRV-003, HW-DRV-006, HW-PWR-007 | thermocouple | bar at most 80 °C and TP507 as S6 for TH561, ± 5 K. FET copper at most 120 °C: the junction is about 3 K hotter (S6: 2 K/W), so it stays below 125 °C. S6 expects about 112 °C. C101 at most 85 °C (**ASSUMPTION**: its data sheet gives 2000 h at 105 °C) | |
| B31 | Set the firmware's temperature limit from B30's readings, then cover the bar to make it trip | HW-SNS-006 | terminal | the current falls before the FET copper passes 120 °C | |

## Stage 8: protection

Supply limit 300 mA for B32, 1.5 A for B33, 5 A for B34 and B35, 500 mA for B36. Keep the diode and the resistor of stage 7 for each step with a motor.

| # | Step | Closes | Instrument | Pass criterion | Result |
|---|---|---|---|---|---|
| B32 | 12 V fault: PWM on at 24 V, connect TP209 to GND through 1 kΩ | | oscilloscope | the PWM stops and stays off (D-029) | |
| B33 | Brown-out, with the FOC firmware: motor at a low speed without load, lower the supply slowly from 24 V to 0 V | HW-UI-001 | oscilloscope on TP307 to TP312 | the firmware trips at about 18 V and the red LED D923 comes on. No FET turns on again on the way down | |
| B34 | Braking: motor at speed, 24 V first and then 50 V, with the diode and the 100 Ω of stage 7. Command a hard stop. Repeat without the resistor, the diode still fitted | HW-PWR-002 | oscilloscope on TP103, current clamp | the bus stays below 66 V (S4). Without the resistor the trip acts. With the resistor, the current in the board's lead at J101 changes direction | |
| B35 | Switch-on at 50 V, ten times, with the supply already connected and a limit of 5 A | HW-PWR-009 | oscilloscope on TP103 | the bus stays below 60 V, and the fuse is whole (S1) | |
| B36 | Node ID: set SW901 to each of its eight positions and reset. Read the ID on the CAN bus | HW-IF-002 | CAN adapter | the ID moves by 0 to 7 | |

## After the last step

- Put the measured dead time, sense gain and temperature limit into the firmware and `docs/firmware-interface.md`.
- Replace the assumptions in `simulation/` with the measured values, and run S2 and S6 again.
- Close the gate of Phase 4 in `docs/plan.md`. Then the release can lose its `-rc`.

Not in this plan: ESD, surge and radiated emissions. They need a test laboratory.
