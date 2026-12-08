import unittest
from collections import Counter

from src.generate_scenarios import schedules
from src.run_simulation import Config, run_case, summarize


class DesignTests(unittest.TestCase):
    def test_schedule_balance(self):
        expected = {"sun": 30, "shade": 30}
        paths = schedules(60)
        self.assertEqual(len(paths), 6)
        for key in list(paths)[:4]:
            self.assertEqual(Counter(paths[key]), expected)
        self.assertEqual(paths["sun_then_shade"], paths["shade_then_sun"][::-1])
        self.assertEqual(
            sum(a != b for a, b in zip(paths["alternate_5"], paths["alternate_5"][1:])),
            11,
        )

    def test_exposure_recovery_and_water_integration(self):
        cfg = Config()
        rows = run_case("sun_then_shade", 70, 1.2, cfg)
        self.assertEqual(len(rows), 81)
        self.assertEqual(
            [rows[i]["phase"] for i in (0, 1, 60, 61, 80)],
            ["baseline", "exposure", "exposure", "recovery", "recovery"],
        )
        self.assertEqual(
            [rows[i]["state"] for i in (1, 30, 31, 60, 61)],
            ["sun", "sun", "shade", "shade", "recovery"],
        )
        self.assertAlmostEqual(
            rows[60]["cumulative_water_loss_g"],
            sum(r["interval_water_loss_g"] for r in rows[1:61]),
        )
        self.assertGreater(
            rows[80]["cumulative_water_loss_g"], rows[60]["cumulative_water_loss_g"]
        )
        self.assertAlmostEqual(summarize(rows, cfg)["mean_mrt_c"], 50)
        self.assertAlmostEqual(rows[0]["head_core_delta_c"], 0)

    def test_true_reversal_shares_initial_state_and_environment(self):
        cfg = Config(step_s=20)
        a, b = (
            run_case(key, 25, 2.0, cfg) for key in ("sun_then_shade", "shade_then_sun")
        )
        self.assertEqual(a[0]["head_core_c"], b[0]["head_core_c"])
        self.assertAlmostEqual(
            summarize(a, cfg)["mean_utci_c"], summarize(b, cfg)["mean_utci_c"]
        )
        self.assertNotAlmostEqual(
            summarize(a, cfg)["final_head_core_delta_c"],
            summarize(b, cfg)["final_head_core_delta_c"],
            places=5,
        )

    def test_invalid_config(self):
        for cfg in (Config(step_s=7), Config(duration_min=45)):
            with self.assertRaises(ValueError):
                run_case("sun_then_shade", 25, 2.0, cfg)


if __name__ == "__main__":
    unittest.main()
