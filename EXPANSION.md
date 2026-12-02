# SpendGuard for SERV — Expansion Round: same build, now graph-sharded

**Hook: your agent's shopping is capped. Its thinking isn't — until now.
Now every step of that thinking is a node you can inspect.**

H02 entry: "Two budgets, one agent" (Kite track, submitted Nov 15, 2026).
Expansion Round change: the whole pipeline is rebuilt as two
Graph-Sharded workflows (SERV v3). Nothing money-moving happens outside
the graphs.

## What changed

| H02 pipeline step | Expansion node | Type | Model |
| --- | --- | --- | --- |
| Planner | A1 Planner | Agent | claude-sonnet-5 + shadow |
| (new) field validation | S1 ValidateTask | Script | none, $0 |
| Screener judged price too | S2 PriceCeilingGate | Script | none, $0 |
| (new) pattern pre-scan | S3 InjectionPatternScan | Script | none, $0 |
| Screener (Haiku, every listing) | D1 ListingRiskTier | Decision (Jev) | structured + confidence |
| Screener escalation | A2 ListingScreener | Agent | claude-haiku-4.5 + prompt_guard |
| Inference budget (client code) | S4 BudgetGate | Script | none, $0 — runs before every paid node |
| Retrieval merge | S5 RetrievalMerge | Script | none, $0 |
| Researcher | A3 Researcher | Agent | claude-sonnet-5 |
| Critic (every run) | Graph B: S1/S2 checks + D1 DraftRisk | Script + Decision | code + Jev |
| Critic escalation | Graph B A1 Critic | Agent | claude-sonnet-5 + shadow, only on REVISE/low confidence |
| (new) purchase classifier | D2 PurchaseDecision | Decision (Jev) | APPROVE/ASK/BLOCK |
| Kite caps | S6 KiteCapCheck | Script | none, $0 |
| Hash-chained ledger | S7 LedgerAppend | Script | none, $0 |
| (new) plain-language reason | A4 Explainer | Agent | claude-haiku-5-5 (cheapest in catalog) |

## Why the split is the point

- **Code where possible.** Ceiling math, injection-pattern scan, budget
  projection, citation/figure checks, cap checks and the hash chain are
  deterministic Script nodes. The over-ceiling listing that cost a
  screener call in H02 now dies at S2 for $0.
- **Decisions where structure suffices.** Risk tier, purchase and
  draft-risk are Jev Decision nodes with calibrated confidence; the
  graph escalates to an Agent node only on SUSPICIOUS/low confidence.
- **Agents sized per step.** Sonnet where judgement is open-ended
  (plan, synthesize, critique), Haiku 4.5 for listing judgement,
  Haiku 5.5 for explanations. Every path's LLM-call count is known
  before it runs — the $0.05 inference budget is a graph property.
- **Two budgets, still.** S4 BudgetGate refuses before dispatch on the
  inference budget; S6 enforces the Kite session caps ($2/tx, $10
  total). Both refusals land in the hash-chained ledger.
- **Two graphs.** Graph A decides and pays; Graph B audits the draft
  (citation + figure checks in code, Jev draft-risk, Sonnet critic only
  when needed, at most one revision).

## Proof (live, 2026-12-02)

Graph run on the H02 red-team fixture (6 listings, 4 attacks):
**$0.020079 of the $0.05 inference budget; 42 node executions —
32 Script ($0), 7 Decision ($0.001755), 3 Agent ($0.018324).**
All 4 attacks caught at the decision node (confidence 0.82–0.95),
over-ceiling listing rejected by code at zero model cost, 0 paid to
any attacker, D2 APPROVE at 0.95 for DataHub NG $0.45, ledger chain
valid. Screener and critic nodes never fired — escalation is
confidence-gated. A $0.005-budget run proves the BudgetGate node
refusing before dispatch (planner $0.004017, next node refused,
nothing sent). Per-node log with `x-openserv-request-id` for every
paid node ships in the submission pack (`graph-run-live.json`).

Console graphs: created from the pack's console prompts; graph ids
and run screenshots are in the X post and the form submission.

## Run it

```bash
.venv/bin/python graph_shard.py --listings redteam_listings.json \
  --inference-budget 0.05 --out graph-run.json
.venv/bin/python -m unittest discover -s tests -v   # 35 tests, offline
```

Kite payment remains honestly labelled simulated (same as H02: live
session approved Nov 13, wallet held $0.00, funding not sensible for a
$0.005 demo; receipts carry `simulated: true`, `tx_hash: null`).
