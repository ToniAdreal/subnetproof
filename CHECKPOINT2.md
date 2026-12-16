# Checkpoint 2 submission text (HackQuest, 2026 Bittensor Global Hackathon)

Project: SubnetProof
Track: Track 2 — Developer Tools & Infrastructure (evaluation tools)
Repository: https://github.com/ToniAdreal/subnetproof
Live report page: https://toniadreal.github.io/subnetproof/

## Prototype summary

SubnetProof is a deterministic verification tool for Bittensor subnet
miner responses. The Checkpoint 2 prototype is fully runnable offline
(Python 3.10+ standard library, zero dependencies):

- Sampling engine with two sources: a deterministic mock miner with
  fault injection (missing fields, out-of-range confidence, inconsistent
  answers, slow responses, endpoint errors) and a read-only HTTP adapter
  for real subnet gateways.
- Six deterministic checkers: schema, field completeness, numeric range,
  cross-sample consistency, latency budget, error rate. Checkers never
  crash on bad input; malformed responses become failed checks with
  evidence.
- Hash-anchored verification receipts (JSON + standalone HTML report).
  `subnetproof verify` recomputes the SHA-256 content hash; mock runs
  are byte-for-byte reproducible.
- Receipt diffing: compare two runs check by check to catch contract
  regressions after miner upgrades.

## Evidence

- Test suite: 16 tests green (`python -m unittest discover -s tests`),
  covering checker behavior, mock determinism, receipt reproducibility,
  tamper detection, and diffing.
- Fixture receipts in `fixtures/`: clean PASS (6/6) and fault-injected
  FAIL (3/6) with per-check expected/actual/detail evidence.
- Live HTML report rendered from a real receipt at the link above.

## Run it

```bash
python -m subnetproof run --mock --out receipt.json --html report.html
python -m subnetproof verify receipt.json
python -m subnetproof run --mock --faults missing_field,inconsistent,slow
python -m subnetproof diff fixtures/receipt-pass.json fixtures/receipt-fail.json
```

## Plan to final submission (Jan 11–12)

- Per-subnet response profiles and percentile latency reporting.
- Demo video (≤3 min): configure → sample → receipt → diff.
- Final README polish and HackQuest final submission with pitch (PITCH.md).

Disclosure: new code written during the hackathon window; the
claim-check methodology is adapted from the author's prior VerifyGate
verification work (no code reused). Built with AI coding assistance
(Muse). No wallet, no on-chain transactions, no subnet deployment.
