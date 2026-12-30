from dataclasses import dataclass
import numpy as np
from scipy.optimize import linprog
from .model import Building


@dataclass
class Plan:
    heat_kw: np.ndarray
    temperature_c: np.ndarray
    slack_low_k: np.ndarray
    slack_high_k: np.ndarray
    objective: float


def solve_mpc(
    model: Building,
    temperature_c,
    outdoor_c,
    price_per_kwh,
    comfort_low_c,
    comfort_high_c,
    previous_heat_kw=0.0,
    ramp_kw_per_step=3.0,
    comfort_penalty_per_kh=100.0,
    gains_kw=None,
):
    """LP with soft temperature bounds and hard heat/ramp constraints.

    Forecast index i applies on interval i; constraints apply to T[i+1].
    Decision vector: [u(0:N), slack_low(0:N), slack_high(0:N)].
    """
    outdoor = np.asarray(outdoor_c, dtype=float)
    if outdoor.ndim != 1 or outdoor.size == 0 or not np.isfinite(temperature_c):
        raise ValueError("A finite state and nonempty 1-D forecast are required")
    n = len(outdoor)
    price = np.asarray(price_per_kwh, dtype=float)
    low = np.asarray(comfort_low_c, dtype=float)
    high = np.asarray(comfort_high_c, dtype=float)
    if gains_kw is None:
        gains = np.zeros(n)
    else:
        gains = np.asarray(gains_kw, dtype=float)
    for values in (outdoor, price, low, high, gains):
        if values.shape != (n,) or not np.all(np.isfinite(values)):
            raise ValueError("Forecasts must be finite, equal-length 1-D arrays")
    if np.any(high < low):
        raise ValueError("Comfort upper bound must be >= lower bound")
    if not np.isfinite(ramp_kw_per_step) or ramp_kw_per_step <= 0:
        raise ValueError("Ramp limit must be positive and finite")
    if not np.isfinite(comfort_penalty_per_kh) or comfort_penalty_per_kh <= 0:
        raise ValueError("Comfort penalty must be positive and finite")
    if (
        not np.isfinite(previous_heat_kw)
        or not 0 <= previous_heat_kw <= model.heater_max_kw
    ):
        raise ValueError("Previous heat must be inside actuator bounds")

    # Condensed predictions T = free + G @ u.
    free = np.empty(n)
    g = np.zeros((n, n))
    state = float(temperature_c)
    for i in range(n):
        state = model.a * state + (1 - model.a) * outdoor[i] + model.b * gains[i]
        free[i] = state
        for j in range(i + 1):
            g[i, j] = model.b * model.a ** (i - j)
    # Each step adds two comfort limits and two limits on changes in heat.
    rows = np.zeros((4 * n, 3 * n))
    rhs = np.zeros(4 * n)
    cost = np.zeros(3 * n)
    for i in range(n):
        for j in range(i + 1):
            rows[i, j] = -g[i, j]
            rows[n + i, j] = g[i, j]
        rows[i, n + i] = -1
        rows[n + i, 2 * n + i] = -1
        rhs[i] = free[i] - low[i]
        rhs[n + i] = high[i] - free[i]

        up = 2 * n + i
        down = 3 * n + i
        rows[up, i] = 1
        rows[down, i] = -1
        rhs[up] = ramp_kw_per_step
        rhs[down] = ramp_kw_per_step
        if i == 0:
            rhs[up] += previous_heat_kw
            rhs[down] -= previous_heat_kw
        else:
            rows[up, i - 1] = -1
            rows[down, i - 1] = 1

        cost[i] = model.step_hours * price[i] / model.cop
        cost[n + i] = comfort_penalty_per_kh * model.step_hours
        cost[2 * n + i] = comfort_penalty_per_kh * model.step_hours

    heat_bounds = [(0, model.heater_max_kw)] * n
    slack_bounds = [(0, None)] * (2 * n)
    solution = linprog(
        cost, A_ub=rows, b_ub=rhs, bounds=heat_bounds + slack_bounds, method="highs"
    )
    if not solution.success:
        raise RuntimeError(f"MPC optimization failed: {solution.message}")
    u = np.clip(solution.x[:n], 0, model.heater_max_kw)
    predicted = []
    state = temperature_c
    for i in range(n):
        state = model.step(state, outdoor[i], u[i], gains[i])
        predicted.append(state)
    return Plan(
        u,
        np.array(predicted),
        solution.x[n : 2 * n],
        solution.x[2 * n :],
        float(solution.fun),
    )


def thermostat(temperature_c, previous_command_kw, low_c, high_c, model):
    """On/off thermostat with hysteresis inside the same comfort band."""
    margin = min(0.2, (high_c - low_c) / 4)
    if temperature_c <= low_c + margin:
        return model.heater_max_kw
    if temperature_c >= high_c - margin:
        return 0.0
    return previous_command_kw
