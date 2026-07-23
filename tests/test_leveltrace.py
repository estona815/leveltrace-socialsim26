from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from leveltrace import (  # noqa: E402
    CHOICES,
    anchor_rows,
    anchor_vector,
    cluster_bootstrap_ci,
    js_divergence_bits,
    load_runs,
    ordered_wasserstein,
    probability_vector,
    variation_rows,
)


STUDY = PROJECT_ROOT / "_tmp" / "upstream" / "data" / "beauty_contest"


class MetricTests(unittest.TestCase):
    def test_probability_vector(self) -> None:
        vector = probability_vector([11, 11, 20, 20])
        self.assertEqual(len(vector), len(CHOICES))
        self.assertEqual(vector[0], .5)
        self.assertEqual(vector[-1], .5)
        self.assertAlmostEqual(sum(vector), 1.0)

    def test_ordered_wasserstein_identity(self) -> None:
        vector = anchor_vector("basic")
        self.assertAlmostEqual(ordered_wasserstein(vector, vector), 0.0)

    def test_ordered_wasserstein_endpoints(self) -> None:
        left = probability_vector([11])
        right = probability_vector([20])
        self.assertAlmostEqual(ordered_wasserstein(left, right), 9.0)

    def test_js_identity_and_symmetry(self) -> None:
        left = probability_vector([11, 12, 12])
        right = probability_vector([19, 20])
        self.assertAlmostEqual(js_divergence_bits(left, left), 0.0)
        self.assertAlmostEqual(js_divergence_bits(left, right), js_divergence_bits(right, left))
        self.assertTrue(0 <= js_divergence_bits(left, right) <= 1)


@unittest.skipUnless(STUDY.exists(), "released data not extracted")
class ReleasedDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.runs = load_runs(STUDY)

    def test_expected_run_contract(self) -> None:
        self.assertEqual(len(self.runs), 670)
        self.assertEqual(sum(run.kind == "grid" for run in self.runs), 480)
        self.assertEqual(sum(run.kind == "variation" for run in self.runs), 190)
        self.assertTrue(all(len(run.choices) == 2 for run in self.runs))

    def test_choice_support_is_valid(self) -> None:
        self.assertTrue(all(choice in CHOICES for run in self.runs for choice in run.choices))

    def test_anchor_table_contract(self) -> None:
        rows = anchor_rows(self.runs)
        self.assertEqual(len(rows), 15)
        self.assertEqual({row["variant"] for row in rows}, {"basic", "cycle", "costless"})
        self.assertTrue(all(math.isfinite(row["w1_choice_points"]) for row in rows))

    def test_variation_table_contract(self) -> None:
        rows = variation_rows(self.runs)
        self.assertEqual(len(rows), 38)
        self.assertEqual(
            {row["axis"] for row in rows},
            {"instruction_wording", "response_format", "temperature", "persona_format"},
        )

    def test_cluster_bootstrap_is_reproducible(self) -> None:
        sample = self.runs[:5]
        statistic = lambda runs: sum(run.mean_choice for run in runs) / len(runs)
        self.assertEqual(
            cluster_bootstrap_ci(sample, statistic, replicates=100, seed=7),
            cluster_bootstrap_ci(sample, statistic, replicates=100, seed=7),
        )


if __name__ == "__main__":
    unittest.main()
