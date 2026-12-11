# FRONT-GAP Paper Gate 5 — Separator G: Record-Sort Permutation + Neighbor Delta (2026-12-10)

**Status:** PAPER GATE COMPLETE — killed at element (2) before any byte screening. No dispatch, no locked-subject access. Frontier tuple unchanged **435/28/5/0**.

## Candidate statement

Semantics (attempted): encoder sorts records by canonical form, emits per-field zigzag deltas against the sorted-predecessor record plus a permutation index (Lehmer-style, backend-compressed); decoder accumulates deltas in sorted order, then inverse-permutes to stream order. Target cell (element 3, attempted): generated.json FRONT-GAP rectangle (PR #79 derivation) — sorted-neighbor deltas could in principle beat arrival-order deltas where arrival order is unsorted.

## Element (2) fast kill — lineage mapping (applied first, per protocol)

| Occupied mechanism | G relation |
|---|---|
| Brotli context maps | Not used — distinct, irrelevant |
| BCJ/Courgette | Not used — distinct, irrelevant |
| VCDIFF/bsdiff copy-with-edits | No byte copies — distinct, irrelevant |
| Grammar/program synthesis | No productions — distinct, irrelevant |
| Generic entropy substitution | Backend unchanged — distinct, irrelevant |
| Columnar/prev-record delta (separators B/E, killed PR #85/#94) | G's delta component **is** B/E semantics (per-field zigzag accumulation) |
| **Burrows-Wheeler permutation transforms** | **G's permutation component IS this family at record granularity: permute → transform → inverse-permute, the incumbent archival-tier composition** |

Decoder semantics of G decompose sequentially as inverse-permutation ∘ delta-accumulation — a composition of two occupied mechanisms with no interaction term creating new decoder semantics. Frozen authority (verbatim): R2 §1.2 "Search gaps, local/global placement changes, parameterization of occupied mechanisms, and novelty-by-difference are not novelty"; R2 §2.2 closed lanes include "fixed-cap BWT subblocking" and "numeric/executable/correction-template variants whose separator is only placement or representation of occupied mechanisms". Record-granular placement of the BWT idea does not change its decoder-semantics class. **KILLED on element (2); no byte screening run (element-2-first protocol).**

Cross-check (derived from already-measured retained numbers, no new compute): G's delta stream equals E's sorted-neighbor stream (PR #94: generated.json 75,214/71,568, generated.jsonl 147,698/153,436 — worse than B on json, identical on jsonl) **plus** a strictly positive permutation charge, so G is byte-dominated by E/B on retained data regardless — element (4) would also fail. Worst-case amplification (permutation index on adversarial record orders) is unbounded relative to the delta stream, an additional independent failure of the caller-ceiling requirement.

## Outcome

No preregistration. The pattern across separators A-G is now closed-form: every measured byte prize on retained data so far is produced by an occupied-family mechanism (delta, columnar, LZ-capturable repetition), and every non-occupied-family semantics attempted has measured prize zero. A future candidate must state decoder semantics outside permutation/delta/dictionary/template/grammar/entropy-substitution composition — not merely recombine them.
