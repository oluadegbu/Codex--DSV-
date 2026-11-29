# REQUEST-0011: Restricted native worker host fallback

CONTEXT
Current Linux Codex startup is blocked by a second unlocalized read-only filesystem failure after a demonstrated supported SQLite-state relocation. Local remediation stops; no task retry or new path guesses are authorized by this decision.

EVIDENCE
See docs/DDB_STARTUP_HOST_DECISION_20261019.md and docs/evidence/ddb-startup-recovery-20261019/. Existing Windows genuine receipt SHA-256 eeb58f4dbdc2dd9fab35cf55e528575e713022621a70230bbd4dc46fa69853e6 proves non-admin Medium execution, not signed DDB delivery or OS isolation. Available platform status exposes no filesystem-denial telemetry. Exact remaining syscall/path is UNKNOWN.

OPTIONS
1. Wait for platform-supported sanitized filesystem-denial telemetry and a documented minimum-scope runtime configuration, keeping protected credentials and sandbox unchanged.
2. Prepare the existing DirectiveCodex Windows host as the native worker fallback; authorize deployment/enrollment and a single bounded signed foreground certification only after reviewing exact host configuration, policy, source/binary pins and credential scope. No scheduler authorization is implied.

RECOMMENDATION
Option 2 for the execution architecture; retain Option 1 as a platform support request. Reuse existing Windows bridge security and durable DDB contracts. Do not run the Linux-only backend on Windows, transfer Linux keys/auth state, reset quarantines, or imply existing Windows receipt certifies the new route.

IMPACT
Approval gate, before any host deployment/enrollment/execution: review one consolidated Windows DDB preparation package identifying exact artifact/hash, DirectiveCodex scratch paths, dedicated signer/GitHub authentication ownership, policy fingerprint and one-task limits; approve only the necessary host/enrollment changes and fresh foreground attempt. No new paid host, ACL/firewall changes, production access or persistent process is proposed. No approval is required merely to review this report. REQUEST-0009 remains WITHHELD. Original task remains quarantined; use a fresh explicitly approved identity-bound task and preserve its predecessor evidence.

BLOCKING: YES
HARD_GATE: YES

## October 20 readiness assessment (supersedes any implication of a runnable package)
Phase A permits read-only inspection and preparation, not enrollment or execution.
Live observer metadata verifies the existing account and official executable hash;
the observer is Administrator and DirectiveCodex is disconnected. No worker was
launched. The existing DDB native backend remains Linux-only. The exact reviewed
release/command/policy cannot yet be approved because the Windows adaptation is
not built. See docs/DDB_WINDOWS_FOREGROUND_CERTIFICATION_PLAN.md and
 deployment/ddb/windows-request-0011/PACKAGE_REVIEW.json. Null release/policy/command
fields are deliberate blockers, never default values. Continue offline preparation;
consolidate approval only after native release validation and exact pins are ready.

## Phase 10.2 offline adapter implementation (activation still WITHHELD)
The Windows native adapter now shares portable native receipt state with Linux;
see docs/DDB_WINDOWS_ADAPTER_CERTIFICATION.md. Existing Linux protocol/branch and
quarantine are unchanged. Proposed fresh compiled Windows branch is exactly
`coordination/dmb-ddb-windows-0011`; it has NOT been created/trusted. Two dedicated
role signers, exact public fingerprints/one-task policy and dedicated DPAPI
repository credential require review/enrollment approval; no enrollment occurred.
The review package version is 0.4.0-ddb-review1. Source-only archive is not a
Windows deployment ZIP. Native CI/full ZIP/hash, current isolated non-admin
executor, actual service destinations and OS-denial evidence remain pending.
Readiness is BLOCKED, not production-ready. Consolidated approval must identify
actual ZIP/source/policy hashes, branch creation, signer/credential ownership,
exact destinations and one bounded command; no placeholder is authorization.
No privilege, ACL, production, scheduler, main merge or VPS launch is approved.

