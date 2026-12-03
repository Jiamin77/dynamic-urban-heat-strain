import math
import unittest
from collections import Counter

from experiment import PATHS, run_path, summarize


class PilotTests(unittest.TestCase):
    def test_exposure_and_activity_are_matched(self):
        a, b = PATHS.values()
        hist = lambda path: Counter((stage.tr, stage.par, stage.posture, stage.wind_body) for stage in path for _ in range(stage.minutes))
        self.assertEqual(sum(s.minutes for s in a), 30)
        self.assertEqual(hist(a), hist(b))
        self.assertNotEqual(a, b)
        self.assertEqual([(s.minutes, s.par, s.posture) for s in a], [(s.minutes, s.par, s.posture) for s in b])

    def test_actual_model_runs_continuously(self):
        a, b = (run_path(route, stages, 70, 60) for route, stages in PATHS.items())
        self.assertEqual([r["minute"] for r in a], list(range(31)))
        self.assertEqual([a[i]["stage"] for i in (10, 11, 15, 16, 20, 21)], [1, 2, 2, 3, 3, 4])
        for name in ("head_core_c", "mean_skin_c"):
            self.assertEqual(a[0][name], b[0][name])
            self.assertTrue(all(math.isfinite(r[name]) for r in a + b))
        self.assertAlmostEqual(summarize(a)["mean_utci_c"], summarize(b)["mean_utci_c"])
        self.assertNotAlmostEqual(a[-1]["head_core_c"], b[-1]["head_core_c"], places=6)

    def test_step_must_divide_a_minute(self):
        with self.assertRaises(ValueError):
            run_path("any", next(iter(PATHS.values())), 70, 7)


if __name__ == "__main__":
    unittest.main()
