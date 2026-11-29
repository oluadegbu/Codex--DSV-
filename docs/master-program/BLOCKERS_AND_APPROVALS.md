# Consolidated connectivity and REQUEST-0011 / REQUEST-0009 review

Updated2026-11-29. Preparation only. No new trust, credentials, deployment, worker launch or persistent process activated. This record supplements, never resets, existing decision grants/quarantines.

## Verified infrastructure and shortest practical path
Existing host WIN-HQAAFGGU1AM; DirectiveCodex account enabled. Read-only management observation: Administrator, High integrity SID S-1-16-12288; child shell exits0. Agent Node path is under Administrator\\AppData\\Local\\OpenClaw\\deps\\portable-node. It is not a verified restricted execution plane. Do not reuse its credential or startup context for DMB, and do not alter OpenClaw.

Official Desktop Commander guide https://desktopcommander.app/help/troubleshooting/remote-cant-find-computer confirms the foreground agent must be started again after reboot; transient network reconnect is automatic. No supported unattended launcher/logon mode was established. No guessed vendor flags or npm version; observed app0.2.52 is not a pinned launcher package. Name-filtered queries found no DesktopCommander service or DMB/report tasks; that limited search is not proof of absent startup registration.

Recommendation: keep Desktop Commander as operator management, use the existing outbound DDB worker as the restricted execution plane, and bind one verified durable carrier. GitHub documents is the prepared interim transport. Existing HTTPS/Temporal ownership, namespace and authorization remain UNKNOWN. Reuse is preferred, but do not claim existing DSV/OpenClaw supplies reliable authenticated durability or browser-independent execution without evidence. No new public listener, hosting purchase or production service is proposed.

## Unchanged package and native preflight
- Worker DMB-DDB-0.4.0-ddb-review1-c7574b2757b4-windows-amd64.zip;58475044bytes;SHA25606a5eded7bcfc3ad2cbecf9140e47b88f6a65848c6929847f1de7dd8281791e0; manifest8aa986c9a02f05fe1cd30fb18b957aa4610dd180e3e2866f23241197c33e5b0f.
- Addon DDB-Preflight-10.5A-75c2f293c634.zip;18683bytes;SHA256ff682dd000a7884f811887de387086dd70c1390da2568b319032175efe5d2bb9;manifestab4b26fed62c80d68e0243f1b65e79e0d686ca880cd596de21d4543615c9ba22.
- Use exact existing docs/DDB_PHASE10_5A_PREFLIGHT.md and preflight/ddb-10.5A/. Do not rebuild either worker release. Stage only under C:\Users\DirectiveCodex\AppData\Local\Directive\DMB-DDB-cert-0011. No staging was performed this cycle.
- Existing historical Codex pin0.162.1 and executable hash dd13bdb162a184fa04039488b234a8258ef9b76f84e926c505d5742b19249a6a retained; current file/token revalidation is required before any separately approved launch. No Codex invocation from management Administrator context.
- Ten historical extracted addon contract tests and42 WindowsCI passes/two skips are offline evidence, not current OS isolation. Native memory pressure and owner-death kill-on-close remain uncertified. Python component cancellation cannot certify native Codex cancellation.