## Phase 10.3 publication/package gate CLOSED; native authority remains WITHHELD
Draft PR #3 publication recovered at d4a02cb, code/CI fixes at f528274914cfe0ccb3743294d29ab6b6bf5e0b9a.
Complete self-contained Windows review package and per-file manifest were built
twice identically on Windows CI39944383870 (42 tests passed,two skipped).
Linux CI39944383888 and legacy native package CI39944383893 PASS. The previously
blocked loopback regression passes in CI. Package ZIP SHA256:
06a5eded7bcfc3ad2cbecf9140e47b88f6a65848c6929847f1de7dd8281791e0.
Source/tree/artifact records:docs/evidence/ddb-phase10-3-20261023/.
Exact approval review:docs/DDB_PHASE10_3_NATIVE_APPROVAL.md. This supersedes only
the earlier missing-adapter/package/CI blockers. It does not approve branch trust,
keys/credentials, deployment, native launch, OS isolation or unattended scheduling.
The two role keys' fingerprints/final signed policy cannot be supplied before
separately approved enrollment. Review actual pins/destinations before a distinct
one-task execution grant. Native cancellation beyond the completed research turn
requires its own named bounded fixture authorization; no implicit second turn.

## Phase 10.4 — decision-ready preparation matrix; native execution NO-GO
Review docs/DDB_PHASE10_4_APPROVAL_GATE.md, including A0–A6 scope, expiry/budget,
permissions and preservation-first rollback. Package hashes and current draft PR
head were rechecked; worker code and historical evidence unchanged. Windows CI
skips are specifically Linux-only paper recovery and native non-admin canary
certification; neither is native isolation evidence. No new tests were required
for this documentation-only review.
Recommendation: GO for owner evaluation of branch/enrollment/deployment preparation
(A1/A2/A3), all still WITHHELD; NO-GO native A4/A5 until actual signer/policy/source
pins, dedicated credential lifetime, exact endpoints and native filesystem evidence
are reviewed. No unnamed fixture or second model turn is implicitly authorized.
Scheduling A6/REQUEST-0009 remains withheld. No branch, keys, credential, deployment
or native process was created or activated during this phase.

## Phase 10.5A — trust/preflight addon prepared, no runtime authority
See docs/DDB_PHASE10_5A_PREFLIGHT.md and preflight/ddb-10.5A/. Verified worker
release is unchanged and not rebuilt. Independent credential-free native Python
identity/canary/Job fixture scripts are prepared but UNRUN, not Windows-certified.
Ten existing disposable signed-receipt/recovery/policy contract tests pass offline.
Conditional GO recommendations concern subsequent branch/enrollment/restricted
package deployment/named Python fixture approvals only. Every grant remains
WITHHELD. Native Codex research and unattended operation are PROHIBITED here.
Windows signer fingerprints, signed policy hash, clean clone pins and actual Codex
service endpoints are missing; responsible owners are named in the report.
No operational key/token was generated, enrolled, read or rotated; no VPS or production action. Existing tests use only ephemeral synthetic fixture keys.

## Standing autonomy reconciliation — 2026-11-29
See docs/master-program/BLOCKERS_AND_APPROVALS.md for one consolidated staged review. Management connectivity is Online but observed Administrator/High via OpenClaw-owned Node; it is not an authorized restricted worker. Existing pinned worker/addon are unchanged. Offline review and nine planning safety tests passed; no native test, enrollment, branch trust or persistent activation occurred. Existing DirectiveCodex is enabled, but its current effective worker token and native OS denial remain unobserved. Staging and named credential-free component cases are the next approval boundary; signer/native-turn/persistent grants remain separate and WITHHELD. Existing REQUEST-0009 and all quarantine/audit bytes remain intact. Routine safe development does not require new approval.

## DCDL offline integration — 2026-11-29
See docs/DCDL_APPROVAL_PACKAGE.md and docs/DMB_CONTINUOUS_DEVELOPMENT_LOOP.md. Existing planner/signed DDB integration and two-worker synthetic coordination pass offline; no native execution, trust enrollment, notification or persistent grant. Original packages and quarantines preserved. Native task templates and delivery/claim timing require review: existing30-second execution lease cannot span420-second mailbox polling. This request remains WITHHELD; no approval inferred from tests, status or general autonomy.
