# Gate B c9 Pair Mapping + Containment Computation Amendment (2026-12-10)

**Status:** PAIR MAPPING PUBLISHED; ONE CONTAINMENT DISPATCH AUTHORIZED under this amendment. Zero codec/network/sealed-byte/archive-decompression counters; frozen tools untouched; no promotion claim; frontier tuple unchanged **435/28/5/0**.

## 1. Reconciliation (>= PR #76)

Main `9a282427…` (PR #76). Blobs: lock-tool amendment `a573b562…`, real lock `0d446135…`, stage results `b10c0b23…`, `build_real_lock.py` `041f8e73…`, `gateb_stage_verify.py` `d9889cca…`, stage workflow `06b85da6…`, evidence index `9f509c27…`. Staging report (run 48723700393) SHA-256 `1802b6f3037627c7b979f7162032ad30472f9947f21c70ebbaf3028e595d9ed9` (PR #76). Zero dispatches since PR #76 merge (latest run remains 48723700393).

## 2. The 9 unevaluated c9 pairs, derived (not asserted)

Frozen tool (`q1a_corpus_lock.py` blob `0d2467c7…`, lines 1662-1690): for every pair of OPEN entries whose lock class is in {`sqlite`, `structured_json`, `structured_ndjson`, `mixed_validity`} with no declared containment claim and bytes brokered, the pair is emitted `not_evaluated_no_bytes`. Real-lock classes come from the operator `build_real_lock.py` `CLASS_BY_SUFFIX` (operator tree, SHA-256 `cd200f22…`): `.json`→structured_json, `.jsonl`/`.ndjson`→structured_ndjson, `.sqlite`→sqlite, `.log`→text_log, `.bin`→random_incompressible, `.exe`→executable, `.md`→text_log, `.cpp`→source_code. No subject maps to `mixed_validity`.

Structured set (5): `generated-json`, `generated-jsonl`, `generated-repeat-jsonl`, `generated-sqlite`, `synth-ndjson-columnar`. Pairs C(5,2)=10. One declared claim exists (`generated-json` contained in `generated-sqlite`, operator builder lines 346-355) → attested c9 edge, `verified=false`. Remaining **9 = the unevaluated cases** (matches R2 §3.2 count and operator adjudication §2.2):

| # | Pair | Staging disposition (run 48723700393) | Class |
|---|---|---|---|
| 1 | generated-json x generated-jsonl | both tracked MATCH | both-sides-MATCH |
| 2 | generated-json x generated-repeat-jsonl | both tracked MATCH | both-sides-MATCH |
| 3 | generated-json x synth-ndjson-columnar | both tracked MATCH | both-sides-MATCH |
| 4 | generated-jsonl x generated-repeat-jsonl | both tracked MATCH | both-sides-MATCH |
| 5 | generated-jsonl x generated-sqlite | both tracked MATCH | both-sides-MATCH |
| 6 | generated-jsonl x synth-ndjson-columnar | both tracked MATCH | both-sides-MATCH |
| 7 | generated-repeat-jsonl x generated-sqlite | both tracked MATCH | both-sides-MATCH |
| 8 | generated-repeat-jsonl x synth-ndjson-columnar | both tracked MATCH | both-sides-MATCH |
| 9 | generated-sqlite x synth-ndjson-columnar | both tracked MATCH | both-sides-MATCH |
| (claimed) | generated-json x generated-sqlite | both tracked MATCH; attested edge exists | both-sides-MATCH + attestation cross-check |

**No pair touches a missing subject; none is byte-closed by PR #73** (that containment covered the sealed AITDCC tree vs dev-corpus hashes, a different pair set). The earlier blanket "9 cases cannot be byte-closed" is therefore withdrawn and replaced by this table: all 9 are computable over already-open, hash-verified bytes. The 8 NOT-RETRIEVABLE subjects (PE/build outputs) are in no c9 pair (executable/random classes), so this computation is unaffected by them.

## 3. Computation preregistration (Q1A-C9 adjudication §4, operator tree SHA-256 `822beec4...`)

- Implementation: new standalone `tools/c9_containment.py` implementing adjudication §4.1-4.4 (framing derived from bytes; type-tagged canonicalization; SQLite via `CAST(col AS BLOB)` through `:memory:` + `deserialize()` only; NULL → `n`; name-ordered tables/columns). Frozen Q1a tool bytes are NOT modified (XRUN anchors preserved). Encoding choices replicate the operator reference implementation (dirty-variant tool lines 1422-1605, SHA-256 `14452295...` per XRUN erratum); record-set digest = `canon_sha256(sorted(R))` with frozen-tool `canon` (lines 404-418). Local smoke (validation only, excluded as evidence) reproduced every §5.1 count and verdict exactly (7000/12000/4000-distinct-1/48000-distinct-19803/11000, exactly one containment json-into-sqlite, ATTEST_MISMATCH on the claimed pair); §7 digest *values* (`84250a19…`/`619474fe…`) are NOT reproduced — tried object-key encoding variants all diverge, i.e. the §4.2 pseudocode leaves that encoding underdetermined and the §7 probe encoding differs from the dirty-variant reference. Digests in our artifact are therefore self-consistent under this tool's declared encoding, comparable by recomputation with the tool, not by §7 values. Verdicts (subset relations) are encoding-invariant here because equivalence structure matches on every pair.
- `containment_min_records = 2` (declared here before dispatch; adjudication §6 item 2 requires the field INT ge=2 with no code default and specifies no larger value). Rule (§4.3): fires iff `R(X) ⊊ R(Y)` and `|R(X)| >= max(2, containment_min_records)`.
- Statuses per §4.4 emitted truthfully (`not_evaluated_no_records` when `|R|<2`, etc.); attestation on the claimed pair cross-checked (`C9.ATTEST_MISMATCH` expected: attested `a51b59b1…` is a prose digest, adjudication §2.1).
- Hypothesis (operator §5.1, to be confirmed/refuted by the GHA run, not assumed): exactly one containment (json strict-subset sqlite); repeat-jsonl pairs `not_evaluated_no_records` (distinct=1); other pairs computed-no-containment.
- Counters asserted zero: codec_invocations, network_ops, archive_decompressions, sealed_byte_reads. SQLite counters reported (`sqlite_databases_decoded`, `sqlite_record_reads`).
- Exactly **one** dispatch of `anvil-gateb-c9.yml` (manual-only, `contents:read`, pinned actions) after this amendment merges; artifact hashes recomputed independently before the adjudication PR. Pairs touching absent bytes (none expected) would emit `not_evaluated_no_bytes`, never attestation-verified.
