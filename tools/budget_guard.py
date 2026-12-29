#!/usr/bin/env python3
"""Budget gate: every job carries a step and cost ceiling, enforced by code.

State lives in a JSON ledger file (default: budget_state.json next to this script).
Before a step: `check` (refuses when the step would exceed the budget).
After a step:  `charge` (records actual consumption).

Usage:
  python3 budget_guard.py --state s.json init --max-steps 40 --max-cost 5.0
  python3 budget_guard.py --state s.json check --est-steps 1 --est-cost 0.2
  python3 budget_guard.py --state s.json charge --steps 1 --cost 0.18 --label "draft"
Exit codes: 0 = within budget, 3 = over budget (stop and report), 1 = usage/IO error.
"""
import argparse
import json
import os
import sys

DEFAULT_STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "budget_state.json")


def load(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return None


def save(path, s):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default=DEFAULT_STATE)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("--max-steps", type=int, required=True); p.add_argument("--max-cost", type=float, required=True)
    p = sub.add_parser("check"); p.add_argument("--est-steps", type=int, default=1); p.add_argument("--est-cost", type=float, default=0.0)
    p = sub.add_parser("charge"); p.add_argument("--steps", type=int, default=1); p.add_argument("--cost", type=float, default=0.0); p.add_argument("--label", default="")
    a = ap.parse_args()

    if a.cmd == "init":
        s = {"max_steps": a.max_steps, "max_cost": a.max_cost,
             "used_steps": 0, "used_cost": 0.0, "charges": []}
        save(a.state, s)
        print(f"budget_guard: budget set — {a.max_steps} steps / {a.max_cost} cost units")
        return 0

    s = load(a.state)
    if s is None:
        print("budget_guard: no budget state — run init first (no budget, no work)")
        return 1

    if a.cmd == "check":
        over_steps = s["used_steps"] + a.est_steps > s["max_steps"]
        over_cost = s["used_cost"] + a.est_cost > s["max_cost"]
        print(f"budget_guard: used {s['used_steps']}/{s['max_steps']} steps, "
              f"{s['used_cost']:.4f}/{s['max_cost']} cost; this step est. "
              f"{a.est_steps} steps / {a.est_cost}")
        if over_steps or over_cost:
            print("budget_guard: OVER BUDGET — stop and report")
            return 3
        return 0

    if a.cmd == "charge":
        s["used_steps"] += a.steps
        s["used_cost"] = round(s["used_cost"] + a.cost, 6)
        s["charges"].append({"steps": a.steps, "cost": a.cost, "label": a.label})
        save(a.state, s)
        print(f"budget_guard: charged. used {s['used_steps']}/{s['max_steps']} steps, "
              f"{s['used_cost']:.4f}/{s['max_cost']} cost")
        if s["used_steps"] > s["max_steps"] or s["used_cost"] > s["max_cost"]:
            print("budget_guard: budget now exceeded — stop and report")
            return 3
        return 0


if __name__ == "__main__":
    sys.exit(main())
