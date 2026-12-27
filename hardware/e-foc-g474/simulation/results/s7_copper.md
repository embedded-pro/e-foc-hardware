## S7: voltage lost in the copper at full load

| path | net | A | mV | mΩ |
|---|---|---|---|---|
| supply terminal to F101 | VIN | 4.33 | 3.5 | 0.8 |
| F101 to the input FETs | VIN_F | 4.33 | 1.1 | 0.3 |
| input FETs to leg A | VBUS | 4.33 | 30.0 | 6.9 |
| C101 to leg A | VBUS | 4.33 | 37.7 | 8.7 |
| leg A's shunt to R407 | SHUNT_COM | 5.00 | 27.7 | 5.5 |
| leg A to the motor | PH_A | 5.00 | 11.8 | 2.4 |
| leg B to the motor | PH_B | 5.00 | 9.1 | 1.8 |
| leg C to the motor | PH_C | 5.00 | 6.6 | 1.3 |
| R407 to the supply terminal | GND | 4.33 | 4.1 | 1.0 |
| 5 V converter to F801 | +5V | 0.12 | 60.7 | 528.0 |
| F801 to the encoder terminal | ENC_5V | 0.12 | 10.6 | 92.5 |

| Check | Result | |
|---|---|---|
| The copper of the longest power path takes less than 1 W (limit: ASSUMPTION) | 0.42 W, every part of the path at its highest current | PASS |
| Motor current in the ground moves the current reading by at most 10 mA (limit: ASSUMPTION) | 0.30 mV between the amplifiers and the MCU's VSSA: 1.5 mA | PASS |
| +5V and ENC_5V lose at most the 80 mV that S0 uses | 71 mV | PASS |

- Copper at 85 °C, 35 µm. The solder joints, the terminals and the parts are not in it.
- Steady current only. Ground noise at the switching edges and radiated emissions are not simulated: bring-up measures them.
