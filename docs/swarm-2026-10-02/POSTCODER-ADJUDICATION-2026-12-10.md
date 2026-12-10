# Postcoder Follow-On Adjudication — NO-GO at Design (2026-12-10)

**Status:** ADJUDICATED NO-GO for a postcoder-only follow-on. No compute is authorized by this document; Q4b's `STAGE_DOMINANT post` verdict authorized *this design adjudication*, and the design gate fails (§2–§3). Frontier tuple unchanged: **435 DOMINATED / 28 DEGENERATE / 5 FRONT-GAP / 0 FRONT-CROSSING**.

## 0. Reconciliation & provenance

Merged main `e14b18c8…` (PR #66) verified; preregistration blob `2cee2864…`, index blob `f968e91f…` recomputed from merged main. Q4b run list: exactly one dispatch (`48546275377`, `STAGE_DOMINATED post`, artifact `16405538679`, `q4b-results.json` `dfd1a0db…` recomputed) — no follow-on compute has been spent from the diagnostic verdict. Frozen-sequence state: Gate A PASS · Q2 complete · Q8C complete · Gate B locked+adjudicated scoped (original graph frozen) · Q7 stopped · shape/FastLZ/Sparse-fast lanes stopped · Q4b diagnostic complete. Pending without new preregistration: Q4a (conditional, §4), sealed I–P awaiting a passing candidate.

## 1. Lineage & novelty adjudication

Candidate space for "postcoder follow-on" = faster entropy decode of the BWT postcoder stream (arith-o0/o1, rANS stream, raw-stream, QLFC variants already in the registry) and/or LF-walk acceleration (libsais aux already adopted). Both are **occupied mechanisms**: generic entropy substitution (arith/rANS/Huffman table variants), libsais aux-index inverse (adopted I10-1A). No new decoder semantics are identified — placement, parameter seeding, and backend substitution of occupied mechanisms do not count (goal gate item 2). **Novelty gate: FAIL for any mechanism-novelty claim.** The only admissible form would be an adopt-class engineering candidate with a credible complete-frontier prize — §2 shows none exists for post-only scope.

## 2. Amdahl quantification (measured Q4b shares vs required gains)

Q4b median decode shares inside `bwt_backend_decode`: dickens post 72.88% / LF 27.08%; webster post 54.77% / LF 45.22%; index ~0%. Post-only elimination caps decode speedup at 1/(1−share): **dickens ≤3.69×, webster ≤2.21×** (at zero postcoder cost — unattainable bound). Required whole-file decode gains vs Brotli q11 (I10 aux portfolio, measured): Silesia 3.447×, enwik8 5.664×. Post-only optimization therefore **cannot close the decode gap** on webster-class shares and cannot reach the enwik8 requirement even at the dickens cap. Encode (serial Brotli+BWT dual evaluation, A97) and RSS (248–599 MiB vs 54–252 MiB references) axes are untouched by any postcoder change and independently block non-domination. A composite post+LF+encode+RSS program is three adopt-class mechanisms, not one preregistrable candidate with a credible single prize; staging it honestly is a multi-cycle program decision, not a follow-on experiment.

## 3. Cell verdict

Named cell (archival tier vs Brotli q11/lgwin30 + xz −9e dense front, complete vector): bytes already won; decode + encode + RSS all fail. Post-only (or post+LF-only) candidates are dominated on unchanged axes regardless of decode gains within §2 caps. **No credible complete-frontier prize exists for a postcoder follow-on. Q7 lesson applied: a stage-share label (`STAGE_DOMINANT`) is not a prize.**

## 4. Q4a status

Q4a (typed/frontend × BWT byte cross-product) remains conditional per R2 lines 477–479: it requires the fair-geometry premise and a decisional justification. With the archival decode lane stopped here, Q4a's premise (typed input making costly BWT worthwhile after parity) has no follow-on consumer; Q4a is **not** preregistered or dispatched under this document. It may be revisited only if a future candidate reopens the archival tier with a new measured prize.

## 5. Return to selection (constraints carried forward)

Next candidate selection must show, before any paired spend: (i) a work-axis prize measured on non-sealed corpora (encode **and** decode geo-ratios within the frozen stop thresholds vs the applicable bars — byte wins alone repeatedly proved insufficient: shape, sparse, FastLZ), (ii) no new-semantics claim without a structural separator stated before compute, (iii) sealed I–P untouched until G1-class PASS plus a G2 amendment. Closed lanes (shape, FastLZ, Sparse-fast, Q7, TCOPY/PNRA-as-constituted, FLI, CAM, generic routing, G4/G5B/G5D-as-constituted, Q3/Q6/Q9) receive zero compute.
