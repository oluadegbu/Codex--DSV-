# DMB continuous development loop (DCDL)

Status: phases A/B and offline portion of C implemented. Native D/E and unattended
F/G/H remain BLOCKED. No worker deployment, operational key, external notification
or persistent process is enabled. This controller is deterministic software, not
this ChatGPT conversation and not a continuously running reasoning agent.

## Reuse and authority

`development_loop.py` connects the existing `PortfolioPlanner`, `AtomicPeerStore`,
`DocumentNode`, `Worker`, Ed25519 DDB v1 envelopes, branch CAS/outbox, audit and
foreground ownership lock. It does not create a replacement Runner, transport,
cryptographic protocol or native execution backend. Original native
INTENT -> SEALED -> REVIEWED, quarantine and Windows packages are unchanged.

The 66-action/21-project master queue is pinned as the initial planning baseline.
An additive `coordination_milestones` field records DCDL phases; simulated efforts
never complete those 66 actual project acceptance actions. Three fixed harmless
fixture templates exercise DMB-01, DAT_MT5-09 and DAT_MT5-10. No free-text prompt,
shell, execution command, path or environment override is accepted. The new module
has no native launcher or enrollment/activation command.

## End-to-end offline behavior

1. Read exact GitHub status commit and bytes through the authorized connector;
   record commit plus content hash. A changed status is a wake hint only.
2. Consume an authenticated signed worker report through DDB stream validation.
   Check sequence, role, route, freshness, policy hash and expiry. Timestamps or
   Markdown completion text cannot finish a task or authorize another task.
3. Pick the highest-priority eligible compiled fixture whose queue dependencies
   have actually completed in this lab. Verify standing offline classification.
4. Build an immutable task manifest with project/worker/repository/branch/workspace,
   objective, exact scope, acceptance, dependencies, limits, expiry, source/status
   commits and policy/report hashes. `SHA256(manifest)` is the signed DDB `task_id`.
   Altering any manifest field invalidates that binding. The sidecar is required;
   Markdown is never authoritative. DDB's exact existing envelope is unchanged.
5. Submit and claim through the existing planner. Its leases, resource budgets,
   fences and workspace/branch locks reserve ownership. Independent workers can
   hold two logical claims; shared resource locks serialize conflicting work.
6. Queue a signed directive in the existing per-worker outbox. Publication is a
   separate bounded DDB flush. Lost acknowledgments reconcile the same ID.
7. Existing Worker validates intake. The fixture backend accepts only the exact
   OFFLINE_SIMULATION manifest; it records a synthetic receipt once, never runs
   Codex or a shell. Signed success must exactly match expected fixture evidence,
   scope, source commit and artifact hash; native/paper substitution is rejected.
8. Controller finishes through the planner, queues signed COMPLETE, and releases
   locks only after valid completion. Cross-store crash recovery reconciles a
   missing COMPLETE outbox without duplicating an execution or receipt.
9. Worker validates COMPLETE and applies the attested review. Controller may
   select the next eligible action. Exhausted objectives/policy budgets stop work.

Two separate MemoryBranch instances represent two single-worker channels. They
are **not GitHub publication certification**. The strict GitHub documents-only
carrier still excludes Markdown and JSONL. Human-readable files are generated in
new local snapshot directories, never added to the authoritative carrier.

## Cadence, events and ownership

One bounded `due()` check supports controller default300s (configurable300–3600)
and worker default420s (configurable420–3600). A new event can wake an earlier
bounded check; same-tick wakeups deduplicate. Existing DDB legacy300s worker
cadence and approved native command are not silently changed. No polling loop is
started here. A future authenticated event adapter must re-fetch exact GitHub
heads; an event alone supplies neither completion evidence nor authority.

SQLite BEGIN IMMEDIATE serializes planner transitions. DDB role nodes retain
their existing single-writer/outbox stream. The projection publisher uses the
existing foreground lock and atomic directory rename to publish a new snapshot,
refuses overwrite, and writes these files:

```
STANDING_AUTHORITY.md
HUMAN_APPROVAL_QUEUE.md
MASTER_ACTION_QUEUE.json
dmb-development/{TASK.md,STATUS.md,HEARTBEAT.json,TASK_RECEIPTS.jsonl}
dat-mt5-development/{TASK.md,STATUS.md,HEARTBEAT.json,TASK_RECEIPTS.jsonl}
```

