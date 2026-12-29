#!/usr/bin/env python3
"""Numeric claim check: numbers count only when traceable to a source.

Scans a report for numeric claims and flags every number that does not appear
in the source data file. It cannot prove a number is right — it proves which
numbers have no source at all, which is where fabricated figures hide.

Sources file: a JSON list of allowed values, e.g. [12.5, 300, 0.98],
or an object whose numeric leaf values are collected.

Usage:
  python3 numeric_claim_check.py report.md sources.json [--tolerance 0.01]
Exit codes: 0 = every number traced, 2 = untraced numbers found, 1 = usage/IO error.
"""
import argparse
import json
import re
import sys

NUM = re.compile(r"-?\d+(?:\.\d+)?")


def collect_numbers(obj, out):
    if isinstance(obj, (int, float)):
        out.append(float(obj))
    elif isinstance(obj, list):
        for v in obj:
            collect_numbers(v, out)
    elif isinstance(obj, dict):
        for v in obj.values():
            collect_numbers(v, out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("sources")
    ap.add_argument("--tolerance", type=float, default=0.01,
                    help="relative tolerance for a match (default 1%%)")
    a = ap.parse_args()
    try:
        text = open(a.report, encoding="utf-8").read()
        src = json.load(open(a.sources, encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"numeric_claim_check: cannot read inputs: {e}")
        return 1
    allowed = []
    collect_numbers(src, allowed)

    def traced(v):
        return any(abs(v - s) <= max(1e-9, abs(s) * a.tolerance) for s in allowed)

    untraced = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in NUM.finditer(line):
            v = float(m.group())
            if not traced(v):
                untraced.append((i, m.group()))
    if untraced:
        print("numeric_claim_check: UNTRACED numbers (no matching source value):")
        for ln, raw in untraced:
            print(f"  line {ln}: {raw}")
        print("numeric_claim_check: FAILED — recompute or cite a source before publishing.")
        return 2
    print("numeric_claim_check: OK — every number in the report traces to the source data.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
