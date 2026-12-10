# Sparse-Fast G0.5 Implementation Amendment (2026-12-10)

**Status:** IMPLEMENTATION AMENDMENT, frozen before G0.5 compute. Amends `SPARSEFAST-PREREG-2026-12-10.md` only by freezing harness/workflow/pins below. No codec source changes; sealed I–P untouched.

## Frozen execution

- **Single dispatch** of `.github/workflows/anvil-sparsefast-g05.yml` (manual-only `workflow_dispatch`, `permissions: contents: read`, SHA-pinned actions `checkout@11d5960a…` / `upload-artifact@ea165f8d…`, concurrency `cancel-in-progress: false`, timeout 60 min, upload under `if: always()`).
- **Candidate argv (exact):** `anvil c <src> <comp> --parse=sparse --entropy=rans --block=262144 --quiet`; decode `anvil d <comp> <dec> --quiet`. Reference: `brotli -q 1 -f -o <comp> <src>` / `brotli -d -f -o <dec> <comp>`.
- **Driver:** `tools/sparsefast_g05.py` (SHA-256 recorded in provenance at dispatch). Per structured dev file (generated.jsonl/json/log/sqlite): 1 warmup/arm, 3 timed reps/arm, `taskset -c 0`, wall-clock via monotonic subprocess timing, roundtrip SHA-256 verified per rep (outside timing), complete bytes recorded per rep. No RSS/timing claims — decision-only scout.
- **Computation (frozen):** per-file median wall per arm/op; per-file ratio = candidate median / q1 median; aggregate = geometric mean across the 4 files, separately for encode and decode.
- **STOP rule (verbatim from preregistration):** aggregate geo encode ratio > 2.0× **or** geo decode ratio > 2.0× ⇒ `G05_STOP` (lane stops, no G1). Any roundtrip failure ⇒ `G05_INVALID` (lane stops). Otherwise `G05_PASS` authorizes only the frozen G1 paired amendment design (separate PR; no paired timing by this amendment).
- **Provenance:** workflow commit SHA, src blob, anvil binary SHA-256, driver SHA-256, runner fingerprint (`uname`, `lscpu`, cpu flags), clang/cmake/python/brotli/xz/zstd versions (recorded; brotli/xz/zstd are context bars only in G0.5 — byte gate already passed at preregistration).
- **Artifact schema:** `g05-results.json` {per-file: bytes, roundtrip, medians, per-file ratios; aggregate geo ratios; verdict}, `provenance.txt`, raw stdout logs. Uploaded always; hashes recomputed from downloaded artifacts before adjudication is recorded.

## Caller ceilings

Harness timeouts per subprocess (300 s) + job timeout; decoder work bounded by existing mode-11 strict invariants and the rev-1 declared-total rule. No new codec surfaces are introduced by this amendment.
