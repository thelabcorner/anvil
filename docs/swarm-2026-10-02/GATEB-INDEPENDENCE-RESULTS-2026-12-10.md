# Gate B Independence Check Results (2026-12-10)

**Status:** SINGLE PREREGISTERED INDEPENDENCE RUN COMPLETE. Completes adjudication element (c) independence. Zero codec/sealed counters; no promotion claim; frontier tuple unchanged **435/28/5/0**. Gate B overall remains **FAIL** (see final adjudication §3; this result does not change it).

## 1. Run identity

- Workflow `anvil-gateb-independence.yml` (blob `2dc56c3f...`), main `fde2979908c2034e7fa4eb583b4d28a40449fe07` (PR #83).
- Run `48729974499`, conclusion `success`, head `fde29799...`. Dispatch accounting: three HTTP 403 secondary-rate-limit refusals at 06:20/06:23/06:28 UTC preceded the successful dispatch at ~06:39 UTC (zero runs created by refusals); this was the cycle's only dispatch.
- Artifact re-hashed locally: `independence-report.json` SHA-256 `ac7446288061684a2e9b8ac825b3786ead8ab48d5dfaa77ba8278575956dc0b7`; `provenance.txt` SHA-256 `f929b21b278a15e180ead5f007741cb310a9bedbed0d253e59badf2a52f395a8`.
- Provenance SHAs match committed blob bytes: `gateb_independence.py cf8cdc2c...`, `c9_containment.py bab8619e...`, exe lock `0637e5cd...`, data lock `ef897358...` (recomputed from `git show origin/main:<path>`).

## 2. Results (independence-report.json, recomputed)

Summary: **MATCH 4 / MISMATCH 0 / FETCH_FAIL 0**. All four archive pins verified fail-closed on re-download (exe publisher pins; data PR #82 acquisition pins).

| Family | Subjects | Hash hits vs CHECKSUMS-24 | Record-set overlaps vs dev union (71,804 records) |
|---|---:|---:|---|
| E-CMAKE-3.30.5 | 5 | 0 | n/a (binary screen; hash-only) |
| E-MINGIT-2.56.1.2 | 92 | 0 | n/a (binary screen; hash-only) |
| S-JSONSUITE | 100 | 0 | 0 |
| S-PLOTLY-NUMERIC | 1,086 | 0 | 4 subjects with 1-2 record overlaps (below) |

Incidental overlaps (NOT containment — `subset_of` empty in all cases): `Dash-Curriculum/Chapter11/rotation_angle.csv` distinct=145 overlap=2; `dash-tsne/data/mnist_1000_labels.csv` distinct=11 overlap=1; `dash-tsne/data/mnist_3000_labels.csv` distinct=11 overlap=1; `histogram_simple.csv` distinct=501 overlap=1. Isolated single-record canonical collisions against a 71,804-record dev union, with no subset relation in either direction — recorded honestly, independence unaffected.

Counters: `codec_invocations=0 sealed_byte_reads=0 sealed_network_fetches=0`; public fetches = 4 pinned archive URLs.

## 3. Element (c) completion

Independence of the 1,283 locked subjects vs consumed/dev corpora: **PASS** on hash-equality (0 hits, local screen + runner re-verification agree) and **PASS** on record-set containment (no subject's record set is contained in, or contains, any dev subject's record set — runner §4 semantics). This completes the independence half of element (c); its pin-strength limitation (element (e)) and the overall Gate B FAIL (element (a) frozen-graph/by-design rows) are unchanged.
