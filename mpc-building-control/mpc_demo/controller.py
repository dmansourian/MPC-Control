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


def solve_mpc(model: Building, temperature_c, outdoor_c, price_per_kwh,
              comfort_low_c, comfort_high_c, previous_heat_kw=0.0,
              ramp_kw_per_step=3.0, comfort_penalty_per_kh=100.0,
              gains_kw=None):
    """LP with soft temperature bounds and hard heat/ramp constraints.

    Forecast index i applies on interval i; constraints apply to T[i+1].
    Decision vector: [u(0:N), slack_low(0:N), slack_high(0:N)].
    """
    outdoor = np.asarray(outdoor_c, dtype=float)
    n = len(outdoor) if outdoor.ndim == 1 else 0
    if n == 0 or not np.isfinite(temperature_c):
        raise ValueError("A finite state and nonempty 1-D forecast are required")
    price, low, high = [np.asarray(x, dtype=float) for x in
                        (price_per_kwh, comfort_low_c, comfort_high_c)]
    gains = np.zeros(n) if gains_kw is None else np.asarray(gains_kw, dtype=float)
    for values in (outdoor, price, low, high, gains):
        if values.shape != (n,) or not np.all(np.isfinite(values)):
            raise ValueError("Forecasts must be finite, equal-length 1-D arrays")
    if np.any(high < low):
        raise ValueError("Comfort upper bound must be >= lower bound")
    if not np.isfinite(ramp_kw_per_step) or ramp_kw_per_step <= 0:
        raise ValueError("Ramp limit must be positive and finite")
    if not np.isfinite(comfort_penalty_per_kh) or comfort_penalty_per_kh <= 0:
        raise ValueError("Comfort penalty must be positive and finite")
    if not np.isfinite(previous_heat_kw) or not 0 <= previous_heat_kw <= model.heater_max_kw:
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
    eye = np.eye(n)
    zeros = np.zeros_like(g)
    rows = [np.hstack([-g, -eye, zeros]), np.hstack([g, zeros, -eye])]
    rhs = [free - low, high - free]
    d = np.eye(n)
    for i in range(1, n):
        d[i, i - 1] = -1
    before = np.zeros(n)
    before[0] = previous_heat_kw
    rows.extend([np.hstack([d, zeros, zeros]), np.hstack([-d, zeros, zeros])])
    rhs.extend([np.full(n, ramp_kw_per_step) + before,
                np.full(n, ramp_kw_per_step) - before])
    cost = np.r_[model.step_hours * price / model.cop,
                 np.full(2 * n, comfort_penalty_per_kh * model.step_hours)]
    solution = linprog(cost, A_ub=np.vstack(rows), b_ub=np.concatenate(rhs),
                       bounds=[(0, model.heater_max_kw)] * n + [(0, None)] * (2 * n),
                       method="highs")
    if not solution.success:
        raise RuntimeError(f"MPC optimization failed: {solution.message}")
    u = np.clip(solution.x[:n], 0, model.heater_max_kw)
    return Plan(u, free + g @ u, solution.x[n:2*n], solution.x[2*n:], float(solution.fun))


def thermostat(temperature_c, previous_command_kw, low_c, high_c, model):
    """On/off thermostat with hysteresis inside the same comfort band."""
    margin = min(0.2, (high_c - low_c) / 4)
    if temperature_c <= low_c + margin:
        return model.heater_max_kw
    if temperature_c >= high_c - margin:
        return 0.0
    return previous_command_kw
