# SubnetProof pitch

**Track:** 2026 Bittensor Global Hackathon, Track 2: Developer Tools &
Infrastructure (evaluation tools).

## Problem

Application developers consuming Bittensor subnet inference cannot easily
prove what a miner endpoint actually returned. Responses drift, fields go
missing, confidence values escape their range, latency spikes, and the
same prompt returns different answers across samples. Validators score
miners for emissions; builders need their own evidence before shipping on
top of a subnet.

## Solution

SubnetProof is a deterministic verification tool for subnet miner
responses. It samples an endpoint repeatedly, runs six evidence-first
checks (schema, field completeness, numeric range, cross-sample
consistency, latency budget, error rate), and emits a SHA-256-anchored
receipt (JSON + HTML) that anyone can recompute offline. A `diff`
command compares receipts across runs, so a miner upgrade that silently
breaks its contract shows up as a verdict flip, not a surprise.

## Why it fits Track 2

Track 2 rewards evaluation tools, testing frameworks, and monitoring.
SubnetProof is exactly that layer for subnet consumers: zero-dependency,
offline-reproducible in mock mode, with a read-only HTTP adapter for real
gateways. The claim-check methodology (expected vs. actual vs. evidence)
comes from the author's VerifyGate work on AI API verification, adapted
here to decentralized inference; all code in this repository is new.

## Evidence

- 16 unit tests green (checker behavior, mock determinism, receipt
  reproducibility, tamper detection, diffing).
- Fixture receipts: a clean PASS run (6/6) and a fault-injected FAIL run
  (3/6) with per-check evidence.
- Live report page rendered from a real receipt.

## Go-to-market sketch

Subnet teams add SubnetProof to CI as a release gate (exit code on FAIL);
gateway operators publish receipts as uptime/quality proof; application
developers run it before integrating a new subnet. The receipt format is
the wedge: a shared, verifiable quality artifact for the ecosystem.
