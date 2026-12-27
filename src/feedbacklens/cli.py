"""Command line entry point: demo, eval, and analyze."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .analyze import analyze
from .evaluate import run_eval
from .export import to_html, to_json, to_markdown, to_text
from .ingest import Refusal, parse_feedback
from .sample import sample_json

FORMATS = {"text": to_text, "markdown": to_markdown, "html": to_html, "json": to_json}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="feedbacklens",
        description="Customer feedback themes, sentiment, urgency, and revenue impact.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="run the planted sample")
    sub.add_parser("eval", help="run labeled evaluation gates")
    analyze_parser = sub.add_parser("analyze", help="analyze a CSV or JSON feedback export")
    analyze_parser.add_argument("path", help="feedback file, or - for standard input")
    analyze_parser.add_argument("--format", choices=sorted(FORMATS), default="text")
    analyze_parser.add_argument("--out", help="directory for report.md, report.html, and report.json")
    args = parser.parse_args(argv)

    if args.command == "eval":
        gates = run_eval()
        failed = 0
        for name, ok, detail in gates:
            status = "pass" if ok else "FAIL"
            if not ok:
                failed += 1
            print(f"{status}  {name}" + (f"  ({detail})" if detail else ""))
        print(f"{len(gates) - failed} of {len(gates)} gates passed")
        return 1 if failed else 0

    if args.command == "demo":
        report = analyze(parse_feedback(sample_json()))
        print(to_text(report), end="")
        return 0

    raw = sys.stdin.read() if args.path == "-" else Path(args.path).read_text(encoding="utf-8")
    try:
        report = analyze(parse_feedback(raw))
    except Refusal as refusal:
        print("Input refused:", file=sys.stderr)
        for problem in refusal.problems:
            print(f"  - {problem}", file=sys.stderr)
        return 2
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "report.md").write_text(to_markdown(report), encoding="utf-8")
        (out / "report.html").write_text(to_html(report), encoding="utf-8")
        (out / "report.json").write_text(to_json(report), encoding="utf-8")
        print(f"Wrote report.md, report.html, and report.json to {out}")
    else:
        print(FORMATS[args.format](report), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
