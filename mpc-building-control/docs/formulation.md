# Model and optimization problem

## Units and plant

Use hours, kW, kWh and degrees C. A temperature difference has units K.

```math
C\frac{dT}{dt}=\frac{T_{out}-T}{R}+u+q_g
```

- `C`: kWh/K; `R`: K/kW.
- `u`: delivered thermal power, kW; electrical input is `u/COP`.
- `q_g`: known internal gain, kW; zero in the default simulation.

For a constant input during an interval of duration `dt`:

```math
a=\exp[-dt/(RC)],\quad b=R(1-a)
```

```math
T_{k+1}=aT_k+(1-a)T_{out,k}+b(u_k+q_{g,k})
```

This is an exact ZOH update for this simplified plant, not a forward-Euler approximation. Outside temperature is sampled once per interval and treated as constant until the next step.

## MPC problem

Given an N-step forecast, minimize:

```math
\sum_{i=0}^{N-1} dt\left[\frac{p_i u_i}{COP}+\rho(s_i^-+s_i^+)\right]
```

subject to:

```math
0\leq u_i\leq u_{max},\quad |u_i-u_{i-1}|\leq r
```

```math
T_{min,i}-s_i^-\leq T_{i+1}\leq T_{max,i}+s_i^+,\quad s_i^-,s_i^+\geq0
```

`u[-1]` is the actual previously applied heat. `r` is kW per control interval, not kW/hour. `p` is currency/kWh and `rho` is currency/(K h). Penalized temperature violations therefore have units of cost.

Predictions are condensed as `T = free + G u`, where `G[i,j] = b*a**(i-j)` for `j <= i`. This makes a linear program; there is **no quadratic tracking term**. With nonnegative prices, heating is usually chosen near the lowest allowed temperature except when preheating is useful. Negative prices are accepted, but power and comfort constraints still apply.

The comfort arrays refer to the predicted **end** of each interval. A poor initial state is not retroactively corrected; unavoidable violations appear in slack and the simulated comfort metric.

## Receding horizon and evaluation

Only `u[0]` is applied. The next solve starts from the observed model state. The deterministic example has no plant/model mismatch. Future forecasts extend beyond the displayed simulation end so the horizon is not truncated on the last steps.

The reported comfort metric is an endpoint-sampled approximation, `dt * sum(max(Tmin-Tend,0)+max(Tend-Tmax,0))`, in K h. It does not integrate an analytical within-step crossing. Final temperatures are reported separately, since there is no terminal equality constraint.

The example checks prediction consistency against repeated physical state updates. It also checks a constructed two-step case where cheap heat should be used before expensive heat; that is a behavioural test of anticipation rather than a hard-coded performance assertion for the full demonstration.
