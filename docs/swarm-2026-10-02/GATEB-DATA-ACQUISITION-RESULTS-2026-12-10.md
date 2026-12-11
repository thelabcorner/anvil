# Gate B Structured/Numeric Acquisition Results (2026-12-10)

**Status:** SINGLE AUTHORIZED ACQUISITION RUN COMPLETE. Hash-lock only; zero codec evaluations; zero sealed access; no promotion claim; frontier tuple unchanged **435/28/5/0**.

## 1. Run identity

- Workflow `anvil-gateb-acquire-data.yml` (blob `8f479e3f...`), main `91dd51223c253d7bec7fd9f45e91a11b0f9c22d2` (PR #81).
- Run `48726265912`, conclusion `success`, head `91dd5122...`.
- Artifact re-hashed locally: `acquire-report.json` SHA-256 `9d58df9f02efe9887f47fb562b84348a451852606f62dde2d9440702d4b5ae1a`; `provenance.txt` SHA-256 `0498bb5b910313d566612c4920292d7321c40f09fb4149165aa88bd08de615be`.
- Provenance `acquire_tool_sha256=4f62135d...` and `lock_sha256=ef897358...` match committed blob bytes (recomputed from `git show origin/main:<path>`).

## 2. Per-family dispositions

### S-JSONSUITE (structured) -- ACQUIRED

- Ref commit `c03f61e290a7f2d36f31ec16d2570c391c594797`; archive 101,767 B, sha256 `a29c272c1e301389d0e8a512fddf5822d9b76202ec05eebe3b79a2008341ca19` (recorded at acquisition as lock pin; publisher publishes no archive digest for codeload tarballs).
- Subjects extracted and hashed: 100
- Largest subject `JSON-Schema-Test-Suite-c03f61e290a7f2d36f31ec16d2570c391c594797/validation/tests/dynamicRef.json` -- 60,195 B, sha256 `3b5049c7b0776e8b918bbf4e0f5b8ee04f65d13b9b0c8151757cea28cfb461f7`
- Largest subject `JSON-Schema-Test-Suite-c03f61e290a7f2d36f31ec16d2570c391c594797/validation/tests/id-legacy.json` -- 58,027 B, sha256 `dd5749fbec38901c50aad190f2e1405c38d355fd95d0fe6946aa6732490b93e7`
- Largest subject `JSON-Schema-Test-Suite-c03f61e290a7f2d36f31ec16d2570c391c594797/validation/tests/unevaluatedProperties.json` -- 55,436 B, sha256 `b49a5645dd9de2e66a9f94aeb3208725ad32bda8fb3fe942d6bc116cd3554545`

### S-PLOTLY-NUMERIC (numeric) -- ACQUIRED

- Ref commit `0c447c47b757ad74edecab31f0d72f849d2e67c2`; archive 337,616,873 B, sha256 `d0c41a741d48c7b696fbd445456f664e14f8f50eb778f61ac8b987ffb663d34f` (recorded at acquisition as lock pin; publisher publishes no archive digest for codeload tarballs).
- Subjects extracted and hashed: 1086
- Largest subject `datasets-0c447c47b757ad74edecab31f0d72f849d2e67c2/processed_data.csv` -- 90,470,092 B, sha256 `2ba46e1d8300a4dbcf1200014b614cc5beaa122924d495973a32642bf9d943c5`
- Largest subject `datasets-0c447c47b757ad74edecab31f0d72f849d2e67c2/uber-rides-data3.csv` -- 58,608,241 B, sha256 `5e46f3d2220d8d024f6e48cb73bca97a3087e450c062a67afbdf04535b301c4d`
- Largest subject `datasets-0c447c47b757ad74edecab31f0d72f849d2e67c2/uber-rides-data2.csv` -- 58,605,721 B, sha256 `0c8656a3c0c2dc0c4af06c3045504c6159aed0288fba9ce3f8a9570a01402a18`

Total subjects hashed: 1186. Full enumeration with per-entry SHA-256 is in the run artifact `acquire-report.json` (hash above).

Counters: `codec_invocations=0 sealed_byte_reads=0 sealed_network_fetches=0`; public fetches = the two commit-pinned codeload URLs.

## 3. Disposition

Structured (S-JSONSUITE) and numeric (S-PLOTLY-NUMERIC) held-out candidate families are now locked with archive + subject hashes recorded before any codec run, completing the Gate B corpus-acquisition program alongside the executable families (PR #79/#80). Role remains `heldout_candidate_sealed_until_G1_PASS_plus_G2_amendment`: acquisition is not Gate B passage and authorizes no codec evaluation. Frozen graph remains `attestation_backed`; Q1A-8 holds by design (4 no_records rows on the dev portfolio). No further acquisition dispatch is authorized by this record.
