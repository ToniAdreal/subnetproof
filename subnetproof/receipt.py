"""Verification receipts: reproducible, hash-anchored run evidence."""

import hashlib
import json


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def build_receipt(target, prompt, samples, checks):
    """Assemble a receipt whose content hash covers everything except itself.

    The receipt is deterministic for deterministic inputs: the same fixture
    run twice yields byte-identical receipts (wall-clock fields are kept
    outside the hashed payload under "run_meta").
    """
    passed = sum(1 for c in checks if c["passed"])
    payload = {
        "tool": "subnetproof",
        "receipt_version": 1,
        "target": target,
        "prompt": prompt,
        "samples": samples,
        "checks": checks,
        "score": {"passed": passed, "total": len(checks)},
        "verdict": "PASS" if passed == len(checks) else "FAIL",
    }
    digest = hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()
    receipt = dict(payload)
    receipt["content_sha256"] = digest
    return receipt


def verify_receipt(receipt):
    """Recompute the content hash; True when the receipt is intact."""
    stored = receipt.get("content_sha256")
    if not stored:
        return False
    payload = {k: v for k, v in receipt.items() if k != "content_sha256"}
    digest = hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()
    return digest == stored


def diff_receipts(before, after):
    """Field-level comparison of two receipts' check outcomes."""
    before_checks = {c["name"]: c for c in before.get("checks", [])}
    after_checks = {c["name"]: c for c in after.get("checks", [])}
    changes = []
    for name in sorted(set(before_checks) | set(after_checks)):
        b = before_checks.get(name)
        a = after_checks.get(name)
        if b is None or a is None:
            changes.append({"check": name, "change": "added_or_removed"})
        elif b["passed"] != a["passed"]:
            changes.append(
                {
                    "check": name,
                    "change": "verdict_flip",
                    "before": "PASS" if b["passed"] else "FAIL",
                    "after": "PASS" if a["passed"] else "FAIL",
                }
            )
    return {
        "verdict_before": before.get("verdict"),
        "verdict_after": after.get("verdict"),
        "score_before": before.get("score"),
        "score_after": after.get("score"),
        "changes": changes,
    }
