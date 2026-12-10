from dataclasses import replace
import unittest
from heatpumps.cycles import BraytonConfig, VaporConfig, reversed_brayton, vapor_compression


class CycleTests(unittest.TestCase):
    def test_brayton_first_law_and_losses(self):
        r = reversed_brayton()
        self.assertAlmostEqual(r["first_law_residual_kw"], 0, places=10)
        self.assertGreater(r["cop_shaft"], r["cop_electrical"])
        self.assertGreater(r["source_heat_kw"], 0)

    def test_ideal_brayton_analytical_solution(self):
        cfg = BraytonConfig(compressor_isentropic_efficiency=1, expander_isentropic_efficiency=1,
                            motor_efficiency=1, generator_efficiency=1, auxiliary_kw=0)
        r = reversed_brayton(cfg)
        k = cfg.pressure_ratio ** ((cfg.gamma-1)/cfg.gamma)
        self.assertAlmostEqual(r["cop_shaft"], k/(k-1), places=10)
        self.assertAlmostEqual(r["cop_electrical"], r["cop_shaft"], places=10)

    def test_mass_flow_scaling(self):
        cfg = BraytonConfig(auxiliary_kw=0)
        r = reversed_brayton(cfg)
        double = reversed_brayton(replace(cfg, mass_flow_kg_s=2*cfg.mass_flow_kg_s))
        self.assertAlmostEqual(double["heating_kw"], 2*r["heating_kw"])
        self.assertAlmostEqual(double["cop_electrical"], r["cop_electrical"])

    def test_vapor_first_law_valve_and_losses(self):
        r = vapor_compression()
        self.assertAlmostEqual(r["first_law_residual_kw"], 0, places=10)
        self.assertAlmostEqual(r["states"][2]["enthalpy_j_kg"], r["states"][3]["enthalpy_j_kg"])
        self.assertGreater(r["cop_shaft"], r["cop_electrical"])
        self.assertGreater(r["cop_electrical"], 1)

    def test_saturation_endpoints(self):
        r = vapor_compression(VaporConfig(superheat_k=0, subcool_k=0))
        self.assertGreater(r["heating_kw"], 0)

    def test_rejections(self):
        for cfg in [BraytonConfig(pressure_ratio=1), BraytonConfig(pressure_ratio=2),
                    BraytonConfig(motor_efficiency=1.2), BraytonConfig(auxiliary_kw=-1)]:
            with self.assertRaises(ValueError):
                reversed_brayton(cfg)
        with self.assertRaises(ValueError):
            vapor_compression(VaporConfig(condensing_k=270))
        with self.assertRaises(ValueError):
            vapor_compression(VaporConfig(condensing_k=500))


if __name__ == "__main__":
    unittest.main()
