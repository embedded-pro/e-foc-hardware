# Simulation suite

| ID | Script | Method |
|---|---|---|
| S0 | `sizing.py` | Hand calculation; writes `REPORT.md` |
| S1 | `power_entry.py` | ngspice: hot plug, reversed supply, input short, surge |
| S2 | `bridge.py` | ngspice with Infineon's FET model: one switching cycle at the die, driver, loop and temperature corners |
| S3 | `sensing.py` | ngspice for the amplifiers; hand calculation for the rails |
| S4 | `braking.py` | ngspice: the 54 V trip and the motor's inductance |
| S5 | `loop.py` | Partial inductances of each half-bridge loop, from the pads on the board |
| S6 | `thermal.py` | Elmer FEM: heat flow in the board's own copper, with and without the heatsink; uses S2's losses |
| S7 | `copper_drop.py` | Resistor grid: steady voltage lost in the copper of the power paths, and the ground shift at the amplifiers |

```bash
sudo add-apt-repository -y ppa:elmer-csc-ubuntu/elmer-csc-ppa
sudo apt-get install -y ngspice elmerfem-csc paraview && pip install numpy scipy matplotlib pillow shapely
python3 simulation/fetch_models.py      # once per clone: Infineon's model is not in git
python3 simulation/run_all.py
```

- R and C values come from the schematic. `scripts/check.sh` fails when a value used in a result changes: run `run_all.py`.
- Values that the schematic does not hold are in `ASSUMPTIONS` in `common.py` and in `models/devices.lib`, with their source.
- `results/` is generated. `work/` holds the netlists and `plots/` the waveforms: both stay out of git.
- S6 is not in `scripts/check.sh`. Run `thermal.py` and `sizing.py --write` after a change of the bridge's copper.
- S6 leaves a 3D temperature field for each case. Open `work/thermal/held_1_heatsink/mesh/case*.vtu` in ParaView.
