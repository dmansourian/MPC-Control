import argparse
import csv
import json
import platform
from dataclasses import replace
from pathlib import Path
import numpy as np
import CoolProp
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .cycles import BraytonConfig, VaporConfig, reversed_brayton, vapor_compression


def run(config, output):
    b = BraytonConfig(**config["brayton"])
    v = VaporConfig(**config["vapor_compression"])
    results = [reversed_brayton(b), vapor_compression(v)]
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "states_and_results.json").write_text(json.dumps(results, indent=2))
    (output / "run_config.json").write_text(json.dumps(config, indent=2))
    versions = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "CoolProp": CoolProp.__version__,
        "matplotlib": matplotlib.__version__,
    }
    (output / "environment.json").write_text(json.dumps(versions, indent=2))
    fields = [
        "cycle",
        "heating_kw",
        "source_heat_kw",
        "net_shaft_kw",
        "electrical_kw",
        "cop_shaft",
        "cop_electrical",
        "first_law_residual_kw",
    ]
    with (output / "summary.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)
    rows = []
    for ratio in np.linspace(2, 12, 81):
        try:
            point = reversed_brayton(replace(b, pressure_ratio=float(ratio)))
            rows.append([ratio, point["cop_electrical"], "valid", ""])
        except ValueError as exc:
            rows.append([ratio, float("nan"), "invalid", str(exc)])
    with (output / "brayton_sweep.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["pressure_ratio", "cop_electrical", "status", "reason"])
        writer.writerows(rows)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    ratios = []
    efficiencies = []
    for row in rows:
        ratios.append(row[0])
        efficiencies.append(row[1])
    axes[0].plot(ratios, efficiencies)
    axes[0].set_xlabel("Pressure ratio [-]")
    axes[0].set_ylabel("Electrical heating COP [-]")
    axes[0].set_title("Brayton: fixed gas terminal temperatures")
    condensing = np.linspace(308.15, 338.15, 30)
    cops = []
    for t in condensing:
        case = replace(v, condensing_k=float(t))
        result = vapor_compression(case)
        cops.append(result["cop_electrical"])
    axes[1].plot(condensing - 273.15, cops, color="darkorange")
    axes[1].set_xlabel("Condensing temperature [C]")
    axes[1].set_ylabel("Electrical heating COP [-]")
    axes[1].set_title("Vapor compression: fixed evaporating temperature")
    for ax in axes:
        ax.grid(alpha=0.25)
    fig.savefig(output / "sensitivity.png", dpi=160)
    plt.close(fig)
    summary = []
    for result in results:
        row = {}
        for field in fields:
            row[field] = result[field]
        summary.append(row)
    return summary


def main():
    parser = argparse.ArgumentParser(
        description="Two educational heat-pump cycle examples; SI units"
    )
    parser.add_argument("--config", default="configs/default.json")
    parser.add_argument("--output", default="outputs")
    args = parser.parse_args()
    config = json.loads(Path(args.config).read_text())
    summary = run(config, args.output)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
