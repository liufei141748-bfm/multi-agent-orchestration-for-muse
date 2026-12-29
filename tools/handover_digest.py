#!/usr/bin/env python3
"""Handover digest generator: windows rotate, memory does not.

Renders a handover digest (the format in templates/handover-digest.md) from a
small state JSON, so a fresh window can pick up exactly where the last one
stopped. State JSON shape:
  {"date": "2026-01-01", "state_line": "...", "decisions": ["..."],
   "open_items": ["..."], "closed_today": ["..."], "anomalies": ["..."]}

Usage:
  python3 handover_digest.py state.json [-o handover.md]   # default: stdout
"""
import argparse
import json
import sys


def section(title, items, empty="- "):
    lines = [f"## {title}"]
    lines += [f"- {i}" for i in items] if items else [empty]
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("state")
    ap.add_argument("-o", "--out")
    a = ap.parse_args()
    try:
        s = json.load(open(a.state, encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"handover_digest: cannot read state: {e}")
        return 1
    out = [f"# Handover Digest — {s.get('date', '')}", ""]
    out += section("Current state in one line", [s["state_line"]] if s.get("state_line") else [])
    out += [""] + section("Decisions in force (with dates)", s.get("decisions", []))
    out += [""] + section("Open items (item / owner / next step / blocker)", s.get("open_items", []))
    out += [""] + section("Closed today (task ID / deliverables / ledger entry)", s.get("closed_today", []))
    out += [""] + section("Anomalies and contradictions", s.get("anomalies", []), empty="- none")
    text = "\n".join(out) + "\n"
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
        print(f"handover_digest: wrote {a.out}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
