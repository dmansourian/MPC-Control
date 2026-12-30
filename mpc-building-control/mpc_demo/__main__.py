import argparse
import csv
import json
import platform
from dataclasses import asdict
from pathlib import Path
import numpy as np
import scipy
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .model import Building
from .controller import solve_mpc, thermostat


def run(config, output):
    model = Building(**config["building"])
    horizon = config["horizon_steps"]
    hours = config["simulation_hours"]
    if not isinstance(horizon, int) or isinstance(horizon, bool) or horizon < 1:
        raise ValueError("horizon_steps must be a positive integer")
    if (
        not np.isfinite(hours)
        or hours <= 0
        or not np.isclose(hours / model.step_hours, round(hours / model.step_hours))
    ):
        raise ValueError("simulation_hours must be a positive multiple of step_hours")
    n = round(hours / model.step_hours)
    if not np.isfinite(config["initial_temperature_c"]):
        raise ValueError("Initial temperature must be finite")
    low, high = config["comfort_low_c"], config["comfort_high_c"]
    if not np.isfinite([low, high]).all() or high <= low:
        raise ValueError("Comfort bounds must be finite and ordered")
    time = np.arange(n + horizon) * model.step_hours
    outdoor = 5 + 4 * np.sin(2 * np.pi * (time - 8) / 24)
    hour = time % 24
    price = np.full(len(time), 0.22)
    for i in range(len(time)):
        if 16 <= hour[i] < 21:
            price[i] = 0.45
        elif hour[i] < 6:
            price[i] = 0.10
    rows, trajectories, summary = [], {}, {}
    for name in ("mpc", "thermostat"):
        state = config["initial_temperature_c"]
        previous = 0.0
        previous_command = 0.0
        temperatures, heating = [state], []
        energy = 0.0
        cost = 0.0
        discomfort = 0.0
        for k in range(n):
            if name == "mpc":
                plan = solve_mpc(
                    model,
                    state,
                    outdoor[k : k + horizon],
                    price[k : k + horizon],
                    np.full(horizon, low),
                    np.full(horizon, high),
                    previous,
                    config["ramp_kw_per_step"],
                    config["comfort_penalty_per_kh"],
                )
                heat = float(plan.heat_kw[0])
            else:
                target = thermostat(state, previous_command, low, high, model)
                previous_command = target
                # Same ramp constraint as MPC, so both have the same actuator.
                ramp = config["ramp_kw_per_step"]
                minimum = max(0, previous - ramp)
                maximum = min(model.heater_max_kw, previous + ramp)
                heat = float(np.clip(target, minimum, maximum))
            next_state = model.step(state, outdoor[k], heat)
            electricity = heat * model.step_hours / model.cop
            violation = max(low - next_state, 0) + max(next_state - high, 0)
            energy += electricity
            cost += electricity * price[k]
            discomfort += violation
            rows.append(
                [
                    name,
                    time[k],
                    outdoor[k],
                    price[k],
                    state,
                    next_state,
                    heat,
                    electricity,
                    electricity * price[k],
                    violation,
                ]
            )
            temperatures.append(next_state)
            heating.append(heat)
            previous, state = heat, next_state
        summary[name] = {
            "electricity_kwh": energy,
            "cost_currency": cost,
            "comfort_violation_kh": discomfort * model.step_hours,
            "final_temperature_c": state,
            "peak_electric_kw": max(heating) / model.cop,
        }
        trajectories[name] = (temperatures, heating)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "timeseries.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "controller",
                "time_start_h",
                "outdoor_c",
                "price_currency_per_kwh",
                "temperature_start_c",
                "temperature_end_c",
                "heat_kw",
                "electricity_kwh",
                "cost_currency",
                "comfort_violation_k",
            ]
        )
        writer.writerows(rows)
    (output / "summary.json").write_text(json.dumps(summary, indent=2))
    (output / "run_config.json").write_text(json.dumps(config, indent=2))
    versions = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "matplotlib": matplotlib.__version__,
    }
    (output / "environment.json").write_text(json.dumps(versions, indent=2))
    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True, layout="constrained")
    state_time = np.arange(n + 1) * model.step_hours
    for name, (temperatures, heating) in trajectories.items():
        axes[0].plot(state_time, temperatures, label=name)
        axes[1].step(time[:n], np.array(heating) / model.cop, where="post", label=name)
    axes[0].axhspan(low, high, alpha=0.12, color="green", label="comfort band")
    axes[0].set_ylabel("Room temperature [C]")
    axes[1].set_ylabel("Electric input [kW]")
    axes[2].step(time[:n], price[:n], where="post", color="black")
    axes[2].set_ylabel("Price [currency/kWh]")
    axes[2].set_xlabel("Time [h]")
    for ax in axes:
        ax.grid(alpha=0.25)
    axes[0].legend(ncol=3)
    fig.savefig(output / "comparison.png", dpi=160)
    plt.close(fig)
    return summary


def main():
    parser = argparse.ArgumentParser(
        description="Thermal MPC versus thermostat; synthetic perfect forecasts"
    )
    parser.add_argument("--config", default="configs/default.json")
    parser.add_argument("--output", default="outputs")
    args = parser.parse_args()
    summary = run(json.loads(Path(args.config).read_text()), args.output)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
