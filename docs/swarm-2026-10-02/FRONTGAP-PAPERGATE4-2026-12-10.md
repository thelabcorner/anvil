# FRONT-GAP Paper Gate 4 — Separator F: Columnar Transposition (2026-12-10)

**Status:** PAPER GATE COMPLETE — separator killed on novelty despite clearing both byte bars. No dispatch. Discovery data only; frontier tuple unchanged **435/28/5/0**.

## Candidate statement

Semantics: transpose records into per-key columns (all values of key K contiguous), compress column stream with existing backend; decoder de-transposes columns into records. (1) Lineage: columnar storage/transposition transforms. (2) Claimed new semantics: field-column grouping as the codec's record representation (vs row-major stream). (3) Target: generated.json FRONT-GAP cell (PR #79 derivation). (4) Arithmetic below vs both matched dual bars, transformed-stream bytes charged incl. schema/presence costs.

## Measured arithmetic (bounded local proxies on retained discovery files)

| File | Whole Brotli q11 | Whole xz-9e | Columnar->Brotli | Columnar->xz |
|---|---:|---:|---:|---:|
| generated.json (827,664 B) | 79,172 | 76,952 | **49,881** | **39,028** |
| generated.jsonl (2,815,267 B) | 150,619 | 153,536 | **105,122** | **108,432** |

Reversibility accounting (measured key uniformity): generated.json has a single keyset across all 7,000 records, so the transform as measured is reversible given the transmitted schema (~50 B, immaterial at these margins). generated.jsonl has 2 keysets (59/12,000 records carry `extra`); a reversible encoding charges a presence bitmap for `extra` (~1,500 B), after which columnar still clears both bars by >29%. Byte clearance is therefore real on retained data, with margins far above separator B's.

## Kill (element 2)

Columnar transposition is occupied decoder semantics: de-transposing per-key columns into records is exactly columnar-store read-out (Parquet/ORC lineage), and permutation-of-input transforms are the generic family already measured harmful for this project on ELF sections (CONTEXT.md lane-transpose ablation: every tested section grew). R2 doctrine: "Search gaps, local/global placement changes, parameterization of occupied mechanisms, and novelty-by-difference are not novelty" (§1.2), and closed: "numeric/executable/correction-template variants whose separator is only placement or representation of occupied mechanisms" (§2.2). F's separator is the placement of values into columns — representation, not new decoder semantics. **KILLED on element (2)** despite clearing both byte bars; work axes unmeasured and cannot cure the novelty failure. No preregistration, no dispatch. (Note also: ANVIL's existing shape parser already exploits record-skeleton repetition on these files, so F's margin vs whole-file bars does not imply a margin vs ANVIL's own retained points, which the complete-vector gate would additionally require.)
