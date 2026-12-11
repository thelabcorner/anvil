# Escape-Arithmetic Provenance Recomputation (2026-12-10)

**Status:** RECOMPUTATION COMPLETE — thresholds survive in paired-ratio form; absolute MB/s brackets are INADMISSIBLE as stated. Zero dispatches; frontier tuple unchanged **435/28/5/0**; no candidate authorized.

## 1. Method

`tools/frontgap_recompute.py` verifies SHA-256 pins of the five retained run artifacts (S1 paired 48536632779, sparse G0.5 48542231822, FastLZ G0 48540370088, Q4b 48546275377, fast-tier oracle 48535665564) and recomputes every load-bearing input from raw reps/medians/counters. Machine-readable output: `docs/swarm-2026-10-02/FRONTGAP-RECOMPUTE.json` (SHA-256 `14af3bb01d7683ff4c4fc7eb843d8cf017a163c27ee9eb355a8b442b29572656`). Pareo-verdict CSV rows for the 5 cells were extracted and marked (below).

## 2. Admissibility per input

| Input | Source | Marking |
|---|---|---|
| Shape enc/dec geo vs q1 (generated.json) | S1 paired-results.json, 7 interleaved reps, raw log-ratios, seed/warmups recorded | **ADMISSIBLE** (same-job paired, raw reps retained) |
| Sparse geo encode 21.01x | G0.5 artifact (3 reps, 1 warmup, medians) | **SCOUT-ONLY** (below paired-protocol reps; not citation-grade) |
| FastLZ bytes ratios | G0 oracle artifact (same-job deterministic bytes, pinned versions) | **ADMISSIBLE for bytes** (no timing claim) |
| Q4b post shares / Amdahl caps | Q4b artifact (per-rep stage ns retained) | **ADMISSIBLE for shares** |
| Fast-tier oracle bytes | Oracle artifact (same-job bytes) | **ADMISSIBLE for bytes** |
| 651.755 MB/s decode, 2.511/0.714 MB/s encode brackets, ratios 0.096/0.113 | Ledger summaries + `tests/pareto-verdict.csv` (local-regime absolute MB/s, no reps/fingerprint) | **INADMISSIBLE for citation** (cross-job/local absolute MB/s, summary-only) |

## 3. Recomputed values (from raw reps; artifact geos reproduced)

- Shape vs q1, generated.json: **enc geo 93.87x, dec geo 1.4439x** (recomputed from 7 log-ratio reps; jsonl dec 1.2676x). Within prior S1 ranges.
- Sparse (scout): geo encode 21.0105, geo decode 1.7568 — recomputed from per-file medians, matches artifact stored geos exactly.
- FastLZ best bytes ratio vs q1: **1.0368** (+3.68%, the binding best-file margin; exact-eps fail).
- Q4b Amdahl caps recomputed from per-rep stage counters: dickens **3.687x**, webster **2.211x** (artifact medians reproduced).

## 4. Corrected thresholds (admissible-only restatement)

Absolute MB/s escape brackets (651.755 decode / 2.511 encode) rest only on inadmissible summaries and are **withdrawn as citation-grade numbers**. In admissible paired-ratio form the escape conditions on generated.json-class geometry are unchanged in substance: decode geo vs q1 <= 1.0 (retained shape: 1.44 fail), encode geo vs q1 <= 2.0 scout bound (retained: 93.9 fail; sparse scout 21.01 fail), bytes <= q11-class at matched geometry with exact-byte eps (FastLZ best +3.68% fail; shape-oracle bytes pass vs q1 but not vs q11-class 79,172-class bars on the same files). No threshold changes materially beyond frozen epsilons when restated admissibly; the bound survives in ratio form.

**Disposition:** no candidate is authorized until a preregistration (elements 1-4) targets this corrected ratio-form cell. No dispatch this cycle; locked subjects untouched.
