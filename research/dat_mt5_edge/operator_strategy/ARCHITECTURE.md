# DAT MT5 — operator-directed execution architecture

2026-11-29. Controlled offline development; non-trading; fail-closed.
This specification supersedes any proposed universal dependency between profitability certification and strategy execution. It does not replace historical research findings or grant broker authority.

## Independent decisions

1. **Operator choice:** an exact immutable strategy definition/version/hash is approved by the operator. Research classification is advisory evidence. Lack of backtests, internal discovery or profitability certification does not veto selection.
2. **Operating authority:** a separate, independently verified account/mode/transport and bounded authorization determine whether any execution path is available. This implementation accepts only the existing in-process synthetic fixture. DEMO/live/SHADOW routing is rejected regardless of strategy status or intelligence mode.
3. **Safety admission:** exact account and contract identity, fresh data, reconciled state, hard quantity/risk/exposure/position/daily-loss/drawdown limits and emergency latch admit each order. Strategy or intelligence parameters cannot raise these ceilings.
4. **Research claims:** certified market data, lineage, chronological independent folds, adequate samples and statistical/economic robustness govern validated-edge claims. Execution permission never supplies that evidence.

Flow: versioned operator definition → bounded closed-bar rules → optional contextual filters/reduction → intent → existing Controller safety admission → existing SimBroker fixture → independent reconciliation/journals. A separate research service consumes eligible evidence and returns recommendations, never order authority. No new service is installed.

## Existing dependencies identified

- `phase7/simulator.py`: no backtest-result, edge registry, research-gate or profitability check in submit/account admission. Its fixed Signal type/label is an **offline execution-test boundary**, not a profitability gate. Retain that boundary; new operator-generated intents remain explicitly synthetic/non-edge.
- `phase6_2/readiness.py`: `research_gate`, `robustness_screen` and verified contract arithmetic constrain research evidence/price validity and explicitly return execution_authority=False. Preserve them. Known synthetic contract specifications are necessary for test mechanics; they are not profitability certification.
- `edge/strategies.py`: fixed causal research candidate classes. Preserve definitions and evaluated results; do not convert their historical signal model into an MT5 adapter.
- Phase 6.6/6.6S/6.7 dataset-certification prerequisites govern market-data research, not universal strategy choice. The earlier 'zero qualifying edges' result stays valid and does not block synthetic execution mechanics.
- Phase 7.1 account/source/isolation and Gate A/B checks are security/authorization prerequisites, not strategy validation. Preserve them unchanged.

Review scope is the current PR's available fixture controller, strategy definitions, research-gate and preflight source and published phase reports. No original recovered production/DMEN runtime or private VPS implementation was inspected during this cycle. No profitability gate was removed from recovered execution code because none was found in the reviewed controller. The architectural dependency is explicitly removed from the proposed product path.

## Configurable strategy interface implemented offline

`runtime.load_strategy` accepts at most 32 KiB strict JSON, duplicate-key rejection, closed schemas, bounded IDs, positive versions, instrument/session restrictions and deterministic entry/exit rules. Definitions are canonicalized and SHA256-bound. No eval, scripting expression, dynamic import, user plugin, broker handle or credential is accepted.

Supported V1 rules: long/short entries (AND within a direction), unambiguous one-direction decision, GT/LT comparisons of close/SMA/EMA over 1M/3M/5M/15M/1H contexts. Closed-bar inputs must be contiguous, aligned, positive, causal and fresh for each requested timeframe. EMA is seeded by the first period's SMA and uses the supplied bounded history thereafter. Consumers must supply a fixed documented warmup window; changing it changes indicator semantics. Bars contain close values only; this is not a full OHLC/volume certifier or an acquisition interface. No lookahead or incomplete bar admitted. Session clocks use IANA ZoneInfo/DST. Overnight sessions must be split into explicit definitions.

Entries use market intents with configured tick-distance initial stop/target, bounded signal lifetime and strategy risk budget. All configured exit predicates must hold to request an owned rule exit. Break-even and trailing rules request **tightening only** through the existing protection path. Price break-even means entry price, not guaranteed fee-adjusted break-even. Pending order mechanics remain in the existing controller but are not yet exposed in this V1 strategy schema.

