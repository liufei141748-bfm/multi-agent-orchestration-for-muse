# Multi-Agent Orchestration for Muse

> [中文版 ↓](#中文版) — full Chinese edition below the English one.

**Launching a fleet of agents is just the mould. This is the seams.**

Multi-window launchers (the Orca class of tools) get a team of agents running at once: seats, workspaces, a status board. What they do not give you is what happens *between* the agents — who breaks the work down, under what contract it is done, why the returned work should be trusted, and who hits the brakes when the budget runs out.

This repository is a Skill for [Muse](https://muse.ai) that turns a long-lived personal agent into the orchestrator of that seam layer:

- **Role ring** — Plan / Execute / Review / Optimize / Re-review, plus two pre-roles (a breakdown seat that only writes briefs and contracts, a resource seat that only assembles minimal context packs). Roles are fixed; the vendor or model filling a seat is swappable by capability.
- **Adapters** — every vendor's product (CLI, API, local service) is driven differently; an adapter per worker absorbs all of that difference. The orchestrator only speaks one protocol: task packs (contracts) in, delivery receipts (manifests) out. Each adapter declares its capabilities and quota reading and carries a liveness probe; swapping a worker means swapping only its adapter. (Mechanism specified in the SKILL; no generic reference implementation ships — adapters are bound to real products by nature, and the author's own layer is still being completed: three of four workers verified, one awaiting access.)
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

<img src="docs/architecture-en.svg" alt="Architecture diagram" width="900">

<details><summary>Mermaid source (renders on github.com web; the image above is the same diagram for app readers)</summary>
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
</details>

The orchestrator never does the heavy work itself and never trusts a self-report: workers deliver against a contract, verification is layered, and all state lives in files — so windows can rotate, workers can be swapped, and nothing depends on one conversation's memory.

## Reference tools

`tools/` carries minimal, dependency-free Python 3 implementations of the gates: `contract_check.py` (no contract, no work), `budget_guard.py` (step/cost ceiling enforced, exit 3 on overrun), `manifest_check.py` (sha256 fingerprint verification for deliveries), `dispatch_ledger.py` (single registry that refuses duplicate dispatch), `numeric_claim_check.py` (flags report numbers with no source), `handover_digest.py` (renders handover digests from state) and `review_check.py` (enforces the shadow review's shape: cross-vendor, binary verdict, evidence required, no self-scores). Every tool ships with adversarial self-tests — `python3 tests/run_tests.py` (30/30). See `tools/README.md` for usage. A checker nobody runs is decoration — wire them into your dispatch flow so a failing gate actually blocks the next step.

## Install

Copy `SKILL.md` into your Muse skills directory, and keep `templates/` alongside it. The templates are the working forms: role roster, task contract, delivery manifest, handover digest, stage map. `examples/contract.json` is a sample contract that passes `contract_check.py`.

## Quickstart: build the loop and run one job through it

Ten minutes, no vendor accounts needed — the tools are plain Python 3. You will run one job through the whole loop: contract → dispatch → budget → delivery → verification → close → handover.

**1. Install the Skill.** Copy `SKILL.md` and `templates/` into your Muse skills directory. From then on, your Muse orchestrates by these rules.

**2. Set up the seats.** Copy `templates/role-roster.md` and fill in which vendor/model in your setup takes each role. Remember the one hard rule: the review seat and the production seat are never the same vendor.

**3. Write a contract for a real small job** (or start from the sample) and check it — an incomplete contract blocks everything downstream:

```bash
python3 tools/contract_check.py examples/contract.json
```

**4. Register the dispatch and open the budget** — the moment work is assigned, it exists in exactly one ledger:

```bash
python3 tools/dispatch_ledger.py --ledger ledger.json register --task example-001 --worker worker-a --contract-version 1
python3 tools/budget_guard.py --state budget.json init --max-steps 20 --max-cost 2.0
```

Try registering the same task twice: the second attempt is refused. That is duplicate dispatch dying at the gate.

**5. Let the worker deliver, then verify in layers.** The worker produces its artifact plus a manifest of fingerprints:

```bash
python3 tools/manifest_check.py --make delivery summary.md > manifest.json
python3 tools/manifest_check.py delivery manifest.json        # layer 1: identity
python3 tools/review_check.py examples/review.json             # layer 3: the shadow review's shape
```

Change one byte in the delivered file and re-run layer 1 — it blocks. That is the difference between a gate and a suggestion.

**6. Close the job and write the handover**, so the next window (or tomorrow's you) picks up from files, not from memory:

```bash
python3 tools/dispatch_ledger.py --ledger ledger.json close --task example-001 --outcome done
python3 tools/handover_digest.py state.json
```

**7. Test the gates themselves** before trusting them with real work:

```bash
python3 tests/run_tests.py   # 30 adversarial cases: empty, malformed, wrong-type, extreme, tampered
```

Once this loop runs clean on a toy job, point it at a real one: same contract discipline, same gates, bigger stakes.

## Sister package

- [anti-degradation-audit-for-muse](https://github.com/liufei141748-bfm/anti-degradation-audit-for-muse) — the governance layer: keeping a long-lived personal agent from degrading over time (mutual review, error ledgers, delivery gates, window rotation).

Both are pieces of an open-sourcing multi-vendor agent collaboration workflow: the mechanisms are public, so you can build a workflow of your own — not a packaged copy of anyone's setup.

## Provenance

Distilled from a working multi-vendor agent collaboration system run by **BFM OPC** — a one-person company experiment in AI workflows and real-business verification. Contact: butterfly000629@gmail.com

Shared as mechanisms only. No results are promised; judgement stays with the orchestrator and the user.

## License

MIT — see [LICENSE](LICENSE).

---

# 中文版

# 给 Muse 用的多 Agent 编排（Multi-Agent Orchestration for Muse）

**把一队 Agent 拉起来只是个模子。这套管的是接缝。**

多窗口启动器（Orca 这类工具）能让你同时开一队 Agent：座位、工作区、状态看板，一应俱全。但它们不给你 Agent 与 Agent **之间**的东西——活由谁拆、按什么契约干、交回来的东西凭什么信、预算超了谁踩刹车。

这个仓库是一个给 [Muse](https://muse.ai) 用的 Skill，把一个长期在线的 personal agent 变成这一层接缝的编排者：

- **角色环**——规划 / 执行 / 审查 / 优化 / 复审，外加两个前置位（拆书位只写任务书和契约，资源位只配最小资料包）。角色固定，坐哪个座位的厂商和模型按能力可换。
- **转接头**——每家厂商的产品（CLI、API、本地服务）调法各不相同，每个执行位配一个转接头，把差异全吸在转接头里。调度层只面对一套统一协议：任务包（契约）进、交付回执（面单）出。每个转接头声明自己的能力与额度读法、带探针验活；换执行位只换它的转接头，调度链不动。（机制在 SKILL 里讲明；不随包提供通用参考实现——转接头必然绑定具体产品的真实接入方式，通用骨架意义有限；作者自家这层也仍在补齐：四个执行位验过三个、剩一个等接入。）
- **契约绑定**——每件活开工前先有一份带版本的任务契约（目标、硬指标、预算、停机条件、交付格式）。执行位开工先回执确认版本；契约改版，旧包全部作废。无契约，不开工。
- **最小资料包**——执行位只拿这件活用得着的东西，参考物以原件形式传递：调度只传存放地址、sha256 指纹和时间戳，绝不传摘要。摘要即失真。
- **校验三层**——交付面单验身份，自动检查验体格（格式、规格、测试），跨厂商影子审验内容。产出者永不自审；数字只认复算和原始记录。
- **事件驱动推进**——上一步完成即触发下一步。只有确实没有事件通道的地方才许轮询，且必须写明理由和间隔。
- **记忆外置**——规矩、账本、交接摘要都存在用户自己的文件里。窗口是临时工位，文件才是家。
- **预算闸**——每件活带步数和花费上限，强制执行，超限自动停机回报。

SKILL 里还把多 Agent 编排的五个硬问题（上下文污染、Agent 之间信任、传达失真、重复派工、成本失控）逐个对应到解法机制，并把三个研究方向——可验证回执链、量化的能力花名册、harness 与模型解耦——明确标注为**研究中、尚未落地**。

## 与 Orca 这类启动器的关系

启动器解决模子问题，这套 Skill 解决模子之上的接缝问题。两者是叠加的：用任何启动器把 Agent 拉起来，用这套框架管它们之间的协作纪律。区别在于：是人坐在控制台前编排，还是 Agent 自己当编排者——这里的编排者是 Muse 本人，人只出意图和拍板。

## 架构图

<img src="docs/architecture-zh.svg" alt="架构图" width="900">

<details><summary>Mermaid 源码（github.com 网页版可直接渲染；上方图片是同一张图，供 App 读者）</summary>
```mermaid
flowchart TB
    U["用户 —— 只出意图和拍板"]
    O["调度位 · Muse<br/>派工、监理、验收"]
    B["拆书位<br/>只写任务书 + 契约"]
    R["资源位<br/>只配最小资料包"]
    W1["执行位 A · 厂商一"]
    W2["执行位 B · 厂商二"]
    W3["执行位 C · 厂商三"]
    V["校验三层<br/>面单 → 自动检查 → 跨厂商影子审"]
    M[("记忆外置<br/>规矩 · 账本 · 交接摘要")]
    G{"契约 + 预算闸<br/>由 tools/ 代码强制"}

    U -->|"意图"| O
    O --> B --> R --> G
    G -->|"执行包 + 契约版本"| W1
    G --> W2
    G --> W3
    W1 -->|"交付 + 面单"| V
    W2 --> V
    W3 --> V
    V -->|"通过：记账结案"| O
    V -->|"不过：按同一契约返工"| G
    O <-->|"读状态 / 写账本"| M
    O -->|"验过的结论，人话回报"| U
```
</details>

调度位自己不下场干重活，也永不轻信自报：执行位按契约交付，校验分层进行，所有状态都落在文件里——所以窗口可以轮换、执行位可以替换，任何事都不依赖某一次对话的记忆。

## 参考工具（tools/）

`tools/` 里是这些闸的最小参考实现，Python 3、零依赖：`contract_check.py`（契约检查，无契约不开工）、`budget_guard.py`（预算闸，超限退出码 3 拒跑）、`manifest_check.py`（交付文件 sha256 指纹校验）、`dispatch_ledger.py`（派工登记账，拒绝重复派工）、`numeric_claim_check.py`（揪出报告里没有出处的数字）、`handover_digest.py`（从状态文件渲染交接摘要）、`review_check.py`（影子审格式校验：必须跨厂商、结论二值、意见必须带证据、禁自评分）。每件工具都带对抗自测——`python3 tests/run_tests.py`（30/30）。用法见 `tools/README.md`。检查器没人跑就是摆设——请把它们接进你的派工流程，让闸不过时真的拦住下一步。

## 安装

把 `SKILL.md` 拷进你的 Muse 技能目录，`templates/` 放在旁边。模板就是干活用的表格：角色花名册、任务契约、交付面单、交接摘要、阶段图。`examples/contract.json` 是一份能通过 `contract_check.py` 的样例契约。

## 快速上手：把整环搭起来，跑一件活测通

十分钟，不需要任何厂商账号——工具就是普通 Python 3。你会把一件活完整走一遍环：契约 → 派工 → 预算 → 交付 → 校验 → 关单 → 交接。

**1. 装 Skill。**把 `SKILL.md` 和 `templates/` 拷进 Muse 技能目录。从此你的 Muse 就按这套规矩做编排。

**2. 定座位。**拷一份 `templates/role-roster.md`，把每个角色由你手头哪家厂商、哪个模型担任填进去。记住唯一一条硬规矩：审查位和产出位永远不能是同一家厂商。

**3. 给一件真实的小活写契约**（或者先用样例），并过检查器——契约不全，下游一切免谈：

```bash
python3 tools/contract_check.py examples/contract.json
```

**4. 登记派工、开预算闸**——活派出去的那一刻，它就只存在于一本账里：

```bash
python3 tools/dispatch_ledger.py --ledger ledger.json register --task example-001 --worker worker-a --contract-version 1
python3 tools/budget_guard.py --state budget.json init --max-steps 20 --max-cost 2.0
```

试着把同一件活登记第二次：会被直接拒绝。这就是重复派工死在闸口的样子。

**5. 让执行位交付，然后逐层验。**执行位交产物加一份指纹面单：

```bash
python3 tools/manifest_check.py --make delivery summary.md > manifest.json
python3 tools/manifest_check.py delivery manifest.json        # 第一层：验身份
python3 tools/review_check.py examples/review.json             # 第三层：影子审的格式
```

把交付文件改掉一个字节，再跑一遍第一层——会被拦下。这就是「闸」和「建议」的区别。

**6. 关单、写交接**，让下一个窗口（或者明天的你）从文件接续，而不是从记忆：

```bash
python3 tools/dispatch_ledger.py --ledger ledger.json close --task example-001 --outcome done
python3 tools/handover_digest.py state.json
```

**7. 在信任这些闸之前，先测闸本身：**

```bash
python3 tests/run_tests.py   # 30 个对抗用例：空、残缺、类型错、极端值、篡改
```

玩具活跑通之后，再指向真实的活：同一套契约纪律、同一批闸，只是赌注更大。

## 姐妹包

- [anti-degradation-audit-for-muse](https://github.com/liufei141748-bfm/anti-degradation-audit-for-muse)——治理层：让长期在线的 personal agent 不随时间降质（互检制、错误账本、交付闸、窗口轮换）。

两个包同属一套多厂商 Agent 协作工作流的开源拼图：公开的是机制，帮你打造属于你自己的工作流——不是把谁的现成实例打包给你。

## 出处

提炼自一套真实在跑的多厂商 Agent 协作系统，由 **BFM OPC** 维护——一个做 AI 工作流与真实业务验证的一人公司实验。联系：butterfly000629@gmail.com

分享的只是机制，不承诺任何效果；判断力始终在编排者和用户手里。

## 许可证

MIT——见 [LICENSE](LICENSE)。
