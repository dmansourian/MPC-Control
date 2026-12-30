from dataclasses import dataclass, asdict
import math


def validate_numbers(parameters, positive, efficiencies):
    for key, value in parameters.items():
        if isinstance(value, (int, float)) and not math.isfinite(value):
            raise ValueError(f"{key} must be finite")
    for key in positive:
        if parameters[key] <= 0:
            raise ValueError(f"{key} must be positive")
    for key in efficiencies:
        if not 0 < parameters[key] <= 1:
            raise ValueError(f"{key} must lie in (0, 1]")


@dataclass(frozen=True)
class BraytonConfig:
    compressor_inlet_k: float = 293.15
    hot_exchanger_gas_outlet_k: float = 423.15
    pressure_ratio: float = 6.0
    low_pressure_pa: float = 100000.0
    mass_flow_kg_s: float = 0.2
    cp_j_kg_k: float = 1005.0
    gamma: float = 1.4
    compressor_isentropic_efficiency: float = 0.85
    expander_isentropic_efficiency: float = 0.90
    motor_efficiency: float = 0.95
    generator_efficiency: float = 0.95
    auxiliary_kw: float = 0.1


def reversed_brayton(config=BraytonConfig()):
    """Constant-cp ideal gas, no recuperator/pressure losses or HX sizing.

    States 1-2 compression, 2-3 useful heat rejection, 3-4 expansion,
    4-1 source heat absorption. T1 and T3 are GAS temperatures, not reservoirs.
    """
    v = asdict(config)
    efficiencies = [
        "compressor_isentropic_efficiency",
        "expander_isentropic_efficiency",
        "motor_efficiency",
        "generator_efficiency",
    ]
    positive = [
        "compressor_inlet_k",
        "hot_exchanger_gas_outlet_k",
        "pressure_ratio",
        "low_pressure_pa",
        "mass_flow_kg_s",
        "cp_j_kg_k",
        "gamma",
    ]
    validate_numbers(v, positive, efficiencies)
    if config.pressure_ratio <= 1 or config.gamma <= 1 or config.auxiliary_kw < 0:
        raise ValueError(
            "Pressure ratio and gamma must exceed 1; auxiliaries must be nonnegative"
        )
    t1 = config.compressor_inlet_k
    t3 = config.hot_exchanger_gas_outlet_k
    if t3 <= t1:
        raise ValueError(
            "Hot gas outlet temperature must exceed compressor inlet temperature"
        )
    exponent = (config.gamma - 1) / config.gamma
    ratio_t = config.pressure_ratio**exponent
    t2 = t1 + (t1 * ratio_t - t1) / config.compressor_isentropic_efficiency
    t4 = t3 - config.expander_isentropic_efficiency * (t3 - t3 / ratio_t)
    mcp = config.mass_flow_kg_s * config.cp_j_kg_k / 1000  # kW/K
    wc = mcp * (t2 - t1)
    wt = mcp * (t3 - t4)
    qh = mcp * (t2 - t3)
    qc = mcp * (t1 - t4)
    shaft = wc - wt
    electrical = (
        wc / config.motor_efficiency
        - config.generator_efficiency * wt
        + config.auxiliary_kw
    )
    if min(qh, qc, shaft, electrical) <= 0:
        raise ValueError(
            "Not a heat-pump operating point: require heat rejection, source absorption and positive net work"
        )
    pl = config.low_pressure_pa
    ph = pl * config.pressure_ratio
    temperatures = [t1, t2, t3, t4]
    pressures = [pl, ph, ph, pl]
    states = []
    for i in range(4):
        states.append(
            {
                "state": i + 1,
                "temperature_k": temperatures[i],
                "pressure_pa": pressures[i],
            }
        )
    return {
        "cycle": "reversed_brayton",
        "states": states,
        "heating_kw": qh,
        "source_heat_kw": qc,
        "compressor_shaft_kw": wc,
        "expander_shaft_kw": wt,
        "net_shaft_kw": shaft,
        "electrical_kw": electrical,
        "cop_shaft": qh / shaft,
        "cop_electrical": qh / electrical,
        "first_law_residual_kw": qh - qc - shaft,
    }


