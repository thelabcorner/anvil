# Gate B Adjudication of c9 Residues + Replacement Executable Lock (2026-12-10)

**Status:** ADJUDICATION + ONE ACQUISITION DISPATCH AUTHORIZED. Zero codec/sealed access in this cycle's acquisition; no promotion claim; frontier tuple unchanged **435/28/5/0**. Sealed AITDCC I-P untouched.

## 1. Reconciliation

Main `2bbb8908…` (PR #78). Blobs verified on origin/main: c9 results `732b813e…`, c9 workflow `aef46698…`, c9 tool `d385bdaf…`, evidence index `8d94ecf4…`. Frozen Q1a tool SHA-256 `c0c027e15f…` unchanged (XRUN anchor). Run `48724839649` artifact `c9-report.json` recomputed SHA-256 `36ebf6e6…32d288` (PR #78). Zero dispatches since PR #78 (latest run overall remains 48724839649, the c9 run itself).

## 2. Residue dispositions under frozen rules (quoted verbatim)

Frozen authority (R2 §3.3): "Promotion-authoritative c9 requires either: 1. direct computation over already-open bytes for every applicable structured/container pair; or 2. a separately retained producer with pinned implementation SHA, pinned input SHA set, exact output, explicit verification semantics, and independent reproducibility." And (R2 §7): "Gate B remains mandatory before any held-out promotion, mechanism-generalization, or novelty claim."

### (a) computed_containment with C9.ATTEST_MISMATCH — pair PASSES by computation; attestation FAILS by design finding

Q1A-C9 adjudication §4.4 (verbatim): "attestation present on a pair the computation also decides | one edge, `evaluated_from: "open_bytes"`, `verified: true`; the attestation is retained in `evidence.attestation` and **cross-checked**: `record_set_sha256` must equal the computed digest or a `C9.ATTEST_MISMATCH` finding fires".

Disposition: the generated-json/generated-sqlite pair is decided by direct computation over open bytes (R2 §3.3 option 1 satisfied for this pair); the mismatch finding correctly indicts the attestation (its digest `a51b59b1…` is over prose, adjudication §2.1), not the pair. Closure condition: a future lock revision drops or recomputes the attestation (producer act); no further compute can or need change the pair verdict.

### (b) 4x not_evaluated_no_records — EXCLUDED from closure by frozen rule on this corpus

Adjudication §4.4 (verbatim): "bytes present, framing is `none`, or `|R(X)| < 2` | c9 **not evaluated** for the pair, `not_evaluated_no_records`, `waived: false`. Recorded, never clean." And §4.3: fires iff "`R(X) ⊊ R(Y)` and `|R(X)| >= containment_min_records` and `|R(X)| >= 2`".

Disposition: generated-repeat-jsonl has distinct=1 (measured, run 48724839649: 4,000 records / 1 distinct), a data fact no computation can alter. Under adjudication §6 item 5 ("`Q1A-8` promotes to `pass` **only** when every c9 edge is `verified is True` **and** the `not_evaluated` list contains zero `criterion == "c9"` rows"), Q1A-8 cannot pass on this portfolio while those rows exist — by frozen design, recorded-not-evaluated is the honest terminal status for these 4 pairs on this corpus. Closure condition: a new lock revision over different corpus contents (a corpus act, not compute); the frozen tool's graph verdict remains `CORPUS_BLOCKED` regardless (adjudication §7 item 13: "A patch that reaches `ADMISSIBLE_PILOT` on this portfolio is a bug, not a success").

### (c) Unreproduced §7 digest values — EXCLUDED by underspecification; verdicts unaffected

Adjudication §4.2 (verbatim fragment): "object -> b\"o{\" + sorted-by-key (len-prefixed json key + \"=\" + canonical_value(v)) + b\"}\" — the pseudocode never defines the exact byte layout of the len-prefixed key. Adjudication §7 item 7 expects `record_set_sha256` to equal `sha256(canon(sorted(R(generated.json))))` with reproduced values `84250a19…` / `619474fe…` under the adjudication author's probe encoding.

Disposition: our implementation follows the dirty-variant reference encoding (lines 1426-1459); four object-key encoding variants were tried locally and none reproduces §7 values, while every §5.1 count and every pair verdict reproduces exactly on both local and runner executions. Frozen rules therefore neither pass nor fail the standalone computation on digest values — the criterion is underspecified (a specification defect, closed only by an encoding amendment with exact byte layout, preregistered before reliance). Digest values in our artifact are self-consistent under the declared encoding and recomputable by any third party with `tools/c9_containment.py`.

## 3. c3/c4/c5 residue and replacement executable family

Byte criteria c3/c4/c5 over anvil.exe, anvil_bench.exe and pe-*.exe remain unevaluated on genuinely unrecoverable bytes (PR #74 per-subject evidence; staging run 48723700393 confirms NOT-RETRIEVABLE-VERIFIED). Replacement (this amendment authorizes locking + one acquisition run; lock: `GATEB-EXE-LOCK.json`):

| Family | Publisher source | Archive pin (recorded pre-dispatch) | License |
|---|---|---|---|
| E-CMAKE-3.30.5 | cmake.org official SHA-256.txt | 45,417,243 B, sha256 `5ab6e1fa…710004b` | BSD-3-Clause |
| E-MINGIT-2.56.1.2 | git-for-windows GitHub API asset digest | 52,686,313 B, sha256 `e9a9cad9…f30d28` | GPL-2.0 |

Role firewall: extracted .exe subjects are `heldout_candidate_sealed_until_G1_PASS_plus_G2_amendment` (hash-locked at acquisition, before any codec run; no codec evaluation authorized here). Inadmissible as held-out (consumed/dev): all tests/corpus subjects, Silesia-12, enwik8. Untouched sealed: AITDCC I-P.

Structured/numeric confirmation from the real lock: its structured subjects (generated.*, synth-ndjson-columnar) and numeric subjects (synth-*) are `synthetic_control` dev corpora — confirmed inadmissible as held-out families; no independent structured/numeric held-out lock exists yet (AITDCC families remain the sealed candidates, untouched).

## 4. Authorized spend

Exactly one dispatch of `anvil-gateb-acquire-exe.yml` after this amendment merges (publisher-pinned URLs, fail-closed archive SHA-256, .exe enumeration + hashing, always-upload). Per-subject MATCH/MISMATCH/FETCH_FAIL reported with evidence; no blanket claims.
