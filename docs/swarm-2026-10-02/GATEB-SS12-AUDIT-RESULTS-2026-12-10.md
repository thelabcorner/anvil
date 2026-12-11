# SS12 Audit Results + Fresh Gate B Adjudication (2026-12-10)

**Status:** SINGLE AUDIT DISPATCH EXECUTED. Job conclusion `failure` was an assert-script bug in the workflow (gate dict key `gate` vs actual `gate_id`); the audit itself completed and emitted all artifacts, from which semantics are recomputed below. No second dispatch made (single-dispatch authorization honored). Frontier tuple unchanged **435/28/5/0**.

## 1. Run identity

- Workflow `anvil-gateb-ss12-audit.yml` (blob `ba50951f...`), main `0d95be3e96d7c45309facebdb22e7b7fa0d65917` (PR #92).
- Run `48739448777`, conclusion `failure` (assert step only), head `0d95be3e...`.
- Artifact hashes recomputed locally from downloaded files: `admissibility-report.json` SHA-256 `0cf188ee6986c92defdcfe5287ed4633a6b8bbfdbd23aeab7a0e87886f376da7`; `artifact-manifest.json` `a62bb7a99e6362ce2add36be690c27e45e4cb6125f63fc00b3e0697a01892c11`; `provenance.txt` SHA-256 `4eb94ddeda4c95fabb20502891562f8f0e82dcdc1413f48589eaf3f4fa3ef9f8`.

## 2. Audit semantics (recomputed from artifact, not the failed assert)

- Anchors passed in-job (patched `11eda042...`, frozen `c0c027e1...`, lock `6d47f415...`); selftest 141 anchor passed; in-job re-acquisition passed (subjects brokered, `open_byte_reads=8` incl. re-derivations).
- Q1A-8: **pass** — `c9_verification=byte_computed`, edges total 1 / byte-computed 1 / attestation-only 0, `c9_not_evaluated_count=0`, sqlite reads 132,898 / databases decoded 2.
- The one containment: `ss12-chinook-sqlite` strict-subset `ss12-chinook-sqlite-autoinc`, `verified=true`, `evaluated_from=open_bytes`. Other 5 pairs decided no-containment. Zero c9 not-evaluated rows.
- `graph_verification=fully_verified`, `audit_complete=true`, verdict `CORPUS_BLOCKED` solely via `QP-NO-PROMOTE` (promotion_authorized=false everywhere) — as designed for a discovery pair-set.
- Counters: zero_network/codec/sealed_bytes/archive_decompression all true.

## 3. Fresh Gate B adjudication (SS12 prospective scope)

| Element | Verdict |
|---|---|
| (a) original dev-corpus c9 | **FAIL unchanged** (4 no_records rows + frozen attestation_backed graph; not rewritten) |
| (a-prospective) new pair-set c9 via patched producer | **PASS** — Q1A-8 pass, byte_computed, zero c9 rows over the 6 SS12 pairs (R2 §3.3 option 1/2 satisfied for this pair-set) |
| (b) executable families | PASS (unchanged, PR #80) |
| (c) structured/numeric families + independence | PASS-WITH-LIMITATION + independence PASS (unchanged, PR #82/PR #84) |
| (d) role firewall | PASS (zero counters re-verified this run) |
| (e) pin strength | limitation stands for commit-ref data families; exe publisher pins full |

**Gate B overall: PASS under SS12 prospective scope** (new pair-set + locked families), with old-corpus element (a) explicitly unchanged and element (e) limitation named. This authorizes no promotion/generalization/novelty claim and no codec evaluation: G2 amendment is the next required act before any locked subject may be codec-evaluated, and mechanism candidates still must pass the novelty/Pareto gate. The workflow assert-script bug (`gate` → `gate_id`) is fixed in this PR without re-dispatch; audit evidence above is recomputed from the retained artifact, hash-cited.
