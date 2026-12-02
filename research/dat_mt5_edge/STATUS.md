# DAT MT5 — STATUS

- Current phase: authorized offline development batch 0003 complete.
- Last updated (UTC): 2026-12-02T03:59:12Z.
- Completed task IDs: DAT_MT5_DEV_0007, DAT_MT5_DEV_0008, DAT_MT5_DEV_0009, DAT_MT5_DEV_0010, DAT_MT5_DEV_0011.
- Exact implementation commit: `859bbc23340d18fd693c3d637f92a82efc63fde2`.
- Reporting commit: latest Git history entry for this file, published with append-only completion views.
- Repository / branch: oluadegbu/Codex--DSV- / research/dat-mt5-edge-phase1; existing draft PR #2, unmerged.
- Completion scope: offline evidence models and native preparation only. No runtime, broker or financial authority.

## Completed changes

- 0007: durable cancellation/late-fill review around the unchanged FillReplay. Unknown state, pending cancellation, late fills, overfills, conflicting replay, gaps and interrupted handoffs cannot be treated as safely cancelled/flat. Quarantine survives restart; known fills remain visible after a crash; no automatic retry or reset.
- 0008: explicit synthetic notional/leverage and fixed-per-lot margin, fresh direct/inverse bid/ask FX, conservative liability/receipt rounding, PnL/cost conversion, pending margin reserves and non-reducing stress. Unknown routes/modes/units fail closed. Actual broker margin and currency economics remain unverified.
- 0009: durable netting/hedging inventory evidence, weighted average, partial reduce, reversal, ticket/strategy ownership, gross margin and replay protection. Observed cap breaches remain visible and flagged; netting cannot adopt another strategy version. No hedge margin discount or native account behavior inferred.
- 0010: separate offline watchdog evaluator/ledger and two-sample fixture flat evidence. Stale/future/regressing/incomplete/foreign evidence, cancellation uncertainty, disconnect, scope expiry and journal failure latch halt. Flat observations do not resume it. No OS process, broker reduction or independently authenticated real flat proof.
- 0011: native compilation/source/EX5/account-isolation preparation and exact published source manifest. No compiler, EX5 or terminal was run. Supplied build-record consistency cannot prove source-to-binary provenance or authorize Gate A.
- Added cross-model fixtures and native preparation procedure. Reconciled 19 queued actions with 11 completed; appended new immutable follow-ups without changing existing action specifications.
- Appended five completion views; prior six receipts preserved byte-for-byte. DDB envelope/signing/worker contracts, strategy runtime, hard risk policy, existing journals and old certificates unchanged.

## Tests and evidence

- **299 tests passed: 51 new plus all 248 retained checks.**
- Two complete final runs produced identical new certificate SHA256 `42132e3725a31db910315f7af1aa138d59ff39703531fcc9c093ec41e6d69220`.
- Reproduce: `python -m development.certify_batch_0003` from research/dat_mt5_edge.
- [Certificate](development/results/batch_0003.json) contains every test ID and source hashes.
- New tests cover cancellation races/crashes/replay, conservative direct/inverse FX and reserves, synthetic margin modes, netting reversal/hedging gross exposure, owner/cap rejection, persistent watchdog/expiry/replay behavior, fixture flat evidence, exact native source and deliberately non-certifying build records.
- Cross-model tests cover cancel uncertainty → latched watchdog, later flat inventory without resume, and adverse FX → gross margin. New models have no network/process/broker transport.
- Restored only the local fetched MQL5 reference to exact published bytes after detecting a reconstruction-added newline. Published Phase 7.1 source is unchanged and matches SHA256 `4dd8f8ce2e90a36422d087806f6f5374f490ab418416b7be5d0bf1a7456b6e80`.
- Earlier certificates remain immutable, revision-specific evidence; none was regenerated. Existing worker test expectations changed only for actual queue progress.

## Remaining eligible tasks and next action

- **Next selected: DAT_MT5_DEV_0018** — mutation-free unified safety-evidence facade correlating fresh owner/account/scope/sequence facts across cancellation, economics, inventory and watchdog.
- DAT_MT5_DEV_0019 — deterministic fault/replay and rounding boundaries for the facade, QUEUED until 0018 completes.
- The current components are separately tested and have cross-model fixtures; they are not a unified native mutation-admission adapter. No additional routine operator task selection is required.
- Historical profitability remains advisory for operator strategy choice, not a universal execution-engine prerequisite.

## Genuine blockers and human intervention

- Historical research: existing standard-user foreground preflight/census handoff still pending. No VPS or source-data processing in this batch. Last actual management diagnostics from 2026-11-29 verified connectivity/source metadata but not a restricted audit worker. Current session state not rechecked.
- Existing deduplicated manual action: resume the approved standard-user session, run the existing Phase 6.6S block and return private preflight/census output or exact failure. No new credentials/permissions requested.
- Native preparation is complete; actual compiler availability/license, isolated build, EX5 provenance, independent review and account/investor/contract evidence remain missing or unverified. Fixture hashes/references cannot substitute for them.
- Native watchdog process/clock/isolation, complete authenticated broker snapshots, real kill/reduction path, reconnect/backfill, margin/FX/stop/fill/account-mode semantics and broker-flat certification still require independent supervised evidence.
- DMB PR #1 was read-only rechecked; its head remains `67ae2dabda0797718b6c602cc3c3136ca876aa22`. Pinned contracts pass unchanged. No certified DAT native template/workspace/peer binding was activated here.
- Gate A and Gate B remain separately unapproved; live trading prohibited. No persistent worker, poller, notification integration or SHADOW activation.
- No new spending, installation, credential, privilege or production changes were needed. Existing human/native/financial requests stay deduplicated in HUMAN_APPROVAL_QUEUE.md.

## Engineering / research / operational readiness

- Engineering: five offline model/preparation tasks verified; ordinary independent development remains eligible under 0018.
- DCDL: receipt/status compatibility retained and native integration preparation available; actual continuous native execution inactive pending certification/authorization. HEARTBEAT is a static view, not liveness.
- Research: blocked independent lane, no transferred dataset certified, actual coverage/provenance/rights UNKNOWN; sealed holdout untouched.
- Operational MT5: NO-GO. No actual broker connection, native compilation, terminal/account verification, order or safety certification.
- Risk: original deterministic controls unchanged. Model consistency or a positive margin budget never grants execution authority or certifies an edge.
- This batch does not deploy a watchdog/worker or guarantee real flattening. No production, main, DMB PR #1, broker, MT5, account, credential, source-data or holdout mutation.

## Publication / references

Exact status/receipt readbacks, append-only prefix and out-of-scope blob preservation are verified before final reporting.

- [Batch report](development/BATCH_0003.md)
- [Native preparation](development/NATIVE_PREPARATION_0003.md)
- [Disabled native source manifest](execution_lab/native_manifest.json)
- [Queue](DEVELOPMENT_QUEUE.json)
- [Completion views](TASK_RECEIPTS.jsonl)
- [Existing DCDL integration package](development/NATIVE_INTEGRATION.md)
- [Human queue](HUMAN_APPROVAL_QUEUE.md)
- [Gate A](phase71/GATE_A_APPROVAL_DRAFT.md) / [Gate B](phase71/GATE_B_REQUIREMENTS.md)

Maintain this designated STATUS.md after each subsequent development cycle.
