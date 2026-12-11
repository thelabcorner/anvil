# FRONT-GAP Paper Gate 2 — Separator D: Cross-Field Value References (2026-12-10)

**Status:** PAPER GATE COMPLETE — separator killed on measured arithmetic. No dispatch. Discovery data only; frontier tuple unchanged **435/28/5/0**.

## Candidate statement (attempted in good faith)

- **(1) Lineage claim:** decoder token `(key, prior-record, prior-field)` copies a field *value* across records/fields at value granularity, transcending byte alignment — claimed distinct from LZ77 byte copies (VCDIFF/bsdiff), Brotli context maps, BCJ, grammar synthesis, generic entropy substitution, and columnar delta (separators A/B/C of PR #85 docs are not retried).
- **(2) Precise semantics:** stream of records; literal fields emit canonical value bytes; non-literal field emits `(key-id, record-backref, field-id)`; decoder substitutes the referenced prior value. Complete bytes charge: key/field tables + backref tokens.
- **(3) Target cell:** PR #79 generated.json FRONT-GAP cell (bytes <= dual bars, geo encode <=2.0x, decode <= q11).
- **(4) Paper arithmetic (measured, bounded local on retained discovery files):** field-value occurrence accounting over generated.json (35,000 scalar field values) and generated.jsonl (144,059):

| File | First occurrences | Repeat same-key (LZ/dict-capturable class) | Repeat cross-key-key only |
|---|---:|---:|---:|
| generated.json | 21,006 | 13,994 | **0** |
| generated.jsonl | 58,989 | 85,070 | **0** |

Cross-field-only prize = **exactly 0 values** on 179,059 field values. Every repeat is same-key (the class already captured by byte-level LZ matching in both dual bars and by columnar dictionary encoding). The separator's distinct territory (cross-key value reuse) is empirically empty on retained structured data; token overhead would be charged against a zero prize. **KILLED on element (4)** (prize <= 0 against both matched bars by construction on this evidence), independently of its element-(2) lineage dispute with dictionary encoding.

## Outcome

No preregistration. Reopening condition (specific, not generic): retained discovery data exhibiting nonzero cross-key value repetition at a byte volume exceeding token+table charges against both matched dual bars — measurable in advance by the same accounting used here.
