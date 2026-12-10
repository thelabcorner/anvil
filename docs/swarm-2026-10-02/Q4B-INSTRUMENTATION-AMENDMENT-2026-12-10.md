# Q4b Instrumentation Amendment — Counter Boundaries Frozen (2026-12-10)

**Status:** IMPLEMENTATION AMENDMENT, frozen before Q4b compute. Amends `Q4B-STAGE-PREREG-2026-12-10.md` only by freezing instrumentation points, driver, and workflow. No production wire/default changes; sealed I–P untouched.

## 1. Provenance close

Merged main verified `564465d47679c07c68bff38403e1f9d970224efc` (PR #64) or descendant at dispatch; preregistration blob `2cee2864…`, index blob `9d428fad…` (pre-row) recomputed from merged main. Run-list check: no `q4b` workflow exists on main and no Q4b dispatch has occurred (workflow added only by this amendment).

## 2. Counter boundaries (frozen, in `bwt_backend_decode`, src blob recorded at dispatch)

Under compile-time `ANVIL_STAGE_PROFILE` (CMake option, default OFF; production binary unchanged when off):

- **index:** function entry → end of header/aux-index parse (before postcoder dispatch).
- **post:** postcoder chain (static-MTF / arith / raw-stream / QLFC decode producing the BWT string).
- **lf:** inverse-BWT call window (`libsais_unbwt` / `libsais_unbwt_aux` incl. work-array allocation).
- **total:** whole `bwt_backend_decode` wall (denominator). Residual (total − index − post − lf) reported, includes input-release and misc.
- Emission: one `STAGE_PROFILE` stderr line per `decompress()` call with accumulated ns + call count. Counters are process-global accumulators (single-threaded decode path in this diagnostic).

## 3. Frozen execution

- **One dispatch** of `.github/workflows/anvil-q4b-stage.yml` (manual-only, `contents: read`, SHA-pinned actions `11d5960a…`/`ea165f8d…`, timeout 240 min, upload `if: always()`), on merged main containing this amendment; run head SHA recorded and must equal dispatch SHA.
- **Build:** instrumented `anvil` only (`-DANVIL_STAGE_PROFILE=ON`, clang-18), libsais vendored in-tree at `v2.10.4` commit `ce90878d784b5ff7d019300535675e4a2e22aae0` (UPSTREAM.md). Provenance: commit/src/driver/binary SHA-256, runner fingerprint, toolchain versions.
- **Corpora (consumed only):** Silesia `dickens`, `webster` fetched from pinned mirror (`{name}.zip`), size+MD5 verified fail-closed against `tools/bench_ratio.py` manifest; plus `generated.sqlite` not used (decision files are the two Silesia files per preregistration). Encoding for the diagnostic: `anvil c --parse=ratio --ratio-backend=bwt --bwt-aux=on` (I10 aux configuration under decision).
- **Reps:** 1 warmup + ≥7 decode reps/file, `taskset -c 0`, per-rep roundtrip SHA verified outside timing; per-rep stage shares = stage_ns/total_ns; per-file median shares + robust CV on total_ns. Raw reps retained in `q4b-results.json`.
- **Decision rule (verbatim from preregistration):** a stage ≥50% median share on **both** Silesia files selects that follow-on lane (index / post / lf); diffuse (no stage ≥50%) ⇒ archival-decode NO-GO; shares within 10 points or CV >15% or any roundtrip failure ⇒ `BLOCKED_INFRA`/inconclusive stop. No other outcome authorizes follow-on design.

## 4. Claim ceiling

Diagnostic only: Q4b can select or stop follow-on *design* work; it cannot produce a candidate PASS, frontier, or promotion claim. Any follow-on requires its own preregistration through the novelty/Pareto gate (with same-transform and external dual bars where applicable) before candidate compute.
