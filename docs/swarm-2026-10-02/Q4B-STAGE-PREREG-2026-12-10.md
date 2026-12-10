# Q4b Stage-Attribution Diagnostic Preregistration (2026-12-10)

**Status:** PREREGISTERED DIAGNOSTIC DESIGN FREEZE. No compute is dispatched by merging this document. This is a measurement/diagnostic item from the frozen R2 sequence, **not** a candidate evaluation: it cannot produce a PASS/frontier/promotion claim.

## 0. Frozen-sequence reconciliation (merged main `6c5c114d…`, index blob `12146b46…`)

Adjudicated/consumed (19 R2 rows on main): Gate A PASS (R2A/R2A2) · Q2 complete byte-only G-S PASS (R2Q2) · Q8C security complete (R2Q8/R2Q8C) · Gate B acquisition + scoped adjudication (R2GB1/R2GB2; original graph frozen `attestation_backed`) · Q7 stopped NO-GO at design (R2Q7P/R2Q7S0/R2Q7X) · fast tier shape stopped NO-GO (R2FT0/R2FT1/R2FTS1) · FastLZ stopped NO-GO (R2FL0/R2FL1/R2FLG0) · Sparse-fast stopped G05_STOP (R2SF0/R2SF1). G0.5 run list verified: exactly one dispatch (`48542231822`), no G1 spend followed the STOP.

Genuinely pending frozen items: (a) **Q4 diagnostics** — conditional in R2 (`Q4b stage decomposition only if a concrete implement/not-implement decision depends on LF-walk/postcoder/index/framing shares`); (b) sealed Gate B families awaiting a future passing candidate (untouched). No other frozen item remains runnable. This preregistration takes up (a) now, with the decisional justification in §1 satisfying the R2 condition explicitly rather than by assertion.

## 1. Named decision this diagnostic decides

Archival ratio tier (BWT backend + aux index) wins bytes on Silesia/enwik8 but decodes 3.447×–5.664× slower than Brotli with 2–9× peak RSS (I10 measured). Aux-index already bought 1.36–2.34× decode for +2.5–3.1 KB. Prior Amdahl estimate: even infinitely fast LF-walk acceleration caps near ~4.5× whole-path *only if* LF-walk is ~78% of decode time — currently unmeasured. **Decision:** fund (i) LF-walk acceleration, (ii) postcoder/stream acceleration, (iii) index-build/memory restructuring, or (iv) stop archival decode optimization (accept ratio-only tier). Q4b stage shares are the evidence that selects among these; that is the concrete implement/not-implement decision R2 requires.

## 2. Method (frozen; implementation amendment next)

Instrumented diagnostic build only (`ANVIL_STAGE_PROFILE` compile-time flag on a branch; production binary unchanged): monotonic stage timers around (1) aux-index load/build, (2) LF-walk inverse-BWT, (3) postcoder entropy decode, (4) CRC/framing/misc residual. Files: Silesia `dickens` + `webster` (consumed canonical, fetched pinned size+MD5 fail-closed) + `generated.sqlite` dev control. Protocol: same-job, `taskset -c 0`, 1 warmup + ≥7 reps/file, medians + robust CV (gate >15% ⇒ `BLOCKED_INFRA` for that file), raw reps retained, full fingerprint (commit/binary SHA, runner, toolchain), always-upload. Correctness: instrumented decode output SHA must equal source per rep. No timing claims beyond stage-share decision use; no cross-job splicing.

## 3. Frozen decision rule

- LF-walk share ≥50% of decode wall on **both** Silesia files ⇒ authorize (i) LF-walk follow-on design amendment.
- Postcoder share ≥50% on both ⇒ authorize (ii).
- Aux-index build+load share ≥50% on both ⇒ authorize (iii) memory/index restructuring amendment.
- No stage ≥50% (diffuse profile) ⇒ **archival decode lane NO-GO**: stop BWT decode optimization, accept ratio-only tier.
- Shares within 10 points of each other, or CV-blocked ⇒ `BLOCKED_INFRA`/inconclusive record; no follow-on without a new diagnostic amendment.

## 4. Boundaries

Diagnostic only: no candidate PASS, frontier, or promotion claim can follow from Q4b. Sealed I–P untouched (consumed canonical + dev control only). No codec wire/default changes in the diagnostic build; instrumentation points and exact counter definitions are frozen in the implementation amendment before dispatch. Closed R2 lanes receive zero compute under this document. Frontier tuple at preregistration: **435 DOMINATED / 28 DEGENERATE / 5 FRONT-GAP / 0 FRONT-CROSSING** (unchanged).
