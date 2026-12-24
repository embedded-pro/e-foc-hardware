# Simulation suite

| ID | Script | Method |
|---|---|---|
| S0 | `sizing.py` | Hand calculation; writes `REPORT.md` |
| S1 | `power_entry.py` | ngspice: hot plug, reversed supply, input short, surge |
| S2 | `bridge.py` | ngspice with Infineon's FET model: one switching cycle at the die, driver, loop and temperature corners |
| S3 | `sensing.py` | ngspice for the amplifiers; hand calculation for the rails |
| S4 | `braking.py` | ngspice: the 54 V trip and the motor's inductance |
| S5 | `loop.py` | Partial inductances of each half-bridge loop, from the pads on the board |

```bash
sudo apt-get install -y ngspice && pip install numpy matplotlib
python3 simulation/fetch_models.py      # once per clone: Infineon's model is not in git
python3 simulation/run_all.py
```

- R and C values come from the schematic. `scripts/check.sh` fails when a value used in a result changes: run `run_all.py`.
- Values that the schematic does not hold are in `ASSUMPTIONS` in `common.py` and in `models/devices.lib`, with their source.
- `results/` and `plots/` are generated. `work/` holds the netlists and is not in git.
