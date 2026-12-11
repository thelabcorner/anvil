# Gate B Governance Amendment: §4.4 Lock Revision Draft + Canonical Encoding (2026-12-10)

**Status:** GOVERNANCE ACTS RECORDED. Drafts/amendments only — frozen lock and frozen tool are not modified; no retroactive passage claim; frontier tuple unchanged **435/28/5/0**.

## 1. (a) §4.4 lock revision draft — json-in-sqlite edge verified by open-byte computation

Draft revised `deduplication.containment_claims` entry (for a future new-lock revision act; new-lock-only-no-splicing per real-lockbuilder lineage):

```json
{
  "contained_corpus_id": "generated-json",
  "container_corpus_id": "generated-sqlite",
  "record_set_sha256": "9cb508d005d67b7ec78229092f6786cf41820f49004711cce801b96f78d106dc",
  "container_record_set_sha256": "9b3a6d0d8a89ac1d12b586342199760c182dcba12073636a55fb92aca601d09f",
  "attestation_kind": "open_bytes_section4_computation",
  "evaluated_from": "open_bytes",
  "verified": true,
  "evidence": "run 48724839649 c9-report.json sha256 36ebf6e67fdba28015e6171b855167428f92da0a019e2716ebf9c7f09b32d288; supersedes prose attestation a51b59b1f9b7d68c757ce50d65049171651a6a2af06bf973890782442f0a9c94 (C9.ATTEST_MISMATCH retained as finding history per adjudication 4.4)"
}
```

Basis (verbatim adjudication §4.4): "attestation present on a pair the computation also decides | one edge, `evaluated_from: "open_bytes"`, `verified: true`; the attestation is retained in `evidence.attestation` and **cross-checked**: `record_set_sha256` must equal the computed digest or a `C9.ATTEST_MISMATCH` finding fires". The 4 `not_evaluated_no_records` pairs remain excluded per §6.5 design (adjudication §4.4 verbatim: "`|R(X)| < 2` | c9 **not evaluated** for the pair ... Recorded, never clean"); they are not waived by this draft.

## 2. (c) Canonical digest encoding amendment (preregistered here, before further reliance)

Adopted exact encoding (the `tools/c9_containment.py` implementation, replicating the operator reference): object keys encode as `b"u" + str(len(key_utf8)) + b":" + key_utf8 + b"=" + canonical_value(v)`, parts joined inside `b"o{" ... b"}"`; strings `b"u"+len+b":"+utf8`; bytes `b"x"+len+b":"+raw`; ints `b"i"+decimal`; floats `b"f"+hex(struct.pack("<d", v))`; bool `b1/b0`; null `b"n"`; lists `b"a["...b"]"`. Record-set digest = `canon_sha256(sorted(R))` with frozen-tool `canon` (Q1a tool lines 404-418).

Recomputed digests under this adopted encoding (already measured identically on local smoke and runner 48724839649): generated-json `9cb508d005d67b7ec78229092f6786cf41820f49004711cce801b96f78d106dc`, generated-sqlite `9b3a6d0d8a89ac1d12b586342199760c182dcba12073636a55fb92aca601d09f`. These supersede adjudication §7 values (`84250a19…`/`619474fe…`, probe encoding unspecified). Verdicts and counts still reproduce adjudication §5.1 exactly (7,000/12,000/4,000-distinct-1/48,000-distinct-19,803/11,000; exactly one containment json-into-sqlite) — measured, both environments.

## 3. Corpus-side completion statement (no passage claim)

With the structured/numeric lock in this cycle (`GATEB-DATA-LOCK.json`, acquisition pending results PR) plus executable families (PR #79/#80) and the governance acts above, the Gate B corpus side is complete as an acquisition program. Gate B passage is **not** claimed: frozen graph remains `attestation_backed` (frozen tool unpatched by design), Q1A-8 cannot pass on the dev portfolio (4 no_records rows persist by design), and no codec evaluation on locked families is authorized until G1 PASS + G2 amendment.

## 4. Step-4 mechanism attempt (by-construction bound) — specific failure recorded

Attempted candidate: budget-capped single-pass shape discovery (hard cap K=2 candidates/position by construction, fast tier kept separate from archival tier). Elements: (1) lineage OpenZL shape parsing (occupied base); (2) claimed new semantics: decoder semantics would be identical to existing shape references — the cap is encoder-side admission only, i.e. parameter seeding/routing, a closed lane under R2 §2.2 ("CAM/model-state seeding as novelty"; "generic CDR/routing/adaptive block selection" closed); (4) prize arithmetic: no measured dev numbers exist for a capped variant (unimplemented); nearest measured points are sparse geo encode 21.01x (run 48542231822) and shape 47-214x (run 48536632779), both >10x outside the frozen <=2.0x bound, while FastLZ-class speed fails bytes (+3.7-9.2%, run 48540370088). Element (4) therefore cannot be honestly stated with measured numbers. Failure is specific: an encoder-side work cap cannot create new decoder semantics, and no measured implementation lands inside both frozen bounds simultaneously. No dispatch.
