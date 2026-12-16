import copy
import unittest

from subnetproof.checkers import run_checkers
from subnetproof.receipt import build_receipt, diff_receipts, verify_receipt
from subnetproof.report import render_html
from subnetproof.sources import MockMiner


def make_receipt(faults=()):
    miner = MockMiner(seed=42, faults=faults)
    samples = []
    for _ in range(5):
        try:
            samples.append(miner.sample("What is the capital of France?"))
        except Exception as exc:
            samples.append({"error": str(exc)})
    return build_receipt("mock", "What is the capital of France?", samples, run_checkers(samples))


class TestReceipt(unittest.TestCase):
    def test_receipt_is_reproducible(self):
        self.assertEqual(make_receipt(), make_receipt())

    def test_receipt_verifies(self):
        self.assertTrue(verify_receipt(make_receipt()))

    def test_tampered_receipt_fails(self):
        receipt = make_receipt()
        receipt["verdict"] = "PASS" if receipt["verdict"] == "FAIL" else "FAIL"
        self.assertFalse(verify_receipt(receipt))

    def test_faulty_run_fails_verdict(self):
        receipt = make_receipt(faults=("out_of_range",))
        self.assertEqual(receipt["verdict"], "FAIL")

    def test_diff_reports_verdict_flip(self):
        before = make_receipt()
        after = make_receipt(faults=("slow",))
        diff = diff_receipts(before, after)
        self.assertEqual(diff["verdict_before"], "PASS")
        self.assertEqual(diff["verdict_after"], "FAIL")
        flipped = [c for c in diff["changes"] if c["change"] == "verdict_flip"]
        self.assertTrue(any(c["check"] == "latency" for c in flipped))

    def test_html_report_renders(self):
        page = render_html(make_receipt())
        self.assertIn("SubnetProof verification receipt", page)
        self.assertIn("field_completeness", page)


if __name__ == "__main__":
    unittest.main()
