# Gate B(a) Attainability Disposition (2026-12-10)

**Status:** STRUCTURAL DISPOSITION RECORDED — path **(b)** selected with draft prospective specification. Local/static only; no dispatch; no locked/sealed bytes touched; overall Gate B FAIL (PR #83) not re-adjudicated.

## 1. Frozen rules (verbatim)

R2 §0 (Gate decoupling): "**Gate B does not block Gate-A-only work.** After Gate A passes, synthetic security probes, measurement-parity experiments, and adopt-class discovery/engineering jobs may run when their own prerequisites are satisfied, but their outputs remain discovery/engineering evidence and may not be laundered into promotion/generalization claims."

R2 §1 doctrine 5: "**No post-hoc gates.** If a gate is mathematically invalid, withdraw it and document the error; never tune it after observing results."

R2 §3.3: "Promotion-authoritative c9 requires either: 1. direct computation over already-open bytes for every applicable structured/container pair; or 2. a separately retained producer with pinned implementation SHA, pinned input SHA set, exact output, explicit verification semantics, and independent reproducibility."

R2 §12: "A future R3 may change R2 only by recording: exact R2 premise invalidated; new evidence and its evidence class; exact source/input/producer identities; whether a preregistered gate fired or was proven invalid; which downstream rows become authorized or cancelled. Do not silently edit R2 thresholds or reinterpret historical measurements."

## 2. Row mapping (from PR #77/#78/#83 evidence)

| Residue row | Subjects / record types | Data fact (measured run 48724839649) |
|---|---|---|
| not_evaluated_no_records (json x repeat-jsonl) | generated.json (json-document, 7,000 distinct) x generated.repeat.jsonl (ndjson, 4,000 records) | repeat distinct = 1 |
| not_evaluated_no_records (jsonl x repeat-jsonl) | generated.jsonl (ndjson, 12,000 distinct) x repeat | repeat distinct = 1 |
| not_evaluated_no_records (repeat x sqlite) | repeat x generated.sqlite (48,000 cell records, 19,803 distinct) | repeat distinct = 1 |
| not_evaluated_no_records (repeat x ndjson-columnar) | repeat x synth-ndjson-columnar (11,000 distinct) | repeat distinct = 1 |
| attestation_backed graph mode | frozen tool output while any c9 edge attested/undecided | tool lines 2368-2382/2767 (c9_status != byte_computed) |

All 4 rows share one side: generated.repeat.jsonl, an ndjson corpus of 4,000 identical records (distinct record set = 1).

## 3. Discriminating answer

**(a) Attainable on the existing corpus with a different pinned producer? NO.** Proven arithmetically: under frozen §4.4, a pair is not evaluated when `|R(X)| < 2`. `|R(repeat)| = 1` is a property of the bytes, independent of producer. Any producer implementing frozen §4 semantics yields the same 4 rows. A producer implementing a *different* rule (min-records 1, multiset containment) changes the criterion definition — that is a gate change, governed by §12/§1.5, not a producer choice under §3.3 option 2 (whose "explicit verification semantics" for c9 are the §4 semantics). The attestation_backed mode likewise cannot flip on this corpus under the frozen tool (its c9 channel cannot byte-compute, tool line 1686 reason path).

**(b) Attainable only on a prospectively preregistered new pair-set/corpus via §12 freeze-change? YES — selected.** Applicability is the frozen §4.4 rule itself (`|R| >= 2` and `>= containment_min_records`), defined before any new results exist; applying it to a new locked corpus is prospective application, not post-hoc exclusion, and changes no epsilon or threshold. Draft specification in §4.

**(c) Unattainable while the frozen attestation_backed mode stands?** True of the status quo (existing frozen tool + existing corpus), and precisely why (a) fails. (c) describes the frozen configuration, not a permanent property: the mode is an output of the frozen tool source, changeable only by a new freeze (patched source + XRUN re-attestation), which is part of path (b).

## 4. Draft prospective specification (path b; for review before any acquisition/dispatch)

1. **Premise recorded (per §12):** no R2 threshold, epsilon, or §4.4 applicability rule is changed. Invalidated premise: none — the change is a new corpus + patched producer under existing rules. Evidence class: byte-computed containment over open bytes (MEASURED).
2. **New OPEN structured pair-set:** public structured corpus subjects (JSON/NDJSON/SQLite/log framings), publisher/commit-pinned, locked with role OPEN (audit subjects, not held-out candidates — locked held-out families are not reused as graph subjects), with per-subject distinct-record counts derived from bytes at lock-build time and recorded; selection disclosed (subjects chosen so every pair satisfies the frozen applicability rule — corpus selection at lock time, before containment verdicts).
3. **Patched producer:** adjudication §6 patch contract (derive_record_set per adopted canonical encoding PR #81; `containment_min_records` declared in audit parameters, no code default; specific §4.4 statuses; Q1A-8 promotion rule). New source freeze with pinned SHA-256.
4. **Re-attestation:** XRUN-class zero-codec reproducibility run over the patched source (Gate A discipline) before any audit dispatch.
5. **Audit dispatch:** one manual-only `contents:read` GHA job over the staged subject root (brokered open bytes, counters zero codec/network/sealed/decompression); verdict reproduction = recompute from emitted artifact.
6. **Downstream rows:** Gate B element (a) c9 channel closable for the new pair-set only; historical dev-corpus rows remain as recorded (no reinterpretation). G1/G2 still required before any held-out codec evaluation.

No acquisition or dispatch is authorized by this draft; execution requires its own preregistration merge.
