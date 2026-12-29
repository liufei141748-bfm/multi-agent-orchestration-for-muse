#!/usr/bin/env python3
"""Shadow-review checker: verification layer 3 has a shape, and the shape is enforced.

A valid shadow review (JSON):
  - names producer and reviewer, and their vendors DIFFER (the producer never reviews itself)
  - verdict is exactly "pass" or "rework" — binary, no scores
  - every finding carries an evidence pointer (file/line/figure/source)
  - contains NO self-assessment score fields anywhere (scores are not evidence)

Usage:
  python3 review_check.py review.json
Exit codes: 0 = valid, 2 = invalid, 1 = usage/IO error.
"""
import json
import sys

SCORE_KEYS = {"score", "scores", "self_score", "rating", "grade", "points"}


def find_scores(obj, path="$"):
    hits = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k.lower() in SCORE_KEYS:
                hits.append(f"{path}.{k}")
            hits += find_scores(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits += find_scores(v, f"{path}[{i}]")
    return hits


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    try:
        r = json.load(open(sys.argv[1], encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"review_check: cannot read review: {e}")
        return 1
    problems = []
    for f in ("task_id", "producer_vendor", "reviewer_vendor", "verdict", "findings"):
        if f not in r:
            problems.append(f"missing field: {f}")
    if r.get("producer_vendor") and r.get("producer_vendor") == r.get("reviewer_vendor"):
        problems.append("producer and reviewer are the same vendor — the producer never reviews itself")
    if r.get("verdict") not in ("pass", "rework"):
        problems.append('verdict must be exactly "pass" or "rework" (binary, no scores)')
    findings = r.get("findings")
    if isinstance(findings, list):
        for i, fd in enumerate(findings):
            if not isinstance(fd, dict) or not fd.get("evidence"):
                problems.append(f"finding #{i + 1} has no evidence pointer")
    elif "findings" in r:
        problems.append("findings must be a list")
    for hit in find_scores(r):
        problems.append(f"self-assessment score field present: {hit} (scores are not evidence)")
    if problems:
        print("review_check: INVALID review:")
        for p in problems:
            print(f"  - {p}")
        return 2
    print(f"review_check: OK — task {r['task_id']} verdict={r['verdict']} "
          f"({r['reviewer_vendor']} reviewed {r['producer_vendor']}, "
          f"{len(findings)} finding(s), all with evidence)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
