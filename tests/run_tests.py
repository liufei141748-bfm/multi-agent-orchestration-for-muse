#!/usr/bin/env python3
"""Adversarial self-tests for the reference tools.

House rule: a checker ships with adversarial samples or it does not ship.
Each tool is exercised on the happy path AND on the five adversarial classes:
empty, malformed, wrong-type, extreme-value, and tampered inputs.

Usage: python3 tests/run_tests.py   (exit 0 = all pass)
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
RESULTS = []


def run(tool, *args):
    return subprocess.run([sys.executable, os.path.join(TOOLS, tool), *args],
                          capture_output=True, text=True)


def expect(name, proc, code):
    ok = proc.returncode == code
    RESULTS.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name} (exit {proc.returncode}, want {code})")
    if not ok:
        print(proc.stdout + proc.stderr)


def write(path, content):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def main():
    tmp = tempfile.mkdtemp()

    # --- contract_check ---
    good = os.path.join(ROOT, "examples", "contract.json")
    expect("contract: valid sample passes", run("contract_check.py", good), 0)
    empty = write(os.path.join(tmp, "empty.json"), "")
    expect("contract: empty file rejected", run("contract_check.py", empty), 1)
    broken = write(os.path.join(tmp, "broken.json"), "{not json")
    expect("contract: malformed JSON rejected", run("contract_check.py", broken), 1)
    missing = write(os.path.join(tmp, "missing.json"), json.dumps({"task_id": "x"}))
    expect("contract: missing fields rejected", run("contract_check.py", missing), 2)
    wrongtype = write(os.path.join(tmp, "wt.json"), json.dumps(
        {"task_id": "x", "version": "1", "goal": "g", "hard_metrics": ["m"],
         "budget": "lots", "stop_conditions": ["s"], "delivery_format": "f"}))
    expect("contract: wrong-type budget rejected", run("contract_check.py", wrongtype), 2)
    neg = write(os.path.join(tmp, "neg.json"), json.dumps(
        {"task_id": "x", "version": "1", "goal": "g", "hard_metrics": ["m"],
         "budget": {"max_steps": -5, "max_cost": 0}, "stop_conditions": ["s"],
         "delivery_format": "f"}))
    expect("contract: non-positive budget rejected", run("contract_check.py", neg), 2)

    # --- budget_guard ---
    state = os.path.join(tmp, "s.json")
    expect("budget: init", run("budget_guard.py", "--state", state, "init",
                                "--max-steps", "2", "--max-cost", "1.0"), 0)
    expect("budget: within budget passes", run("budget_guard.py", "--state", state,
                                                "check", "--est-steps", "1", "--est-cost", "0.5"), 0)
    expect("budget: extreme estimate refused", run("budget_guard.py", "--state", state,
                                                     "check", "--est-steps", "999999", "--est-cost", "1e9"), 3)
    expect("budget: charge records", run("budget_guard.py", "--state", state,
                                          "charge", "--steps", "2", "--cost", "1.0"), 0)
    expect("budget: full budget refuses next step", run("budget_guard.py", "--state", state,
                                                          "check", "--est-steps", "1", "--est-cost", "0.1"), 3)
    expect("budget: no state refuses", run("budget_guard.py", "--state",
                                             os.path.join(tmp, "nope.json"), "check"), 1)

    # --- manifest_check ---
    d = os.path.join(tmp, "delivery"); os.makedirs(d)
    write(os.path.join(d, "a.txt"), "hello")
    mk = run("manifest_check.py", "--make", d, "a.txt")
    man = write(os.path.join(tmp, "m.json"), mk.stdout)
    expect("manifest: intact delivery passes", run("manifest_check.py", d, man), 0)
    write(os.path.join(d, "a.txt"), "tampered")
    expect("manifest: tampered file blocked", run("manifest_check.py", d, man), 2)
    ghost = write(os.path.join(tmp, "g.json"), json.dumps(
        {"artifacts": [{"file": "ghost.txt", "sha256": "0" * 64}]}))
    expect("manifest: missing file blocked", run("manifest_check.py", d, ghost), 2)
    badman = write(os.path.join(tmp, "bm.json"), "[]")
    expect("manifest: wrong-type manifest blocked", run("manifest_check.py", d, badman), 2)

    # --- dispatch_ledger ---
    led = os.path.join(tmp, "l.json")
    expect("ledger: register", run("dispatch_ledger.py", "--ledger", led, "register",
                                    "--task", "T1", "--worker", "w1"), 0)
    expect("ledger: duplicate active refused", run("dispatch_ledger.py", "--ledger", led,
                                                     "register", "--task", "T1", "--worker", "w2"), 2)
    expect("ledger: close", run("dispatch_ledger.py", "--ledger", led, "close", "--task", "T1"), 0)
    expect("ledger: re-register after close", run("dispatch_ledger.py", "--ledger", led,
                                                    "register", "--task", "T1", "--worker", "w2"), 0)
    expect("ledger: close unknown refused", run("dispatch_ledger.py", "--ledger", led,
                                                  "close", "--task", "ZZZ"), 2)

    # --- numeric_claim_check ---
    src = write(os.path.join(tmp, "src.json"), "[12.5, 300]")
    clean = write(os.path.join(tmp, "clean.md"), "Cost 12.5 over 300 runs.")
    expect("numeric: traced numbers pass", run("numeric_claim_check.py", clean, src), 0)
    dirty = write(os.path.join(tmp, "dirty.md"), "Cost 12.5, plus a fee of 999.")
    expect("numeric: fabricated number flagged", run("numeric_claim_check.py", dirty, src), 2)
    nansrc = write(os.path.join(tmp, "nan.json"), "[NaN]")
    expect("numeric: NaN source never traces", run("numeric_claim_check.py", clean, nansrc), 2)

    # --- review_check ---
    good_rev = os.path.join(ROOT, "examples", "review.json")
    expect("review: valid cross-vendor review passes", run("review_check.py", good_rev), 0)
    selfrev = write(os.path.join(tmp, "self.json"), json.dumps(
        {"task_id": "x", "producer_vendor": "a", "reviewer_vendor": "a",
         "verdict": "pass", "findings": []}))
    expect("review: self-review rejected", run("review_check.py", selfrev), 2)
    scored = write(os.path.join(tmp, "scored.json"), json.dumps(
        {"task_id": "x", "producer_vendor": "a", "reviewer_vendor": "b",
         "verdict": "pass", "score": 95, "findings": []}))
    expect("review: self-score rejected", run("review_check.py", scored), 2)
    noev = write(os.path.join(tmp, "noev.json"), json.dumps(
        {"task_id": "x", "producer_vendor": "a", "reviewer_vendor": "b",
         "verdict": "rework", "findings": [{"finding": "bad"}]}))
    expect("review: finding without evidence rejected", run("review_check.py", noev), 2)

    # --- handover_digest ---
    hs = write(os.path.join(tmp, "hs.json"), json.dumps(
        {"date": "2026-01-01", "state_line": "ok", "decisions": [], "open_items": [],
         "closed_today": [], "anomalies": []}))
    expect("handover: renders from state", run("handover_digest.py", hs), 0)
    expect("handover: malformed state rejected", run("handover_digest.py", broken), 1)

    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
