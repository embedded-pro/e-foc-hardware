## S1: power entry

| case | input A | A in each P-FET | I²t A²s | bus max V | V_GS max V |
|---|---|---|---|---|---|
| hot plug, 50 mΩ, 0.5 µH | 429 | 215 | 3.48 | 50.0 | 11.9 |
| hot plug, 50 mΩ, 2.0 µH | 309 | 154 | 3.38 | 60.5 | 11.9 |
| hot plug, 100 mΩ, 0.5 µH | 307 | 153 | 2.13 | 50.0 | 11.9 |
| hot plug, 100 mΩ, 2.0 µH | 242 | 121 | 2.13 | 51.9 | 11.9 |
| hot plug, 250 mΩ, 0.5 µH | 163 | 81 | 0.99 | 50.0 | 11.9 |
| hot plug, 250 mΩ, 2.0 µH | 145 | 72 | 0.99 | 50.0 | 11.9 |
| hot plug, 500 mΩ, 0.5 µH | 90 | 45 | 0.53 | 50.0 | 11.9 |
| hot plug, 500 mΩ, 2.0 µH | 85 | 43 | 0.53 | 50.0 | 11.9 |
| hot plug, 1000 mΩ, 0.5 µH | 47 | 24 | 0.27 | 49.9 | 11.9 |
| hot plug, 1000 mΩ, 2.0 µH | 46 | 23 | 0.27 | 49.9 | 11.9 |
| −50 V on a bus at 0 V, 0.3 µH | 3 | 1 | 0.00 | 0.0 | 1.9 |
| −50 V on a bus at 0 V, 1.0 µH | 1 | 1 | 0.00 | 0.0 | 1.8 |
| −50 V on a bus at 2 V, 0.3 µH | 33 | 17 | 0.00 | 2.5 | 2.8 |
| −50 V on a bus at 2 V, 1.0 µH | 17 | 8 | 0.00 | 2.3 | 2.4 |
| −50 V on a bus at 5 V, 0.3 µH | 99 | 50 | 0.01 | 6.9 | 5.4 |
| −50 V on a bus at 5 V, 1.0 µH | 68 | 34 | 0.00 | 5.0 | 5.3 |
| −50 V on a bus at 13.3 V, 0.3 µH | 181 | 91 | 0.03 | 14.3 | 12.0 |
| −50 V on a bus at 13.3 V, 1.0 µH | 131 | 65 | 0.03 | 13.3 | 11.9 |
| the same at 13.3 V without Q103, 0.3 µH | 380 | 190 | 32.95 | 13.3 | 12.1 |
| the same at 13.3 V without Q103, 1.0 µH | 353 | 176 | 35.30 | 13.3 | 12.0 |
| input shorted at 50 V, 0.3 µH | 169 | 84 | 1.26 | 51.6 | 12.0 |
| input shorted at 50 V, 1.0 µH | 170 | 85 | 1.30 | 50.0 | 11.9 |
| surge, 32 A 10/1000 µs | 0 | 0 | 0.00 | 76.0 | 11.9 |
| 6.6 A of braking, hot | 7 | 3 | 0.85 | 51.0 | 11.9 |

| Check | Result | |
|---|---|---|
| Hot plug through 0.25 Ω or more: each P-FET within its 100 A pulse rating (HW-PWR-009) | 81 A; 215 A through 50 mΩ | PASS |
| Reversed supply on a bus of 0 V to 13.3 V: each P-FET within 100 A (HW-PWR-002) | 91 A; 190 A without Q103 | PASS |
| Reversed supply, the first 2 ms: the bus does not go below −0.3 V | -0.03 V; -5.2 V without Q103 | PASS |
| Reversed supply that stays on: the bus settles above −0.7 V, at less than 1 mA (D-069) | -0.42 V and 0.49 mA after 1.5 s; U201 allows −0.3 V (SNVSC73B 7.1) | PASS |
| Input shorted at 50 V: each P-FET within 100 A | 85 A | PASS |
| Fuse whole in every case: I²t below 15 A²s | 3.5 A²s; 35 A²s without Q103 | PASS |
| Bus below 80 V (HW-PWR-003) | 76.0 V | PASS |
| P-FET gate within ±20 V | 12.0 V | PASS |
| Avalanche energy when the blocker opens below a tenth of the 345 mJ rating | 14.5 mJ | PASS |
| Braking at the 6.6 A trip leaves the P-FETs on | V_GS 11.8 V at the end | PASS |
| The surge and braking cases start with the P-FETs on | V_GS above 10 V at time zero | PASS |

- When the blocker opens, the leads' inductance puts the P-FETs in avalanche for under 1 µs, at more than the 28 A of the data sheet's avalanche test. The energy is small, but the current is outside what the maker tested.
- The P-FET and TVS models come from data sheet values. The P-FETs share the current evenly in the model.
