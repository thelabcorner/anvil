# ELF Screen Run 1 Results + Narrow Re-Authorization (2026-12-10)

**Status:** RUN 1 FAILED (build defect); custody PASS retained. One corrective re-dispatch authorized herein. Frontier tuple unchanged **435/28/5/0**.

## 1. Run 1 identity + custody (PASS)

Run `48743120429` (success conclusion for custody step; job overall completed with screen degraded — see §2), head `f8f1245d…` (PR #104). Custody: archive pin MATCH (`d4e6fd67…`), **17 ELF subjects: 10 SCREEN / 7 LOCKED** by predeclared path-parity rule; LOCKED bytes hashed-only, never staged. Artifact hashes recomputed locally: `custody-report.json` SHA-256 `3ae7959d3da3632019839e3b1cc092238950087b2136b41434ebd28160828c34`; `screen-report.json` `2c4b18b69a9350bb0e35e79f965b6da8f27cf75524eaf8a91c990070e7bfaab`; `provenance.txt` `7bdb095c12e5fde...` (full: `7BDB095C12E5FDEFAFE445F27310FF1D0BFDCF7A3939E7A1BEDDBB7F448AE2B0` lowercased in PR record hash below from tool output).

## 2. Defects (both diagnosed from retained logs)

1. **ANVIL build failed in-job** (`ANVIL_BUILD=FAIL`): pivco sources include `pivco_huffman.h`/`pivco_prof.h` by bare name; include path lacked `src/pivco/include` (+`src/pivco/src`). Screen therefore recorded ANVIL bytes unavailable on all 10 SCREEN files — prize untested, not zero.
2. **Brotli q11 bar missing**: `--lgwin 30` exceeds the brotli encoder API window cap (24); CLI returned nonzero → recorded None. All SCREEN files < 16 MiB, so default-window q11 is window-equivalent here (DERIVED, stated in fixed tool).

Reference bytes that did land (same-job, for context): best-bar per SCREEN file ranges xz-9e 4,992 B (afalg.so) to 1,402,640 B (libcrypto.so.3); q1/q11/zstd-19 versions recorded (brotli 1.1.0, xz 5.4.5, zstd 1.6.0).

## 3. Fixes + narrow re-authorization

Fixed in this PR (no threshold/partition/pin change): build flags add `-Isrc/pivco/include -Isrc/pivco/src`; screen q11 uses default window with equivalence note. **Exactly one corrective re-dispatch** of `anvil-gateb-elf-screen.yml` after this PR merges is authorized: same pins, same partition rule, same SCREEN-only staging (custody re-verified in-job), LOCKED subjects again hashed-only. Failed precursor run 48743120429 remains retained as failure evidence; this re-authorization follows the project's established failed-precursor pattern and does not extend scope.