@dataclass(frozen=True)
class VaporConfig:
    fluid: str = "R134a"
    evaporating_k: float = 278.15
    condensing_k: float = 323.15
    superheat_k: float = 5.0
    subcool_k: float = 3.0
    mass_flow_kg_s: float = 0.05
    compressor_isentropic_efficiency: float = 0.75
    motor_efficiency: float = 0.95
    auxiliary_kw: float = 0.05


def vapor_compression(config=VaporConfig()):
    """Subcritical cycle using CoolProp: compressor, condenser, valve, evaporator.

    State 1: evaporator outlet; 2: compressor outlet; 3: condenser outlet;
    4: expansion-valve outlet. Valve is isenthalpic; pressure drops neglected.
    """
    from CoolProp.CoolProp import PropsSI

    v = asdict(config)
    validate_numbers(
        v,
        ["evaporating_k", "condensing_k", "mass_flow_kg_s"],
        ["compressor_isentropic_efficiency", "motor_efficiency"],
    )
    if config.condensing_k <= config.evaporating_k:
        raise ValueError("Condensing temperature must exceed evaporating temperature")
    if min(config.superheat_k, config.subcool_k, config.auxiliary_kw) < 0:
        raise ValueError("Superheat, subcooling and auxiliaries must be nonnegative")
    f = config.fluid
    try:
        pl = PropsSI("P", "T", config.evaporating_k, "Q", 1, f)
        ph = PropsSI("P", "T", config.condensing_k, "Q", 0, f)
        if ph <= pl:
            raise ValueError("Invalid saturation pressure ordering")
        if config.superheat_k == 0:
            h1 = PropsSI("H", "P", pl, "Q", 1, f)
            s1 = PropsSI("S", "P", pl, "Q", 1, f)
        else:
            t1 = config.evaporating_k + config.superheat_k
            h1 = PropsSI("H", "P", pl, "T", t1, f)
            s1 = PropsSI("S", "P", pl, "T", t1, f)
        h2s = PropsSI("H", "P", ph, "S", s1, f)
        h2 = h1 + (h2s - h1) / config.compressor_isentropic_efficiency
        if config.subcool_k == 0:
            h3 = PropsSI("H", "P", ph, "Q", 0, f)
        else:
            t3 = config.condensing_k - config.subcool_k
            h3 = PropsSI("H", "P", ph, "T", t3, f)
        if h3 >= PropsSI("H", "P", ph, "Q", 1, f):
            raise ValueError("Condenser outlet is not liquid")
        h4 = h3
        pressures = [pl, ph, ph, pl]
        enthalpies = [h1, h2, h3, h4]
        states = []
        for i in range(4):
            p = pressures[i]
            h = enthalpies[i]
            temperature = PropsSI("T", "P", p, "H", h, f)
            states.append(
                {
                    "state": i + 1,
                    "temperature_k": temperature,
                    "pressure_pa": p,
                    "enthalpy_j_kg": h,
                }
            )
    except ValueError as exc:
        raise ValueError(
            f"Invalid subcritical vapor-compression state for {f}: {exc}"
        ) from exc
    factor = config.mass_flow_kg_s / 1000
    qh = factor * (h2 - h3)
    qc = factor * (h1 - h4)
    wc = factor * (h2 - h1)
    if min(qh, qc, wc) <= 0:
        raise ValueError(
            "Operating point must absorb source heat and reject useful heat with positive work"
        )
    electrical = wc / config.motor_efficiency + config.auxiliary_kw
    return {
        "cycle": "vapor_compression",
        "fluid": f,
        "states": states,
        "heating_kw": qh,
        "source_heat_kw": qc,
        "compressor_shaft_kw": wc,
        "net_shaft_kw": wc,
        "electrical_kw": electrical,
        "cop_shaft": qh / wc,
        "cop_electrical": qh / electrical,
        "first_law_residual_kw": qh - qc - wc,
    }
