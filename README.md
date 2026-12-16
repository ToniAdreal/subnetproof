# SubnetProof

Deterministic verification for Bittensor subnet miner responses.

SubnetProof samples a subnet miner endpoint repeatedly, runs a battery of
deterministic checks over the responses, and emits a hash-anchored
verification receipt (JSON + HTML report) that anyone can re-verify
offline. It is the evidence layer for decentralized inference: before you
trust a miner's answer, you can prove what it actually returned, how
consistent it was, and whether it stayed inside its contract.

Built for the **2026 Bittensor Global Hackathon, Track 2: Developer Tools
& Infrastructure** (evaluation tools / testing frameworks / monitoring).

## Why

Bittensor validators score miners, but application developers calling a
subnet gateway have no lightweight way to answer basic questions:

- Does this endpoint return well-formed responses every time?
- Does the same prompt produce the same answer across samples?
- Are confidence values inside their declared range?
- Is latency inside budget, and how often does the endpoint error?

SubnetProof turns those questions into reproducible checks with receipts:
every check records its expected value, actual value, and evidence detail,
and the whole receipt is anchored by a SHA-256 content hash.

## Quick start

Zero dependencies (Python 3.10+ standard library only), fully offline in
mock mode:

```bash
python -m subnetproof run --mock --out receipt.json --html report.html
python -m subnetproof verify receipt.json
```

Run against a real subnet gateway (read-only POST, no keys stored):

```bash
python -m subnetproof run --url https://your-gateway.example/infer --samples 10
```

Compare two runs (for example before and after a miner upgrade):

```bash
python -m subnetproof diff before.json after.json
```

Simulate faulty miners to see the checkers catch real failure shapes:

```bash
python -m subnetproof run --mock --faults missing_field,inconsistent,slow
```

## Checks

| Check | What it proves |
|---|---|
| `schema` | Every response body is a JSON object with correctly typed fields |
| `field_completeness` | Required fields (`miner_uid`, `subnet_netuid`, `answer`, `confidence`) are always present |
| `numeric_range` | Confidence values stay inside [0.0, 1.0] |
| `consistency` | The same prompt yields one distinct answer across samples |
| `latency` | Reported miner latency stays within a 500 ms budget |
| `error_rate` | No sample ends in a transport or endpoint error |

Checkers never crash on bad input: a malformed response becomes a failed
check with evidence, not an exception.

## Receipts

A receipt contains the target, prompt, every raw sample, every check
result, a score, a PASS/FAIL verdict, and `content_sha256` computed over
the canonical JSON of everything else. `subnetproof verify` recomputes
the hash, so a tampered receipt is detectable. Mock-mode runs are
byte-for-byte reproducible: the same seed and faults produce the identical
receipt, which the test suite asserts.

Sample receipts live in `fixtures/` (`receipt-pass.json`,
`receipt-fail.json`), and `docs/index.html` is a rendered report page
(GitHub Pages ready).

## Architecture

```
subnetproof/
  sources.py   MockMiner (deterministic, fault-injecting) + HttpMiner (read-only)
  checkers.py  six deterministic checkers, evidence-first results
  receipt.py   receipt assembly, SHA-256 anchoring, receipt diffing
  report.py    standalone HTML report renderer
  cli.py       run / verify / diff commands
tests/         unittest suite (checkers, mock determinism, receipt integrity)
```

## Tests

```bash
python -m unittest discover -s tests
```

16 tests cover checker behavior on good and faulty batches, mock
determinism, receipt reproducibility, tamper detection, and diffing.

## Scope and honesty notes

- New work for this hackathon: the sampling engine, checkers, receipt
  format, and report renderer were written during the event window. The
  claim-check methodology (expected vs. actual vs. evidence, recomputable
  receipts) is adapted from the author's prior VerifyGate verification
  work, disclosed here per hackathon rules; no VerifyGate code is reused.
- Mock mode is the default so judges can reproduce every result offline
  with no keys and no network. The HTTP adapter is read-only and stores
  no credentials.
- No subnet deployment, no on-chain transactions, no wallet required.
- AI assistance: this project was built with AI coding assistance
  (Muse). All claims in this README are backed by the test suite and
  the fixture receipts in this repository.

## Roadmap (post-checkpoint)

- Per-subnet response profiles (field contracts beyond the generic set)
- Percentile latency reporting (p50/p95) alongside the budget check
- CI mode: exit-code gating for miner release pipelines
- Signed receipts (ed25519) for third-party attestation

## License

MIT. See [LICENSE](LICENSE).
