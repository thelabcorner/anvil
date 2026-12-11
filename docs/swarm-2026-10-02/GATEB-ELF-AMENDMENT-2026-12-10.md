# ELF Family Acquisition + Screen Amendment (2026-12-10)

**Status:** SINGLE ACQUIRE+SCREEN DISPATCH AUTHORIZED. Custody before codec; SCREEN is explicitly not held-out evidence; LOCKED partition gets zero codec runs and zero staging. Frontier tuple unchanged **435/28/5/0**.

## 1. Reconciliation + orphan disposition

Main `ccf79baa…` (PR #103) verified by ls-tree (final exhaustion `8e7d8bd3…`, index `d25a97f1…`); latest run still 48739448777 before this amendment. No orphan artifacts from this workstream (all cycle branches merged PR #27-#103; scratch scripts live outside the repo).

## 2. Family + pin (least-covered type: ELF executables; PE covered, ELF not)

- Source: Alpine Linux official CDN, `alpine-minirootfs-3.20.3-x86_64.tar.gz`, 3,490,290 B, publisher SHA-256 `d4e6fd67dcf75e40c451560ac7265166c2b72a0f38ddc9aae756a7de3d1efa0c` (official `.sha256` sidecar fetched 2026-12-11; HEAD size verified).
- Subjects: tarball entries with ELF magic (`7f 45 4c 46`), hashed for custody. Expected span: busybox applets + musl libc + shell utilities (exact enumeration in custody report at acquisition).

## 3. Predeclared SCREEN/LOCKED partition (committed before any codec run)

Rule (in `tools/gateb_elf_acquire.py`, committed before dispatch): **SCREEN iff sha256(entry_path_utf8)[0] is even, else LOCKED.** Path-derived only — no content-based selection. LOCKED subjects: content-hashed for custody, bytes discarded, never staged, never read by any codec step. SCREEN subjects are staged and screened; they are explicitly **not held-out evidence** and support no promotion/generalization claim. Role firewall: LOCKED = `heldout_candidate_sealed_until_G1_PASS_plus_G2` (this family would additionally require G2 terms amendment naming it before any evaluation); SCREEN = discovery.

## 4. Screen (byte-only, deterministic)

SCREEN files compressed whole-file at matched geometry: ANVIL archival (default auto) and ANVIL fastlz vs Brotli q1, Brotli q11/lgwin30, xz -9e, Zstd -19 (versions recorded; unavailable tools reported honestly). ANVIL roundtrip verified per mode. No timing/RSS claims. Prize bound per file = best reference bytes − min(ANVIL modes). Only a positive prize bound on a named non-C1-C5 cell would justify drafting elements (1)-(4) preregistration in a later cycle; otherwise the screen closes the fresh-corpus-prize hypothesis for this family. Exactly one dispatch of `anvil-gateb-elf-screen.yml` after this amendment merges.