## One staged approval matrix
| Stage | Exact scope / limits | Owner and approval | Evidence / rollback |
|---|---|---|---|
| Offline | Existing code/docs/tests and draft PR3 publication | Standing development; already authorized | Exact commit and test report; revert additive docs/code only |
| Restricted staging | Existing two ZIP hashes above; fixed cert root; no production paths or ACLs | Host owner approval required;30-minute bounded preparation window | Verify per-file hashes/token first; leave all prior installations/journals; remove only exact newly created inert package after preserving evidence |
| Component fixtures | Existing named addon cases, DirectiveCodex/non-admin/Medium, <=120s total;64MiB/two processes/CPU2s; no Codex/network/credentials | Separate native fixture grant required, approvalJSONhash+expiry<=30min | Token, negative canaries, Job process/cancel/timeout/recovery evidence; failed case stops, no blind rerun; preserve uncertain state |
| Trust branch | coordination/dmb-ddb-windows-0011 only; documents-only path ownership; no Linux stream change | Repository owner explicit branch/trust approval required | Initial commit and exact path policy; revoke admission and preserve branch/audit rather than deleting history |
| Enrollment | Dedicated DMB controller/worker Ed25519 role keys; repository-only credential, user DPAPI, no DAT/DPM/Pulse reuse | Credential/security owner approval required; exact credential scope/lifetime/fingerprints then review | No key/token generated or accessed now; revoke exact dedicated grants through owner, retain public audit; notification is not approval |
| Native DDB | Fresh task/policy, one read-only DCI models/scoring turn;420s overall/20s Codex; exact source/binary/host/policy/endpoint binding | Separate execution approval AFTER verified trust and isolation; policy window<=60min, no auto-renewal | Signed admission, actual process/artifact, signed completion, GitHub readback, durable review and duplicate rejection; uncertainty quarantined |
| Native recovery | Named actual cancellation/worker-crash/owner-crash cases; each separate from research turn | Exact fixture scope required; no implicit extra model turns | No duplicate effects, acknowledged stop, quarantine and audit; never reset intent to force retry |
| Persistent startup | REQUEST-0009 remains WITHHELD | Final exact host/launcher/credential/logon/task approval required | No task/service installed; tested stop/drain, disable exact approved task, preserve pairing/state and evidence |

Only preparation/component stages may be considered next under Phase10.5A; this matrix is not permission to skip stage-specific grants. No extra human diagnostics are requested: existing bounded procedures will collect evidence after the named approval is granted.

## Persistent configuration review — not ready to register
Existing XML deployment/phase10/lifecycle-v0.3.0/Directive.DMB.ShadowWorker.Phase10.xml SHA2562dd50b9b5493513cb1c4b2510d732a75320949980a126dc5143cc58f2aed5b14 is retained: task\\Directive.DMB.ShadowWorker.Phase10;boot+1min;repeat5min;IgnoreNew;DirectiveCodex SID S-1-5-21-3675741470-1525898003-3877381073-1000;LeastPrivilege;Password logon. Exclusive worker ownership, normal-exit continuation and persistent three-crash circuit remain the lifecycle design. A3600-second worker budget is bounded rotation, not authorization for an uncontrolled restart loop; STOP, expiry and quarantine must dominate continuation.

That XML binds the older lifecycle payload, not a newly certified DDB launcher. Do not register it as if it implements this DDB integration. Exact new executable/argv/workdir/hash and endpoint must first be fixed. No available endpoint ownership is verified. A separate service-independent heartbeat observer also needs an existing approved host and authority; a local heartbeat alone cannot prove independent monitoring.

Password task logon uses Windows-protected task credentials, not plaintext in XML/scripts/chat, but still requires explicit credential enrollment and any batch-logon policy review by the host security owner. S4U avoids stored password but does not supply normal network credentials; compatibility with this user-bound DPAPI/auth flow is unverified. InteractiveToken depends on logged-in session and does not meet boot/logoff requirements. Do not grant logon rights, infer Password authentication works, or select Administrator/SYSTEM as a workaround.

## Exact missing facts and decision
NO-GO unattended activation and native DDB turn. Missing: approved current DirectiveCodex executor/session, actual OS access-denial results; dedicated fingerprints/signed policy and credential lifetime; clean source pins and exact native service destinations; verified durable carrier; supported pinned launcher and validated user-protected authentication/logon behavior. The user need not supply secrets in chat. Responsible approval owners: repository owner(trust branch), credential owner(enrollment), host security owner(staging/native fixtures/logon/persistence), supervisor(exact native task).

Shortest approval now: one consolidated grant for the existing hash-pinned restricted staging plus named credential-free Phase10.5A native fixtures under DirectiveCodex, retaining30-minute expiry and120-second fixture cap. Signing/native-task/persistence approvals remain distinct conditional stages, not routine substep approvals. No persistent activation request is executable until exact missing runtime bindings are filled.

## Preservation / rollback
Leave v0.1.0/v0.1.1/v0.1.2/v0.1.3 installations, native receipts, pairing, failed Linux intent, both quarantines and all audit bytes intact. Do not remove a potentially running process or uncertain state by deleting files. For approved foreground work use its explicit STOP/drain and owned-process cancellation only, then record exit/uncertainty. No production directories, schedules, ACLs, firewall, credentials, trading controls or Administrator recovery are changed.

