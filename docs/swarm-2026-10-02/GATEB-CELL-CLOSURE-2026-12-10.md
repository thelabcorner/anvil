# Per-Cell Closure Table — Corrected Ratio-Form Thresholds (2026-12-10)

**Status:** CLOSURE ADJUDICATED per cell on admissible inputs only. One candidate draft attempted and killed (element 2 + element 4). Zero dispatches; frontier tuple unchanged **435/28/5/0**; locked subjects untouched.

Inputs: `FRONTGAP-RECOMPUTE.json` SHA-256 `14af3bb01d7683ff4c4fc7eb843d8cf017a163c27ee9eb355a8b442b29572656` (PR #101; script `tools/frontgap_recompute.py` verifies 5 artifact pins). Admissible thresholds (ratio form, PR #101): bytes <= q11-class (generated.json: 79,174 B brotli-q11/lgwin30, same-job artifact) at exact eps; encode geo <= 2.0 vs q1 (scout bound; citation-grade claim would require >=7 paired reps); decode geo <= 1.0 vs q1; RSS <= +5% eps.

## 1. Candidate attempt (one draft, killed before preregistration)

**Snapshot/keyframe interleave framing:** stream = periodic full snapshot records interleaved with delta records against the last snapshot; decoder reconstructs snapshots then accumulates deltas. Target: R-A generated.json cell. Element (1) lineage: video I/P-frame structure + delta coding. Element (2) kill: decoder semantics decompose as delta-accumulation reset by periodic literals — composition of occupied delta (B/H killed) with periodic-reset placement; no new decoder operation (R2 §1.2/§2.2 verbatim). Element (4) arithmetic on admissible inputs: encode still requires the shape parse per record (geo 93.87 vs q1 unchanged — framing does not reduce parse cost; needed <=2.0, short by 47x); decode still accumulates per record (geo 1.4439 vs q1 unchanged; snapshots add copy work); bytes gain bounded by the already-counted delta component (B: 66,580 B, occupied). KILLED on elements (2) and (4); not preregistered, not dispatched.

## 2. Per-cell closure (all 5 cells, admissible axes)

Bytes bars (same-job artifact, generated.json): q11-class = 79,174 B; xz-9e = 76,952 B. MDL rows' bytes derive from inadmissible local-regime ratios (0.108/0.112 x 827,664) and are marked accordingly; shape rows use admissible same-job cand bytes (92,300 B).

| Cell | Bytes vs <=79,174 | Encode geo vs q1 (<=2.0) | Decode geo vs q1 (<=1.0) | RSS (<=+5%) | Verdict |
|---|---|---|---|---|---|
| C1 anvil-mdl-rans (0.108, ~89,388 B) | FAIL +12.9% (inadmissible source ratio) | INADMISSIBLE input (no paired geo retained) → fail-closed | INADMISSIBLE input → fail-closed | unverifiable retained | **CLOSED (fail bytes; others unverifiable)** |
| C2 anvil-mdl-rans-l0 (0.108) | FAIL +12.9% (as C1) | INADMISSIBLE → fail-closed | INADMISSIBLE → fail-closed | unverifiable | **CLOSED** |
| C3 anvil-mdl-rans-l001 (0.108) | FAIL +12.9% (as C1) | INADMISSIBLE → fail-closed | INADMISSIBLE → fail-closed | unverifiable | **CLOSED** |
| C4 anvil-shape-rans | FAIL +16.6% (92,300 admissible) | **FAIL 93.87x** (47.15x vs q4) | **FAIL 1.4439x** (1.6556x vs q4) | FAIL (S1 beyond eps, retained record) | **CLOSED all axes** |
| C5 anvil-shape-rans-l0 | FAIL +17.1% (0.112 inadmissible ratio) | FAIL (shape wire geo, admissible S1) | FAIL (shape wire geo, admissible S1) | FAIL (S1 record) | **CLOSED** |

No cell passes any axis under admissible inputs; three cells additionally rest on inadmissible absolute inputs and fail-closed. This table is the evidence needed to judge exhaustion at cell granularity: escaping any cell requires simultaneous bytes+encode+decode movement for which no retained mechanism shows a measured path (encode shortfall >=47x admissible, decode shortfall >=1.44x admissible, bytes shortfall >=12.9% even on inadmissible-best numbers). No promotion/generalization/novelty claim is made; Gate B prospective PASS (PR #93) and G2 eligibility (PR #94) are unaffected.
