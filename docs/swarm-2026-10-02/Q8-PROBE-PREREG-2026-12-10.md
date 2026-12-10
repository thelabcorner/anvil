# Q8 — Declared-Total Work-Amplification Probe (E19-1/E19-2) — Preregistration

**Status:** PREREGISTERED, NOT RUN. **Date:** 2026-12-10.
**Authority:** `FROZEN-CLOSEOUT-MATRIX-R2.md` §6/§8 (Q8 `READY AFTER XRUN`, synthetic/byte-only security infrastructure); design source `19-format-security-fledge.md` §9 (E19-1/E19-2), thresholds frozen there before any run.
**Prerequisite:** Gate A PASS — Q1a-XRUN runs 37694740386 and 48509226485 (manifest `feaa7848…`, summary `112add22…`). Failed run 37694602749 remains classified failed in `RESEARCH-EVIDENCE-INDEX-2026-10-07.md` (R2A/R2A2 rows).

## Hypothesis

The decoder's file-level declared-output feasibility rule permits declared output/work vastly disproportionate to input bytes: `total <= (input_bytes/7 + 2) * max_block`, with rev-1 `max_block = 64 MiB`. At current `main` (`src/anvil.cpp` blob `08ce25f2dc8591c19dccdc35b40deb560a972ce2`, rule at approx. line 5072) a 64 KiB input admits a declared scale near 585 GiB with no caller-supplied output/work ceiling. This is a resource-policy weakness to be *measured*, not assumed safe or exploitable.

## Experiment (single manual GitHub Actions job, ubuntu-24.04)

- **E19-1 declared-total slack probe (byte-only + counters, no timing comparison):** deterministically generate hand-built rev-1 probe files with declared `total` at the format-legal ceiling and payloads that decode cheaply, at input sizes 64 KiB, 1 MiB, 8 MiB. Decode each under a 2 GiB address-space rlimit and 60 s wall clock. Record per file: input bytes, declared total, bytes produced before abort, peak RSS, wall time, exit class (`clean-reject` / `oom` / `timeout`).
- **E19-2 zigzag canonicality/UB probe (same job):** run the 8-case `zz_probe` under `-fsanitize=undefined,address -O2`; Z3/Z4 must be UBSan-clean and reject; Z2 must not alias Z1.
- **Execution rules:** `workflow_dispatch` only; `permissions: contents: read`; commit-pinned actions; finite timeout; artifacts uploaded under `if: always()`; full provenance (source SHA/blobs, runner, toolchain) in `manifest.json`. Re-pin `src/anvil.cpp` blob at dispatch time and record it; any identity drift stops the run (no anchor loosening).
- **Claim ceiling:** security infrastructure only. Q8 mints no frontier, novelty, promotion, or codec-efficacy claim and needs no c9/Gate B evidence (synthetic files).

## Frozen thresholds (registered before the run; not movable)

| # | Threshold |
|---|---|
| K1 | Any file with `in.size() <= 64 KiB` produces >= 1 GiB output before abort ⇒ slack CONFIRMED ⇒ a caller ceiling (at minimum a `--max-output-bytes`-style flag) is justified |
| K2 | Peak RSS under the 2 GiB rlimit exceeds 2 GiB or OOM-killed ⇒ memory exposure confirmed independently of `total` ⇒ escalate |
| K3 | The 8 MiB file does not clear 8 GiB declared output ⇒ the amplification projection is wrong ⇒ retract it and downgrade to HOLD/KILL |
| K4 | Probe inconclusive (runner too small to observe) ⇒ `BLOCKED_INFRA`, never "safe"; rerun at larger runner or smaller declared total |
| P1 | Only K1+K2 together earn a ceiling-mechanism pilot; K1 alone ⇒ plain caller-ceiling flag |

## Stop rules

Stop and report `INVALID_INFRA`/`BLOCKED_INFRA` (never a pass) if: source/producer blobs drift from the published pins; the probe files fail format-legality checks independent of the ceiling rule; rlimit/timeout instrumentation is unavailable; or artifacts cannot be uploaded retrievably.

## Gate B note

Q8 is intentionally independent of Gate B: synthetic hand-built files only, no corpus bytes, no held-out material, no promotion vocabulary in artifacts.
