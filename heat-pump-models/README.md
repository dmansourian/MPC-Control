# Heat Pump Models

Two runnable steady-state thermodynamic examples in Python:

1. **Reversed Brayton heat pump**: constant-property ideal gas, compressor, hot exchanger, work-recovering expander and cold exchanger.
2. **Vapor-compression heat pump**: subcritical R134a cycle using CoolProp properties, compressor, condenser, isenthalpic valve and evaporator.

**Status:** educational cycle calculations. They are not manufacturer maps, calibrated CoBra models, dynamic simulators, or engineering designs.

![Sensitivity examples](examples/results/sensitivity.png)

## Installation and execution

Python 3.11 or 3.12 is recommended. From the project root:

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux instead:
# source .venv/bin/activate
python -m pip install -r requirements.txt
python -m heatpumps --config configs/default.xlsx --output outputs
python -m unittest discover -s tests -v
```

If activation is unavailable on Windows, invoke `.venv\Scripts\python.exe` directly. No CoolProp license server or REFPROP installation is needed for these examples.

## Excel workflow

Edit the blue cells in column C of [default.xlsx](configs/default.xlsx). Keep the section and parameter names unchanged. Enter numbers directly, save the file and rerun the command above. Close the output workbook before rerunning.

[Open the sample results](examples/results/states_and_results.xlsx). Each workbook contains the results, a copy of the inputs and software versions. These are snapshots calculated by Python. Changing a result sheet does not rerun the model.

## Sample cases

The Brayton case uses gas temperatures of 293.15 K at compressor inlet and 423.15 K at hot-exchanger outlet, pressure ratio 6, and mass flow 0.2 kg/s. Compression and expansion have specified isentropic efficiencies. Motor/generator efficiencies and auxiliary input are included in a separate electrical COP.

The vapor-compression case uses 5 C evaporation, 50 C condensation, 5 K superheat, 3 K subcooling, and 0.05 kg/s R134a. These are refrigerant-side temperatures, not outdoor and room temperatures. R134a is used as a familiar teaching fluid; this is not a refrigerant-selection recommendation.

**These cases have different temperature levels and capacities. Their COP values must not be used to rank the technologies for the same application.** A fair technology comparison would need matched source/sink streams, duties, exchanger approaches, pressure losses and auxiliaries.

## Outputs

- `states_and_results.xlsx`: state points, duties, powers and COPs.
- `summary.csv`: principal results and first-law residuals.
- `brayton_sweep.csv`: pressure-ratio sensitivity; invalid heat-pump points are marked with a reason.
- `sensitivity.png`: separate parameter sweeps for each cycle.

The complete executed example is in `examples/results/`. Edit `configs/default.xlsx` and run again to create your own output directory.

## Model boundaries

`cop_shaft` uses idealized net shaft work. `cop_electrical` includes specified drive/recovery efficiencies and auxiliaries. These are deliberately separate. Mechanical/electrical conversion losses are assumed rejected outside the useful heat boundary. The first-law residual refers to the **working-fluid cycle**, so it uses shaft work rather than purchased electricity.

No heat-exchanger sizing, compressor maps, surge limit, real-gas Brayton properties, recuperation, pressure drops, TES, start-up, defrost or control are implemented. The Brayton terminal temperatures must be feasible: the hot exchanger must reject heat and the cold exchanger must absorb heat. Invalid points raise errors rather than returning a misleading COP.

The temperature sweeps are sensitivity examples with fixed assumptions, not optimizations or validated off-design plant models.

## Documentation and tests

- `docs/equations.md`: cycle equations, units, boundaries and assumptions.
- `heatpumps/cycles.py`: calculation API with validated dataclass inputs.
- `tests/test_cycles.py`: first law, ideal Brayton analytical solution, flow scaling, throttling and invalid-point checks.

## Sources

- [CoolProp high-level API and property definitions](https://coolprop.org/coolprop/HighLevelAPI.html).
- [CoolProp examples](https://coolprop.org/coolprop/examples.html).
- [Tran & Stathopoulos (2025), dynamic Brayton modelling](https://doi.org/10.1016/j.applthermaleng.2025.126536): research context only. This project does **not** reproduce or validate against that paper.
