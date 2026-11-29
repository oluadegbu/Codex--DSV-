# DAT MT5 revised coordination contract

Authority: operator-directed strategy execution supported by intelligent risk assessment. This is a development specification, not a broker connection or order authorization. PR2 remains the product workstream and is not modified here.

Execution engineering inputs: versioned operator-selected strategy and parameter hash; exact account/server/symbol/timeframe binding; explicit approval scope and expiry; deterministic position/exposure/loss/staleness limits; kill-switch and independent account-isolation evidence. Missing or uncertain mandatory input => reject. Intelligent assessment may explain uncertainty and recommend reduced activity, but cannot widen approved limits or replace deterministic controls.

Historical study inputs are optional advisory context for operator-selected strategies: provenance, costs, out-of-sample period, sample size and uncertainty, explicitly UNKNOWN when absent. Failed/missing profitability alone must not become a universal prerequisite for engineering or authorized operator selection. Conversely a profitable study never grants authority or overrides a risk rejection.

Required product acceptance cases: no authority rejected; wrong account rejected; stale or breached mandatory risk rejected; kill switch rejected; valid mandatory context with missing/negative historical evidence produces advisory warnings without granting new authority; positive research with failed hard gate rejected. Assessment and hard decision artifacts must identify their source and scope. Real adapter execution, Gate A, Gate B and live authorization remain separate.

Research lane: existing Phase6.6S audit -> rights/data qualification -> chronological research. Preserve frozen evaluated periods and sealed 2026 holdout. Do not consume held-out data merely because the objective changed.
