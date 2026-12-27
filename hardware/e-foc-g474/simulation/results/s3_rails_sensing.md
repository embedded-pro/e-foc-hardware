## S3: rails and current sensing

| PWM | time to settle | error at the sample |
|---|---|---|
| 20 kHz, 70 % | 6.55 µs | 0.00 % |
| 40 kHz, 57 % | 4.42 µs | 0.01 % |
| 40 kHz, 70 % | 2.80 µs | 0.30 % |

| Check | Result | |
|---|---|---|
| Phase current settled to 0.5 % at the sample, 20 kHz and 70 % duty (D-028) | 0.00 % | PASS |
| The same at 40 kHz and 57 % duty | 0.01 % | PASS |
| Sensing slope 0.2 V/A within 1 % (HW-SNS-001) | 0.1999 V/A | PASS |
| Total-current signal reaches 90 % within 5 µs, for the COMP3 trip | 3.9 µs | PASS |
| Amplifiers' phase margin at least 45° | 106° on the phases, 67° on the total | PASS |
| 12 V rail within the driver's 5 V to 20 V, and above 11 V (HW-PWR-006) | 11.59 / 11.99 / 12.39 V | PASS |
| 5 V rail within 4.75 V to 5.5 V | 4.85 / 5.07 / 5.29 V | PASS |
| U201's output capacitance: 15 µF at 60 % loss, at most 220 µF (SNVSC73B 9.2.2.5) | 76 µF nominal, all parts on +12V | PASS |
| U201 charges +12V in its 4 ms soft start within its 1 A | 228 mA and 154 mA of load (S0) | PASS |
| U202's crossover below 40 kHz (SLVSD26A equation 14) | 18 kHz, 30 kHz with 40 % of the capacitance lost | PASS |
| +12V shorted: L201's peak within 1.5 times the highest limit | 2.25 A; limit 1.3 A to 1.9 A, L201 at 30 % of its value | PASS |
| +5V shorted: L202's peak within 1.5 times the highest limit | 4.20 A; limit 2.5 A to 3.9 A, L202 at 30 % of its value | PASS |
| VDDA rings no more than U204's own 1 µF test (SBVS032F) | damping 0.46 against 0.28; 0.08 without R222 | PASS |
| Power-up: VDDA at most 0.3 V above VDD while VDD is below 1 V (RM0440 6.1) | 0.22 V at the most, if U204 starts at 1.2 V (ASSUMPTION) | PASS |
| U202's ripple on VDDA below 1 LSB at 500 kHz | 3 µV from 3.7 mV; 1 LSB is 806 µV | PASS |
| The same when U202 skips pulses: 50 mV at 20 kHz (ASSUMPTION), below 2 LSB | 110 µV | PASS |

- At 40 kHz and 70 % duty the first phase needs two ADCs sampling in parallel, whatever the filter.
- A shorted encoder cable takes U202 into its current limit until F801 opens. The MCU resets and the FETs go off (D-030).
- The bucks' loops and U203's loop are not simulated: no usable models. Bring-up steps their loads.