HEARTBEAT projections explicitly say live identity is unverified. They are not
proof of a running native process. Real signed source freshness expires; stale
reports cannot seed/dispatch. Actual heartbeat renewal and independent monitoring
remain native/carrier acceptance gates.

## Reliability and fail-closed behavior

- Existing planner supports at most three proven-prestart retries with bounded
  backoff. Existing DDB flush supports at most three CAS attempts per document.
  No endless retry or automatically renewed execution policy.
- Expired started leases retain resource locks/reservations and NEEDS_HUMAN.
  Uncertain intents, expired authority and original Linux quarantines are never
  reset. Independent routes continue only inside remaining budgets/locks.
- Local trusted PAUSE/revoke stops new dispatch and survives restart. Mailbox text
  and message replies cannot invoke these controls as authenticated approvals.
- Queued cancellation is terminal. Dispatched cancellation quarantines and keeps
  locks; it does **not** claim the worker was killed or acknowledged interruption.
  Native cancellation still requires the existing real process/Job tests.
- Existing task states and durable exception records serve dead-letter review.
  Eight fixed exception categories deduplicate by category/scope. Routine test or
  task progress does not escalate. Delivery remains DISABLED, attempts0.
- Audit chaining detects corruption; it is not privileged-attacker proof or
  externally anchored, and same-user workspaces are logical, not OS isolation.

## Remaining architecture gaps

The native policy permits exactly one DCI review, not DMB development or DAT MT5
development. Operational template onboarding requires reviewed fixed task
contracts and approval; do not route this lab to existing native credentials.
Native identity, OS access denial, cancellation and recovery are still untested
for the new Windows DDB route. Current Desktop Commander observer is historically
Administrator/High and must never launch the restricted worker.

The planner's current execution lease is20s+10s, intentionally preserved. A
controller claim before delivery cannot survive a seven-minute mailbox poll.
For real activation, delivery reservation and worker-start execution claim must
be reconciled near the acknowledged start using existing fences/receipts; never
extend a policy or clear uncertainty to hide latency. The current offline claims
are simulated and complete within logical time. This is an explicit NO-GO gate.

One DDB branch has one worker role stream; two workers need separately reviewed
carrier namespaces, policies and keys. Do not put two worker writers on the
existing quarantined branch, or create a trusted branch under this directive.
Actual approved controller/relay host, service endpoints, restricted launcher,
protected authentication and independent monitor remain unverified. Temporal
contracts and protected DAT Integration milestone remain intact, no deployment.

## Notification investigation

Existing ChatGPT automation tooling supports scheduled reporting, but regular
schedule minimum is10minutes; condition watches have a stricter hourly limit.
It cannot be substituted for required five/seven-minute worker supervision.
Existing daily Directive EOD reporting remains unchanged. Tool descriptions
mention authenticated GitHub webhook automation; the required schema/trigger API
is not exposed in this session, so no supported live subscription is certified.
An ordinary conversation cannot self-wake.

OpenClaw WhatsApp is a historical integration candidate, not a certified DMB
route. No approved recipient, scoped sender, independent availability or delivery
acknowledgment has been verified. No private configuration/credential was read and
no message sent. Reuse is preferred after owner-approved route/recipient review;
WhatsApp/Pulse and independent email require their existing HEG grants. Delivery
or a reply is never authenticated approval. Control-plane degradation must use:

🔴🔴🔴 HUMAN INPUT REQUIRED — CONTROL PLANE DEGRADED 🔴🔴🔴

## Reproduce the bounded offline evidence

```
PYTHONPATH=src python -m unittest ddb_tests.test_development_loop -v
PYTHONPATH=src python tools/certify_development_loop.py --output /tmp/dcdl-new-evidence
```

Output must be new. The driver creates ephemeral in-memory **test** signing keys,
records public fixture policies and signed snapshots, and discards private keys.
No operational signer enrollment, GitHub calls, native Codex task or service is
performed. See `docs/evidence/dcdl-20261129/` for exact tested source hashes and
limitations; `DCDL_APPROVAL_PACKAGE.md` contains the consolidated remaining gates.
