## S2: half-bridge

| loop nH | driver | FET | I A | °C | fall V/ns | rise V/ns | V_DS peak V | held-off gate V | E_HS µJ | E_LS µJ |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | strong | low Vth | +5 | 25 | 1.54 | 1.31 | 54.8 | 1.48 | 14.3 | 5.6 |
| 4 | strong | low Vth | +5 | 100 | 1.54 | 1.54 | 54.6 | 1.33 | 13.9 | 4.9 |
| 4 | strong | low Vth | -5 | 25 | 1.48 | 1.54 | 54.9 | 1.45 | 5.8 | 13.9 |
| 4 | strong | low Vth | -5 | 100 | 1.67 | 1.54 | 54.7 | 1.34 | 5.1 | 13.6 |
| 4 | weak | high Vth, high C | +5 | 100 | 1.31 | 0.67 | 54.3 | 1.36 | 21.0 | 5.7 |
| 4 | weak | high Vth, high C | -5 | 100 | 0.76 | 1.31 | 54.3 | 1.30 | 5.9 | 20.1 |
| 8 | strong | low Vth | +5 | 25 | 1.54 | 1.31 | 55.8 | 1.51 | 14.1 | 5.7 |
| 8 | strong | low Vth | +5 | 100 | 1.54 | 1.57 | 55.7 | 1.35 | 13.8 | 4.9 |
| 8 | strong | low Vth | -5 | 25 | 1.45 | 1.57 | 56.3 | 1.50 | 5.8 | 13.7 |
| 8 | strong | low Vth | -5 | 100 | 1.63 | 1.57 | 56.1 | 1.39 | 5.1 | 13.4 |
| 8 | weak | high Vth, high C | +5 | 100 | 1.29 | 0.67 | 55.1 | 1.37 | 20.8 | 5.7 |
| 8 | weak | high Vth, high C | -5 | 100 | 0.77 | 1.31 | 55.5 | 1.31 | 5.9 | 20.0 |

| Check | Result | |
|---|---|---|
| PHx slew within TI's 2 V/ns, the lower limit of the two drivers (D-031) | 1.67 V/ns at worst; with 47 Ω (D-027) 11.4 V/ns | PASS |
| Drain-source peak at 50 V, 5 A below 64 V (HW-DRV-005) | 56.3 V; with 47 Ω 78.9 V | PASS |
| The held-off FET stays below its lowest threshold | 0.55 V of margin at worst | PASS |
| Gate voltage on the die within ±20 V | -1.5 V to 12.1 V | PASS |
| High-side gate supply at 95 % duty above 6 V, where the FET's on-resistance is specified | 10.0 V at 20 kHz, 7.4 V at 50 kHz; without D311 to D313 at most 4.8 V and 0.0 V | PASS |
| FET T_J at 50 V, 5 A, 50 kHz, 40 °C at or below 125 °C (HW-DRV-003) | 122 °C; 84 °C at 20 kHz; 21 µJ a cycle in the worst FET | PASS |

- R_thJA is the data sheet's 60 K/W on 6 cm² of 70 µm copper. This board has 35 µm on two layers: bring-up decides.
- 5 A is held for the whole cycle: the standstill case. A turning motor spreads it over six FETs.
