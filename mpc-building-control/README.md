# MPC Building Control

A runnable Python example of economic model predictive control (MPC) for a single-zone building. The controller shifts heating within a temperature band in response to a synthetic electricity tariff. It is compared with a ramp-limited on/off thermostat using the same plant and actuator.

**Status:** educational, deterministic simulation. No measured building data, equipment interface, or experimental validation is included. The heat source is represented by a **constant COP**, not a dynamic heat-pump cycle.

![Example comparison](examples/results/comparison.png)

## Run the example

Use Python 3.11 or 3.12. From the project root:

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux instead:
# source .venv/bin/activate
python -m pip install -r requirements.txt
python -m mpc_demo --config configs/default.xlsx --output outputs
python -m unittest discover -s tests -v
```

If PowerShell does not allow activation, run `.venv\Scripts\python.exe` instead of `python`; changing execution policy is not necessary.

## Excel workflow

Edit the blue cells in column C of [default.xlsx](configs/default.xlsx). Keep the section and parameter names unchanged. Enter numbers directly, save the file and rerun the command above. Close the output workbook before rerunning.

[Open the sample results](examples/results/summary.xlsx). Each workbook contains the results, a copy of the inputs and software versions. These are snapshots calculated by Python. Changing a result sheet does not rerun the model.

## Sample problem

The default example simulates 72 hours with 15-minute steps and a six-hour prediction horizon. It uses a 20–22 C comfort band, 6 kW maximum delivered heat, a 3 kW change limit per step, and COP = 3. Outdoor temperature and electricity prices are synthetic; the controller has perfect disturbance forecasts. Currency units are arbitrary.

At every step the controller predicts future room temperatures, solves a constrained linear program, applies only the first heat command, observes the new temperature, and replans. Temperature limits are soft constraints so insufficient heating capacity produces explicit comfort violations rather than hiding an infeasible task.

The same ramp limit applies to the thermostat. Its hysteresis thresholds sit 0.2 K inside the comfort band. This is a transparent teaching baseline, not a claim to outperform every tuned controller.

## Files and outputs

- `mpc_demo/model.py`: continuous 1R1C model and exact zero-order-hold update.
- `mpc_demo/controller.py`: condensed prediction matrices, LP, soft comfort limits and actuator constraints.
- `mpc_demo/__main__.py`: closed-loop example, baseline, CSV/Excel export and plotting.
- `configs/default.xlsx`: editable parameters with explicit units.
- `docs/formulation.md`: equations, objective and indexing.
- `tests/`: physical equilibrium, rollout consistency, bounds, price shifting and infeasible-comfort tests.
- `examples/results/`: actual example outputs, including software versions and the configuration used.

Running the example produces `timeseries.csv`, `summary.xlsx`, `comparison.png`. Heat is in kW; electricity is in kWh; temperatures are in C. The CSV contains both start- and end-of-interval temperatures to avoid a one-step plotting ambiguity.

## Interpretation and limits

Read cost, comfort violations, and final temperature together. The example has no terminal-state equality or terminal value function: different final thermal states can affect a finite-run cost comparison. No universal savings claim is made. Comfort is penalized, not guaranteed. The code raises a clear error on solver failure rather than silently returning an unverified control action.

The model omits humidity, multiple zones, solar gains, measured disturbances, defrost, cycling losses, forecast error, and state estimation. It has no connection to real heating hardware. Replacing constant COP with a state-dependent heat-pump model is a possible extension, but is not implemented here.

## References and implementation

- [SciPy HiGHS linear programming interface](https://docs.scipy.org/doc/scipy/reference/optimize.linprog-highs.html).
- The thermal balance and optimization formulation are documented in this project. This is an original teaching example, not a reproduction of a published building experiment.
