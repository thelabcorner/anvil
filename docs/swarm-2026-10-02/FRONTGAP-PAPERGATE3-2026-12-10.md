# FRONT-GAP Paper Gate 3 — Separator E: Rank-Neighbor Field Delta (2026-12-10)

**Status:** PAPER GATE COMPLETE — separator killed; no dispatch. Discovery data only; frontier tuple unchanged **435/28/5/0**.

## Candidate statement

Semantics: numeric field encoded as zigzag delta from the same-key value in the *rank-predecessor* record (predecessor in canonical-record sorted order among previously decoded records; decoder maintains the sorted set, reversible in stream order). Claimed distinction from separator B (previous-record delta, PR #85): neighbor selection by value proximity rather than arrival order. Elements (1) lineage: delta coding family (Gorilla/columnar lineage, occupied); (2) precise semantics as above; (3) target: generated.json FRONT-GAP cell (PR #79); (4) arithmetic below vs both matched dual bars (bounded local proxies, py-brotli q11 lgwin24 ≡ lgwin30 at these sizes; python lzma xz-9e proxy).

## Measured arithmetic (retained discovery files)

| File | Whole Brotli | Whole xz | Prev-delta (B, PR #85) | **Rank-neighbor delta (E)** |
|---|---:|---:|---:|---:|
| generated.json | 79,172 | 76,952 | 66,580 / 66,244 | **75,214 / 71,568** |
| generated.jsonl | 150,619 | 153,536 | 147,698 / 153,436 | **147,698 / 153,436** (identical) |

E is strictly worse than B on generated.json (-13,000 B vs B-matched) and exactly identical on generated.jsonl (records already in canonical sorted order, so predecessor ≡ previous). E therefore adds nothing over the already-killed B: **KILLED on element (4)** (dominated by B on retained data) and independently on **element (2)** (rank-neighbor selection is a placement variant of the same occupied per-field delta semantics; decoder still reconstructs by accumulation). No preregistration, no dispatch. Reopening requires a separator whose matched-transform arithmetic beats B's numbers above while stating semantics outside the delta family — none generated this cycle survives both tests.
