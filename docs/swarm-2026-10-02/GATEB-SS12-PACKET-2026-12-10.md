# §12 Freeze-Change Packet: Prospective OPEN Pair-Set for Gate B(a) (2026-12-10)

**Status:** PREREGISTERED PACKET. **This packet authorizes exactly one audit dispatch, conditional on the staged preconditions in §5 (patch merged + XRUN re-attestation PASS + subject lock acquired). None of those preconditions is met as of this packet; no dispatch is executed in this cycle.** Frontier tuple unchanged **435/28/5/0**; overall Gate B FAIL (PR #83) not rewritten.

## 1. §12 recordings

- Exact R2 premise invalidated: **none.** No R2 threshold, epsilon, or §4.4 applicability rule changes. The historical dev-corpus rows (4 `not_evaluated_no_records`, PR #78) remain exactly as recorded; this packet adds a *new* pair-set under existing rules.
- New evidence and class: prospective byte-computed c9 containment over open bytes (MEASURED class, adjudication §4 semantics with PR #81 adopted canonical encoding).
- Source/input/producer identities: §2 pins (commit refs verified by API/HEAD at packet time; content SHA-256s recorded in the execution lock JSON before any verdict computation).
- Preregistered gate fired/invalid: none fired, none proven invalid. Attainability path (b) selected PR #85.
- Downstream rows authorized/cancelled: on successful audit, Gate B element (a) closes *for the new pair-set only*; dev-corpus rows unchanged; G1/G2 still required before any held-out codec evaluation.

## 2. New OPEN structured pair-set (selection rule + named candidates)

**Selection rule (guaranteeing frozen distinct>=2 by construction):** subjects are public structured files (suffix classes `structured_json`/`structured_ndjson`/`sqlite` per real-lockbuilder `CLASS_BY_SUFFIX`); at lock-build, `derive_record_set` is run over the open bytes and the subject is admitted only if distinct record count >= 2 (asserted in the lock JSON with counts recorded). Applicability is thus the frozen §4.4 rule applied prospectively to a corpus locked before any containment verdict exists — no post-hoc exclusion (§1.5): a candidate failing the distinct>=2 assertion at lock-build is replaced under the same rule, disclosed in the lock.

Named candidates (pins verified at packet time by GitHub API/HEAD, 2026-12-11):

| Subject | Source | Pin | Framing (from bytes at lock-build) |
|---|---|---|---|
| countries.json | mledoze/countries @ `5d15c0ff8c87ef2f1f8e944093522d4b2de2dd5b` (ODbL-1.0), codeload tarball; subject = tarball `dist/countries.json` entry (enumerated at lock-build) | commit-ref + recorded archive/subject SHA-256 | json-document (top-level array, ~250 distinct objects) |
| ChinookData.json | lerocha/chinook-database @ repo HEAD (commit recorded at lock-build), `ChinookDatabase/DataSources/ChinookData.json` | commit-ref + recorded SHA-256; LICENSE.md text verified at lock-build (GitHub license NOASSERTION at packet time) | json-document |
| Chinook_Sqlite.sqlite | same repo, `ChinookDatabase/DataSources/Chinook_Sqlite.sqlite` | commit-ref + recorded SHA-256 | sqlite (11 tables, thousands of cells) |
| Chinook_Sqlite_AutoIncrementPKs.sqlite | same repo, `ChinookDatabase/DataSources/Chinook_Sqlite_AutoIncrementPKs.sqlite` | commit-ref + recorded SHA-256 | sqlite |

Pairs: C(4,2)=6, all structured-class pairs; none touches consumed/locked subjects (below). Distinct>=2 for every subject is asserted from bytes at lock-build (countries ~250 objects; Chinook tables thousands of distinct cells — expectations recorded, lock-build assertion is authoritative).

## 3. Independence proof plan (executed at lock-build/acquisition, before audit)

New subject SHA-256s screened against: (i) CHECKSUMS-24 consumed manifest (exact hash), (ii) Silesia-12/enwik8 (size + MD5 computed at acquisition vs `bench_ratio` pins), (iii) the 1,283 locked subjects' SHA-256 sets from runs 48725600386/48726265912 artifacts (hashes cited in PR #80/#82). Any hit disqualifies the subject under the selection rule (disclosed replacement). Record-set independence vs dev corpora is the audit's own output (§5), not a precondition.

## 4. Role firewall

Pair-set subjects are OPEN audit subjects (role per real-lockbuilder: discovery/synthetic_control analogues — here: public reference data, OPEN). They are **not** held-out families and authorize no promotion. Locked held-out families (1,283 subjects) and sealed I-P remain untouched by this packet (hash screens in §3 read only previously recorded hashes, never locked bytes).

## 5. Patch, re-attestation, audit — staged authorization

1. **§6 patch** (adjudication §6 items 1-10, condensed): `sqlite3`/`struct` imports with source assertions; `containment_min_records` declared (INT ge=2, no code default; value recorded in lock = 2 per PR #77 preregistration); `derive_record_set` per adopted encoding (PR #81); c9 evaluation over open pairs with §4.4 statuses and reason-string fix; Q1A-8 promotion rule; dedup-report c9 inclusion; PB-11 pair normalization; containment_verification wiring; edge evidence with both digests; positive+negative selftest controls. New frozen source SHA-256 recorded.
2. **XRUN re-attestation:** zero-codec workflow mirroring `anvil-q1a-xrun.yml` (pinned patched-tool blob/SHA assertions, selftest, deterministic fixture, semantic contract) — PASS required before step 3.
3. **Audit dispatch (the single authorized dispatch):** manual-only `contents:read`, SHA-pinned actions, full fingerprinting, subject-root broker over staged OPEN bytes at lock-pinned hashes (acquisition via packet §2 pins, hashes recorded in execution lock before audit), counters codec/network/sealed/decompression = 0, always-uploaded graph/manifest artifacts. Timing is not claimed (byte computation only), so paired-rep protocol does not apply to this job; determinism is by exact byte reproduction.
4. **Adjudication:** element (a) closes prospectively iff every pair in the new pair-set is decided (computed_containment/computed_no_containment) with zero `not_evaluated` c9 rows for that pair-set under the patched tool.

**Authorization statement:** this §12 packet is the authorization instrument for step 3's single dispatch, exercisable only after steps 1-2 merge and pass. As of this packet neither precondition exists; **no dispatch is executed in the packet cycle.** If preconditions are later met, exactly one dispatch under §5.3 is authorized and no other.
