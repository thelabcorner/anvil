# Candidate-Selection Adjudication — NO-GO This Cycle (2026-12-10)

**Status:** ADJUDICATED NO-GO for candidate selection. No candidate is authorized for compute by this document. Frontier tuple unchanged: **435 DOMINATED / 28 DEGENERATE / 5 FRONT-GAP / 0 FRONT-CROSSING**. Sealed I–P untouched; no consumed corpora recycled.

## 0. Provenance & frozen-sequence reconciliation (merged main `ed63a5f0…`)

Blobs recomputed from merged main: this sequence's index `06c02db4…`, postcoder adjudication `96d88b3c…`. Run-list verified: `anvil-q4b-stage` workflow has exactly one run (`48546275377`); PR #67 touched only two docs files (no workflow), so zero dispatches occurred from it.

| Frozen item | State | Pin |
|---|---|---|
| Gate A / XRUN | PASS adjudicated | runs 37694740386, 48509226485 |
| Q2 parity | Complete byte-only, G-S PASS, D_ref withheld | run 48519807521 |
| Q8 / Q8C security | Complete, SLACK_CONFIRMED (security ceiling only) | runs 48521872919, 48526078128 |
| Gate B acquisition + adjudication | Families locked+verified; scoped PASSED-FOR-NEW-FAMILIES; original graph frozen | runs 48528150259; PR #44 |
| Q7 DEFLATE reconstruction | STOPPED NO-GO at S1/S2-design | PR #51 |
| Fast tier `--parse=shape` | STOPPED NO-GO at S1 paired timing | run 48536632779 |
| FastLZ mode 18 | STOPPED NO-GO at G0 byte oracle | run 48540370088 |
| Sparse-fast mode 11 | STOPPED G05_STOP (encode work) | run 48542231822 |
| Q4b stage diagnostic | COMPLETE, STAGE_DOMINANT post (diagnostic only) | run 48546275377 |
| Postcoder follow-on | STOPPED NO-GO at design (novelty + Amdahl) | PR #67 |
| Q4a frontend×BWT | CONDITIONAL, not authorized (no follow-on consumer after postcoder stop) | R2 matrix |
| Sealed I–P families | Locked, awaiting a passing candidate; never opened | R2GB1/R2GB2 |

No pending frozen item remains runnable without a new preregistration (Gate B acquisition itself is complete; families await a candidate).

## 1. Screened successor candidates (all fail ≥1 pre-compute gate)

| Candidate | Novelty (new decoder semantics?) | Measured work-axis prize? | Verdict |
|---|---|---|---|
| FastLZ + lazy matching | None (lazy matching occupied: zstd/deflate class) | Bytes gap to q1 was 3.7–9.2% greedy; lazy gains historically partial; encode work of greedy class already ≫2× vs q1 (sparse G0.5 geo 21×) | NO-GO: no credible encode prize; revisiting = config shopping on closed lane |
| Shape/sparse "lite" variants | None (book/suite removal = FastLZ/sparse already measured) | Shape enc 47–214×, sparse enc 21× geo vs q1 measured | NO-GO: work axis dispositive |
| Postcoder/LF composite | None (generic entropy substitution + adopted libsais aux) | Amdahl caps 3.69×/2.21× vs required 3.45×/5.66×; encode+RSS untouched | NO-GO (PR #67) |
| Q7 with new precompressed family | None (preflate-rs occupied) | No non-sealed replayable family identified where dual bars don't dominate (mozilla measured: xz/Brotli win) | NO-GO until such a family is measured on non-sealed sources |
| Span IR / innovation factorization | None identified (Brevis/OpenZL/FastLanes/ALP occupied) | No measured prize on any axis | NO-GO: novelty gate fails pre-compute |

## 2. Verdict

**No candidate passes the novelty/Pareto gate this cycle.** The binding constraint is now measured and repeated: ANVIL token-path encode work trails Brotli q1 by one to two orders of magnitude across three independent implementations (shape, sparse, FastLZ bytes), while byte prizes over q1 (shape/sparse) never rescued the work axes. Per the frozen rules this is recorded as a selection NO-GO — not a pause-by-assertion: any future candidate must first show, on non-sealed corpora, a measured encode **and** decode work prize (same-job scout geo-ratios within the frozen 2.0× stop thresholds, en route to 2% paired epsilons) plus a precise new-semantics statement, before any paired spend is preregistered.

## 3. Standing constraints for the next selection

Frozen epsilons unchanged (bytes exact / time 2% / RSS 5%); single declared config; complete-byte accounting incl. all headers/tables/framing/selection; caller ceilings; same-transform + external dual bars (transform→Brotli q11/lgwin30, transform→xz −9e where applicable); ≥7 interleaved paired reps with A/A null and bootstrap CIs at G1; sealed I–P only after G1 PASS under a G2 amendment; closed R2 lanes zero compute. Archival tier remains ratio-only with decode/RSS prices stated; fast tier remains separate.
