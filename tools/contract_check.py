#!/usr/bin/env python3
"""Contract checker: no contract, no work — enforced.

Validates a task contract JSON against the fields the framework requires.
A worker should not start, and acceptance should not proceed, unless this passes.

Usage:
  python3 contract_check.py contract.json
Exit codes: 0 = valid, 2 = invalid (reasons printed), 1 = usage/IO error.
"""
import json
import sys

REQUIRED = ["task_id", "version", "goal", "hard_metrics",
            "budget", "stop_conditions", "delivery_format"]
BUDGET_REQUIRED = ["max_steps", "max_cost"]


def check(path):
    try:
        with open(path, encoding="utf-8") as f:
            c = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"contract_check: cannot read contract: {e}")
        return 1
    problems = []
    for field in REQUIRED:
        if field not in c or c[field] in ("", None, [], {}):
            problems.append(f"missing or empty: {field}")
    budget = c.get("budget")
    if isinstance(budget, dict):
        for field in BUDGET_REQUIRED:
            v = budget.get(field)
            if not isinstance(v, (int, float)) or v <= 0:
                problems.append(f"budget.{field} must be a positive number")
    elif "budget" in c:
        problems.append("budget must be an object with max_steps and max_cost")
    if problems:
        print("contract_check: INVALID contract:")
        for p in problems:
            print(f"  - {p}")
        return 2
    print(f"contract_check: OK — task {c['task_id']} contract v{c['version']} "
          f"(budget: {budget['max_steps']} steps / {budget['max_cost']} cost units)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(check(sys.argv[1]))
