"""Focused tests for the engine using clearly illustrative values."""

import json
import math
import unittest
from pathlib import Path

from engine import (
    ConsumptionLine,
    Scenario,
    calculate_scenario,
    compare_scenarios,
    factors_from_rows,
    load_factors,
)


ROOT = Path(__file__).parents[1]


class EngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.factors = load_factors(ROOT / "data" / "factors.csv")

    def test_loads_only_unverified_example_factors(self) -> None:
        self.assertTrue(self.factors)
        self.assertTrue(
            all(factor.status == "PENDING VERIFICATION" for factor in self.factors)
        )

    def test_calculates_and_compares_emissions_and_cost(self) -> None:
        base = Scenario(
            "Base", (ConsumptionLine("Diesel", 100, "l"),), 500
        )
        alternative = Scenario(
            "Alternative", (ConsumptionLine("Biodiesel blend", 100, "l"),), 600
        )

        base_result = calculate_scenario(base, self.factors)
        comparison = compare_scenarios([base, alternative], self.factors)

        self.assertAlmostEqual(base_result.emissions_t_co2e, 0.27)
        self.assertAlmostEqual(comparison[1].delta_t_co2e_vs_base, -0.13)
        self.assertEqual(comparison[1].delta_cost_eur_vs_base, 100)

    def test_rejects_unknown_factor_and_duplicate_scenario_names(self) -> None:
        unknown = Scenario("Missing factor", (ConsumptionLine("Unknown source", 1, "l"),), 0)
        with self.assertRaisesRegex(ValueError, "No factor found"):
            calculate_scenario(unknown, self.factors)

        repeated = Scenario("Base", (), 0)
        with self.assertRaisesRegex(ValueError, "unique name"):
            compare_scenarios([repeated, repeated], self.factors)

    def test_rejects_non_finite_or_negative_factor_values(self) -> None:
        row = {
            "source": "Sample",
            "unit": "l",
            "kg_co2e_per_unit": math.inf,
            "origin": "Illustrative",
            "year": "",
            "link": "",
            "status": "PENDING VERIFICATION",
        }
        with self.assertRaisesRegex(ValueError, "finite"):
            factors_from_rows(row.keys(), [row])

    def test_demo_data_keeps_the_values_from_the_brief(self) -> None:
        demo = json.loads((ROOT / "data" / "demo_case.json").read_text(encoding="utf-8"))
        self.assertEqual(demo["totals"]["conventional_t_co2e"], 23.7)
        self.assertEqual(demo["totals"]["fylm_t_co2e"], 14.2)
        self.assertEqual(demo["totals"]["saved_t_co2e"], 9.5)
        self.assertEqual(
            demo["energy_tradeoff"]["approx_cost_per_extra_tonne_eur"], 3200
        )
        self.assertEqual(demo["track"]["below_objective_percent"], 23)


if __name__ == "__main__":
    unittest.main()
