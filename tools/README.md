# Reference tools

Minimal, dependency-free Python 3 implementations of the three gates the SKILL describes in words. They are deliberately small: adapt them, don't worship them.

| Tool | Gate it enforces | SKILL element |
|---|---|---|
| `contract_check.py` | No contract, no work: validates that a task contract JSON carries every required field (goal, hard metrics, budget, stop conditions, delivery format, version) | 2 · Contract binding |
| `budget_guard.py` | Budget gate: a per-job step/cost ledger; `check` refuses (exit 3) before a step that would exceed the ceiling, `charge` records actuals | 7 · Budget gates |
| `manifest_check.py` | Verification layer 1: every delivered artifact exists and its sha256 matches the delivery manifest; `--make` generates a manifest skeleton | 4 · Three-layer verification |
| `dispatch_ledger.py` | One authoritative registry for task state: dispatch registers the task immediately; a second active registration of the same task is refused (exit 2) | 6 · Externalized memory / hard problem: duplicate dispatch |
| `numeric_claim_check.py` | Flags every number in a report that does not trace to the source data file — where fabricated figures hide | 4 · numbers count only when traceable |
| `handover_digest.py` | Renders a handover digest from a small state JSON, so a fresh window picks up where the last stopped | 6 · Externalized memory |
| `review_check.py` | Enforces the shape of a shadow review: cross-vendor only, binary verdict, every finding carries evidence, no self-assessment scores | 4 · layer 3 (shadow review) |

## Tests

`tests/run_tests.py` exercises every tool on the happy path and on adversarial inputs (empty, malformed, wrong-type, extreme-value, tampered). House rule: a checker ships with adversarial samples or it does not ship. Run it after any change:

```bash
python3 tests/run_tests.py   # 30/30 passed
```

## Quick smoke test

```bash
cd tools
python3 contract_check.py ../examples/contract.json
python3 budget_guard.py --state /tmp/s.json init --max-steps 3 --max-cost 1.0
python3 budget_guard.py --state /tmp/s.json check --est-steps 1 --est-cost 0.2   # exit 0
python3 budget_guard.py --state /tmp/s.json charge --steps 3 --cost 0.9 --label draft
python3 budget_guard.py --state /tmp/s.json check --est-steps 1 --est-cost 0.2   # exit 3: over budget
mkdir -p /tmp/delivery && echo hello > /tmp/delivery/a.txt
python3 manifest_check.py --make /tmp/delivery a.txt > /tmp/manifest.json
python3 manifest_check.py /tmp/delivery /tmp/manifest.json
```

Exit-code convention across all three: `0` pass, `2` validation failed, `3` budget exceeded (budget_guard only), `1` usage/IO error. Wire them into your dispatch flow so a failing gate actually blocks the next step — a checker nobody runs is decoration.
