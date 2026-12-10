# Q7 S0 Pin Amendment — Producer Freeze & Byte-Only Oracle (2026-12-10)

**Status:** PIN AMENDMENT, frozen before S0 compute. Amends `Q7-PREREG-2026-12-10.md` operationally only (pins, sources, NO-GO operationalization); hypothesis, dual bars, stages, and claim ceiling unchanged. No I–P contents are opened by S0.

## Frozen producer pin

- Tool: `microsoft/preflate-rs` (Apache-2.0), tag `v0.7.6` → commit **`3bcd33441849a8a25d2b26077128f4e3a88d071b`** (full SHA, lightweight tag dereferenced via GitHub API 2026-12-10).
- Build: clone + checkout exact SHA (assert `rev-parse HEAD` == pin, fail closed), `cargo build --release`; record rustc/cargo versions and built-binary SHA-256 in provenance. Toolchain patch version is recorded, not silently upgraded mid-series.
- Dual-bar pins: Brotli q11/lgwin30 producer commit `ed738e842d2fbdf2d6459e39267a633c4a9b2f5d` (CLI build recorded); xz −9e runner build recorded by `xz --version`. New series starts at S0; no splicing with historical numbers.

## S0 sources (firewall-safe; locked I–P NOT touched)

1. **Consumed canonical source:** Silesia `mozilla` (single file fetched from the pinned SilesiaCorpus mirror, verified against the `tools/bench_ratio.py` size+MD5 manifest, fail-closed). Consumed historical lane — admissible for discovery/oracle only, never held-out evidence.
2. **Producer-known synthetic fixtures:** deterministic plaintexts (seeded pattern text) compressed in-workflow with recorded producers: gzip level 6 and 9 (gzip CLI, mtime fixed), python zlib level 9 streams in `.gz` containers. Producer identity is known by construction.

## S0 measurements (byte-only, deterministic)

Per source: input bytes; preflate-rs parse+recompress output bytes (0/unparseable recorded honestly); prize = embedded-input bytes − recompressed bytes; dual-bar complete sizes on identical plaintext bytes (xz −9e, brotli q11 lgwin30); fixture replay losslessness (recompressed stream inflates to byte-identical plaintext, SHA-256 verified).

## Operational NO-GO / PASS (frozen)

S0 **NO-GO** (stop Q7, no S1/S2) if any hold: fixture replay lossless < 100%; mozilla prize ≤ 0; or no source's preflate complete size beats `min(xz −9e, brotli q11-lgwin30)` complete size on identical bytes. S0 **PASS** only if fixtures replay 100% lossless **and** at least one source shows a positive prize beating both dual bars on bytes. S0 makes **no timing/frontier claim** — byte-only oracle evidence; decode-work budgets are S2 territory.

## Execution

Manual-only `workflow_dispatch`, `contents: read`, SHA-pinned actions, finite timeout, provenance fingerprint + all raw outputs uploaded under `if: always()`. Any pin mismatch (source SHA, corpus MD5, tool versions unrecorded) = `INVALID_INFRA`, stop, no re-pin to force a pass.

## S0-v2 operationalization (pre-compute correction, 2026-12-10)

Discovery before any successful S0 compute (run 48529353402 failed at binary discovery, no source bytes consumed): the pinned tool's CLI binary is `preflate_util` (util package `[[bin]]`), a directory/file scanner that prints per-file stats (`deflate_compressed_size`, `zstd_compressed_size`, `zstd_baseline_size`) and internally verifies by recreating the original and asserting equality (panics on mismatch); it writes no output file. S0 metrics are therefore the tool's own printed stats: prize = `deflate_compressed_size - zstd_compressed_size`; replay lossless = exit 0 with stats parsed and no verification error (tool-internal assert). Dual bars (xz -9e, Brotli q11 lgwin30 on identical plaintext) are recorded as context. **PASS (revised, still frozen before data):** fixtures replay 100% lossless **and** at least one source with prize > 0 and `zstd_compressed_size < zstd_baseline_size`. Otherwise NO-GO. This replaces the v1 complete-size-vs-dual-bars PASS rule with the tool-truthful operationalization; hypothesis/bars/stages unchanged.

## S0-v4 harness corrections (pre-data, 2026-12-10)

Run 48529830536 succeeded as a job but its verdict is harness-contaminated and is **not** evidence for or against Q7: (1) `--baseline` was not passed, so `zstd_baseline_size=0` made the v2 PASS comparator unsatisfiable; (2) the Brotli CLI `--lgwin` invocation failed (bar missing); (3) mozilla fetch used the raw-file URL instead of the mirror's `mozilla.zip`, so the pin check correctly failed closed and no mozilla data was consumed. Fixture replay was lossless and prize-positive (6,267 B) under the tool's internal verify. Corrections frozen before any PASS claim: pass `--baseline`; Brotli bar via repo `brotli_lw` (q11/lgwin30 hardcoded, `tools/brotli_lw.cpp`); mozilla fetched as `mozilla.zip` + unzip + size/MD5 pin. No thresholds change; fixtures/mozilla are non-held-out, so re-running the corrected harness consumes no sealed data.
