# DCDL worker-side integration package — offline only

## Reuse and coordination

Read-only inspected DMB draft PR #1 in the same authorized repository at commit `67ae2dabda0797718b6c602cc3c3136ca876aa22`. Pinned exact Git blobs are in DDB_REUSE_LOCK.json. Reused unchanged dci.bridge protocol, store, Runner, identity boundary and dci.master.windows_protocol HMAC verification. Copies live only in this isolated research package; nothing was installed, deployed or changed in PR #1, DMB, DDB or production.

The local queue is planning metadata, not a competing master scheduler. OfflineWorker is a **worker-side lab adapter** over the existing durable DDB transition authority; it does not interpret prompts, spawn agents/processes or implement a transport/controller. It uses a dedicated synthetic SQLite mailbox and workspace fixtures only. Do not pass a production DMB database. Master PortfolioPlanner ownership is not replaced. The ordinary upstream Runner itself refuses a database marked for DMB planning.

Existing v1 TASK envelopes accept only allowlisted action names with empty parameters. Local replay uses fixture_replay, not an invented remote development action. Existing RESULT envelopes carry task/correlation/sequence and bounded evidence, so the unchanged DDB validator can consume the receipt format. The repository JSONL is an informational historical view, not an operational ingress or authenticated execution grant.

The existing Windows signed task validator accepts **only the fixed codex_shadow_ping_v1 template and DCI_WINDOWS_SCRATCH_V1 workspace**. It cannot authorize DAT development or broker work. This adapter reuses sign/verify in synthetic tests but rejects *all* external signed dispatches. Real signed-document/peer trust, DAT template admission and current DCDL schemas must be reviewed and supplied by DMB; packet signature alone is never human approval. No new keys, credentials, trust roots or protocol are provisioned.

## Tested local lifecycle

Validate scope/dependencies → choose highest-priority eligible local action → immutable task binding → reserve workspace atomically → upstream DDB claim/lease/fence → fixed externally driven offline operation → correlated completion evidence → upstream durable RESULT/STATUS → backlog completion projection. No loop runs in the background.

Task completion and workspace locks use SQLite transactions; completion is guarded against pause/revocation races. Missing or expired leases become NEEDS_HUMAN with retained ownership, never blind retries. Only upstream proven-before-start-unavailable behavior permits bounded retry (maximum three attempts). Unknown side effects require reconciliation. Receipt views are reconstructed from DDB results; they do not cause dispatch. Local backlog reconciliation after restart uses committed task results to avoid repeating completed work. Operator pause is latched; no automatic resume mechanism is added.

These tests establish single-host offline behavior, not multi-host exactly-once delivery, authenticated human identity or tamper-proof state against privileged edits/tail rollback. Source and state ownership/ACL proof remains essential. Synthetic workspace markers are not native certification. Local evidence hashes/commit references correlate outputs but cannot independently prove a broker or human event.

## Native activation prerequisites

DMB must review exact worker/project routing, workspace/identity ownership, least privilege, resource limits, native template/hash and bounded scope, trust/peer provisioning, event/claim fences, cancellation/revocation and completion publication. Preserve its current contracts rather than weakening the ping template. Require independent native certification before a supervised end-to-end development cycle; only then consider a separately bounded unattended pilot.

Target notification is event-driven through DMB's supported interface. Proposed fallback configuration is 420 seconds (seven minutes), adjustable by reviewed configuration after certification. **No poller, daemon, scheduler, service, notification integration, browser wait or Codex wake mechanism was activated.** HEARTBEAT.json is a static view and explicitly not a live heartbeat. Existing chats do not wake when a file changes.

## Continuity and next tasks

The bounded current batch completed queue/lifecycle preparation and compatible durable fill replay. The exact next local task is DAT_MT5_DEV_0004; margin/currency, netting/hedging, independent watchdog, real adapter and contextual trust work stay queued. No profitability certificate is a universal prerequisite for this engineering.

Historical audit remains a separate existing standard-user foreground handoff. Gate A/B and live restrictions remain unchanged. Offline preparation is ready for DMB contract review; **native integration, supervised runtime and continuous unattended operation are NOT READY / NOT ACTIVATED**.
