# Architecture revision — operator-directed strategy execution

2026-11-29. Offline controlled development; NON-TRADING; FAIL-CLOSED.

**Implemented and tested for synthetic fixtures. Broker-connected readiness: NO-GO.** Unvalidated operator strategies can run in the authorized in-process simulator without research certification. This does not grant DEMO/live permissions or claim an edge.

[Architecture and dependency audit](ARCHITECTURE.md) | [Roadmap/timeline](ROADMAP.md) | [Disabled example](example.json) | [Machine-readable results](results/offline_verification.json)

No profitability-certification predicate was found in the existing fixture execution admission path. Kept the fixed synthetic label/account/transport safeguards. Revised the architecture to separate operator choice, operating authority, hard risk admission and research claims. Research-only certification requirements remain in their original functions and documents; no historical finding was rewritten.

Added a closed, bounded versioned strategy interface and offline runtime: long/short close/SMA/EMA multi-timeframe comparisons, session/instrument restrictions, stop/target/risk budgets, owned exit conditions, break-even/trailing tightening and durable entry disable. Default MODE B supports explicit approved risk reductions and required contextual filters. MODE A is advisory; MODE C selects only operator-approved exact versions using supplied evidence. Missing confidence remains null. No live intelligence feed, trained scoring model or portfolio adapter is claimed.

Reused the existing execution lifecycle rather than rebuilding it. Only necessary controller extensions are a reduction-only per-intent risk cap, journalled owned rule exit and persistent synthetic peak-equity drawdown cap. All existing hard gates remain final. Older fixture journals are intentionally incompatible with the expanded policy/state and are never migrated or overwritten automatically.

## Reproducible regression results

Run from research/dat_mt5_edge:

    python -m operator_strategy.certify

**165 tests pass: 38 new operator tests + all 127 existing regressions.** Two complete final runs produced identical result JSON: SHA256 `db16a96a46a39a2e7ba8f093ec00e31f605e3f1bea60847997713aaf7535586d`.

New tests demonstrate unvalidated load/execution, exact version selection, invalid/duplicate/unsupported configuration rejection, both directions/multi-timeframes, future/gapped/stale data rejection, deterministic indicators, no ambiguous signals, no risk-cap increase, approved reduction bounds/minimum-size refusal, independent peak-drawdown shutdown/restart persistence, daily/position/emergency/quote/account controls via retained suites, MODE A/B/C distinctions, no invented confidence, explicit DEMO/live rejection, restart/duplicate suppression, cap-conflict halt, owned rule exits/lost-ack reconciliation, stop tightening/no widening, persistent disable with continued exit management and independent research-gate rejection. Network/process calls are prohibited in offline acceptance tests.

Old phase certificates remain immutable evidence for their original source revisions. The Phase 7.1 baseline lock will intentionally reject the changed simulator at this revision; the old Phase 7.0 generator would regenerate different source evidence. Do not overwrite or relabel either earlier certificate as current evidence. The new certificate covers the revised code and retains source hashes/test IDs. No native MQL5 compile, actual account, operational signing/approval proof, broker request, market data or profitability is certified.

## Blockers and next actions

Historical archive remains uninspected; restricted-worker/audit outputs, actual coverage, provenance and rights still missing. Last VPS observation was the 2026-11-08 Offline report; not freshly rechecked in this offline architecture cycle. Execute the existing non-admin foreground handoff independently of engine development.

Real order transport, actual investor/account/terminal isolation, EX5 compilation review, external evidence trust/calibration, portfolio correlation, partial/async/netting/margin semantics and independent watchdog remain outstanding. Next authorized engineering action: independently review this change and expand offline adapter-semantic fixtures. No immediate broker authorization requested; Gate A and Gate B retain separate unchanged future requirements. Timeline is conditional in ROADMAP.md, not a promised broker go-live date.

Publication scope: new operator_strategy files plus updated phase7/simulator.py and designated STATUS.md only. Earlier research definitions, research gates, preflight/Gate A/B files and frozen results preserved. Draft PR #2 only; no merge/main, DMB PR #1, production, credentials, permissions, MT5, broker, sealed-holdout or SHADOW changes.
