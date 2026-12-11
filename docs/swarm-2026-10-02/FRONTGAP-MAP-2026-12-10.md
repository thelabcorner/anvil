# FRONT-GAP Opportunity Map + Exhaustion Argument (2026-12-10)

**Status:** MAP COMPLETE — option (b): no structurally distinct semantics targets a mapped rectangle with a measured prize. Zero dispatches; frontier tuple unchanged **435/28/5/0**. G2 eligibility (PR #94) untouched; no locked-subject codec use.

## 1. Provenance limits (stated first)

Retained docs do not enumerate the 5 Class-A FRONT-GAP cells' coordinates: R2 §2.1 calls them "unresolved timing/reference-envelope cases, not proof of a candidate win"; handoff B-05 rates them HIGH claim-risk, timing-sensitive, resolvable only by "separate preregistered PR4 same-job timing, if justified (not Q2)". The Class-A grid artifact itself is not tracked on main. The rectangles below are therefore reconstructed from retained paired measurements for the documented gap shapes; exact cell coordinates remain a named evidence gap (not filled by invention).

## 2. Rectangle map (retained paired measurements only)

Fast production tier (reference points: oracle 48535665564, paired S1 48536632779, G0.5 48542231822, G0 48540370088):

| Rectangle | Bracket (identical-geometry bars) | ANVIL point headroom vs frozen bounds (bytes exact, time 2%, RSS 5%, scout geo <=2.0x) | Binding axis |
|---|---|---|---|
| R-A generated.json shape/mdl encode-plane | bytes>= q11<->zstd-19 bracket; decode dominated by Brotli q11 | Bytes pass vs q1 (shape 89,158 < q1 134,833, oracle); encode geo **47-214x** vs q1 (need <=2.0x: short by >20x); decode 1.27-2.98x worse than q1; RSS beyond 5% eps vs q1+q4 (S1) | encode, then decode/RSS |
| R-B sparse-fast encode | same q1 reference | Bytes pass vs q1; geo encode **21.01x** (closest measured, still 10.5x outside bound); geo decode 1.76x | encode |
| R-C FastLZ bytes | Brotli q1 bytes | Bytes **+3.7..+9.2%** vs q1 (fail exact-bytes); work axes scout-only measured at G0 byte oracle (no paired timing claim) | bytes |
| R-D archival decode (BWT+post) | q11-class decode | Post-only Amdahl caps **3.69x (dickens) / 2.21x (webster)** vs required 3.45x/5.66x (Q4b 48546275377 shares); webster cap below required | decode |

Archival tier price: BWT-class encode is the slowest retained encoder (shape geo above is its family proxy); decode carries the post-stage share quantified in R-D. Fast tier price: sparse decode geo 1.76x, shape decode up to 2.98x, shape RSS beyond eps — fast tier does not buy decode/RSS headroom on R-A/R-B evidence.

Dual-evaluation route (serial Brotli+BWT best-of): encode work >= each constituent alone (lower-bounded by the BWT/shape encode geo 21-214x class) while bytes gain is capped at min(both) <= shape bytes, which already passes bytes on R-A/R-B. Dual-eval therefore worsens the binding encode axis on every rectangle it could affect and escapes none. Rejected arithmetically, no compute.

## 3. Family-to-rectangle exhaustion (option b)

| Family tried (evidence) | R-A | R-B | R-C | R-D | Status |
|---|---|---|---|---|---|
| Shape/template discovery | enc fail >20x | - | - | - | measured (S1) |
| Sparse-corrected refs | - | enc fail 10.5x | - | - | measured (G0.5) |
| FastLZ/PivCo | - | - | bytes fail | - | measured (G0) |
| Typed templates (Q4a) | prize 0 B measured | | | | measured |
| Cross-block dictionary (Q2) | +0.159% bytes, negative prize | | | | measured |
| Per-field delta (B/E) | bytes clear, occupied placement | numeric rectangles synthetic-only | | | killed element 2 |
| Columnar transpose (F) | bytes clear reversibly, occupied placement | | | | killed element 2 |
| Permutation/copy/dict/cross-field (A/C/D/G) | prize exactly 0 measured (A,D) or LZ-reducible (C) or BWT-family (G) | | | | killed elements 2/4 |
| Postcoder substitution | novelty fail + R-D Amdahl cap below required on webster | | | | measured + lineage |
| Q7 DEFLATE replay | loses both dual bars measured (15,824,716 vs 13,376,240 xz / 13,806,141 Brotli) | | | | measured |
| Grammar/PPM/CTW, wavelet/lifting, learned-index models (lineage screen, zero compute this cycle) | occupied lineages (grammar synthesis, classic context modeling, transform coding); no measured prize on retained data exists to preregister | | | | killed element 2/4 at lineage screen |

**Conclusion (option b):** every mechanism family in the retained record either (i) is occupied placement/composition under R2 §2.2, or (ii) has a measured prize that misses its rectangle's binding axis by >=10x (encode) or exactly 0 (bytes), or (iii) sits in a closed lane. No structurally distinct decoder semantics emerges from the map that targets a real rectangle with a measurable prize; generating another lettered variant without a new measured separation would repeat the A-G pattern. The map's missing exact cell coordinates (B-05) remain the one named evidence gap: if a future semantics is proposed, its preregistration must first reconstruct the target rectangle from same-job paired timing on discovery corpora (Gate-A role), then face elements (1)-(4) before any locked-subject evaluation under G2.
