# Offline execution development — asynchronous event contract

2026-11-29. Non-trading / fail-closed. Engineering proceeds independently of historical strategy validation.

Added a pure offline event-reconciliation prototype and 12 tests without modifying the existing operator runtime, Controller, SimBroker or earlier certificates. It models ACK, partial cumulative fills, full fill, asynchronous rejection and cancellation with retained filled exposure. Exact duplicate events are suppressed; conflicting replays, wrong account/intent/side/quantity, regressing fills and unexpected post-terminal events are rejected. Sequence gaps and missing acknowledgements require independent reconciliation. Every result explicitly denies submission retry and execution authority.

**177 tests pass: 12 new + all 165 previous checks**, with two identical final certificates (SHA256 `25aae1b40ed1bc4fcb355a3b50705b562dc3f38a4d24a542d5a743200e1fbde4`). Reproduce from research/dat_mt5_edge:

    python -m operator_strategy.certify_events

[Evidence](results/adapter_verification.json). All prior certificate files remain unchanged.

This is **not integrated into the atomic full-fill simulator or an actual broker adapter**. It supplies a reviewed-contract starting point; it does not prove real broker semantics, authenticate external events, persist an event stream, execute partial-position management or provide production recovery. Terminal events with later fills are quarantined for independent position/deal snapshot reconciliation rather than guessed away. Cumulative quantities are synthetic lot units, not certified broker contracts. Real partial-fill stop protection, order/deal/position linkage, netting/hedging, fees, FX margin and watchdog semantics remain blockers.

Next offline step: independently review this contract, then test recorded synthetic order/deal/position snapshots and partial-position risk/protection reconciliation before integration. No profitability prerequisite, real account permission or Gate A/B authorization is added.
