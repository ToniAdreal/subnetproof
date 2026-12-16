"""Response sources: deterministic mock miner and read-only HTTP endpoint."""

import json
import random
import time
import urllib.request


class MockMiner:
    """Deterministic mock of a subnet miner endpoint.

    Produces the same response sequence for the same seed, so verification
    runs are reproducible offline. Fault modes simulate the failure shapes
    real miners exhibit: missing fields, out-of-range values, inconsistent
    answers, slow responses, and hard errors.
    """

    def __init__(self, seed=42, faults=()):
        self._rng = random.Random(seed)
        self._faults = set(faults)
        self._calls = 0

    def sample(self, prompt):
        self._calls += 1
        if "error" in self._faults and self._calls % 3 == 0:
            raise ConnectionError("mock miner: simulated endpoint error")
        latency_ms = round(self._rng.uniform(40, 180), 2)
        if "slow" in self._faults:
            latency_ms = round(self._rng.uniform(900, 1600), 2)
        answer = "The capital of France is Paris."
        if "inconsistent" in self._faults and self._calls % 2 == 0:
            answer = "The capital of France is Lyon."
        body = {
            "miner_uid": 17,
            "subnet_netuid": 1,
            "prompt": prompt,
            "answer": answer,
            "confidence": round(self._rng.uniform(0.82, 0.97), 4),
            "tokens": 9,
            "latency_ms": latency_ms,
        }
        if "missing_field" in self._faults:
            body.pop("confidence", None)
        if "out_of_range" in self._faults:
            body["confidence"] = 1.42
        # Simulated elapsed time equals the reported latency so mock runs
        # are byte-for-byte reproducible.
        return {"status": 200, "body": body, "elapsed_ms": latency_ms}


class HttpMiner:
    """Read-only HTTP adapter for a real subnet gateway endpoint.

    Sends a JSON POST {"prompt": ...} and expects a JSON object back.
    No credentials are embedded; pass headers explicitly if a gateway
    needs them. Only used when the operator opts in with --url.
    """

    def __init__(self, url, timeout_s=10.0, headers=None):
        self._url = url
        self._timeout_s = timeout_s
        self._headers = headers or {}

    def sample(self, prompt):
        payload = json.dumps({"prompt": prompt}).encode("utf-8")
        request = urllib.request.Request(
            self._url,
            data=payload,
            headers={"Content-Type": "application/json", **self._headers},
            method="POST",
        )
        started = time.perf_counter()
        with urllib.request.urlopen(request, timeout=self._timeout_s) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            status = resp.status
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        return {"status": status, "body": body, "elapsed_ms": elapsed_ms}
