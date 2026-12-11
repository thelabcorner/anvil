# Gate B c9 Containment Results + Candidate Closures (2026-12-10)

**Status:** SINGLE AUTHORIZED C9 RUN COMPLETE; candidate closures stated. Zero codec/network/sealed/decompression counters; frozen tools untouched; no promotion claim; frontier tuple unchanged **435/28/5/0**.

## 1. Run identity

- Workflow `anvil-gateb-c9.yml` (blob `aef46698…`, main `683852c85285b9b37138e1542c8f5403259209f2`, PR #77).
- Run `48724839649`, conclusion `success`, head `683852c8…`.
- Artifact re-hashed locally: `c9-report.json` SHA-256 `36ebf6e67fdba28015e6171b855167428f92da0a019e2716ebf9c7f09b32d288`; `provenance.txt` SHA-256 `2d957b31eb5fccde2ef084fb89e1f54bd062704c5846036fda49759672c11879`.
- Provenance tool SHAs match committed blob bytes exactly (recomputed from `git show origin/main:<path>`): `c9_containment.py bab8619e…`, frozen `q1a_corpus_lock.py c0c027e15f…` (= XRUN anchor, untouched), lock `0df5a8ec…`.

## 2. Pair results (10 pairs, containment_min_records=2)

Subjects (all lock-pin verified on runner): generated-json json-document 7,000 rec / 7,000 distinct, digest `9cb508d0…`; generated-jsonl ndjson 12,000/12,000 `799148f2…`; generated-repeat-jsonl ndjson 4,000/1 `fbf1fdf5…`; generated-sqlite sqlite 48,000/19,803 `9b3a6d0d…`; synth-ndjson-columnar ndjson 11,000/11,000 `f4ca5969…`. Runner digests equal local-smoke digests byte-for-byte (cross-environment determinism).

| Pair | Status |
|---|---|
| generated-json x generated-sqlite (claimed) | **computed_containment** (json strict-subset sqlite), `C9.ATTEST_MISMATCH` (attested prose digest `a51b59b1…` != computed) |
| generated-json x generated-jsonl | computed_no_containment |
| generated-json x synth-ndjson-columnar | computed_no_containment |
| generated-jsonl x generated-sqlite | computed_no_containment |
| generated-jsonl x synth-ndjson-columnar | computed_no_containment |
| generated-sqlite x synth-ndjson-columnar | computed_no_containment |
| generated-json x generated-repeat-jsonl | not_evaluated_no_records (`|R(repeat)|=1 < 2`) |
| generated-jsonl x generated-repeat-jsonl | not_evaluated_no_records |
| generated-repeat-jsonl x generated-sqlite | not_evaluated_no_records |
| generated-repeat-jsonl x synth-ndjson-columnar | not_evaluated_no_records |

Counters: `codec_invocations=0 network_ops=0 archive_decompressions=0 sealed_byte_reads=0 open_byte_reads=5 sqlite_databases_decoded=1 sqlite_record_reads=48000`.

Disposition: the 9 unevaluated c9 cases are now byte-computed over open bytes (5 decided-no-containment, 4 truthfully not_evaluated_no_records, 0 with missing bytes) and the claimed pair's attestation is replaced by a computed containment edge with mismatch finding. This matches the operator adjudication §5.1 measurement independently. The frozen tool's emitted graph remains `attestation_backed` by design (frozen tool unpatched to preserve XRUN anchors; patching it is a separate frozen-source decision) — but no c9 pair any longer rests on attestation or on missing bytes. Earlier blanket "cannot be byte-closed" (PR #76 §4) is superseded by PR #77's mapping + this run. Other byte criteria (c3/c4/c5) over the 8 unrecoverable PE/build subjects remain unevaluated on missing bytes, truthfully.

## 3. Candidate closures (R2MS0 list, measured numbers; no new screen, no new dispatch)

| Candidate (R2MS0) | Closing measured evidence | Verdict |
|---|---|---|
| Cross-block dictionary / window parity | Q2 run 48519807521: gate-ON +12,063 B (+0.159%) vs gate-OFF -8.399% on stratum A; no byte prize to spend on any axis | CLOSED by measurement |
| Numeric lane (delta/Gorilla/ALP family) | PR #74 exact proxies: brotli+delta14 80,650 B (= ledger CLI) vs q1 raw 162,015 B on synthetic AP files, but delta is the occupied dual bar itself (xz+delta 89,556 B) and evidence is synthetic-only with no encode-axis prize; no new decoder semantics statable | CLOSED (novelty + synthetic-only) |
| Executable / span / topology transforms | Collide frozen lanes (H2/TCOPY/PNRA as constituted, BCJ occupied); no measured non-sealed scout prize (bytes<q1 AND geo <=2.0x) has ever been stated for them | CLOSED (frozen-lane rule; no arithmetic to falsify) |

Already measured-closed lanes are not re-screened here: shape (enc 47-214x), sparse-fast (geo enc 21.01x), FastLZ (bytes +3.7-9.2% vs q1), Q7 (dual bars), Q4a (prize 0 B), postcoder (novelty fail + Amdahl caps 3.69x/2.21x). No candidate from the R2MS0 list states new decoder semantics plus measured prize arithmetic, so step 4's dispatch precondition is not met for any of them; no mechanism dispatch is authorized by this record.

## 4. Stop-rule state

Step 2+3 complete: every c9 pair is decided or truthfully recorded over verified open bytes; the graph's c9 channel no longer depends on attestation. Step 4: no qualifying candidate. Per the cycle stop rule, the evidence now supports closeout/blocked at 0 crossings unless a genuinely new mechanism with measured prize is proposed. Sealed I-P remains untouched pending G1 PASS + G2 amendment.
