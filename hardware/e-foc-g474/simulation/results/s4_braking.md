## S4: braking and the over-voltage trip

| motor, line to line | current | trip | FETs off at | bus max V |
|---|---|---|---|---|
| 0.2 mH | 5.0 A | 56.4 V | 233 µs | 58.2 |
| 0.2 mH | 6.6 A | 56.4 V | 178 µs | 59.3 |
| 1.0 mH | 5.0 A | 56.4 V | 233 µs | 62.9 |
| 1.0 mH | 6.6 A | 56.4 V | 178 µs | 64.1 |
| 5.0 mH | 5.0 A | 56.4 V | 233 µs | 64.9 |
| 5.0 mH | 6.6 A | 56.4 V | 178 µs | 65.8 |
| 10.0 mH | 5.0 A | 56.4 V | 233 µs | 65.2 |
| 10.0 mH | 6.6 A | 56.4 V | 178 µs | 66.1 |
| 1.0 mH | 5.0 A | 51.6 V | 64 µs | 60.8 |
| 1.0 mH | 5.0 A | 54.0 V | 148 µs | 61.7 |

| Check | Result | |
|---|---|---|
| The trip acts in every case | 50 V bus, supply takes nothing back | PASS |
| Bus below 80 V, the FETs' rating (HW-SNS-005) | 66.1 V at worst, 10 mH and 6.6 A or less | PASS |
| Bus below the driver's and buck's limits, 85 V | 66.1 V | PASS |

- C101 at 80 % of nominal, the TVS with the highest breakdown, back-EMF of 50 V line to line: motor at the top of its speed.
- A motor driven faster than that charges the bus through the body diodes with the FETs off. Only D101 then limits it, and not for long.
- These are the hardware's thresholds. The firmware still trips at 58 V in software (`docs/firmware-interface.md`).
