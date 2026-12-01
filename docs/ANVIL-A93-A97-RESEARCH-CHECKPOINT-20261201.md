# ANVIL A93–A97 continuation checkpoint — 2026-12-01

The objective remains strict all-axis Pareto dominance over frozen reference operating points, not a relaxed gate or a local optimization. All computational validation is manual-dispatched on standard public-repository GitHub-hosted Ubuntu runners. Do not rerun falsified mechanisms without a materially different hypothesis.

| Campaign | Immutable hosted evidence | Decision |
|---|---|---|
| A70 | https://github.com/thelabcorner/anvil/actions/runs/46590599674 | Exact old-wire replay; decode time reductions 3.41% dickens and 4.84% mr, neutral Mozilla control; one-shot RSS increases and full CLI footprint 494816 -> 586784 bytes. Not all-axis dominance. |
| A92 | https://github.com/thelabcorner/anvil/actions/runs/46591071860 | Exact-winner forced BWT oracle on 1 MiB dickens/mr prefixes: time ratios 0.09876246592784789 and 0.07022162936593912. Not a deployable selector. AdaptiveDecModel inclusive instruction shares 63.21%/61.00%, not native wall-clock shares. |
| A93 | https://github.com/thelabcorner/anvil/actions/runs/46593221702 | Reciprocal arithmetic exact wire/four-way compatibility but valid decode regressions 5.81% and 6.29%; reject. Unanimous 3x64 KiB sample selector picked Brotli on all eight full files, four exact and four larger (osdb +166549, dickens +191176, mr +410146, x-ray +651224). Reject without tuning on discovery outcomes. |
| A94 | https://github.com/thelabcorner/anvil/actions/runs/46593571250 | Both independent archive audit jobs passed: A70/A92 artifact hashes, raw paired records and frozen bootstrap recomputation. Not an independent native replay. |
| A95 | https://github.com/thelabcorner/anvil/actions/runs/46593853941 | All four jobs completed. Observable Brotli conservative bound crossed after >99.99% CPU on dickens/mr/osdb, with matching one-shot/streaming bytes. NCI negative control. Park this output-bound mechanism; no safe early abort implemented. |
| A96 | https://github.com/thelabcorner/anvil/actions/runs/46594260791 | 64/64 alternatives reconstruct in existing C5 prototype, none byte feasible. Minimum complete modeled wire regret: dickens +205528, mr +210053, osdb +194071, x-ray +440663. Single-subblock cap-128 prototype, not cap-8 production. No paired timing arms qualified. |
| A97 initial | https://github.com/thelabcorner/anvil/actions/runs/46594759995 | Four source-isolation steps failed before compilation: shallow candidate checkout lacked baseline commit object. No candidate hypothesis evaluated. |
| A97 corrected | https://github.com/thelabcorner/anvil/actions/runs/46595282689 | Same candidates and protocol, repair commit 91edc888467a1b340e651b371ee2445c4cced222 imports exact base object from sibling checkout and retains source-isolation checks. Four jobs dispatched. Outcome pending at this checkpoint. |

A97 CDF candidate b791a9b66e397bb4f1a77a2bc3561eba1371c4d3; renorm candidate 3135739b7d92653f6c64ac83c0200c8e83248a47; prereg 3867ec1f1f1bf517532018a59287508be801d997. Next gate: hosted sanitizer/differential execution, then full-file paired A/B with exact wire and four-way roundtrip. Do not merge either candidate, combine arms, loosen criteria or dispatch duplicate jobs while the corrected run is active.

Historical OXP goal blocker concerning workflow authorization is obsolete. Publication and manual dispatch are working. No workstation compute, no paid runners, no production codec merge. No strict Pareto crossing has been demonstrated.
