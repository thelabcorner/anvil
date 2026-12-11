# SS12 Acquisition Results — Run 48738587435 (2026-12-10)

**Status:** ACQUISITION **FAIL (by design assertion)**. Stop rule invoked: failure evidence published, thresholds not relaxed, no re-dispatch this cycle. Frontier tuple unchanged **435/28/5/0**.

## 1. Run identity

- Workflow `anvil-gateb-ss12-acquire.yml` (blob `eb785610...`), main `ee52e4ddbdabc562d91120518dee1b0db8391439` (PR #90).
- Run `48738587435`, conclusion `failure` (tool exit 1 on assertion failure, by design), head `ee52e4dd...`.
- Artifact re-hashed locally: `acquire-report.json` SHA-256 `0f2a540a9d1c66969a9d3de32080bc16ac7d3eaac35a26678b614834a099dd44`; `SS12-LOCK.json` SHA-256 `ab95f68dc61e6cf9fa90b1ebfee0066480ddb45267cf0103c8c0271f2b3ee3fe`; `provenance.txt` SHA-256 `3ba2d0dcc8da17490e86d126b8f975227e8d6f9f7b06ee61f6477248a80b9c76` (tool `32df19e1...`, patched `11eda042...`, locked-hashes `69ceea40...`).

## 2. Per-subject dispositions (SS12-LOCK.json, recomputed)

| Subject entry | Size | Framing | Distinct | distinct>=2 | Screens (CHECKSUMS/Silesia/locked) |
|---|---:|---|---:|---|---|
| countries-…/countries.json | 1,398,218 | json-document | 250 | PASS | clean |
| countries-…/dist/countries.json | 787,843 | json-document | 250 | PASS | clean |
| ChinookData.json | 1,897,482 | json-document | **1** | **FAIL** | clean |
| Chinook_Sqlite.sqlite | 1,007,616 | sqlite | 15,652 | PASS | clean |
| Chinook_Sqlite_AutoIncrementPKs.sqlite | 1,011,712 | sqlite | 15,662 | PASS | clean |

Archives: countries tarball 5,942,120 B sha256 `871501b695949309ede2a7879356213156444f50c080c9602a7687e650152414`; chinook tarball 3,026,939 B sha256 `9761d8a587a8ebe01d26be44f670382ac8937833c9d076132365bbb961ea0272`. License evidence recorded (countries LICENSE sha256 `a221a27a…`; chinook LICENSE.md sha256 `5064d720…`).

## 3. Disposition

The distinct>=2 assertion caught exactly the trap class it exists for: `ChinookData.json` is a single top-level dataset object (distinct=1), the same structural shape as the dev corpus's repeat-jsonl rows. Per packet replacement rule (disclosed, no threshold change), **v2 pair-set** = {root countries.json, dist/countries.json, Chinook_Sqlite.sqlite, Chinook_Sqlite_AutoIncrementPKs.sqlite} — all four already measured distinct>=2 with clean screens in this run. Tool defects found and fixed in this PR (no dispatch): basename-fallback selected both countries entries implicitly (now explicit v2 selection) and staging collided on duplicate basenames (now family-prefixed). Re-acquisition of v2 under the fixed tool is the next cycle's dispatch (packet precondition 2 completion), followed by Q1a-schema lock construction and the single audit dispatch. Counters zero codec/sealed throughout.
