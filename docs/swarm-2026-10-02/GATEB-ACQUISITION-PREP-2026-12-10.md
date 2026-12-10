# Gate B — Subject Staging & Held-Out Acquisition Prep (2026-12-10)

**Status:** PREP ONLY. No families acquired, no c9 computation run, no promotion claim. `graph_verification` remains `attestation_backed` until byte-computed containment exists. Companion: `GATEB-C9-INVENTORY-2026-12-10.md`.

## Frozen tool (verified on main)

`prototypes/swarm-2026-10-02/q1a-corpus-lock/space-bunny/q1a_corpus_lock.py` — SHA-256 `c0c027e1…`, blob `0d2467c7…` (identical to Q1a-XRUN anchors, runs 37694740386/48509226485). Modes: `selftest`, `audit --lock --tombstone --subject-root --emit-dir` (OPEN roles only via broker, SHA-verified, no network/codec/decompression), `build_real_lock.py --repo --out-dir --git-sha`.

## Staging plan (next execution steps, in order)

1. **Subject root (outside git, on runner workspace):** stage the 24-object Q1a audit graph's OPEN subjects at their lock-pinned SHA-256 (canonical corpora fetch via `tools/gha_fetch_corpus.py` pinning, PE/container subjects from pinned releases). Sealed-role bytes never enter the subject root.
2. **Lock/tombstone reconstruction:** derive `--lock`/`--tombstone` from the Q1A adjudication docs on main (`Q1A-C9-ADJUDICATION.md`, `Q1A-CORPUS-ADMISSIBILITY-*`) via `build_real_lock.py` at an exact `--git-sha`; record lock SHA-256 in the workflow manifest before any audit bytes are consumed.
3. **Byte-computed c9 (GitHub Actions, manual, contents:read):** run frozen-tool `audit` over the staged subject root; publish emitted graph + `graph_verification` upgrade only if every applicable cross-container edge is directly computed over OPEN bytes. Attested edges with `verified=false` stay inadmissible.
4. **Held-out family acquisition (separate, sealed):** acquire 2–3 independent real families — structured (real JSONL/logs from a public dataset with license), numeric (real time-series CSV/parquet-free raw), executable (PE/ELF from pinned public releases) — hash-locked *before* any codec run, recorded in `source-lock`-style manifests with publisher/release/license/role (`sealed_test`), firewall: no peeking, no tuning against test role, consumed-once semantics. Consumed V1, synthetic/smoke dev corpora, and self-generated corpora are permanently inadmissible as held-out.
5. **Gate B pass criterion:** (a) byte-verified c9 containment over staged OPEN bytes **and** (b) ≥1 locked independent family per claimed lane with sealed manifest — both machine-readable and recomputable by a third party. Until then: Gate-A-only work (Q2/Q8-class diagnostics) may proceed; no promotion/generalization/novelty claims and no complete-vector candidate dispatch.

## Immediate unblockers owned by operator

- Approve staging storage location/host for subject-root bytes (runner-workspace ephemeral vs retained cache) — affects reproducibility retention, not verdict logic.
- Confirm first acquisition targets/licenses for the three lanes (prevents acquiring a family whose license forbids redistribution-as-fixture).
