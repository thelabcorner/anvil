# SS6 XRUN Re-Attestation Results (2026-12-10)

**Status:** RE-ATTESTATION PASS (source only). SS12 precondition 1 satisfied; acquisition precondition remains. Frontier tuple unchanged **435/28/5/0**; no Gate B passage claim.

## 1. Run identity

- Workflow `anvil-ss6-xrun.yml` (blob `bd9e7ad7...`), main `d75f4795e113b9e14bf61458ce7256e398924eb4` (PR #88).
- Run `48737882095`, conclusion `success`, head `d75f4795...`. Dispatch accounting: two HTTP 403 secondary-rate-limit refusals (07:22/07:27 UTC) created zero runs; the single authorized dispatch succeeded at 07:37 UTC after reset. Run list confirms intervening latest run before it was 48729974499.
- Artifact re-hashed locally: `provenance.txt` SHA-256 `3ff2608454de189da2283080647f1cf63de0232c2fb7b87be1ce8c65a0fc3e00`; `a-summary.json` SHA-256 `4528e284a842087a495b404ccfeaed1ecb9ecf50fb0c7357d3890ae57c3e7f92` (equals provenance `summary_sha256`); `selftest.txt` SHA-256 `8c9fccd19f544f4592b1281f77b72c384c92fea4dbbdd14f60884de6f1d07134`; `a/artifact-manifest.json` SHA-256 `4a942200f7504c436a813a79010569f150b3cc4a019f7cbe33e86dd8c0b2a630` (equals provenance; b/ identical by job diff/cmp).

## 2. Anchor + semantic results (recomputed from artifact)

- Patched blob `8fde00e7…` / SHA-256 `11eda042…` and frozen blob `0d2467c7…` / SHA-256 `c0c027e1…` asserted exact on runner (provenance lines recomputed locally).
- Selftest on runner: `Q1a self-test: 141 checks, 0 failed`, tool SHA `11eda042…` (matches clean-checkout local runs this cycle: patched 141/141, frozen 135/135).
- Summary: verdict `CORPUS_BLOCKED`, `audit_complete=true`, `graph_verification=attestation_backed`, independence_units 7, conflict_edges 30, not_evaluated **115**, manifest artifacts 13, zero_network/codec/archive/sealed all true.

## 3. Disposition

SS12 precondition 1 (patched-source re-attestation) is met. Remaining preconditions before the single authorized audit dispatch: subject-root acquisition under packet §2 pins with lock-build distinct>=2 assertions and independence screens (§3 of packet), then the §5.3 audit dispatch. Neither is authorized by this result alone beyond the packet's staged terms; no codec evaluation of any locked subject is authorized.
