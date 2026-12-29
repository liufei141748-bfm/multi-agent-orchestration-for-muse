# Multi-Agent Orchestration for Muse

**Launching a fleet of agents is just the mould. This is the seams.**

Multi-window launchers (the Orca class of tools) get a team of agents running at once: seats, workspaces, a status board. What they do not give you is what happens *between* the agents — who breaks the work down, under what contract it is done, why the returned work should be trusted, and who hits the brakes when the budget runs out.

This repository is a Skill for [Muse](https://muse.ai) that turns a long-lived personal agent into the orchestrator of that seam layer:

- **Role ring** — Plan / Execute / Review / Optimize / Re-review, plus two pre-roles (a breakdown seat that only writes briefs and contracts, a resource seat that only assembles minimal context packs). Roles are fixed; the vendor or model filling a seat is swappable by capability.
- **Contract binding** — every job starts from a versioned task contract (goal, hard metrics, budget, stop conditions, delivery format). The worker receipts the version before starting; a revision voids all old packs. No contract, no work.
- **Minimal context packs** — workers receive only what the job needs, and references travel as originals: dispatch passes a storage address, a sha256 fingerprint and a timestamp, never a summary. A summary is distortion.
- **Three-layer verification** — a delivery manifest verifies identity, automated checks verify physique (format, spec, tests), and a cross-vendor shadow review verifies content. The producer never reviews itself; numbers count only when recomputed or traced to original records.
- **Event-driven progression** — a finished step triggers the next. Polling only where no event channel exists, with the reason and interval written down.
- **Externalized memory** — rules, ledgers and handover digests live in the user's own files. Windows are temporary workstations; files are home.
- **Budget gates** — every job carries a step and cost ceiling, enforced, with automatic stop-and-report on overrun.

The SKILL also maps the five hard problems of multi-agent orchestration (context pollution, inter-agent trust, transmission distortion, duplicate dispatch, runaway cost) to the mechanism that answers each, and marks three research directions — verifiable receipt chains, a quantified capability roster, and harness/model decoupling — as **in research, not yet implemented**.

## Relation to Orca and similar launchers

Launchers solve the mould problem; this Skill solves the seam problem above the mould. They stack: launch your agents with any launcher, govern their collaboration with this framework. Orchestration by an agent, instead of orchestration by a human sitting at a console — the orchestrator here is Muse itself, and the human only supplies intent and decisions.

## Architecture

```mermaid
flowchart TB
    U["User — intent & decisions only"]
    O["Orchestrator · Muse<br/>dispatch, supervision, acceptance"]
    B["Breakdown seat<br/>brief + contract only"]
    R["Resource seat<br/>minimal context pack only"]
    W1["Worker A · vendor 1"]
    W2["Worker B · vendor 2"]
    W3["Worker C · vendor 3"]
    V["Three-layer verification<br/>manifest → automated checks → cross-vendor shadow review"]
    M[("Externalized memory<br/>rules · ledger · handover digests")]
    G{"Contract + budget gates<br/>enforced by tools/"}

    U -->|"intent"| O
    O --> B --> R --> G
    G -->|"work pack + contract version"| W1
    G --> W2
    G --> W3
    W1 -->|"delivery + manifest"| V
    W2 --> V
    W3 --> V
    V -->|"pass: book & close"| O
    V -->|"fail: rework under the same contract"| G
    O <-->|"read state / write ledger"| M
    O -->|"verified result, in plain words"| U
```

The orchestrator never does the heavy work itself and never trusts a self-report: workers deliver against a contract, verification is layered, and all state lives in files — so windows can rotate, workers can be swapped, and nothing depends on one conversation's memory.

## Reference tools

`tools/` carries minimal, dependency-free Python 3 implementations of the gates: `contract_check.py` (no contract, no work), `budget_guard.py` (step/cost ceiling enforced, exit 3 on overrun), `manifest_check.py` (sha256 fingerprint verification for deliveries), `dispatch_ledger.py` (single registry that refuses duplicate dispatch), `numeric_claim_check.py` (flags report numbers with no source), `handover_digest.py` (renders handover digests from state) and `review_check.py` (enforces the shadow review's shape: cross-vendor, binary verdict, evidence required, no self-scores). Every tool ships with adversarial self-tests — `python3 tests/run_tests.py` (30/30). See `tools/README.md` for usage. A checker nobody runs is decoration — wire them into your dispatch flow so a failing gate actually blocks the next step.

## Install

Copy `SKILL.md` into your Muse skills directory, and keep `templates/` alongside it. The templates are the working forms: role roster, task contract, delivery manifest, handover digest, stage map. `examples/contract.json` is a sample contract that passes `contract_check.py`.

## Sister package

- [anti-degradation-audit-for-muse](https://github.com/liufei141748-bfm/anti-degradation-audit-for-muse) — the governance layer: keeping a long-lived personal agent from degrading over time (mutual review, error ledgers, delivery gates, window rotation).

Both are pieces of an open-sourcing multi-vendor agent collaboration workflow: the mechanisms are public, so you can build a workflow of your own — not a packaged copy of anyone's setup.

## Provenance

Distilled from a working multi-vendor agent collaboration system run by **BFM OPC** — a one-person company experiment in AI workflows and real-business verification. Contact: butterfly000629@gmail.com

Shared as mechanisms only. No results are promised; judgement stays with the orchestrator and the user.

## License

MIT — see [LICENSE](LICENSE).
