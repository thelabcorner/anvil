# FastLZ Candidate Preregistration — Adopt-Class Fast Engine (Design Freeze)

**Status:** PREREGISTERED DESIGN FREEZE. No implementation and no compute are authorized by this document beyond the sequenced gates frozen below. Merging this document freezes config, cell, epsilons, and stop rules; implementation dispatch requires the oracle amendment in §5.

## 0. Frozen-sequence reconciliation (2026-12-10, main `f08f38fd…`)

| Item | State | Evidence |
|---|---|---|
| Gate A / Q1a-XRUN | ADJUDICATED PASS (runs 37694740386, 48509226485) | R2A/R2A2 |
| Q2 parity | COMPLETE byte-only, G-S PASS, D_ref withheld (run 48519807521) | R2Q2 |
| Q8 security (E19-1/E19-2 + counting sink) | COMPLETE, SLACK_CONFIRMED security ceiling only (runs 48521872919/48526078128) | R2Q8/R2Q8C |
| Gate B acquisition + adjudication | LOCKED families (AITDCC I–P verified); scoped PASSED-FOR-NEW-FAMILIES; original graph frozen attestation_backed | R2GB1/R2GB2 |
| Q7 DEFLATE reconstruction | STOPPED NO-GO at S1/S2-design (dual bars dominate) | R2Q7X |
| Fast tier `--parse=shape` | STOPPED NO-GO at S1 paired timing (run 48536632779) | R2FTS1 |
| Q4a/Q4b, Q5, Q3/Q6/Q9 | Conditional/closed diagnostics — no standing authorization | R2 matrix §6 |

No unconsumed frozen item remains runnable without a new preregistration. Sealed I–P stays untouched until a candidate passes its own gates below plus a held-out amendment.

## 1. Candidate (single declared configuration, frozen)

**ANVIL FastLZ**: one new rev-1 block mode (next-free mode number assigned at implementation freeze; existing modes/wires untouched) comprising exactly:

- **Parse:** single-pass greedy hash-chain LZ (existing match-finder family), frozen chain cap recorded at implementation amendment. No DP/MDL/shape-book, no multi-parser `auto` trials, no per-stream backend search.
- **Offsets:** OpenZL-style V-optimal bucketed offsets (16 or 32 buckets; bucket boundaries + count transmitted in block header and charged in complete bytes; bucket-id bitpacked 4/5 bits, position-in-bucket minimum-bits). Occupied mechanism, adopted with citation — no novelty claim.
- **Entropy:** PivCo-Huffman layout (Żukowski, arXiv:2606.05765) adopted from upstream implementation at a pinned commit recorded before implementation dispatch (upstream is WIP — integration risk logged; fallback is existing table-Huffman **only** via pre-paired amendment, never post-hoc after timing data). Separate streams for literals / literal-lengths / match-lengths / bucket-ids as the layout requires.
- **No pre-transform** (hence no same-transform dual-bar obligation beyond whole-task bars; if a transform is ever added, transform→Brotli q11/lgwin30 and transform→xz −9e become mandatory).

## 2. Lineage & novelty adjudication (gate items a+b)

Occupied: bucketed/V-optimal offsets (OpenZL native LZ, 2026-09-29; external-reported >2× decode vs Zstd), PivCo-Huffman/PHA (arXiv:2606.05765; OpenZL v0.3.0 default backend), greedy LZ + Huffman fast engines (LZ4/zstd-1 class), stream portfolios (zstd block types, OpenZL graphs). **No new decoder semantics are claimed.** Placement/renaming/parameter-seeding of these mechanisms does not count and is not claimed. This candidate can only ever support an adopt-class engineering Pareto result, gated exactly like the closed fast-tier attempt.

## 3. Why this avoids the S1 failure mode (measured-mechanism explanation)

S1 failure (`--parse=shape`, run 48536632779): encode geo-ratios 47–214× worse than Brotli q1/q4, decode 1.27–2.98× worse, RSS beyond 5% — despite winning bytes. Attributed work drivers in that config: shape-book synthesis + per-shape displacement state, stream-suite multi-backend trials (J-selection builds rANS/Huffman/exception candidates per stream), and per-token rANS pulls + shape-state updates on decode. FastLZ removes all three by construction: one greedy pass (encode work class of q1/zstd-1, not parser-search class), one entropy backend (no per-stream trials), bucketed offsets decoded by table/bitpack (no entropy decode), bulk-copy match decode. This is a *mechanism-level work reduction claim*, tested—not assumed—by §5's oracle and §6's paired gates. Byte prize alone is insufficient (Q7 lesson).

## 4. Target cell (complete vector, identical declared geometry)

Escape the Brotli q1/q4 rectangle in (complete bytes, decode time) **and** remain non-dominated vs the dense front {Brotli q1/q4/q6/q11-lgwin30, Zstd-1/-3/-19-long, xz −9e, LZ4-1 anchor} on the full declared vector `(complete_bytes incl. headers/tables/indices/framing/selection, T_encode, T_decode, RSS_encode_peak, RSS_decode_peak)`; decoder binary reported descriptively. Fast tier stays separate from the BWT archival ratio tier; decode/RSS prices stated with any result.

## 5. Sequenced gates (each frozen before its compute)

1. **G0 byte oracle (dev corpora only, sealed I–P untouched):** after implementation, complete bytes of the single FastLZ config vs Brotli q1 (primary bar) + q4/q6/q11-lgwin30/xz/zstd context bars on the 4 structured dev files. **PASS iff FastLZ bytes < Brotli q1 bytes on ≥1 file.** Internal-baseline-only wins = NO-GO (Q7 lesson). Oracle PASS authorizes only G1.
2. **G1 paired timing (dev corpora only):** frozen epsilons — bytes exact; time practical epsilon **2%**; RSS **5%**. PASS iff non-dominated vs BOTH paired q1/q4 arms on all classifying axes (no-worse beyond epsilon), strictly better beyond epsilon on ≥1 axis, not FRONT-GAP/DEGENERATE (PR-2/PR-3). Protocol: manual-only `contents:read` SHA-pinned workflow, full fingerprint, taskset, 3 warmups, ≥7 seeded interleaved reps same job/VM, A/A null fail-closed, seeded bootstrap 95% CIs, CV/ambient gates, no outlier deletion, raw reps retained, roundtrip/fuzz/malformed checks, always-upload. Caller output/work ceilings enforced in harness.
3. **G2 held-out amendment (only after G1 PASS):** separate preregistration for sealed I–P evaluation under Gate B firewall + identical-geometry dense front. No I–P access before G2 merges.

## 6. Stop rules

Oracle NO-GO, G1 NO-GO, pin drift, replay/roundtrip failure, or ceiling breach ⇒ lane stops, verdict recorded, return to candidate selection. No epsilon relaxation, no config shopping (backend swap, mode switch, or `auto` substitution requires a new amendment *before* the relevant compute), no sealed-data peeking to manufacture a cell.

Frontier tuple at preregistration: **435 DOMINATED / 28 DEGENERATE / 5 FRONT-GAP / 0 FRONT-CROSSING** (unchanged by this document).
