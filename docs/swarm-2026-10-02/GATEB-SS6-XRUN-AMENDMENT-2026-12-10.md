# SS6 XRUN Re-Attestation Amendment (2026-12-10)

**Status:** SINGLE RE-ATTESTATION DISPATCH AUTHORIZED under the SS12 packet (precondition 1). Zero codec/network/sealed/decompression by construction; frontier tuple unchanged **435/28/5/0**.

Authority (SS12 packet §5, verbatim): "XRUN re-attestation: zero-codec workflow mirroring `anvil-q1a-xrun.yml` (pinned patched-tool blob/SHA assertions, selftest, deterministic fixture, semantic contract) — PASS required before step 3." Patch-status doc §4 (verbatim): "XRUN re-attestation workflow for the patched source (zero-codec, pinned patched blob/SHA assertions) → subject-root acquisition under §2 pins → single audit dispatch. None executed in this cycle."

## Preregistered expectations (recorded before dispatch)

- Patched source blob `8fde00e7e601f24aacd4aa7ef4e8f9bfc25f38ed`, SHA-256 `11eda04252500727c45ecff766dbd0eb9e1132b82b14f2d81ca8b84bc5c17033`; frozen blob `0d2467c719daef37d301fa221fb8b4b3d069934b`, SHA-256 `c0c027e15f2a572d2816396129a1d0ed950bdd86dbf84d3c3d1e6310ccb399a4` (unchanged). Any mismatch stops the job (Gate A discipline).
- Selftest: `Q1a self-test: 141 checks, 0 failed` with `tool source_sha256: 11eda042…` (reconfirmed on clean checkout of `440015c7…` this cycle: patched 141/141 exit 0, frozen 135/135 exit 0).
- Deterministic double emission from staged patched copy (checkout never modified): manifests/summaries byte-identical across the two emissions; hashes recorded in provenance (no pre-registered fixture-anchor values — patched fixture differs from frozen by design, SS6 patch-status §3).
- Semantic contract: verdict `CORPUS_BLOCKED`, `audit_complete=true`, `graph_verification=attestation_backed`, promotion false, 7 units / 30 edges / **115** not-evaluated, 13 manifest artifacts, zero counters true.
- Workflow: `.github/workflows/anvil-ss6-xrun.yml`, manual-only, `contents: read`, pinned checkout `11d5960a…` / upload `ea165f8d…`, always-upload.

PASS here means source re-attestation only. It does not adjudicate Gate B(a) (that requires the §5 step-3 subject-root audit) and authorizes no codec evaluation.
