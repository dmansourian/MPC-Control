from dataclasses import dataclass, asdict
import math


@dataclass(frozen=True)
class Building:
    resistance_k_per_kw: float = 2.0
    capacity_kwh_per_k: float = 4.0
    step_hours: float = 0.25
    heater_max_kw: float = 6.0
    cop: float = 3.0

    def __post_init__(self):
        for name, value in asdict(self).items():
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be positive and finite")

    @property
    def a(self):
        time_constant = self.resistance_k_per_kw * self.capacity_kwh_per_k
        return math.exp(-self.step_hours / time_constant)

    @property
    def b(self):
        return self.resistance_k_per_kw * (1.0 - self.a)

    def step(self, temperature_c, outdoor_c, heat_kw, gains_kw=0.0):
        """Exact ZOH update for piecewise-constant outdoor temperature and heat."""
        values = (temperature_c, outdoor_c, heat_kw, gains_kw)
        for value in values:
            if not math.isfinite(value):
                raise ValueError("State and inputs must be finite")
        if not 0 <= heat_kw <= self.heater_max_kw:
            raise ValueError("Heat input outside actuator bounds")
        free_temperature = self.a * temperature_c + (1 - self.a) * outdoor_c
        return free_temperature + self.b * (heat_kw + gains_kw)
