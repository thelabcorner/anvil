# Gate B Final Adjudication (2026-12-10)

**Status:** FINAL ADJUDICATION RECORDED — Gate B **FAIL** (not passed). Acquisition program complete; passage requires frozen-graph closure + G1/G2, neither present. Frontier tuple unchanged **435/28/5/0**. One independence dispatch authorized herein (§4); all other counters zero.

## 1. Reconciliation

Main `255e44ec…` (PR #82). Blobs verified on origin/main: data results `20c39f64…`, data lock `b44f2dee…`, governance amendment `40b7b962…`, acquire tool `16f4c806…`, workflow `8f479e3f…`, index `6b44ef49…`. Run `48726265912` artifact re-hashed locally from retained files: `acquire-report.json` SHA-256 `9d58df9f…b5ae1a`, `provenance.txt` `0498bb5b…615be` (identical to PR #82 cites). Zero worker dispatches since that run before this cycle's preregistered independence job (run-list API returned 403 rate-limit at cycle start; rechecked before dispatch — see results PR).

## 2. Frozen rules (verbatim)

R2 §0: "This gate remains blocked by c9 plus the lack of genuinely new independent structured/numeric/executable held-out families."
R2 §3.3: "Promotion-authoritative c9 requires either: 1. direct computation over already-open bytes for every applicable structured/container pair; or 2. a separately retained producer with pinned implementation SHA, pinned input SHA set, exact output, explicit verification semantics, and independent reproducibility."
R2 §7: "Gate B remains mandatory before any held-out promotion, mechanism-generalization, or novelty claim."

## 3. Per-element dispositions

| Element | Verdict | Evidence |
|---|---|---|
| (a) Original c9 pairs/residues | **FAIL (by frozen design)** | 9 pairs byte-decided + claimed pair verified by computation (run 48724839649, PR #78); 4 `not_evaluated_no_records` excluded from closure on this corpus under adjudication §4.4/§6.5 (distinct=1 data fact); `C9.ATTEST_MISMATCH` retained as finding; §7 digests superseded by adopted encoding (PR #81 governance). Frozen-tool graph remains `attestation_backed` (tool unpatched by design). c3/c4/c5 over original PE/build subjects unevaluated on unrecoverable bytes (PR #74). |
| (b) Executable families | **PASS (acquisition)** | E-CMAKE-3.30.5 + E-MINGIT-2.56.1.2 archive-pinned MATCH (PR #80, run 48725600386); 97 subjects hash-locked pre-codec. |
| (c) Structured/numeric families | **PASS-WITH-LIMITATION (acquisition)** | S-JSONSUITE (100 subjects) + S-PLOTLY-NUMERIC (1,086 subjects) ACQUIRED (PR #82, run 48726265912); archive+subject hashes recorded pre-codec. Limitation = element (e). |
| (d) Role firewall | **PASS** | Counters re-verified from artifacts: codec_invocations=0, sealed_byte_reads=0, sealed_network_fetches=0 in runs 48723700393 / 48724839649 / 48725600386 / 48726265912; I-P untouched; locked subjects unevaluated. |
| (e) Pin strength | **PASS-WITH-NAMED-LIMITATION** | Exe archives: publisher pins verified (official SHA-256.txt / GitHub API digest) — full pin standard met. Structured/numeric archives: immutable full-commit-ref URLs with archive SHA-256 recorded at acquisition — immutability met, publisher-digest attestation NOT met (publishers publish no archive digest for codeload tarballs). No publisher MATCH is retro-claimed for S-JSONSUITE/S-PLOTLY-NUMERIC. |

**Overall Gate B: FAIL.** Acquisition completeness (b)(c)(d) does not close (a): the frozen c9 graph remains attestation-backed with by-design not-evaluated rows, and passage additionally requires G1 PASS + G2 amendment for any held-out codec use. This FAIL is evidence-stated per element, not a blanket absence claim.

## 4. Independence extension (preregistered; verdict in results PR)

Local hash-equality screen (this cycle, from retained acquisition reports, bounded): 1,283 locked subjects (97 exe + 1,186 data) — **0 SHA-256 hits** vs CHECKSUMS-24 consumed manifest, **0 size-only collisions** vs CHECKSUMS sizes, **0** vs Silesia-12/enwik8 sizes.

Record-set containment over the large Plotly subjects genuinely exceeds local bounded work (subject bytes exist only ephemerally on runners; local retention is hashes only). Exactly ONE manual-only `contents:read` dispatch is therefore preregistered: `anvil-gateb-independence.yml` running `tools/gateb_independence.py` (archive pins fail-closed incl. PR #82 archive SHAs; §4 record-set derivation via `tools/c9_containment.py`; intersections vs tracked dev record sets; counters codec/sealed = 0; always-upload). Expected (hypothesis, not result): empty hash hits and empty record overlaps. Element (c) independence verdict completes in the results PR.

## 5. Q7 prerequisite audit (retained evidence only; no dispatch)

(i) **Producer-replay artifact: PRESENT.** Pinned producer preflate-rs commit `3bcd33441849a8a25d2b26077128f4e3a88d071b`, built binary SHA-256 `0d694a709f7c8c820cc6d1078f2a079c860662038cc1822eb732e41191334879`, Silesia input pins, exact S0 outputs in `s0.json` (SHA-256 `e463c3f9…`, run 48530788683) — sufficient to freeze replay. (ii) **Prize element: FAILS on retained measurement.** Q7 adjudication table: silesia-mozilla preflate stream 15,824,716 B vs xz 13,376,240 B and Brotli 13,806,141 B (negative margin on every S0 source; fixtures likewise lose) — no cell credibly preregistrable; adjudication verbatim: "Reopening requires new measured evidence (e.g., a pinned source class where embedded-DEFLATE prevalence × prize beats whole-file dual bars) under a fresh preregistration — not a reinterpretation of S0." (iii) **Dual bars + held-out routing: SPECIFIED** (whole-file Brotli/xz bars in S0 protocol; held-out use only after Gate B + G1/G2 on locked families — none evaluated). Verdict: Q7 fails prerequisite (ii); no candidate sheet is preregistered and no Q7 dispatch is authorized.
