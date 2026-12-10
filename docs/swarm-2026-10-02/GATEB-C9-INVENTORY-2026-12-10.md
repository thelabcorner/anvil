# Gate B — c9 Byte-Verification Inventory (2026-12-10)

**Status:** INVENTORY ONLY. `graph_verification` for the XRUN fixture remains `attestation_backed`; real-tree c9 containment has **not** been computed in this pass. No promotion, generalization, or novelty claim is made or authorized until Gate B passes (R2 §0/§3.3).

## Frozen tool identity (verified on current main)

- Tool: `prototypes/swarm-2026-10-02/q1a-corpus-lock/space-bunny/q1a_corpus_lock.py`
- SHA-256 `c0c027e15f2a572d2816396129a1d0ed950bdd86dbf84d3c3d1e6310ccb399a4`, git blob `0d2467c719daef37d301fa221fb8b4b3d069934b`, 189,792 B — identical to the Q1a-XRUN anchors (runs 37694740386, 48509226485). The dirty-worktree variant (`14452295…`) is a different, unfinished file and must not be substituted.
- Tool modes: `selftest` (synthetic fixtures only), `audit --lock LOCK.json --tombstone TOMB.json --subject-root DIR --emit-dir DIR` (OPEN roles only, SHA-256-verified through the subject-root broker; no network/codec/archive decompression), `build_real_lock.py --repo DIR --out-dir DIR --git-sha SHA`.

## OPEN bytes actually present in this checkout (tracked dev corpus)

Computed locally 2026-12-10 (SHA-256 over working bytes at `main` lineage):

| File | Bytes | SHA-256 |
|---|---:|---|
| tests/corpus/CHECKSUMS.txt | 3210 | `7081233734dce3b42b7dc83d8b556d8dd61240cf543ac09cd02666ad775b6be2` |
| tests/corpus/README.md | 16048 | `1b930c3716c62ea8a9abeb17f3280be4b4d63c0a94f6750c628359fb92558182` |
| tests/corpus/doc.md | 2724 | `091961daf263e0ad7b0fba178d59dd91499fb4602733f63312a9920f38bab705` |
| tests/corpus/generated.json | 827664 | `c114c83ab50084d1d34a2165a085564f6f2b144fce7a267ab906fd24968a89b3` |
| tests/corpus/generated.jsonl | 2803267 | `0a2d1266494a84f97f108e80973544073c04911ba1e30d6d3d3af25b475a201f` |
| tests/corpus/generated.log | 1924280 | `a404f8adf7c64689720ccb43e6483b3314e1add54c0391b70ef1ded251864abb` |
| tests/corpus/generated.repeat.jsonl | 936000 | `b7c90cde3317087cecd40377d65ab81aca3a7a1167c6362b2998a4aa2b677c3e` |
| tests/corpus/generated.sqlite | 1740800 | `fe2cbad25ed1614093abc9bef15f2e11258069270c73b536063cc11f1677b08a` |
| tests/corpus/random.bin | 262144 | `0c2a8c337ac53f016f1d4cdf84b75ae80400417fb4767149215ac8d8304aeb02` |
| tests/corpus/src.cpp | 32512 | `75751176c83f708c9ede9e719c027196af09bfd30b05f576494705f0a928830e` |
| tests/corpus/synth-arith.bin | 256000 | `af05309f0e1eefb33df71cc444ca56be8d233088378eb4395332f4678d52e16d` |
| tests/corpus/synth-counters.log | 1107326 | `df0a9d9b48dd4935d00888607257916293ba399f0baba5c92839f710d2a151c5` |
| tests/corpus/synth-jitter.bin | 974920 | `baf543eb4b9d7c6fc3745e71c22748f94497ff632fb710fb97a57dcb74239ac5` |
| tests/corpus/synth-ndjson-columnar.ndjson | 995894 | `8ad1e086b93cad2bf920be06f70738f3779b2fe6787c9b3bd196be9ee2b2d417` |
| tests/corpus/synth-timeseries.bin | 280000 | `1b7d618234f13418959a7dce166d65f1d08c7018fd1e335b7360f07869417425` |

Total 12,162,789 B. **Classification:** development/smoke corpus — generated and `synth-*` files are synthetic by construction; `doc.md`/`src.cpp` are tiny in-repo files. None of these is an independent held-out promotion family, and none may be recycled as one.

## What c9 still needs (concrete gaps)

1. The real-tree audit inputs are absent from this checkout: no Q1a `--lock`/`--tombstone` pair and no subject-root containing the 24-object audit graph's OPEN bytes (canonical corpora, containers, PE/executable subjects). Direct containment computation over already-OPEN bytes (R2 §3.3 option 1) therefore cannot start until those bytes are staged under a subject root with their lock hashes.
2. New locked independent structured/numeric/executable held-out families must still be acquired with provenance/license records and role firewall (sealed until test consumption). I19 Phase-0 verified four origin identities on main — data-preparation evidence only, no codec efficacy, and not a substitute for sealed families.
3. The only `*lock*.json` present is `prototypes/i19-origin-lock/source-lock.json` (I19 origin lock, different scheme; not a Q1a lock).

## Next concrete Gate B steps

1. Stage a subject root (outside git) holding the OPEN audit subjects at their lock-pinned hashes; run frozen-tool `audit` byte-only on GitHub Actions (heavy hashing belongs there, not locally) and publish the emitted graph with `graph_verification` upgraded only if every applicable edge is directly computed.
2. Acquire 2–3 genuinely independent real families (different publishers/lineages, license-clean), lock hashes before any codec run, seal roles, and register the firewall in the lock.
3. Until both land: Gate B remains blocked; no promotion/novelty claims.
