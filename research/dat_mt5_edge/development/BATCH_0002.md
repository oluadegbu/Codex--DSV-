# Batch 0002 — semantics, owned partial fills and typed risk fixtures

2026-11-29. Offline development only; fail-closed. Completes DAT_MT5_DEV_0004–0006. This is internal source/test review, **not independent external/native certification**.

## Strategy semantics and ownership — 0004

Review found variable-length EMA seeding and lack of a persisted unique `(strategy_id, version) → full definition hash` binding. V2 now requires `warmup_bars` for every operand. Close/SMA use exactly their period; EMA uses exactly its explicitly configured trailing window, seeded with its first period's SMA. Older prefixes cannot change results; insufficient/future/gapped required-window data fails. All configured entry operands are checked before Boolean short-circuiting. Fixed warmup length is an operator definition, not an optimized research result.

V1 definitions and their historical results are not rewritten. V1 close/SMA execution remains supported. **New V1 EMA entries now reject with an explicit V2 migration instruction**; V1 EMA calculations/exit management retain their earlier semantics for already owned positions. Existing journals are not migrated automatically. The new disabled example is operator_strategy/example_v2.json, version 2. Changing schema/rules under a previously bound ID/version is rejected even with a supplied new digest; an explicit new version is required. A research classification is still advisory and does not certify profitability.

Definitions are registered durably, with a one-time audit event, in the existing fixture controller ledger. Existing positions remain owned by their original full hash. Replacement, disable, restart or deletion of owner metadata cannot grant a new strategy management rights. Original-version managers must be retained until flat. No original DMEN or broker authority is reconstructed.

## Intelligent risk fixtures — 0005

Added `operator_strategy/context.py`: registered **synthetic-only** source policy, symbol/provenance binding, explicit units, quality label, bounded JSON and metric timestamps. It calculates sample return volatility, total-return momentum, executable spread and supplied-risk utilization from fixtures; IANA session fixtures explicitly test DST. Confidence is never generated. A confidence reading requires an exact registered calibration reference and [0,1] range; this is simulated evidence, not proof of real calibration or primary-source entitlement.

Required unknown/stale/future/wrong-unit/incompatible observations reject. Context spread must match the controller's fresh executable fixture quote. MODE A stays advisory, including unavailable optional reduction evidence. MODE B/C apply only explicit reduction factors within approved bounds through the existing controller. A needed factor below the approved floor aborts instead of clipping upward. Minimum-lot and hard risk rejection remain final.

The old raw Observation API remains an offline fixture interface; it is not a production trust bypass because no connected adapter exists. Registered IDs and provenance strings are local fixture contracts, **not cryptographic authentication**. Real context transport/identity, quality evidence, units across broker products, calibration, event/liquidity/correlation and performance feeds remain native readiness blockers. Unavailable mandatory dimensions cannot be invented.

## Partial-fill reconciliation — 0006

Added `operator_strategy/snapshots.py`, integrated with the existing durable FillReplay ledger. New snapshot-capable replay streams must pin the original owner hash before processing events; legacy ownerless streams cannot be silently adopted. Reconcile exact synthetic account/symbol/client/position/strategy owner, order remainder, cumulative event fills, entry/exit deals, commission reports, position quantity and weighted entry price. Deal identity, chronology, quantity, side, tick grid and fresh bid/ask are checked. One owned fixture position is supported; netting/hedging/foreign portfolio adoption is not inferred.

Missing or invalid stop/target, modeled risk breach, wide spread, unquantified unfilled reservation risk and event gaps produce **HALT_RECONCILE_PROTECT_OR_REDUCE** evidence, never a mutation. Snapshot application is durable/idempotent; sequence/scope conflicts roll back, and original-owner binding survives restart. Entry/exit balance with no position/remainder can supply `flat_evidence_in_fixture_model`; `broker_flat_independently_verified` is always false. New entries after an exit are quarantined pending the next late-fill/netting review rather than using an incorrect gross-entry average. Reported commissions differing from the synthetic contract prevent consistent-risk classification. No real stop attachment, margin, FX conversion, fill/cancel request or external flat proof is implemented. Prices/contracts are explicitly synthetic units.

## Verification and preservation

**248 tests pass: 40 new + all 208 previous checks.** Two complete final runs produce identical new result JSON SHA256 `91ad9fea04c672c8ab92bb14b9483defc46793b652d45244595338d4513a567b`.

    python -m development.certify_batch_0002

Evidence: development/results/batch_0002.json. Old certificates remain byte-for-byte frozen and revision-specific; do not run their generators to overwrite old results with current sources. The DCDL queue test's expected next action/completion count is updated for actual progress; its safety tests and all eight pinned DDB source blobs remain intact. Queue reconciliation checks immutable action specifications against the previous state. Durable completion views append new task IDs; they do not cause another execution.

No DDB envelope/signing/worker contract changes, native activation, persistent poller, production, broker/MT5, credential, privilege, historical source, SHADOW or sealed-holdout activity. Gate A/B remain separate and unapproved. Independent native safety review remains necessary. Native adapter preparation task 0011 remains eligible; no profitability dependency was added.

## Selected next action

DAT_MT5_DEV_0007 — cancellation races and late-fill snapshot quarantine. Margin/FX (0008), watchdog/flat proof (0010) and native-procedure review (0011) are also READY; the next selector follows priority then immutable ID. The current bounded batch is complete; no background continuation is claimed.
