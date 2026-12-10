# Cycle equations and units

Temperatures in the API are K; pressure is Pa; mass flow is kg/s; enthalpy is J/kg. Reported powers are kW. Heating COP is dimensionless.

## Reversed Brayton

States: 1 compressor inlet, 2 compressor outlet, 3 hot-exchanger gas outlet, 4 expander outlet. No recuperator or pressure losses are represented.

```math
n=(\gamma-1)/\gamma,\quad T_{2s}=T_1 r_p^n,\quad T_{4s}=T_3/r_p^n
```

```math
T_2=T_1+(T_{2s}-T_1)/\eta_c,\quad T_4=T_3-\eta_t(T_3-T_{4s})
```

```math
\dot Q_h=\dot m c_p(T_2-T_3),\quad \dot Q_c=\dot m c_p(T_1-T_4)
```

```math
\dot W_c=\dot m c_p(T_2-T_1),\quad \dot W_t=\dot m c_p(T_3-T_4)
```

```math
P_{el}=\dot W_c/\eta_m-\eta_g\dot W_t+P_{aux}
```

Divide the expressions in watts by 1000 to report kW. `COP_shaft = Qh/(Wc-Wt)` and `COP_electrical = Qh/Pel`. Reject points with `Qh <= 0`, `Qc <= 0`, or nonpositive net input. For lossless compression/expansion and equal pressure ratios, the analytical identity `COP_shaft = r_p^n/(r_p^n-1)` provides a useful unit test within the feasible region.

T1 and T3 are prescribed **gas** temperatures. External source and sink streams, their approach temperatures and their flow rates are absent. T2 is not automatically the delivered process-stream temperature. For example, choosing a higher T3 without changing pressure ratio can eliminate source heat absorption; the code rejects such a point.

The fixed `cp` and `gamma` values are model assumptions. Constant efficiencies in a sweep do not represent an actual machine's off-design map. Absolute pressure scales state pressure but, with this ideal-gas/fixed-flow model, does not change computed temperature ratios or COP.

## Vapor compression

Use saturation pressure at evaporating/condensing temperatures. State 1 is superheated vapor (or saturated vapor for zero superheat); state 3 is subcooled liquid (or saturated liquid for zero subcooling). Saturation endpoints use quality `Q` in CoolProp rather than an ambiguous pressure-temperature pair.

```math
h_{2s}=h(p_h,s_1),\quad h_2=h_1+(h_{2s}-h_1)/\eta_c,\quad h_4=h_3
```

```math
\dot Q_h=\dot m(h_2-h_3),\quad \dot Q_c=\dot m(h_1-h_4),\quad \dot W_c=\dot m(h_2-h_1)
```

```math
P_{el}=\dot W_c/\eta_m+P_{aux}
```

Here `COP_shaft=Qh/Wc`. The valve performs no shaft work. CoolProp supplies the non-ideal refrigerant properties; the equipment model is still simplified. Only subcritical saturation-based evaporation/condensation is supported. Supercritical settings fail clearly rather than silently switching cycle interpretation.

## Energy accounting

Both fluid cycles satisfy `Qh-Qc-Wnet=0` within floating-point error. With conversion losses outside the useful boundary, `Qh-Qc-Pel` is not generally zero: it accounts for losses/auxiliaries omitted from the fluid-cycle control volume. Reported electrical COP is therefore lower than shaft COP for the default cases.

These balance and identity tests check implementation consistency. They do not constitute experimental validation or uncertainty quantification.
