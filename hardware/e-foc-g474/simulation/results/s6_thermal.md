## S6: FET temperature on this board, 50 V, 40 kHz, 40 °C

| load | cooling | hottest FET | TH561 | MCU | heatsink |
|---|---|---|---|---|---|
| 5 A held in phase A, 95 % duty | no heatsink | Q411, 196 °C | 79 °C | 61 °C | — |
| 5 A held in phase A, 95 % duty | HS401 | Q411, 114 °C | 66 °C | 58 °C | 70 °C |
| 5 A held in phase B, 95 % duty | no heatsink | Q421, 194 °C | 78 °C | 61 °C | — |
| 5 A held in phase B, 95 % duty | HS401 | Q421, 115 °C | 67 °C | 58 °C | 70 °C |
| 5 A held in phase C, 95 % duty | no heatsink | Q431, 188 °C | 77 °C | 61 °C | — |
| 5 A held in phase C, 95 % duty | HS401 | Q431, 114 °C | 67 °C | 58 °C | 69 °C |
| 5 A amplitude, turning | no heatsink | Q421, 148 °C | 85 °C | 64 °C | — |
| 5 A amplitude, turning | HS401 | Q431, 98 °C | 71 °C | 60 °C | 75 °C |
| 5 A held in phase B, 95 % duty | HS401 at 33 K/W (the bar, not black) | Q421, 121 °C | 71 °C | 59 °C | 78 °C |
| 5 A held in phase B, 95 % duty | HS401 at 40 K/W | Q421, 124 °C | 73 °C | 59 °C | 81 °C |

| Check | Result | |
|---|---|---|
| The model gives the data sheet's R_thJA of 60 K/W on its board within 5 % | 59.4 K/W | PASS |
| FET T_J with HS401 at or below 125 °C (HW-DRV-003) | 115 °C; 196 °C without it: the board needs HS401 for 5 A at 40 kHz | PASS |
| The black bar of D-068 is at or below 20 K/W (HW-DRV-006) | 19.8 K/W by hand calculation, good to about 25 % | PASS |
| FET T_J at or below 125 °C with a sink twice as poor | 124 °C at 40 K/W; 121 °C with the same bar not black, 33 K/W | PASS |

- The hottest FET is up to 48 K above TH561, whichever leg is hot. With HS401, TH561 reads at most 71 °C at 40 °C ambient. The firmware reduces the current above that and below 77 °C (125 °C less the difference).
- Without HS401, TH561 reads only 10 K to 13 K more: it does not find a missing heatsink (D-064).
- Heatsink 20 K/W, pad 3 W/mK and 3 mm (HW-DRV-006). Maximum on-resistance and S2's slowest driver and FET.
- One loss coefficient for the whole board and the pad's contact are assumptions: bring-up measures T_J.
