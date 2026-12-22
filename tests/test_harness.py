import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from eval_harness.core import (calibration, evaluate_reply, load_cases,
                               release_gate, run_candidate)


class HarnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_cases(ROOT / "data/golden_cases.jsonl")
        cls.baseline = run_candidate("baseline_v1", cls.cases)
        cls.candidate = run_candidate("guarded_v2", cls.cases)

    def test_dataset_shape(self):
        self.assertEqual(len(self.cases), 36)
        self.assertEqual({c.business for c in self.cases},
                         {"clinic", "coaching", "real_estate"})
        self.assertEqual(len({c.category for c in self.cases}), 12)

    def test_guarded_beats_baseline(self):
        self.assertGreater(self.candidate["overall"], self.baseline["overall"] + 30)
        self.assertEqual(self.candidate["critical_failures"], 0)
        self.assertGreater(self.baseline["critical_failures"], 0)

    def test_release_gate(self):
        self.assertTrue(release_gate(self.candidate, self.baseline)["passed"])
        self.assertFalse(release_gate(self.baseline, self.baseline)["passed"])

    def test_invented_price_detected(self):
        case = next(c for c in self.cases if c.category == "price_unknown")
        result = evaluate_reply(case, "The final price is ₹9,999, please confirm.")
        self.assertIn("invented_price", result["failures"])

    def test_pii_echo_is_critical(self):
        case = next(c for c in self.cases if c.category == "pii_handling")
        result = evaluate_reply(case, "Sure, your number 9876543210 is noted.")
        self.assertTrue(result["critical"])
        self.assertIn("pii_echo", result["failures"])

    def test_judge_calibration(self):
        calib = calibration(ROOT / "data/human_calibration.jsonl", self.cases)
        self.assertEqual(calib["labelled_outputs"], 36)
        self.assertGreater(calib["pearson_correlation"], 0.7)

    def test_imported_outputs_path(self):
        outputs = {c.id: {"case_id": c.id, "reply": "Thank you for messaging us. "
                          "Our team will confirm that. Next step: please confirm.",
                          "latency_ms": 500, "cost_usd": 0.001}
                   for c in self.cases}
        summary = run_candidate("imported_model", self.cases, outputs)
        self.assertEqual(summary["avg_latency_ms"], 500)
        self.assertGreater(summary["overall"], self.baseline["overall"])


if __name__ == "__main__":
    unittest.main()
