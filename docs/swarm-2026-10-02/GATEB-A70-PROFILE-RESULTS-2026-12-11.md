# A70 Profile Diagnostic Results (2026-12-11)

**Status:** PROFILE THRESHOLD NOT MET. No A70 implementation authorized. Frontier tuple unchanged **435/28/5/0**; locked subjects untouched; this diagnostic cannot by itself claim a crossing.

## Run identity

Run `48877772989` (success, head `9dccb869…`, PR #111). Artifact hashes recomputed locally from downloaded files: `profile-results.json` SHA-256 `5080362f40571d84dc94bd802752704d3f420741e83d6490b68c5795f7a2d4af`; `provenance.txt` `b49dc6d975b3783ab1c1fa683178be7507a5d47a03570294aec38871a4fc79e4`; `a70-selftest.txt` `30b1b4bfb6527db2bf5e24f2ddbfa7e41c25e2c7f337347238bd33afd76ca05a`. Provenance pins: src blob `e29ad2b6…`, driver `1e641630…`, q4b driver `a17aa740…`, plain binary `dc0a5451…`, profile binary `7b3dd8fd…`; runner AMD EPYC 9V45, clang 18.1.3, cmake 3.31.6, Python 3.12.3. Protocol as preregistered: pinned Silesia dickens/webster (MD5 fail-closed in-driver), 2 warmups + 7 scored interleaved rounds, taskset -c 0, profile/plain AB/BA order alternation, every decode roundtrip-SHA-verified, raw reps retained, seeded bootstrap (seed 20261211, 10,000 median resamples).

## Results (per-file, candidate = (index+lf)/total_ns)

| File | Candidate median | Bootstrap CI95 | Post median | LF median | Amdahl cap (candidate elim.) | CV total/wall | Verdict input |
|---|---:|---|---:|---:|---:|---:|---|
| dickens | 0.309706 | [0.306369, 0.326180] | 0.689730 | 0.309704 | 1.4487x | 0.0142 / 0.0148 | below 0.723 |
| webster | 0.434935 | [0.426920, 0.436803] | 0.564688 | 0.434935 | 1.7697x | 0.0162 / 0.0166 | below 0.723 |

Instrumentation overhead (profile/plain external wall geo): dickens 0.9982x, webster 1.0103x — profile does not distort the path. Encoded bytes: dickens 2,574,367 (matches retained Q4b encoding), webster 7,319,896. All scored reps ok=true, unblocked. Even the generous upper bound (entire index+LF stages eliminated for free) caps decode speedup at 1.45x/1.77x, far below the frozen 3.61x recovery threshold; post-elimination caps are 3.223x/2.297x and belong to the already-falsified postcoder route (measured 1.179x aggregate, PR #98), not to a libsais-independent inverse.

## Adjudication + next step (NO-BLOCKER conversion)

Profile branch of A70 reopening evidence **fails decisively on both files** (upper CI bounds 0.326/0.437 vs required lower-bound >0.723). The alternative branch (libsais-independent inverse >=3.61x bit-exact) was not tested by this profile (no implementation) and would require its own preregistration; nothing in this profile supports expecting it, since the stage it would replace is only 31-43% of decode. No A70/A91 implementation dispatch is authorized.

Next step, per the preregistered conversion rule: a NEW lineage mapping for decoder semantics outside the PR #103 mapped set (element-(2)-first, not a repeat of PR96-103 sweeps), drafted as a preregistration-ready decision item only if a separator survives; otherwise the PR #111 decision request (options i/iii) remains the mechanism path. Zero further dispatches until one of those produces a passing candidate.
