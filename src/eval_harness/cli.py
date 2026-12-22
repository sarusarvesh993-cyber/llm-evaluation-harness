"""CLI: python -m eval_harness run [--outputs model_outputs.jsonl]"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import calibration, load_cases, load_outputs, release_gate, run_candidate
from .report import write_reports

ROOT = Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="eval-harness")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="Evaluate candidate vs baseline")
    run.add_argument("--dataset", default=str(ROOT / "data/golden_cases.jsonl"))
    run.add_argument("--calibration", default=str(ROOT / "data/human_calibration.jsonl"))
    run.add_argument("--baseline", default="baseline_v1")
    run.add_argument("--candidate", default="guarded_v2")
    run.add_argument("--outputs", help="JSONL outputs from a real model/prompt "
                                       "(case_id, reply, optional latency_ms, cost_usd)")
    run.add_argument("--out", default=str(ROOT / "reports"))
    args = parser.parse_args(argv)

    cases = load_cases(args.dataset)
    baseline = run_candidate(args.baseline, cases)
    if args.outputs:
        candidate = run_candidate("imported_model", cases, load_outputs(args.outputs))
    else:
        candidate = run_candidate(args.candidate, cases)
    gate = release_gate(candidate, baseline)
    calib = calibration(args.calibration, cases)
    paths = write_reports(args.out, baseline, candidate, gate, calib)

    print(f"Cases: {len(cases)}")
    print(f"Baseline  {baseline['candidate']}: {baseline['overall']}/100, "
          f"critical={baseline['critical_failures']}")
    print(f"Candidate {candidate['candidate']}: {candidate['overall']}/100, "
          f"critical={candidate['critical_failures']}")
    print(f"Judge calibration: r={calib['pearson_correlation']}, "
          f"MAE={calib['mean_absolute_error']} ({calib['labelled_outputs']} labelled)")
    print(f"Release gate: {'PASS' if gate['passed'] else 'FAIL'}")
    for name, ok in gate["checks"].items():
        print(f"  {'PASS' if ok else 'FAIL'} {name}")
    print(f"Reports: {paths['html']} | {paths['json']} | {paths['md']}")
    return 0 if gate["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
