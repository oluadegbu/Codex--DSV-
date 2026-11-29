# Test provenance and limitations

Published source baseline:1cccc132554637bf2e56ea17e00d195ee5cb9d93, fetched through
the authorized GitHub connector. Source was reconstructed in a disposable
non-root UID1000 checkout; its local Git commits support unchanged fixture-clone
tests and are not remote publication commits. Exact new DCDL source hashes are
in CERTIFICATION.json. Synthetic policy times/commit values and workspace paths
in the signed trace are explicit fixture data, not human approvals or native
worker identity evidence. Public fixture policies permit independent signature
and stream validation; no private key is retained.

Final targeted suite:22 passed. DDB aggregate66 run/65 passed/one native-Windows
skip. Core109 passed; control-plane9 passed. Existing DMB certifier100 cycles,
100 executions, zero lost/duplicate/replayed dispatches,1099 worker checks and
three overlapping trusted Linux verifier processes. Existing paper workflow3
completions, controller crash73 and same-receipt recovery PASS. BHB synthetic
regression PASS; overall external certification remains BLOCKED.

Initial disposable checkout attempts lacked the original ignore rules/schema/
baseline fixtures. This caused tracked bytecode to dirty cloned paper workers
and missing-file errors in unchanged tests. Original pinned fixture/ignore files
were restored and bytecode removed from the disposable Git index; no security
gate or product test was weakened. Logs here are the subsequent passing runs.
No failed native Codex execution was retried; these were offline fixture/test
checkout repairs only. Old journals and published certification bytes untouched.

The22 tests are included in the66 DDB total, not an additional66+22 distinct
tests. Historical Windows42pass/two skips and addon10 offline contracts are
retained at their original source, not relabeled as current native runs.
Mailboxes and synthetic receipts complete lab efforts only; zero of the66 real
project acceptance actions are marked complete by this certification.

MANIFEST.json hashes the exported test evidence before this explanatory file;
PROVENANCE.md is an additional tracked document, not an unhashed runtime input.
Production/workspace OS denial, native Windows cancellation/recovery, real
GitHub coordination delivery, OpenClaw/ChatGPT outage, notification delivery,
native delivery/claim timing and unattended scheduling remain NOT TESTED/BLOCKED.
