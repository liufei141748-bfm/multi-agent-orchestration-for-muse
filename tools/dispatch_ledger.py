#!/usr/bin/env python3
"""Dispatch ledger: one authoritative source for task state.

Duplicate dispatch and conflicting state start when two workers take the same
job, or a job is dispatched twice because nobody checked. This ledger is the
single registry: dispatch registers the task the moment it happens, and a
second active registration of the same task_id is refused.

Usage:
  python3 dispatch_ledger.py --ledger l.json register --task T1 --worker codex-a --contract-version 1
  python3 dispatch_ledger.py --ledger l.json register --task T1 --worker codex-b --contract-version 1   # exit 2: already active
  python3 dispatch_ledger.py --ledger l.json close --task T1 --outcome done
  python3 dispatch_ledger.py --ledger l.json list
Exit codes: 0 = ok, 2 = refused (duplicate active task / unknown task), 1 = usage/IO error.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone


def load(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {"tasks": {}}


def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default="dispatch_ledger.json")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("register"); p.add_argument("--task", required=True); p.add_argument("--worker", required=True); p.add_argument("--contract-version", default="")
    p = sub.add_parser("close"); p.add_argument("--task", required=True); p.add_argument("--outcome", default="done")
    sub.add_parser("list")
    a = ap.parse_args()
    data = load(a.ledger)
    tasks = data["tasks"]

    if a.cmd == "register":
        t = tasks.get(a.task)
        if t and t["status"] == "active":
            print(f"dispatch_ledger: REFUSED — task {a.task} is already active "
                  f"(worker {t['worker']}, since {t['registered_at']}). "
                  f"Check the ledger before dispatching.")
            return 2
        tasks[a.task] = {"worker": a.worker, "contract_version": a.contract_version,
                         "status": "active", "registered_at": now(), "closed_at": None, "outcome": None}
        save(a.ledger, data)
        print(f"dispatch_ledger: registered {a.task} -> {a.worker} (contract v{a.contract_version})")
        return 0
    if a.cmd == "close":
        t = tasks.get(a.task)
        if not t:
            print(f"dispatch_ledger: unknown task {a.task}")
            return 2
        t["status"] = "closed"; t["outcome"] = a.outcome; t["closed_at"] = now()
        save(a.ledger, data)
        print(f"dispatch_ledger: closed {a.task} ({a.outcome})")
        return 0
    if a.cmd == "list":
        if not tasks:
            print("dispatch_ledger: (empty)")
        for tid, t in tasks.items():
            print(f"  {tid}: {t['status']} worker={t['worker']} outcome={t['outcome']}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
