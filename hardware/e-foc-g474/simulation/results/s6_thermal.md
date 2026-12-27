## S6: FET temperature on this board, 50 V, 40 kHz, 40 °C

| load | cooling | hottest FET | TH561 | MCU | heatsink |
|---|---|---|---|---|---|
| 5 A held in one phase, 95 % duty | no heatsink | Q411, 196 °C | 79 °C | 61 °C | — |
| 5 A held in one phase, 95 % duty | HS401 | Q411, 114 °C | 66 °C | 58 °C | 70 °C |
| 5 A amplitude, turning | no heatsink | Q421, 148 °C | 85 °C | 64 °C | — |
| 5 A amplitude, turning | HS401 | Q431, 98 °C | 71 °C | 60 °C | 75 °C |

| Check | Result | |
|---|---|---|
| The model gives the data sheet's R_thJA of 60 K/W on its board within 5 % | 59.4 K/W | PASS |
| FET T_J with HS401 at or below 125 °C (HW-DRV-003) | 114 °C; 196 °C without it: the board needs HS401 for 5 A at 40 kHz | PASS |

- The hottest FET is up to 48 K above TH561: the firmware's limit must allow for it.
- Heatsink 20 K/W, pad 3 W/mK and 3 mm (HW-DRV-006). Maximum on-resistance and S2's slowest driver and FET.
- One loss coefficient for the whole board and the pad's contact are assumptions: bring-up measures T_J.
