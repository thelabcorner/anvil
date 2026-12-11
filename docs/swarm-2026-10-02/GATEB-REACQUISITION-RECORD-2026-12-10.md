# Gate B Per-Subject Re-Acquisition Attempt Record (2026-12-10)

**Status:** ATTEMPT RECORD. No sealed I–P access (byte-access counters zero for I–P); no codec evaluation; no promotion claim. Frontier tuple unchanged: **435 DOMINATED / 28 DEGENERATE / 5 FRONT-GAP / 0 FRONT-CROSSING**.

## 0. Provenance

Merged main `6feb0ea5…` (PR #73) verified descendant at attempt time; blobs recomputed: exhaustion `efc511be…`, gap screen `641ddc0d…`, lock `6d995b46…`. Local tracked-input verification only (bounded hashing of ≤12 MB tracked corpus + deterministic regeneration into temp); heavyweight public-corpus staging remains GitHub-Actions-only and is itemized, not executed locally.

## 1. Per-subject attempt (24 CHECKSUMS-manifest subjects)

| Subject | Attempt | Result |
|---|---|---|
| doc.md, generated.json, generated.jsonl, generated.log, generated.repeat.jsonl, generated.sqlite, random.bin, src.cpp | tracked in checkout; SHA-256 recomputed vs CHECKSUMS | **MATCH (8)** |
| synth-arith.bin, synth-counters.log, synth-jitter.bin, synth-ndjson-columnar.ndjson, synth-timeseries.bin | tracked; SHA-256 recomputed vs CHECKSUMS | **MATCH (5)** |
| synth-columnar-align.bin, synth-drift-stride.bin, synth-telemetry-f64.bin | absent from checkout; regenerated via `tests/make_synth_corpus.py` (seeded, deterministic) into temp | **MATCH (3)** — regeneration byte-exact vs CHECKSUMS |
| anvil.exe, anvil_bench.exe | Windows build outputs; no canonical public byte source; CHECKSUMS drift note itself records old-hash bench bytes unrecoverable | **NOT-RETRIEVABLE-VERIFIED (2)** |
| pe-git.exe, pe-ninja.exe, pe-notepad.exe, pe-python.exe, pe-where.exe, pe-winver.exe | Windows system binaries; no pinned byte-exact public source tracked in repo (versions/builds unpinned) | **NOT-RETRIEVABLE-VERIFIED (6)** — hash-pin fetch would require version-pinned public builds not in evidence |

Byte-verified subjects: **16/24**. Remaining 8 are precisely itemized above with source evidence (not a blanket "absent from repo"). Fetchable-pinned canonical corpora outside this manifest (Silesia-12 + enwik8, MD5/size pins in `tools/bench_ratio.py`, mirror in `tools/gha_fetch_corpus.py`) were **not** staged locally (heavy staging is GitHub-Actions-only by protocol); staging them still cannot complete the Q1a broker audit because `build_real_lock.py` and lock/tombstone JSON are absent from merged main — that absence, with the 8 subjects above, is the exact remaining c9 residue. Original graph therefore remains correctly frozen `attestation_backed` (9 unevaluated cases), while new-tree containment stands byte-computed (PR #44).

## 2. Numeric-lane exact comparators (non-sealed synth files; python proxies labelled)

File identity reconciled first: synth-timeseries/synth-arith/synth-jitter SHAs match CHECKSUMS (above). Brotli via py-brotli 1.1.0 (lgwin30 accepted; reproduces ledger CLI number exactly), xz via python lzma FORMAT_XZ preset-9-extreme ± delta filter (proxy of CLI `xz -9e [--delta=dist=N]`, ±8 B class differences vs CLI retained numbers).

| File (bytes) | H0 floor | Brotli q1 raw | Brotli q11 raw | Brotli q11+delta | xz-9e raw | xz-9e+delta |
|---|---:|---:|---:|---:|---:|---:|
| synth-timeseries (280,000) | 221,465 | 162,015 | 134,718 | **80,650** (= ledger CLI) | 117,448 | 89,556 (CLI 89,564) |
| synth-arith (256,000) | 201,941 | 201,308 | 87,013 | 28,337 | 79,372 | **27,184** |
| synth-jitter (974,920) | 729,123 | 97,324 | 62,717 | 106,942 (delta hurts) | 54,308 | 101,064 (hurts) |

Delta distances: timeseries 14 (ledger period), arith 16 (record size, generator), jitter 64 (skeleton size, assumption recorded). **Verdict: numeric lane NO-GO.** Delta coding is occupied mechanism (xz `--delta` is itself the dual bar; Gorilla/ALP/FastLanes lineage) — novelty gate fails regardless of byte prize; evidence is synthetic-only (generator-structured AP files, consumed dev corpus), and no encode/decode work prize vs q1 is shown. Bytes < q1 on synthetic AP files via an occupied transform does not reopen the lane.

## 3. Residue & next authorized step

Gate B locked families (AITDCC I–P) remain sealed awaiting a passing candidate; original-graph residue is itemized in §1 (8 subjects + missing lock tooling). No further Gate B compute is authorized until a candidate passes the frozen novelty/work gates — at which point staging fetchable-pinned corpora on GitHub Actions (ephemeral subject root, MD5 fail-closed) is the first step, with lock construction from tracked pins as its own amendment.
