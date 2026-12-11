# FRONT-GAP Candidate Paper Gate (2026-12-10)

**Status:** PAPER GATE COMPLETE — no separator dispatched. Three separators attempted in-cycle; each killed with exact numbers or lineage proof. Discovery/consumed data only (generated.json/jsonl); locked subjects and I-P untouched; frontier tuple unchanged **435/28/5/0**.

Target cell (PR #79 derivation): generated.json-class structured JSON; bytes <= dual bars with geo encode <=2.0x q1 and decode <= q11 reference. All measurements below are bounded local proxies on retained discovery bytes (py-brotli q11 lgwin24 — inputs <<16MB window so lgwin30 identical; python lzma xz-9e proxy), labelled as such; no timing claimed.

## Separator A — permutation-record references (copy-with-reorder)

Semantics: decoder token copies a prior record and applies a transmitted field permutation. Lineage claim (element 2): record-reorder copy is absent from VCDIFF/bsdiff (byte-position copies) — attempted as new.

**Kill arithmetic (measured):** permutation-only record collisions on retained discovery data: generated.json (7,000 records) = **0**; generated.jsonl (12,000 records) = **0** (exact-duplicate records also 0 in both). Prize = 0 B before any token overhead. **KILLED on element (4).**

## Separator B — per-field numeric delta references (cross-record same-key delta)

Semantics: numeric field encoded as zigzag delta from previous record's same-key value; decoder reconstructs by accumulation. Transform charged fully (transformed stream bytes below include all field values; header cost of schema implicit in stream).

**Byte arithmetic vs both dual bars (measured proxies):**

| File | Whole-file Brotli q11 | Whole-file xz-9e | Transform->Brotli | Transform->xz |
|---|---:|---:|---:|---:|
| generated.json (827,664 B) | 79,172 | 76,952 | **66,580** | **66,244** |
| generated.jsonl (2,815,267 B) | 150,619 | 153,536 | **147,698** | **153,436** |

Both matched bars beaten on both files at byte level (generated.json: -16.1% vs best whole bar; generated.jsonl: -1.9% brotli-matched, -0.07% xz-matched).

**Kill on element (2) (non-reducibility):** per-column numeric delta decoding is occupied semantics (columnar delta encoding in Parquet/ORC lineage; Gorilla/FPC-family delta coding for numeric series). Restricting it to same-key fields across JSON records is placement/representation of the occupied mechanism, closed verbatim by R2 §2.2: "numeric/executable/correction-template variants whose separator is only placement or representation of occupied mechanisms." **KILLED on element (2) despite clearing both byte bars on paper** — byte-only clearance cannot authorize dispatch, and work axes (parse+delta encode/decode) remain unmeasured. No preregistration.

## Separator C — field-value dictionary references (cross-record value backrefs)

Semantics: (key, backref-index) token reuses a prior record's field value. **Kill on element (2):** decoder-side value backreference is LZ77 copy semantics at field granularity (occupied); whole-file dual bars already exploit the same repetitions via byte-level matching, so no matched-transform byte prize is available by construction — the transform adds dictionary-table charges (complete bytes) without new matching power. Not measured further: reducibility is definitional, and a measurement could only reproduce the dual bars' own matches. **KILLED on elements (2)/(4) by construction.** No preregistration.

## Outcome

No separator clears all four gate elements on paper: A dies on measured zero prize, B clears bytes but is occupied placement, C is reducible to LZ77. Per protocol, none is dispatched and no generic screen is emitted. Reopening requires a separator that simultaneously (i) states decoder semantics irreducible to the occupied list and (ii) shows matched-transform dual-bar arithmetic with a positive margin on retained data — B shows such margins exist for delta-class transforms on JSON numerics, which is precisely why its occupied status matters: any future claim must separate from columnar-delta semantics, not merely re-place them.
