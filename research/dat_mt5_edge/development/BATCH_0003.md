# Authorized offline batch 0003 — tasks 0007 through 0011

2026-12-01 America/New_York; machine evidence uses explicit UTC timestamps.
**Five existing eligible actions completed within their offline/model/preparation scope. Native runtime remains NO-GO.**

## 0007 — cancellation races and late-fill quarantine

Added `execution_lab.cancellation.CancelReview`, a durable observation journal around the unchanged event reducer/FillReplay. Cancellation review requests persist without sending a broker request. Partial fills while cancellation is pending remain visible; a cancel acknowledgement cannot erase filled exposure. Late fills, overfills, conflicting replays and sequence gaps latch quarantine. The two-ledger handoff records an observation intent before replay; uncertain/crashed handoffs are never automatically retried, including crashes after the replay effect. Exact valid replays are idempotent. Unknown order state remains unresolved. No automatic quarantine reset or order resubmission exists.

## 0008 — margin and currency conversion

Added explicit synthetic contract specifications, notional/leverage and fixed-per-lot initial/maintenance margin models, lot/price-grid validation and gross reserve checks. Notional maintenance deliberately uses the same specified notional/leverage basis; actual broker rules are unknown. FX supports one explicit fresh direct/inverse route only, with bid-side receipts, ask-side liabilities (inverse sides reversed), adverse rounding of PnL and upward rounding of positive reserves. Free margin accounts for existing use, pending reservations and non-reducing stress. Unknown modes, missing/stale/crossed/ambiguous FX or speculative multihop routes reject. Values are synthetic; no actual account currency, margin discount, financing, broker quote or execution economics is certified.

## 0009 — netting and hedging

Added durable owned inventory replay using the existing fixture Ledger. Netting covers same-direction weighted average, partial reduction, realized PnL, reversal basis and flat/reopen tickets. Strategy versions cannot silently share/adopt a net symbol. Hedging requires explicit ticket-level OPEN/CLOSE and original owner/side; separate long/short tickets do not cancel gross margin reserves. Replay IDs, ownership, chronology, malformed fills and crashes fail closed. Observed over-limit fills remain recorded and flagged rather than hidden; they never authorize new entries. Position/lot/spread caps are compared to unchanged Policy defaults. Reported commissions are explicit supplied observations, not invented broker fees. Actual broker netting/FIFO/close-by and account mapping remain unverified.

## 0010 — independent watchdog and fixture flat evidence

Added a separate offline evaluator/ledger, not a native OS process. Stale/future quotes, heartbeat/reconciliation/snapshot, disconnect, scope expiry, cancellation uncertainty, incomplete journals/account snapshots, sequence/time regression and foreign/capped exposure latch a persistent halt. Its action is an advisory request for owned reduction review; no mutation or deployed kill path exists. Two complete fresh zero-exposure observations at least one second apart can establish only `two_sample_flat_evidence_in_fixture_model`. Exact replay cannot renew freshness or create a second sample. Flat observations never reset the halt; `broker_flat_verified` and execution authority stay FALSE. Real process independence and broker-authenticated flat proof are future certification gates.

## 0011 — native preparation

Prepared [NATIVE_PREPARATION_0003.md](NATIVE_PREPARATION_0003.md) and tested exact published-source integrity and bounded build-record consistency. No compiler or EX5 was executed. Arbitrary synthetic binary bytes cannot become native build provenance, account isolation or Gate A authority. Existing Phase 7.1/Gate A/B requirements, private identity, exact mappings and investor role remain unchanged. This task is preparation complete, **not native certification complete**.

## Verification and next actions

**299 tests pass: 51 new plus all 248 retained checks.** Two full final runs produce identical result SHA256 `42132e3725a31db910315f7af1aa138d59ff39703531fcc9c093ec41e6d69220`.

    python -m development.certify_batch_0003

[Machine evidence](results/batch_0003.json) includes every test ID and source hashes. Cross-model fixtures verify cancellation uncertainty → latched watchdog; later flat inventory → fixture flat evidence without resume; conservative FX → gross margin; no network/process use. No earlier certificate is overwritten. DDB source/signing/worker contracts, original strategy/risk runtime and historical records remain unchanged.

The five components are not a connected MT5 adapter or a unified mutation-admission facade. **Next selected DAT_MT5_DEV_0018** creates a mutation-free unified evidence interface with cross-model freshness/owner/sequence/scope correlation; **0019** adds bounded deterministic fault replay after that integration. Both are ordinary offline engineering, independent of blocked historical research. New IDs are appended; existing immutable action specifications stay unchanged.

No broker connection, MT5 startup, orders, credentials, privilege, production, historical processing, SHADOW or persistent activation. Actual native build/role/account/worker certification and separate Gate A/B approvals remain genuine blockers. Existing foreground audit request remains deduplicated; no new routine approval requested.
