# Decision Request + A70 Profile Diagnostic Amendment (2026-12-11)

**Status:** DECISION REQUEST FILED + ONE PROFILE DISPATCH AUTHORIZED. Zero dispatches in this PR. Frontier tuple unchanged **435/28/5/0**; Gate B prospective-scope only; no LOCKED subject touched.

## Track 1 — Specific decision request (verbatim reopening options, PR #110 §4)

> Precise external decisions that would reopen: (i) user authorization of a new semantics direction outside the mapped lineage (with §12 freeze-change recording if it revisits any closed lane), or (ii) new measured evidence meeting a stated reopening threshold already on record (A70: >72.3% eliminable share same-job profile, or libsais-independent inverse >= 3.61x bit-exact), or (iii) acceptance of this consolidated exhaustion as closeout.

No mechanism compute proceeds under (i)/(iii) pending reply. Track 2 below continues regardless under the NO-BLOCKER amendment: it is a measurement on consumed diagnostic corpora, not mechanism implementation and not a crossing claim.

## Track 2 — A70 reopening PROFILE diagnostic (preregistered here, before dispatch)

- **Question:** on the current aux-BWT decode path, is the predeclared candidate eliminable share above the frozen reopening threshold? Profile only — no A70/A91 implementation, no wire change.
- **Corpora (consumed diagnostic only):** Silesia dickens/webster from the pinned mirror, size+MD5 fail-closed vs `tools/bench_ratio.py` (dickens 10,192,446 B / `88334708559f6db57d79096bc0aca07e`; webster 41,458,703 B / `474931ad907ac27bf962c75ded46c069`). Explicitly not held-out evidence.
- **Binaries:** same source commit, cmake Release + clang-18; plain (`ANVIL_STAGE_PROFILE=OFF`) and profile (`ON`) builds. Encode once per file with the plain binary (`--parse=ratio --ratio-backend=bwt --bwt-aux=on`); wire bytes identical by construction (counters compile-time only).
- **Protocol:** manual-only `contents: read` workflow, SHA-pinned checkout/upload actions, full fingerprinting (commit, source blob, driver + both binary SHA-256s, uname/lscpu/cpuflags, compiler/cmake/python versions). 2 warmup rounds + 7 scored rounds; within each round file order alternates and profile/plain order alternates (AB/BA), all decodes under `taskset -c 0` in one job/VM; external wall time captured per decode by the driver; every decode roundtrip-verified against the source SHA-256; raw reps retained; seeded bootstrap (seed 20261211, 10,000 resamples, median, percentile 95% CI); robust-CV gate 15% on profile total_ns and profile wall time; no outlier deletion; always-uploaded artifacts.
- **Predeclared primary statistic:** per rep, `candidate_share = (index_ns + lf_ns) / total_ns`, where index = header+aux-index parse, lf = libsais inverse-walk stage (incl. its work-array allocation), total = whole `bwt_backend_decode` profiled time (denominator stated explicitly). This is the generous upper bound a libsais-independent inverse could remove (postcoder share reported separately, not in the numerator; even a zero-cost replacement inverse leaves post + index parsing + caller overhead).
- **Reopening criterion (frozen):** profile branch passes iff on **both** files the median candidate share > 0.723 **and** the bootstrap CI95 lower bound > 0.723, with no CV/roundtrip block. The alternative branch (libsais-independent inverse >= 3.61x bit-exact on identical streams) is **not** tested by this profile (no implementation exists in this cycle) and remains a separate reopening route requiring its own preregistration.
- **Predeclared next step:** if the profile passes, the next cycle preregisters the A70 scout (complete-vector paired protocol, same-transform + dual bars) before any implementation compute. If it fails (or is infra-blocked), the negative is recorded in ledger/index and converted — per the NO-BLOCKER rule — into the next lineage/decision step (decision options above remain the mechanism path; no repeated paper loop).

Exactly one dispatch of `anvil-gateb-a70-profile.yml` is authorized after this amendment merges.
