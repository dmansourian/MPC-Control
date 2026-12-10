import unittest
import numpy as np
from mpc_demo.model import Building
from mpc_demo.controller import solve_mpc, thermostat


class ThermalTests(unittest.TestCase):
    def test_equilibrium_and_passive_response(self):
        model = Building()
        self.assertAlmostEqual(model.step(21, 5, 6, 2), 21)
        self.assertLess(model.step(21, 5, 0), 21)
        self.assertGreater(model.step(21, 5, 0), 5)

    def test_predictions_and_constraints(self):
        model = Building()
        n = 12
        plan = solve_mpc(model, 20.5, np.full(n, 5), np.full(n, .2),
                         np.full(n, 20), np.full(n, 22), ramp_kw_per_step=1)
        state = 20.5
        for i, u in enumerate(plan.heat_kw):
            state = model.step(state, 5, float(u))
            self.assertAlmostEqual(state, plan.temperature_c[i], places=9)
        self.assertTrue(np.all(np.abs(np.diff(np.r_[0, plan.heat_kw])) <= 1 + 1e-8))
        self.assertTrue(np.all(plan.temperature_c + plan.slack_low_k >= 20-1e-7))
        self.assertTrue(np.all(plan.temperature_c - plan.slack_high_k <= 22+1e-7))

    def test_infeasible_comfort_is_visible(self):
        model = Building(heater_max_kw=.1)
        plan = solve_mpc(model, 10, np.zeros(4), np.ones(4), np.full(4, 20), np.full(4, 22))
        self.assertTrue(np.all(np.isfinite(plan.heat_kw)))
        self.assertGreater(plan.slack_low_k.max(), 9)

    def test_cheaper_slot_is_used_with_thermal_memory(self):
        model = Building(resistance_k_per_kw=1e6, capacity_kwh_per_k=1, step_hours=1, heater_max_kw=2, cop=1)
        plan = solve_mpc(model, 20, [20, 20], [.01, 1], [20, 21], [22, 22], ramp_kw_per_step=2)
        self.assertGreater(plan.heat_kw[0], .99)
        self.assertLess(plan.heat_kw[1], .01)

    def test_bad_forecast_rejected(self):
        with self.assertRaises(ValueError):
            solve_mpc(Building(), 21, [5], [.2, .3], [20], [22])
        with self.assertRaises(ValueError):
            Building(capacity_kwh_per_k=-1)

    def test_thermostat_latches_requested_on_off_state(self):
        model = Building()
        on = thermostat(20, 0, 20, 22, model)
        self.assertEqual(on, model.heater_max_kw)
        self.assertEqual(thermostat(21, on, 20, 22, model), on)
        off = thermostat(22, on, 20, 22, model)
        self.assertEqual(off, 0)
        self.assertEqual(thermostat(21, off, 20, 22, model), off)


if __name__ == "__main__":
    unittest.main()
