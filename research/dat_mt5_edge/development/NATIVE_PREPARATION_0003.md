# DAT MT5 native preparation — task 0011, offline preparation complete

2026-12-01 America/New_York. No compiler, MT5, broker connection or EX5 was run.
Actual native compilation, artifact provenance, account isolation and runtime safety remain **UNVERIFIED / NO-GO**.

## Existing source and authority boundaries

Reuse the unchanged Phase 7.1 `ReadOnlyDemoPreflight.mq5`, Git blob `36ed923809d3e1269ee394141c809c855fa02157`, SHA256 `4dd8f8ce2e90a36422d087806f6f5374f490ab418416b7be5d0bf1a7456b6e80`. The current source is independently hash-pinned to the published bytes and checked with the existing closed call-surface audit. No silent whitespace normalization, code additions or source substitution is accepted by the new manifest helper. This is integrity evidence, not a native compiler result or external security certification.

The local fetched reference had one extra newline introduced by earlier workspace reconstruction. This batch restored that **local reference only** from the exact pinned GitHub file; the published source remains unchanged. No terminal/production source was touched. Earlier certificates were not regenerated.

Gate A remains a separate approval for one bounded read-only investor session. Gate B remains a separate fresh bounded demo-order authorization after actual reviewed prerequisites. Build metadata, supplied references and a successful unit test cannot authorize either gate. Keep the existing Gate A/B documents and preflight checks unchanged.

## Proposed bounded compilation procedure — not executed

1. Under an already approved non-admin research session, confirm an existing authorized MetaEditor compiler is available. Record its exact executable hash/version and intended isolated build directory. If unavailable, licensing/install unclear, elevation required or security policy blocks it: stop; no installation or bypass.
2. Use a new per-run build directory outside all production/terminal data directories. Obtain the exact pinned source as inert text; verify SHA256 before compilation. Do not attach it to a production terminal, import arbitrary includes or reuse live configuration.
3. Independently review the compiler-only invocation against that installed version. It must compile the exact source to the isolated directory and bounded log without launching a terminal, connecting accounts, enabling trading, loading a DLL or using credentials. No executable command is issued by this package. Any compiler behavior requiring MT5/account startup remains outside authorization.
4. Collect compiler executable hash/version, source hash, exact EX5 hash, compile-log hash, exit/result evidence and independent source-to-binary review. Use bounded output/time/resource controls under the approved restricted worker; no scheduler/service. Do not overwrite prior artifacts. A file named EX5 or supplied hash alone is not proof of a valid build.
5. Review the resulting binary/source/build linkage independently before proposing Gate A. Do not execute the EX5 in a terminal during this preparation phase.

`execution_lab.native_prep.review_build_record` checks only supplied metadata/binary hash consistency. It intentionally accepts arbitrary fixture bytes in tests while returning native-compilation/provenance/runtime flags FALSE, demonstrating that metadata cannot promote an artifact to readiness. No EX5 format decoding, signing key, native compiler or live trust enrollment is implemented.

## Private identity/isolation checklist — retained prerequisites

- User-designated server is `VantageMarkets-Demo`; its name does not establish broker-reported DEMO mode. Exact private login/company/currency and server must be separately approved/pinned, with REAL/CONTEST/unknown rejected.
- Dedicated isolated terminal binary/build/data path; exact terminal and collector source/EX5 identities; no production configuration/credential sharing, switching or fallback.
- Independently evidenced broker-enforced investor/read-only role; account trading FALSE, terminal/script trading and DLL permissions OFF, and no existing orders/positions. No test order may be used to prove the role.
- Exact EURUSD/GBPUSD/XAUUSD/BTCUSD broker symbols supplied privately, never suffix guessing. Actual contract/tick values, volume grid, stop/freeze/fill/margin modes and currency fields must be verified at approved Gate A; fixtures do not supply them.
- Existing nonce/window, source/EX5 review, latency/quote checks, account fences and secret-redacted output controls remain mandatory. Reuse the existing Phase 7.1 approval packet.

## Native adapter/watchdog requirements added by batch 0003

Real retcode/order/deal/position identity, cancellation races, partial protection, event ordering, margin calculation/FX valuation, netting/hedging ownership, reconnect backfill and foreign exposure must be reviewed against actual broker/account semantics. The new models are fixture contracts, not implementations of those broker APIs.

The watchdog is an independently evaluated *software model with a separate ledger*, not an independently running Windows process. Native process/clock/kill-path independence, authenticated complete account snapshots, stale/disconnect escalation and independently verified flat proof require supervised certification. The model issues no close/cancel operation and cannot guarantee flattening during a disconnect.

DMB must certify its restricted worker and exact DAT task/template/workspace/peer binding before native task execution. Existing DCDL envelopes/signatures remain unchanged; no persistent worker or seven-minute poller activated. Historical-data research is a separate blocked lane, not a dependency for this preparation.
