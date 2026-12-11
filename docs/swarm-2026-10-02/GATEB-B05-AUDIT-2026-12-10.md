# B-05 FRONT-GAP Adversarial Audit + Counterexample Search (2026-12-10)

**Status:** ADVERSARIAL AUDIT COMPLETE — exhaustion claim survives targeted re-check. Zero dispatches; frontier tuple unchanged **435/28/5/0**; locked subjects untouched.

## 1. Exact B-05 cell coordinates (recovered from retained provenance)

Search set: `RESEARCH_LEDGER.md` (gate/classifier sections), `docs/gate-ruling-i9-frontier-tokens.md` (cited at ledger:4154), `docs/ANVIL-STATE-RESEARCH-HANDOFF-2026-10-07.md`, `tests/pareto-verdict.csv` / `tests/pareto-baseline.csv` / `tools/pareto_front.py` (existence verified). Coordinates recovered from ledger §2 gate ruling (machine-verified table, lines 4180-4195) and PR-3 ruling (lines 4498-4525):

All 5 cells: file `tests/corpus/generated.json`, **encode plane only**, bracket `brotli-q11` (ratio 0.096, enc 0.674 MB/s in ledger table / 0.714 in committed fc23d9a grid) <-> `zstd-19` (ratio 0.113, enc 1.963 / 2.511 MB/s). Rectangle: ratio (0.096, 0.113) x enc-speed (0.674, 1.963) [committed grid: (0.714, 2.511)]. Rows:

| Codec | Ratio | Enc MB/s | Dec MB/s | Decode plane |
|---|---:|---:|---:|---|
| anvil-mdl-rans | 0.108 | 1.060 | 112.815 | DOMINATED (q11) |
| anvil-mdl-rans-l0 | 0.108 | 1.300 | 154.874 | DOMINATED (q11) |
| anvil-mdl-rans-l001 | 0.108 | 1.329 | 155.235 | DOMINATED (q11) |
| anvil-shape-rans | 0.112 | 1.004 | 156.166 | DOMINATED (q11) |
| anvil-shape-rans-l0 | 0.112 | 0.979 | 180.362 | DOMINATED (q11) |

Decode dominator: brotli-q11 at 651.755 MB/s (PR-3 ruling). Escape (complete vector, frozen classifier order DOMINATED -> DEGENERATE -> FRONT-GAP -> FRONT-CROSSING, dual-bar qualifier binding): non-dominated on **both** planes AND outside the bracket — i.e. decode >= q11-class (651.755 MB/s at this geometry) AND (ratio <= 0.096-class bytes OR encode >= 2.511 MB/s-class), with RSS/code-size charged. Every retained ANVIL point fails the decode leg by 3.6-5.8x before bytes are even considered; that is the rectangle's binding wall.

## 2. Closest-rectangle margin re-checks (complete costs, retained numbers)

- **R-C FastLZ bytes (+3.7% best file):** frozen bytes epsilon is exact (0). Shortfall on best file ≈ 5.0 KB (3.7% of 134,833 B q1-json). All 4 measured files lose (+3.7/+5.6/+8.4/+9.2%); closing the gap requires a new mechanism, which is the candidate itself — no exploitable slack inside the family (parameter variants = seeding, closed).
- **R-B sparse encode (json-specific 17.82x, geo 21.01x):** reaching the 2.0x scout bound needs an 8.9x encode speedup at equal bytes on the best file. No retained mechanism is within an order of magnitude on the encode axis while holding bytes (FastLZ-class speed loses bytes; shape/sparse-class bytes lose encode). No margin.
- **R-D archival decode caps:** dickens post-only Amdahl ceiling 3.69x vs required 3.45x is a *ceiling* (+7% arithmetic headroom on one file), webster ceiling 2.21x vs required 5.66x is 61% short — and ceilings are upper bounds on the post stage alone, before encode/RSS/bytes legs and before the postcoder novelty failure (generic entropy substitution, PR #67). No all-axis escape exists inside the cap.

## 3. Counterexample search (families beyond A-G, narrow)

| Family | Disposition (no compute; lineage/arithmetic) |
|---|---|
| PPM/CTW context mixing | Occupied classic lineage; encode-side context modeling cannot meet geo <=2.0x scout bound by construction on R-A/R-B |
| PAQ-style secondary mixing / neural models (NNCP/cmix class) | Occupied; decoder model bytes charged under complete-vector rule fail decoder-size axis by construction |
| Wavelet lifting / bit-plane decomposition | Transform-coding lineage occupied; columnar-bit placement family (F) |
| Content-defined chunk dedup (CDC) | Dictionary/LZ family (killed C/G lineage) |
| Finite-state transducer record models | Grammar/FLI family (closed) |
| Second-order delta (delta-of-delta, curvature refs) | Delta family placement variant (B/E/G killed) |
| Exception-list sparse correction on LZ matches | VCDIFF copy-with-edits occupied verbatim |

No family outside the already-closed set names decoder semantics that are not placement/renaming/seeding of Brotli context maps, BCJ/Courgette, VCDIFF/bsdiff, grammar synthesis, entropy substitution, BWT, delta, or columnar transposition. Combined with §1-2, the PR #96 exhaustion argument survives adversarial re-check: the binding wall on the only evidenced gap rectangle is decode (3.6-5.8x short) compounded with encode (10-100x short), and no retained or newly screened semantics moves either axis into range while holding the others. No candidate is preregistered; no dispatch made.
