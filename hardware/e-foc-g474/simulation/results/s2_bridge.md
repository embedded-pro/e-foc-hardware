## S2: half-bridge

| loop nH | driver | FET | I A | °C | fall V/ns | rise V/ns | V_DS peak V | held-off gate V | E_HS µJ | E_LS µJ |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | strong | low Vth | +5 | 25 | 1.60 | 1.54 | 54.8 | 1.47 | 14.3 | 5.6 |
| 4 | strong | low Vth | +5 | 100 | 1.57 | 1.67 | 54.7 | 1.33 | 14.0 | 4.9 |
| 4 | strong | low Vth | -5 | 25 | 1.63 | 1.60 | 55.0 | 1.42 | 5.8 | 14.0 |
| 4 | strong | low Vth | -5 | 100 | 1.78 | 1.57 | 54.9 | 1.36 | 5.1 | 13.7 |
| 4 | weak | high Vth, high C | +5 | 100 | 1.33 | 0.68 | 54.3 | 1.36 | 21.0 | 5.7 |
| 4 | weak | high Vth, high C | -5 | 100 | 0.78 | 1.33 | 54.4 | 1.29 | 5.9 | 20.1 |
| 8 | strong | low Vth | +5 | 25 | 1.57 | 1.54 | 55.0 | 1.57 | 14.1 | 5.6 |
| 8 | strong | low Vth | +5 | 100 | 1.57 | 1.86 | 55.1 | 1.44 | 13.8 | 4.9 |
| 8 | strong | low Vth | -5 | 25 | 1.78 | 1.60 | 56.1 | 1.66 | 5.8 | 13.7 |
| 8 | strong | low Vth | -5 | 100 | 1.90 | 1.60 | 56.0 | 1.53 | 5.1 | 13.5 |
| 8 | weak | high Vth, high C | +5 | 100 | 1.33 | 0.68 | 55.0 | 1.36 | 20.8 | 5.7 |
| 8 | weak | high Vth, high C | -5 | 100 | 0.77 | 1.33 | 55.5 | 1.30 | 5.9 | 20.0 |

| Check | Result | |
|---|---|---|
| PHx slew within TI's 2 V/ns, the lower limit of the two drivers (D-031) | 1.90 V/ns at worst; with 47 Ω (D-027) 10.0 V/ns | PASS |
| Drain-source peak at 50 V, 5 A below 64 V (HW-DRV-005) | 56.1 V; with 47 Ω 79.2 V | PASS |
| The held-off FET stays below its lowest threshold | 0.41 V of margin at worst | PASS |
| Gate voltage on the die within ±20 V | -1.6 V to 12.1 V | PASS |
| High-side gate supply at 95 % duty above 6 V, where the FET's on-resistance is specified | 10.0 V at 20 kHz, 7.4 V at 50 kHz; without D311 to D313 at most 4.8 V and 0.0 V | PASS |
| FET T_J at 50 V, 5 A, 50 kHz, 40 °C at or below 125 °C (HW-DRV-003) | 122 °C; 84 °C at 20 kHz; 21 µJ a cycle in the worst FET | PASS |

- R_thJA is the data sheet's 60 K/W on 6 cm² of 70 µm copper. This board has 35 µm on two layers: bring-up decides.
- 5 A is held for the whole cycle: the standstill case. A turning motor spreads it over six FETs.
