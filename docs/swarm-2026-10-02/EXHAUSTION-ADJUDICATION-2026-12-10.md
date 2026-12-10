# Final Exhaustion Adjudication — Candidate Space as Currently Evidenced (2026-12-10)

**Status:** FINAL exhaustion adjudication for the currently evidenced candidate space. This is not an impossibility claim about compression research generally; it records that every frozen lane below has been measured or adjudicated closed, with the specific numbers that close it. No compute is authorized by this document. Frontier tuple unchanged: **435 DOMINATED / 28 DEGENERATE / 5 FRONT-GAP / 0 FRONT-CROSSING**. Sealed I–P untouched.

## 0. Provenance (merged main `8ab12e51…`, PR #71)

Blobs recomputed from merged main: gap screen `641ddc0d…`, evidence index `c85649fe…` (pre-row), Gate B lock `6d995b46…`, Gate B adjudication `ba932102…`. Run-list: PR #71 merge touched only the screen doc + index (no workflow) — zero dispatches since PR #68's screen; Q4b workflow still shows exactly one run (`48546275377`).

## 1. Lane dispositions (every frozen lane, with binding evidence)

| Lane | Disposition | Binding measured evidence |
|---|---|---|
| Gate A / XRUN | PASS (infrastructure only) | runs 37694740386, 48509226485; manifest `feaa7848…` |
| Q2 parity | COMPLETE byte-only, G-S PASS | run 48519807521; contrasts `4e53968d…` deterministic ×2 runs |
| Q8 security | COMPLETE, SLACK_CONFIRMED (security ceiling only) | runs 48521872919, 48526078128 |
| Gate B acquisition/adjudication | LOCKED + scoped PASSED-FOR-NEW-FAMILIES; original graph frozen `attestation_backed` | lock `6d995b46…`; inventory `6c87b9dc…` (run 48528150259, 8/8 pins) |
| Q7 DEFLATE reconstruction | STOPPED NO-GO at design | mozilla preflate 15,824,716 vs xz 13,376,240 / Brotli 13,806,141 B |
| Fast tier `--parse=shape` | STOPPED NO-GO paired timing | enc geo 47–214×, dec 1.27–2.98×, RSS beyond eps vs q1+q4 (run 48536632779) |
| FastLZ mode 18 | STOPPED NO-GO byte oracle | bytes +3.7%…+9.2% vs Brotli q1 on all 4 dev files (run 48540370088) |
| Sparse-fast mode 11 | STOPPED G05_STOP | geo encode 21.01× > 2.0× stop (run 48542231822) |
| Q4b stage diagnostic | COMPLETE (diagnostic only) | post 72.88%/54.77% shares (run 48546275377) |
| Postcoder follow-on | STOPPED NO-GO at design | novelty FAIL + Amdahl caps 3.69×/2.21× vs required 3.45×/5.66× |
| Q4a frontend×BWT | CLOSED NEGATIVE | prize 0 B on all 4 F1 files (run 48547776271) |
| Selection screens | NO-GO recorded ×2 | R2SEL0, R2SEL1 (gap screen, PR #71) |

Closed R2 lanes (H2/TCOPY/PNRA-as-constituted, FLI, CAM, generic routing, ratio-path parser work, fixed-cap BWT, G4/G5B/G5D-as-constituted, Q3/Q6/Q9) remain at zero compute per R2.

## 2. Binding gaps (smallest measured complete-vector gaps)

- **Encode:** smallest measured geo ratio vs Brotli q1 = **17.82×** (sparse, generated.json, run 48542231822). Shape 47–214×. No retained ANVIL encoder is within an order of magnitude of the fastest bar.
- **Decode:** smallest geo ratio = shape on generated.jsonl **1.27×**, but paired with 214× encode on the same file. Archival aux decode gap 3.447× (Silesia) / 5.664× (enwik8) vs Brotli, Amdahl-capped for post-only fixes (≤3.69×/2.21× measured-file caps).
- **Bytes:** FastLZ loses to q1 everywhere (+3.7–9.2%); shape/sparse beat q1 bytes but lose work axes by above margins — the repeated pattern across five measured attempts is that byte wins and work wins never coincide in one declared config.

## 3. Reopening conditions (specific, measurable — any one suffices to re-preregister)

1. A same-job scout on non-sealed corpora showing geo encode ≤ 2.0× **and** geo decode ≤ 2.0× vs Brotli q1 **and** complete bytes < q1, for one declared config; or
2. A new decoder-semantics statement surviving lineage mapping (not placement/renaming/parameter-seeding of Brotli context maps, BCJ/Courgette, VCDIFF/bsdiff copy-with-edits, grammar synthesis, generic entropy substitution, OpenZL/PivCo-class mechanisms) with a measured prize on (1); or
3. A newly identified, non-sealed, producer-replayable precompressed family where measured prize beats both whole-task dual bars (the Q7 condition, unmet on mozilla/fixtures).

Until one condition is met with evidence, Gate B families remain sealed and no candidate compute is authorized. Frozen epsilons (bytes exact / time 2% / RSS 5%) and stop thresholds (geo >2.0×) do not relax retrospectively.