`OperatorRuntime` receives the exact independently selected definition hash; that supplied hash is an offline operator-selection fixture, **not a cryptographic human authorization mechanism for a broker**. It requires exact Controller type and OFFLINE_FIXTURE mode. Versioned definitions can be loaded/replaced by configuration without rebuilding the engine for supported rules. A durable entry-only enable/disable switch survives restart and does not disable owned position management. Disabled-in-definition templates must be deliberately revised/enabled and the new hash selected. Existing positions retain the original full definition hash and must remain managed by that version until flat; replacing a strategy cannot adopt old positions.

Signal identity binds definition hash, direction and required closed-bar timestamps. Full owner hash is persisted before dispatch; the existing controller binds signal payload plus effective risk cap and suppresses duplicates durably. Conflicting replay payload/cap halts rather than silently re-entering or changing an intent. Entry prices are derived from fresh quotes; a changed quote/expiry replay may therefore conservatively halt for manual reconciliation. No automatic reentry loop is introduced.

## Intelligence modes

- **A / rules first:** mandatory hard safety admission; contextual evidence is advisory. Multiplier must be 1; optional contextual filters cannot veto solely for missing advisory context.
- **B / intelligent assist — recommended default:** operator-selected required evidence and numeric bounded filters; missing/stale required evidence fails closed. Explicit requested risk multiplier must lie between the configured approved minimum and 1. Default example has no required evidence, does not fabricate inputs and applies no automatic score or reduction.
- **C / intelligent selection:** a deterministic selector ranks only exact enabled versions in an operator-approved universe, using explicitly supplied score/evidence rows and stable hash tie-breaks. Unknown strategies/versions or missing evidence are rejected. Selection confers no account or order authority. A trusted selection-policy/scoring implementation and independent evidence are still required for real operation.

Observation dimensions cover higher-timeframe context, regime, momentum/trend strength, volatility, spread/liquidity, signal confidence, correlation, events, execution conditions, recent performance, drawdown and utilization. V1 ingests **trusted numeric observations with as-of times/evidence references**, not real feeds or a trained intelligence model. Categorical values require a reviewed numeric encoding. Values must be finite, no more than 5 seconds old and not future-dated. Confidence is null when absent and restricted to [0,1] when supplied; it is not calibrated or independently authenticated. Negative risk quantities are rejected. Evidence references do not prove provenance. Do not use invented LLM scores.

Risk reductions can never increase quantity/risk above hard limits: effective budget = min(hard per-trade cap, available equity, remaining daily budget, strategy budget × approved multiplier). The existing lot-grid sizing may reject a reduced budget when even minimum size is unaffordable; it must not round up. No stops are widened to compensate. Correlated/multi-account exposure and event/performance feeds remain future trusted-adapter work; missing mandatory evidence blocks them. Current synthetic aggregate open-risk/position limits remain enforced independently.

## Minimum engine changes

Reuse Controller, SimBroker, PassiveCollector, Decimal validators, durable ledgers, quote/account checks, risk/position/daily caps, duplicate suppression, recovery, tighten-only SL/TP and emergency stop. No alternate execution engine.

Only `phase7/simulator.py` changes outside the new module:

- Optional per-intent risk_cap, reduction-only and part of the durable fingerprint; absent cap preserves existing signal fingerprint behavior.
- Owned rule-exit method with intent journaling, fresh identity/quote/state checks, no foreign adoption and post-effect reconciliation. Lost close acknowledgement can reconcile without another effect in the fixture model.
- Explicit synthetic peak-equity drawdown ceiling (default USD 2) independent of the daily limit. Persist peak, never reset it at day rollover, and use the existing persistent emergency latch on breach. This strengthens fixture protection and changes no production risk setting. Gaps can exceed nominal limits.

New policy identity and required peak state deliberately refuse old fixture journals; **no automatic migration, reset or historical-journal rewrite**. Preserve old journals and use isolated fresh synthetic ledgers for the revised model until a reviewed migration is explicitly scoped. Broker partial fills/real netting/FX margin are not implied by synthetic full-fill results.

## Runtime and research separation

The engine requires none of Desktop Commander, ChatGPT, DMB, DSV, OpenClaw or Temporal. Existing future Temporal design remains optional; durable retries cannot blindly resubmit broker mutations. No scheduler, worker service, deployment or SHADOW runtime is activated.

Historical-data certification continues as an independent workstream: existing restricted foreground audit is the next evidence-producing action. No data source, sealed holdout, research definition, historical result or old certificate was modified. Self-declared research_status is logged as an **operator claim**, with research_certified=False; it does not establish research-supported/independent validation. A future independently controlled evidence registry may supply those classifications without becoming universal execution authority.
