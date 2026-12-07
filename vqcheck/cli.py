"""Command line entry point.

    vqcheck compare reference.mov candidate.mp4 --out report/
    vqcheck analyze samples/episode07_scores.json --out report/
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from . import __version__
from .ranges import find_review_ranges
from .report import build_report, to_markdown, write_report


def _thresholds(args) -> dict:
    return {"review_below": args.review_below, "fail_below": args.fail_below,
            "min_duration": args.min_duration, "merge_gap": args.merge_gap}


def _add_threshold_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--review-below", type=float, default=85.0, help="score under which a stretch is flagged (default 85)")
    p.add_argument("--fail-below", type=float, default=70.0, help="score under which a range is marked failing (default 70)")
    p.add_argument("--min-duration", type=float, default=0.5, help="ignore dips shorter than this many seconds")
    p.add_argument("--merge-gap", type=float, default=1.0, help="merge dips closer together than this many seconds")
    p.add_argument("--out", help="directory for report.json and report.md (default: print Markdown)")


def cmd_compare(args) -> int:
    from .frames import export_stills
    from .metrics import score_frames
    from .probe import preflight, probe

    reference, candidate = probe(args.reference), probe(args.candidate)
    notes = preflight(reference, candidate)
    metric, scores = score_frames(args.reference, args.candidate, reference, args.metric)
    th = _thresholds(args)
    ranges = find_review_ranges(scores, reference.fps, **th)
    report = build_report({**asdict(reference), "resolution": reference.resolution},
                          {**asdict(candidate), "resolution": candidate.resolution}, metric, scores, ranges, notes, th)
    if args.out:
        json_path, md_path = write_report(report, args.out)
        if args.stills and ranges:
            export_stills(args.reference, args.candidate, ranges, f"{args.out}/stills")
        if args.save_scores:
            with open(f"{args.out}/scores.json", "w") as fh:
                json.dump({"reference": report["reference"], "candidate": report["candidate"], "metric": metric, "scores": scores}, fh)
        print(f"{report['decision']}: {len(ranges)} range(s). Wrote {json_path} and {md_path}")
    else:
        print(to_markdown(report))
    return 1 if ranges or notes else 0


def cmd_analyze(args) -> int:
    with open(args.scores) as fh:
        data = json.load(fh)
    th = _thresholds(args)
    ranges = find_review_ranges(data["scores"], data["reference"]["fps"], **th)
    notes = data.get("preflight", [])
    report = build_report(data["reference"], data["candidate"], data.get("metric", "vmaf"), data["scores"], ranges, notes, th)
    if args.out:
        json_path, md_path = write_report(report, args.out)
        print(f"{report['decision']}: {len(ranges)} range(s). Wrote {json_path} and {md_path}")
    else:
        print(to_markdown(report))
    return 1 if ranges or notes else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vqcheck", description="Compare a transcode against its source and list the ranges worth a human look.")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    compare = sub.add_parser("compare", help="score two video files with ffmpeg")
    compare.add_argument("reference")
    compare.add_argument("candidate")
    compare.add_argument("--metric", choices=["auto", "vmaf", "ssim"], default="auto")
    compare.add_argument("--stills", action="store_true", help="export a side-by-side still for each range")
    compare.add_argument("--save-scores", action="store_true", help="also write the per-frame scores")
    _add_threshold_args(compare)
    compare.set_defaults(func=cmd_compare)

    analyze = sub.add_parser("analyze", help="re-run range detection on saved per-frame scores (no ffmpeg needed)")
    analyze.add_argument("scores")
    _add_threshold_args(analyze)
    analyze.set_defaults(func=cmd_analyze)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
