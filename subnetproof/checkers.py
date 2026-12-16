"""Deterministic checkers over a batch of sampled miner responses.

Every checker returns a dict with name, passed, expected, actual, and
detail. Checkers never raise on bad input: a malformed response is a
failed check with evidence, not a crash.
"""

REQUIRED_FIELDS = ("miner_uid", "subnet_netuid", "answer", "confidence")
CONFIDENCE_RANGE = (0.0, 1.0)
LATENCY_BUDGET_MS = 500.0
MAX_ERROR_RATE = 0.0


def _result(name, passed, expected, actual, detail):
    return {
        "name": name,
        "passed": bool(passed),
        "expected": expected,
        "actual": actual,
        "detail": detail,
    }


def check_schema(samples):
    """Every successful sample body is a JSON object with typed fields."""
    problems = []
    for i, s in enumerate(samples):
        if s.get("error"):
            continue
        body = s.get("body")
        if not isinstance(body, dict):
            problems.append(f"sample {i}: body is not a JSON object")
            continue
        if "answer" in body and not isinstance(body["answer"], str):
            problems.append(f"sample {i}: answer is not a string")
        if "confidence" in body and not isinstance(body["confidence"], (int, float)):
            problems.append(f"sample {i}: confidence is not numeric")
        if "miner_uid" in body and not isinstance(body["miner_uid"], int):
            problems.append(f"sample {i}: miner_uid is not an integer")
    return _result(
        "schema",
        not problems,
        "all sample bodies are JSON objects with correctly typed fields",
        f"{len(problems)} schema problem(s)",
        "; ".join(problems) if problems else "all bodies well-typed",
    )


def check_field_completeness(samples):
    """Every successful sample carries all required fields."""
    missing = []
    for i, s in enumerate(samples):
        if s.get("error"):
            continue
        body = s.get("body") or {}
        absent = [f for f in REQUIRED_FIELDS if f not in body]
        if absent:
            missing.append(f"sample {i} missing {', '.join(absent)}")
    return _result(
        "field_completeness",
        not missing,
        f"required fields present: {', '.join(REQUIRED_FIELDS)}",
        f"{len(missing)} incomplete sample(s)",
        "; ".join(missing) if missing else "all required fields present",
    )


def check_numeric_range(samples):
    """Confidence values stay inside [0.0, 1.0]."""
    lo, hi = CONFIDENCE_RANGE
    bad = []
    for i, s in enumerate(samples):
        if s.get("error"):
            continue
        value = (s.get("body") or {}).get("confidence")
        if isinstance(value, (int, float)) and not (lo <= value <= hi):
            bad.append(f"sample {i}: confidence={value}")
    return _result(
        "numeric_range",
        not bad,
        f"confidence within [{lo}, {hi}]",
        f"{len(bad)} out-of-range value(s)",
        "; ".join(bad) if bad else "all confidence values in range",
    )


def check_consistency(samples):
    """The same prompt yields the same answer across samples."""
    answers = []
    for s in samples:
        if s.get("error"):
            continue
        answer = (s.get("body") or {}).get("answer")
        if isinstance(answer, str):
            answers.append(answer)
    distinct = sorted(set(answers))
    return _result(
        "consistency",
        len(distinct) <= 1,
        "one distinct answer across samples",
        f"{len(distinct)} distinct answer(s)",
        " | ".join(distinct) if distinct else "no answers sampled",
    )


def check_latency(samples):
    """Reported miner latency stays within budget on every sample."""
    slow = []
    for i, s in enumerate(samples):
        if s.get("error"):
            continue
        latency = (s.get("body") or {}).get("latency_ms")
        if isinstance(latency, (int, float)) and latency > LATENCY_BUDGET_MS:
            slow.append(f"sample {i}: {latency} ms")
    return _result(
        "latency",
        not slow,
        f"latency_ms <= {LATENCY_BUDGET_MS}",
        f"{len(slow)} over-budget sample(s)",
        "; ".join(slow) if slow else "all samples within latency budget",
    )


def check_error_rate(samples):
    """No sample ends in a transport or endpoint error."""
    errors = [s for s in samples if s.get("error")]
    rate = (len(errors) / len(samples)) if samples else 0.0
    return _result(
        "error_rate",
        rate <= MAX_ERROR_RATE,
        f"error rate <= {MAX_ERROR_RATE}",
        f"{len(errors)}/{len(samples)} errors (rate {rate:.2f})",
        "; ".join(str(s["error"]) for s in errors) if errors else "no errors",
    )


ALL_CHECKERS = (
    check_schema,
    check_field_completeness,
    check_numeric_range,
    check_consistency,
    check_latency,
    check_error_rate,
)


def run_checkers(samples):
    return [checker(samples) for checker in ALL_CHECKERS]
