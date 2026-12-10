# Q7 S1/S2-Design Adjudication — NO-GO for Cell Escape (2026-12-10)

**Status:** ADJUDICATED NO-GO at S1/S2-design. Q7 stops here: no S1 dispatch, no S2, no I–P codec evaluation under Q7. This adjudication resolves the dual-bar tension in the S0 verdict; it does not alter S0's recorded facts.

## Provenance confirmed

Main `a71701ebb09f2ba2c957a4d17c93504578dc7ce2` (PR #50 merge). Blobs: evidence index `6b2ef620…`, S0 pin amendment `40d18491…`, `tools/q7_s0.py` `fdfe64d6…`. S0 evidence: run `48530788683`, artifact `16398479502`, `s0.json` SHA-256 `e463c3f9…` (recomputed), preflate pin `3bcd33441849a8a25d2b26077128f4e3a88d071b`, built binary SHA-256 `0d694a709f7c8c820cc6d1078f2a079c860662038cc1822eb732e41191334879`.

## The discriminating numbers (S0, byte-only)

| Source | Embedded deflate (B) | Preflate zstd stream (B) | Tool baseline (B) | xz −9e whole (B) | Brotli q11/lgwin30 whole (B) |
|---|---:|---:|---:|---:|---:|
| fixture-gz6 | 6,605 | 338 | 116 | 516 | **78** |
| fixture-gz9 | 6,605 | 338 | 117 | 516 | **78** |
| silesia-mozilla | 51,220,480 | 15,824,716 | 16,813,021 | **13,376,240** | 13,806,141 |

S0_PASS was awarded against the *tool-baseline* comparator (preflate < baseline on mozilla). Against the frozen external dual bars — the applicable same-task operations for ANVIL's general-purpose frontier — the preflate stream **loses on every measured source**: mozilla xz beats it by 2,448,476 B (15.4%), Brotli beats fixtures by 260 B (4.3×). A pass-vs-tool-baseline label therefore cannot authorize S2 spend; the dual-bar cell question is dispositive and already answered by measured bytes.

## Cell candidates considered (before seeing any I–P contents)

1. **Whole-file general compression (the frontier task):** dual bars applicable and measured stronger. No cell.
2. **Container-preserving transcoding** (replace embedded streams, container otherwise intact): whole-file xz/Brotli are not the same operation — but this is a different product task than ANVIL's general-purpose frontier, its incumbent is preflate-rs itself (occupied prior art), and adopting it to fit the mechanism would move the goalposts. Not a credible ANVIL cell; rejected as task invention.
3. **Format-restricted emission:** preflate output is the tool's container format requiring its recreate processor, not a standard gzip stream — not an applicable ANVIL decoder cell.

No candidate cell is credibly preregistrable on current numbers without peeking at sealed I–P (firewall forbids using I–P contents to hunt for a fitting cell). **Verdict: Q7 NO-GO for cell escape.** Reopening requires new measured evidence (e.g., a pinned source class where embedded-DEFLATE prevalence × prize beats whole-file dual bars) under a fresh preregistration — not a reinterpretation of S0.

## S1 external-replay protocol (frozen for the record; NOT dispatched)

Frozen so any future revival is reviewable without redesign: independent verification = (i) fixtures with known producers (gzip 6/9, zlib) — python-side `gzip.decompress(container)` SHA-256 equals plaintext SHA-256, and tool exit 0 with stats parsed and no `Verification error`; (ii) malformed/truncated fixtures must be skipped/rejected with nonzero-or-skip evidence, never silent accept; (iii) mozilla-class consumed source: tool-internal recreate assert (exit 0) reported *as tool-internal*, never relabelled independent. Manual-only `contents:read` SHA-pinned workflow, always-upload. Rationale for non-dispatch: S1 can only confirm replayability of a representation already dominated on complete bytes by both dual bars; it cannot change the cell ordering above. Spending Actions to re-confirm a dominated representation violates the sequence-by-information rule.

## Return to candidate selection

Q7 closed at design. Closed R2 lanes remain zero-compute. Next candidate selection returns to the novelty/Pareto gate with S0's measured lesson: any new candidate must show, *before* sealed-data spend, a byte-oracle prize that beats **whole-task dual bars** (not merely an internal baseline) on non-held-out sources. The fast-production-tier branch (adopt-class engineering vs OpenZL/PivCo-huffman/Brotli-Zstd comparators, per Pareto strategy Branch 1) is the standing next selection item and requires its own preregistration; no compute is authorized by this adjudication.

Frontier tuple unchanged: **435 DOMINATED / 28 DEGENERATE / 5 FRONT-GAP / 0 FRONT-CROSSING**. Gate B adjudication (PR #44) unaffected; I–P remains sealed_test, untouched by Q7.
