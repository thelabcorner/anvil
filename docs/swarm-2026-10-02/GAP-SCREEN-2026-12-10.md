# Smallest-Gap Screen — No Named Cell Clears the Pre-Compute Gate (2026-12-10)

**Status:** SCREENING NO-GO (second consecutive selection NO-GO, PR #68/R2SEL0 precedent). No candidate is authorized for compute by this document. Frontier tuple unchanged: **435 DOMINATED / 28 DEGENERATE / 5 FRONT-GAP / 0 FRONT-CROSSING**. Sealed I–P untouched; no consumed runs re-dispatched.

## 0. Provenance

Merged main `7fd5998699e1500a9310be8807086ff264e3aeff` (PR #70) verified descendant; index blob `4f3d4f0c…` (pre-row) recomputed from merged main. Inputs are downloaded retained artifacts only: S1 paired results (run `48536632779`, `be9392a5…`), Sparse-fast G0.5 (run `48542231822`, `0234c7ce…`), FastLZ G0 (run `48540370088`, `ea56766a…`), I10 aux portfolio (retained same-job ratios). No new compute was spent on this screen.

## 1. Method

For each retained ANVIL point × dev/Silesia file, worst classifying-axis ratio vs the best applicable bar (bytes vs Brotli q1; encode/decode time vs Brotli q1 geo-ratios; RSS where measured). A named cell clears the pre-compute gate only if a candidate shows, on non-sealed corpora, bytes < q1 **and** geo encode ≤ 2.0× **and** geo decode ≤ 2.0× vs q1 (carried G0.5 stop thresholds; paired PASS additionally requires the frozen 2%/5% epsilons vs q1 **and** q4).

## 2. Measured gaps (worst axis per point-file)

| Point | File | Bytes vs q1 | Encode geo | Decode geo | Worst axis |
|---|---|---:|---:|---:|---:|
| shape (S1) | generated.jsonl | 195,919 < 263,586 ✓ | 213.86× | 1.27× | encode 213.9× |
| shape (S1) | generated.json | 92,300 < 134,833 ✓ | 93.87× | 1.44× | encode 93.9× |
| shape (S1) | generated.log | 129,739 < 189,610 ✓ | 147.63× | 1.36× | encode 147.6× |
| shape (S1) | generated.sqlite | 358,011 < 398,026 ✓ | 141.51× | 2.08× | encode 141.5× |
| sparse (G0.5) | generated.jsonl | 221,596 < 263,586 ✓ | 23.76× | 1.63× | encode 23.8× |
| sparse (G0.5) | generated.json | 120,566 < 134,833 ✓ | 17.82× | 1.78× | **encode 17.8× (smallest)** |
| sparse (G0.5) | generated.log | 175,723 < 189,610 ✓ | 18.11× | 1.67× | encode 18.1× |
| sparse (G0.5) | generated.sqlite | 363,364 < 398,026 ✓ | 25.41× | 1.97× | encode 25.4× |
| FastLZ (G0) | all 4 dev | +3.7%…+9.2% vs q1 ✗ | unmeasured (byte-only) | unmeasured | bytes fail |
| archival aux (I10) | Silesia portfolio | wins bytes | serial dual-eval >1 (source-level) | 3.447× time | decode 3.45× |

Smallest worst-axis gap among all measured complete-vector points: **sparse on generated.json, 17.82× (encode)** — an order of magnitude beyond the 2.0× stop threshold and ~900× beyond the 2% paired epsilon. Every retained point fails the pre-compute gate on at least one classifying axis by ≥3.4× (archival decode) and most by ≥17× (token-path encode).

## 3. Verdict

**No named frontier cell clears the pre-compute gate.** No candidate is authorized. This is a measured-gaps NO-GO, not a pause by assertion: the binding constraint across three independent fast implementations and the archival tier is encode/decode *work*, with worst-axis gaps of 17.8×–214× (token paths) and 3.45× (archival decode, Amdahl-capped per R2PC0). Any future candidate must first demonstrate on non-sealed corpora a same-job scout with geo encode ≤ 2.0× **and** geo decode ≤ 2.0× vs Brotli q1 (and bytes < q1), under a fresh preregistration stating new decoder semantics or honest adopt-class scope. Closed lanes (shape, FastLZ, Sparse-fast, Q7, postcoder, Q4a) stay closed; sealed I–P remains sealed.
