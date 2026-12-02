# Publication reconciliation and authorized continuation — batch 0004

Evidence timestamps are UTC. This cycle is offline / non-trading / fail-closed.

## Direct remote findings

The DAT MT5 assigned batch 0003 was executed and published: PR #2 draft branch `research/dat-mt5-edge-phase1` returned head `4f2df4637a764c86e246d15668e006848f668140`. Its designated `research/dat_mt5_edge/STATUS.md` reported `2026-12-02T03:59:12Z` (December 1, 22:59:12 America/New_York), implementation `859bbc23340d18fd693c3d637f92a82efc63fde2`, and tasks 0007–0011 complete in offline scope. The actual remote certificate independently returned 299 tests, passed=true and those five task IDs.

No repository-root STATUS.md exists on the DAT branch. Read-only inspection of DMB PR #1 head `67ae2dabda0797718b6c602cc3c3136ca876aa22` found no STATUS.md path in that tree. Its branch was not modified. The exact refs/time used by Master Brain's earlier audit were not supplied; its cause is UNKNOWN, and the audit may have preceded later publication. No unsupported claim of caching or reader malfunction is made.

Use the designated reporting path/ref, not main or a root-file assumption. The exact locator and observations are in PUBLICATION_RECONCILIATION.json. Local comparison found 62 matching files, 11 newline-only fetched-source artifacts, no new local files, and one detailed historical metadata draft corresponding to the already published aggregate. It contains no processed market rows and is not unpublished implementation; it was not promoted. No completed code from batch 0003 was missing remotely. Earlier receipts/certificates remain unchanged.

## Actual continuation: 0018 and 0019

Added `execution_lab.facade.SafetyFacade`, an evidence-only facade binding a bounded local fixture scope, exact owner, fixed synthetic account/contract and three source journal heads. It combines cancellation/order uncertainty, margin reservations/budget, owned netting inventory, fresh order/deal/position linkage and independent watchdog observations. Source-head fences before/after evaluation reject cooperative mid-read changes. No order or broker mutation API exists; only the facade/watchdog lab journals change.

Raw position snapshots must correlate scope/sequence/time/quote, order/deal/position facts and inventory. Missing linkage, missing protection, uncertain cancellation, budget shortfall, incomplete/disconnected observations and unsupported contracts cannot become healthy evidence. Snapshot/risk currency semantics are deliberately restricted to the exact existing synthetic Spec; other contracts require reviewed conversion/linkage profiles. Partial-order reservation ambiguity remains conservative rather than relaxing the original hard cap. This is the next task, 0020.

Exact frame replay never creates a new flat sample or renews data freshness. Durable intent before watchdog observation, uncertain-cycle latch and restart handling prevent blind retries. Fault injection covers cross-ledger changes, crashes after watchdog effects, stale/scope/owner/sequence/quote/linkage conflicts, budget/protection problems, and conservative FX rounding boundaries. Consistent fixtures can supply model-only flat evidence, never broker certification or entry authority.

Tests exposed one replay-clock gap: a fresh exact replay did not advance the last evaluation clock, allowing a later call to regress behind it. Fixed both the new facade and existing offline watchdog to persist replay-observation time without treating replay as fresh data or clearing halts. The facade also explicitly applies the existing per-trade risk ceiling when reconciling positions; the larger aggregate open-risk ceiling cannot replace it. A boundary fixture verifies this distinction. Existing risk/authority policy remains unchanged.

## Verification

**323 tests pass: 24 new plus all 299 retained cases.** Two complete final runs produced identical result JSON SHA256 `367f44d982e7e2de58bd41a2fc1b8ebe877d4465f91797a2fb06c27c6c2f0b49`.

    python -m development.certify_batch_0004

Evidence: development/results/batch_0004.json. No earlier certificate regenerated. Queue expectations change only for actual completion/next-action progress. DDB envelope/signature/worker contracts are unchanged; receipt views append and cannot dispatch tasks.

Next selected **DAT_MT5_DEV_0020**: partial-order reservation, reversal/close deal linkage and currency-profile boundaries in the facade without weakening hard caps. Historical standard-user foreground access, actual native build/account/worker/watchdog certification and separate Gate A/B approvals remain genuine blockers in independent lanes. No broker/MT5/orders, credentials, privilege, production, source-data/holdout processing, persistent activation or main merge.
