# SS12 Audit Amendment — Single Authorized Audit Dispatch (2026-12-10)

**Status:** SINGLE AUDIT DISPATCH AUTHORIZED under SS12 packet §5.3 (preconditions: §6 patch merged PR #87, XRUN re-attestation PASS PR #89, v2 acquisition PASS run 48738994876). Byte computation only; frontier tuple unchanged **435/28/5/0**.

## Inputs (hash-pinned)

- Patched tool blob `8fde00e7…` / SHA-256 `11eda042…`; frozen tool blob `0d2467c7…` asserted unchanged in-job.
- Q1a lock `docs/swarm-2026-10-02/SS12-Q1A-LOCK.json` SHA-256 `6d47f415be89d6a6ee73cd7715a7b6a8acbf694a6cc1ea97a509141e9e17e676` (4 entries: ss12-countries-root, ss12-countries-dist, ss12-chinook-sqlite, ss12-chinook-sqlite-autoinc; role discovery; classes structured_json x2, sqlite x2; `containment_min_records=2`, evidence kind `open_bytes`, claims []), built metadata-only by `tools/gateb_ss12_lockbuild.py` from v2 `SS12-LOCK.json` (SHA-256 `c2dd69ee…`); `validate_lock` findings = **0** (local, this cycle). Tombstone empty-entries file alongside.
- Subjects re-acquired in-job under SS12-LOCK pins (archive SHAs countries `871501b6…`, chinook `9761d8a5…`) with distinct>=2 + independence screens re-asserted before audit bytes are brokered.

## Semantics asserted in-job

Patched selftest 141/141 anchor; audit over brokered subject root; Q1A-8 gate = pass (all c9 edges verified AND zero c9 not-evaluated rows for this pair-set per patched §6 item 5); zero counters (network/codec/sealed bytes/archive decompression) true. Overall verdict may remain `CORPUS_BLOCKED` (QP gates) without contradicting Q1A-8 pass — element (a) adjudication follows from Q1A-8 + c9 rows, not verdict string. Exactly one dispatch of `anvil-gateb-ss12-audit.yml` after this amendment merges.
