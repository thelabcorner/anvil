# Sparse-Fast Candidate Preregistration — Design Freeze (2026-12-10)

**Status:** PREREGISTERED DESIGN FREEZE. No compute is dispatched by merging this document. The only authorized next step is the G0.5 work-oracle dispatch frozen in §5 (after merge), then G1 paired timing only if G0.5 passes.

## 0. Frozen-sequence reconciliation (from merged main `47d76948…`, index blob `a1fe539d…`)

| Item | State | Evidence |
|---|---|---|
| Gate A / XRUN | PASS adjudicated | R2A, R2A2 |
| Q2 parity | Complete byte-only, G-S PASS, D_ref withheld | R2Q2 |
| Q8 security | Complete; SLACK_CONFIRMED (security ceiling only) | R2Q8, R2Q8C |
| Gate B acquisition + adjudication | Families locked & verified; scoped PASSED-FOR-NEW-FAMILIES; original graph frozen attestation_backed | R2GB1, R2GB2 |
| Q7 DEFLATE reconstruction | STOPPED NO-GO at S1/S2-design | R2Q7X |
| Fast tier `--parse=shape` | STOPPED NO-GO at S1 paired timing | R2FTS1 |
| FastLZ (mode 18) | STOPPED NO-GO at G0 byte oracle | R2FLG0 |
| Q4a/Q4b diagnostics | Conditional only (decisional justification required) — not candidates | R2 matrix §6 |
| Gate B sealed families (AITDCC I–P) | Locked, untouched, awaiting a passing candidate | R2GB1/R2GB2 |

No unconsumed frozen item is runnable without this preregistration. Closed R2 lanes (H2/TCOPY/PNRA as constituted, FLI, CAM seeding, generic routing, canonical `--parse=ratio` parser work, fixed-cap BWT subblocking, G4/G5B/G5D-as-constituted, Q3/Q6/Q9) receive zero compute under this document.

## 1. Single declared configuration (frozen)

**Candidate = ANVIL `--parse=sparse --entropy=rans --block=262144`** (existing mode-11 sparse-corrected reference wire, single-pass greedy sparse parse with structural channels at CLI defaults, separated-stream static rANS; binary SHA pinned at dispatch). No `auto`, no best-of-modes, no post-hoc selection. Sparse-corrected copies are the mechanism itself (no separate pre-transform), so whole-task dual bars are the applicable controls; exact-LZ greedy-rANS (mode 10, same parse family without corrections) is recorded as the causal ablation arm.

## 2. Prior-art lineage & novelty adjudication

Occupied: VCDIFF/RFC 3284 COPY+ADD/RUN self-referential copy-with-corrections, bsdiff, Zdelta, DNA approximate-repeat compressors; separated-stream rANS (generic entropy substitution); Brotli context maps (not used here). **No new decoder semantics are claimed in this preregistration.** Sparse-mask-as-first-class-entropy-stream was scoped narrowly in the ledger (C1) and is not re-claimed. The candidate proceeds solely as a preregistered adopt-class Pareto attempt under the frozen gates below; any future semantics claim requires a separate preregistration with a structural separator stated before compute.

## 3. Measured byte prize (existing authoritative evidence)

Fast-tier oracle run `48535665564` (main `b59dbf57…`, `fasttier-oracle.json` `3bfaa0df…`): sparse-mode complete bytes beat Brotli q1 on all 4 structured dev files — jsonl 221,596 < 263,586; json 120,566 < 134,833; log 175,723 < 189,610; sqlite 363,364 < 398,026 (all roundtrip_ok). This satisfies the preregistered byte-oracle screen for *this* config on dev data. It establishes no timing/frontier claim.

## 4. Target cell & S1-failure avoidance (measured-mechanism statement)

Target: escape the Brotli q1/q4 rectangle in (complete bytes, decode time) **and** remain non-dominated on the full declared vector `(complete_bytes incl. all framing, T_encode, T_decode, RSS_encode_peak, RSS_decode_peak)` vs the dense front {q1, q4 paired; q6, q11-lgwin30, zstd-19, xz −9e context} at identical source bytes with geometry declared per arm. Decoder binary reported descriptively.

Why this candidate might avoid the shape S1 failure (encode 47–214×, decode 1.27–2.98×, RSS beyond epsilons): shape's costs came from shape-book synthesis, per-shape state, and multi-backend stream trials. Sparse mode has none of those: one single-pass parse (bounded work budgets already in the parser), one rANS backend, decode = copy + sparse stores. Historical dev aggregates (directional, different hosts — motivation only, never evidence): sparse encode ≈23.6 MB/s vs shape ≈0.7 MB/s aggregate — roughly 30× less encode work by construction. **Honest risk stated up front:** even sparse encode/decode were historically ~10×/~2–4× behind Brotli q1-class tools on other hosts, so G0.5 below is expected to be discriminating and may stop the lane cheaply. Byte prize alone is insufficient (Q7/S1 lessons).

## 5. Sequenced gates (frozen before compute)

- **G0.5 work oracle (first dispatch after this merges; dev corpora only):** same-job scout measuring encode/decode wall geo-ratios (candidate vs Brotli q1, 3 reps/file median, taskset, fingerprint recorded; decision-only, no claims). **STOP rule:** if geometric-mean encode ratio > 2.0× **or** decode ratio > 2.0× (aggregated over the 4 structured dev files), record NO-GO and stop — paired spend cannot pass epsilons from that starting point. Otherwise proceed to G1.
- **G1 paired timing:** epsilons frozen — bytes exact; encode/decode time practical epsilon **2%**; RSS **5%**. ≥7 interleaved paired reps same job/VM vs q1 and vs q4, 3 warmups, taskset, A/A null fail-closed, seeded bootstrap 95% CIs on paired log-ratios, CV ≤15% + ambient gates, no outlier deletion, raw reps retained, roundtrip + bounded fuzz + malformed rejection, always-upload. **PASS (dev stage) iff** non-dominated vs BOTH q1 and q4 on all classifying axes beyond epsilons, strictly better beyond epsilon on ≥1 axis, not FRONT-GAP/DEGENERATE (PR-2/PR-3). PASS authorizes only a G2 sealed-family amendment design.
- **G2 (separate amendment, only after G1 PASS):** sealed I–P evaluation under Gate B firewall with dense front + same-geometry declaration. No I–P access before G2 merges.

Caller ceilings: harness rlimit/timeout caps as in prior drivers; decoder work amplification bounded by existing strict mode-11 invariants + declared-total rule; malformed inputs must reject within caps.

## 6. Stop rules

G0.5 stop, G1 NO-GO, pin drift, roundtrip/fuzz failure, or ceiling breach ⇒ lane stops and verdict is recorded. No epsilon relaxation, no mode/backend shopping after paired data, no `auto` substitution. Frontier tuple at preregistration: **435 DOMINATED / 28 DEGENERATE / 5 FRONT-GAP / 0 FRONT-CROSSING** (unchanged by this document).
