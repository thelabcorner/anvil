# §6 Patch Status — Byte-Computed c9 in Patched Q1a Tool (2026-12-10)

**Status:** PATCH IMPLEMENTED ON COPY; SELFTEST GREEN. Frozen tool untouched. No dispatch (XRUN re-attestation + acquisition are next preconditions per SS12 packet §5). Frontier tuple unchanged **435/28/5/0**.

## 1. Artifacts

- Frozen tool: `prototypes/swarm-2026-10-02/q1a-corpus-lock/space-bunny/q1a_corpus_lock.py` — unchanged (SHA-256 `c0c027e15f…`, XRUN anchors intact).
- Patched copy: `q1a_corpus_lock_patched.py` (same directory), self-reported source SHA-256 `11eda04252500727c45ecff766dbd0eb9e1132b82b14f2d81ca8b84bc5c17033` (recompute from file in PR record).

## 2. §6 item disposition

| Item | Status | Implementation |
|---|---|---|
| 1 imports + AST assert | DONE | `sqlite3`/`struct` imports; W16.8b asserts every `sqlite3.connect` arg is literal `":memory:"` and `deserialize` is used; neither module in `_FORBIDDEN_IMPORTS` |
| 2 containment_min_records | DONE | `AUDIT_PARAM_OBJ` field INT ge=2 (auto-joins `REQUIRED_AUDIT_PARAMETERS` + threshold lint); fixture declares 2; params threaded to graph builder; no code default beyond schema floor read from lock |
| 3 derive_record_set | DONE | Ported §4.1-4.2 semantics (framing from bytes; CAST AS BLOB cells; NULL→`n`; name-ordered tables/columns; adopted canonical encoding PR #81); total function |
| 4 c9 evaluation | DONE | Claimed pairs cross-checked (ATTEST_MATCH/MISMATCH/UNSUBSTANTIATED, invalid-claim rows for unknown/self/duplicate); unclaimed structured pairs byte-computed; §4.4 statuses incl. truthful `not_evaluated_no_bytes` only when broker genuinely has nothing; false reason string removed |
| 5 Q1A-8 promotion | DONE | pass iff every c9 edge verified AND zero c9 not_evaluated rows; evidence carries counts + sqlite counters |
| 6 dedup-report filter | DONE | edges filter includes c9 |
| 7 PB-11 normalization | DONE | `computed_pairs` built from sorted tuples |
| 8 CV/evidence-kind wiring | DONE | `C9.CV_MISMATCH` if lock declares byte_computed while status differs; `C9.EVIDENCE_KIND` if declared_manifest with computed edges |
| 9 edge evidence | DONE | c9 edges carry contained/container ids + both record-set digests; attestation retained under `evidence.attestation` |
| 10 positive/negative controls | DONE (adapted) | W4.8: synthetic brokered superset pair fires verified `open_bytes` edge with claims deleted. W4.9a-d: strict-subset derivation, superset-field non-containment, equal-set non-firing, malformed NaN/dup-key/lone-surrogate never raise. Deviation note: adjudication §6.10 sketches a disjoint-metadata fixture pair; fixture's own container is manifest-only by design (fx-arch-m: external_mixed, no brokered bytes, fx-json-a distinct=1), so the control uses mutated brokered bytes on the fixture graph instead of a new disjoint-metadata lock — same assertion (delete claim, edge still fires from bytes) |

Supporting changes: `ByteIndex` retains brokered `data` (slots) for record derivation; `ExposureGuard` gains `sqlite_record_reads`/`sqlite_databases_decoded` counters surfaced in `counters.json` and Q1A-8 evidence; fixture lock declares `containment_evidence_kind=open_bytes`, `containment_min_records=2` (fixture bytes changed vs frozen fixture — new freeze candidate, XRUN anchors for frozen tool unaffected).

## 3. Selftest evidence (local bounded runs this cycle)

| | Frozen | Patched |
|---|---|---|
| Checks | 135 / 0 failed | **141 / 0 failed** (exit 0) |
| Fixture edges | 30 | 30 |
| Fixture not_evaluated | 113 | 115 |
| c9 not_evaluated rows | 14 (9x no_bytes mislabeled) | 16 (5 sealed, 6 no_records, 4 no_decoder, 1 truthful no_bytes) |
| Fixture verdict | CORPUS_BLOCKED | CORPUS_BLOCKED |

Delta explanation (measured by direct fixture audit on both modules): the 9 frozen mislabeled `no_bytes` rows become truthful specific statuses under computation (fx-json-a distinct=1 → no_records; fx-sqlite derivation error → no_decoder; claimed fx-arch-m pair with no brokered bytes → 1 true no_bytes). Both claimed attestation edges remain `verified=false` on the fixture (containers not byte-decidable there), so fixture verdict/units/findings counts are otherwise unchanged.

## 4. Next preconditions (SS12 packet §5)

XRUN re-attestation workflow for the patched source (zero-codec, pinned patched blob/SHA assertions) → subject-root acquisition under §2 pins → single audit dispatch. None executed in this cycle.
