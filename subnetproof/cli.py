"""SubnetProof command line interface."""

import argparse
import json
import sys

from . import __version__
from .checkers import run_checkers
from .receipt import build_receipt, diff_receipts, verify_receipt
from .report import render_html
from .sources import HttpMiner, MockMiner

DEFAULT_PROMPT = "What is the capital of France?"


def _collect(source, prompt, count):
    samples = []
    for _ in range(count):
        try:
            samples.append(source.sample(prompt))
        except Exception as exc:  # a failed sample is evidence, not a crash
            samples.append({"error": f"{type(exc).__name__}: {exc}"})
    return samples


def cmd_run(args):
    if args.url:
        source = HttpMiner(args.url, timeout_s=args.timeout)
        target = args.url
    else:
        faults = [f.strip() for f in args.faults.split(",") if f.strip()]
        source = MockMiner(seed=args.seed, faults=faults)
        target = f"mock-miner(seed={args.seed}, faults={faults or 'none'})"
    samples = _collect(source, args.prompt, args.samples)
    checks = run_checkers(samples)
    receipt = build_receipt(target, args.prompt, samples, checks)
    text = json.dumps(receipt, indent=2, ensure_ascii=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    else:
        print(text)
    if args.html:
        with open(args.html, "w", encoding="utf-8") as fh:
            fh.write(render_html(receipt))
    print(
        f"subnetproof: verdict={receipt['verdict']} "
        f"checks={receipt['score']['passed']}/{receipt['score']['total']} "
        f"sha256={receipt['content_sha256'][:16]}...",
        file=sys.stderr,
    )
    return 0 if receipt["verdict"] == "PASS" else 1


def cmd_verify(args):
    with open(args.receipt, encoding="utf-8") as fh:
        receipt = json.load(fh)
    ok = verify_receipt(receipt)
    print("receipt intact" if ok else "receipt TAMPERED or malformed")
    return 0 if ok else 1


def cmd_diff(args):
    with open(args.before, encoding="utf-8") as fh:
        before = json.load(fh)
    with open(args.after, encoding="utf-8") as fh:
        after = json.load(fh)
    print(json.dumps(diff_receipts(before, after), indent=2, ensure_ascii=False))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="subnetproof",
        description="Deterministic verification for Bittensor subnet miner responses.",
    )
    parser.add_argument("--version", action="version", version=f"subnetproof {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="sample a target and produce a verification receipt")
    run.add_argument("--mock", action="store_true", help="use the deterministic mock miner (default)")
    run.add_argument("--url", help="real subnet gateway URL (read-only POST)")
    run.add_argument("--prompt", default=DEFAULT_PROMPT)
    run.add_argument("--samples", type=int, default=5)
    run.add_argument("--seed", type=int, default=42)
    run.add_argument(
        "--faults",
        default="",
        help="mock fault modes, comma-separated: missing_field,out_of_range,inconsistent,slow,error",
    )
    run.add_argument("--timeout", type=float, default=10.0)
    run.add_argument("--out", help="write receipt JSON to this path")
    run.add_argument("--html", help="also write an HTML report to this path")
    run.set_defaults(func=cmd_run)

    verify = sub.add_parser("verify", help="recompute a receipt's content hash")
    verify.add_argument("receipt")
    verify.set_defaults(func=cmd_verify)

    diff = sub.add_parser("diff", help="compare two receipts check by check")
    diff.add_argument("before")
    diff.add_argument("after")
    diff.set_defaults(func=cmd_diff)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
