## S2: half-bridge

| loop nH | driver | FET | I A | °C | fall V/ns | rise V/ns | V_DS peak V | held-off gate V | E_HS µJ | E_LS µJ |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | strong | low Vth | +5 | 25 | 1.57 | 1.27 | 54.8 | 1.48 | 14.5 | 5.7 |
| 4 | strong | low Vth | +5 | 100 | 1.57 | 1.51 | 54.6 | 1.32 | 14.1 | 4.9 |
| 4 | strong | low Vth | -5 | 25 | 1.43 | 1.54 | 54.9 | 1.44 | 5.8 | 14.1 |
| 4 | strong | low Vth | -5 | 100 | 1.60 | 1.54 | 54.7 | 1.33 | 5.1 | 13.8 |
| 4 | weak | high Vth, high C | +5 | 100 | 1.31 | 0.67 | 54.3 | 1.36 | 21.0 | 5.7 |
| 4 | weak | high Vth, high C | -5 | 100 | 0.76 | 1.31 | 54.3 | 1.30 | 5.9 | 20.1 |
| 8 | strong | low Vth | +5 | 25 | 1.54 | 1.27 | 55.8 | 1.50 | 14.3 | 5.7 |
| 8 | strong | low Vth | +5 | 100 | 1.51 | 1.51 | 55.7 | 1.34 | 13.9 | 4.9 |
| 8 | strong | low Vth | -5 | 25 | 1.40 | 1.57 | 56.4 | 1.49 | 5.9 | 13.9 |
| 8 | strong | low Vth | -5 | 100 | 1.60 | 1.54 | 56.1 | 1.38 | 5.1 | 13.6 |
| 8 | weak | high Vth, high C | +5 | 100 | 1.29 | 0.67 | 55.1 | 1.37 | 20.8 | 5.7 |
| 8 | weak | high Vth, high C | -5 | 100 | 0.77 | 1.31 | 55.5 | 1.31 | 5.9 | 20.0 |

| Check | Result | |
|---|---|---|
| PHx slew within the driver's 2 V/ns (D-031) | 1.60 V/ns at worst; with 47 Ω (D-027) 11.4 V/ns | PASS |
| Drain-source peak at 50 V, 5 A below 64 V (HW-DRV-005) | 56.4 V; with 47 Ω 76.2 V | PASS |
| The held-off FET stays below its lowest threshold | 0.56 V of margin at worst | PASS |
| Gate voltage on the die within ±20 V | -1.5 V to 12.1 V | PASS |
| High-side gate supply at 95 % duty above 6 V, where the FET's on-resistance is specified | 10.3 V at 20 kHz, 7.4 V at 50 kHz | PASS |
| FET T_J at 50 V, 5 A, 50 kHz, 40 °C at or below 125 °C (HW-DRV-003) | 122 °C; 84 °C at 20 kHz; 21 µJ a cycle in the worst FET | PASS |

- R_thJA is the data sheet's 60 K/W on 6 cm² of 70 µm copper. This board has 35 µm on two layers: bring-up decides.
- 5 A is held for the whole cycle: the standstill case. A turning motor spreads it over six FETs.
