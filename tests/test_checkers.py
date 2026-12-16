import unittest

from subnetproof.checkers import (
    check_consistency,
    check_error_rate,
    check_field_completeness,
    check_latency,
    check_numeric_range,
    check_schema,
    run_checkers,
)
from subnetproof.sources import MockMiner


def good_sample(**overrides):
    body = {
        "miner_uid": 17,
        "subnet_netuid": 1,
        "prompt": "What is the capital of France?",
        "answer": "The capital of France is Paris.",
        "confidence": 0.9,
        "tokens": 9,
        "latency_ms": 120.0,
    }
    body.update(overrides)
    return {"status": 200, "body": body, "elapsed_ms": 5.0}


class TestCheckers(unittest.TestCase):
    def test_good_batch_passes_all(self):
        samples = [good_sample() for _ in range(5)]
        for result in run_checkers(samples):
            self.assertTrue(result["passed"], result)

    def test_schema_flags_wrong_types(self):
        result = check_schema([good_sample(answer=123)])
        self.assertFalse(result["passed"])

    def test_schema_never_raises_on_garbage(self):
        result = check_schema([{"body": "not-a-dict"}, {"body": None}, {}])
        self.assertFalse(result["passed"])

    def test_missing_field_fails_completeness(self):
        sample = good_sample()
        del sample["body"]["confidence"]
        result = check_field_completeness([sample])
        self.assertFalse(result["passed"])
        self.assertIn("confidence", result["detail"])

    def test_out_of_range_confidence_fails(self):
        result = check_numeric_range([good_sample(confidence=1.42)])
        self.assertFalse(result["passed"])

    def test_inconsistent_answers_fail(self):
        samples = [good_sample(), good_sample(answer="The capital of France is Lyon.")]
        result = check_consistency(samples)
        self.assertFalse(result["passed"])
        self.assertEqual(result["actual"], "2 distinct answer(s)")

    def test_slow_sample_fails_latency(self):
        result = check_latency([good_sample(latency_ms=1500.0)])
        self.assertFalse(result["passed"])

    def test_error_sample_fails_error_rate(self):
        result = check_error_rate([good_sample(), {"error": "boom"}])
        self.assertFalse(result["passed"])


class TestMockMiner(unittest.TestCase):
    def test_mock_is_deterministic(self):
        a = MockMiner(seed=7)
        b = MockMiner(seed=7)
        self.assertEqual(
            [a.sample("p")["body"] for _ in range(3)],
            [b.sample("p")["body"] for _ in range(3)],
        )

    def test_mock_faults_trigger_checkers(self):
        miner = MockMiner(seed=1, faults=("missing_field", "inconsistent"))
        samples = [miner.sample("p") for _ in range(4)]
        results = {r["name"]: r for r in run_checkers(samples)}
        self.assertFalse(results["field_completeness"]["passed"])
        self.assertFalse(results["consistency"]["passed"])


if __name__ == "__main__":
    unittest.main()
