# Gate B Adjudication — AITDCC Testing Tranche (2026-12-10)

**Status:** ADJUDICATED. **Verdict: Gate B PASSED-FOR-NEW-FAMILIES for the locked AITDCC Testing tranche I–P only.** The original Q1a 24-object graph remains frozen `attestation_backed` / `CORPUS_BLOCKED` and is never promotion evidence. `promotion_authoritative=true` is scoped strictly to the locked I–P families under the firewall below; all other corpora remain non-authoritative. Frontier tuple unchanged: **435 DOMINATED / 28 DEGENERATE / 5 FRONT-GAP / 0 FRONT-CROSSING**.

## 1. Provenance close

Main at adjudication: `7e9b417d71e69cb7c8757c973d4bddca6a1f8d2c` (PR #43 merge). Blobs recomputed: acquisition lock `6d995b46…`, `tools/gateb_inventory.py` `b29004fd…`, acquire workflow `ea812339…`, evidence index `06bf6960…` (pre-adjudication). Verification run `48528150259` artifact `16398446920`; inventory.json SHA-256 `6c87b9dc94936baf505e7a5ea023ec4c3a6d270f809e595970790f2b9684d2c1` recomputed locally from downloaded artifacts. Failed precursor `48527738070` (argparse) remains failed; fixed by PR #42.

## 2. Bounded attempt to stage the original Q1a subjects (checked, absent)

Checked on current main (2026-12-10): tracked-file search for lock/tombstone/subject artifacts finds only `GATEB-ACQUISITION-LOCK.json` and `prototypes/i19-origin-lock/source-lock.json` (different scheme) — no Q1a `--lock`/`--tombstone` pair and no subject-root manifest exists in the repo. R2 §3.2 records the 24-object inventory as 13 present at pinned `b8eae11`, 11 absent/local-only, 204 conflict edges, 9 unevaluated c9 cases, verdict `INVALID_INFRA` (intentionally dirty operator tree), `attestation_backed`, promotion-authoritative independence **false**. The fetchable-by-pin subsets (Silesia 12-file MD5 manifest and enwik8 MD5/size in `tools/bench_ratio.py` / `tools/gha_fetch_corpus.py`) are *consumed* corpora — staging them would prove fetchability, not independence. PE/build-output subjects are git-ignored build artifacts, absent by design.

**Frozen verdict for the original graph:** `attestation_backed` / `CORPUS_BLOCKED`, permanently inadmissible offspring of the dirty-tree era. It will not be retried indefinitely; it is superseded for Gate B family purposes by the rule in §3. This is a freeze, not a silent pass: no claim anywhere may cite the original graph as promotion evidence.

## 3. Supersession rule (preregistered here, before any codec use of the new families)

For Gate B *family* purposes going forward, independence evidence is the byte-verified locked tree (§4–§5) because: (a) lock merged before contents use (PR #41, `b8da3244…`); (b) fetch+hash verification run after lock merge (run `48528150259`, `PINS_VERIFIED` 8/8); (c) hash-intersection vs every consumed set computed empty (§4); (d) sealed_test firewall (§5). The original graph is thereby neither needed nor usable for these families' promotion. Any future candidate evaluation on I–P must cite this adjudication and its scoped verdict.

## 4. Containment computation (new tree vs consumed sets, recomputed 2026-12-10)

Method: SHA-256/MD5/size set intersection of locked I–P inventory (run `48528150259`) against consumed sets parsed from the checkout. Strata:

| Consumed set | Set size | Intersection with I–P | Result |
|---|---:|---|---|
| `tests/corpus/CHECKSUMS.txt` SHA-256 (incl. all dev/generated/synth files) | 24 | ∅ (0/8) | empty |
| Silesia canonical MD5s (`tools/bench_ratio.py` SILESIA manifest) | 12 | ∅ (0/8) | empty |
| enwik8 (MD5 `a1fa5ffd…`, 100,000,000 B) | 1 | ∅; no size match | empty |
| Consumed V1 (DrugQA raw size 15,374,047 B) | 1 size | no size match (max locked 4,194,304 B) | empty |

Overlap excluded files: none. This is direct hash computation over already-open pinned bytes (inventory manifest + repo manifests), satisfying R2 §3.3 option-1 style evidence *for the new tree's independence from consumed sets*. It does not retroactively byte-verify the original 24-object graph (§2).

## 5. Per-file family classification (AITDCC paper Table 1 semantics, arXiv:2606.17712v1 §2.1)

| File | Bytes | SHA-256 (prefix) | Family stratum (paper Table 1) | Role |
|---|---:|---|---|---|
| I | 3,295,751 | `ce0c9f78…` | structured (human protein sequences) | sealed_test |
| J | 3,000,000 | `7472a60e…` | structured/source (zlib source-code-derived) | sealed_test |
| K | 3,000,000 | `80732276…` | text (English Wikipedia, distinct from C) | sealed_test |
| L | 3,000,000 | `954ede81…` | control (pseudo-random, different seed) | sealed_test |
| M | 3,145,728 | `f0b8d9f3…` | numeric (CERN ATLAS floating-point) | sealed_test |
| N | 4,194,304 | `d787c7ca…` | binary/image (raw astronomical) | sealed_test |
| O | 2,607,090 | `8a0ae94e…` | binary/image (raw astronomical) | sealed_test |
| P | 2,910,138 | `da2ca4c7…` | executable/package binary (deb package data) | sealed_test |

Coverage: structured ✓ (I, J), numeric ✓ (M), executable/package ✓ (P; note: deb package stratum — pure native-executable lane, if later required, uses locked fallback Training H zstd binary via the lock's substitution rule), text ✓ (K), image/binary ✓ (N, O), incompressible control ✓ (L). No supplementary tranche is required for coverage.

**Licence:** AITDCC dataset page reuse terms (benchmarking/research permitted with mandatory AITDCC attribution + paper citation; underlying third-party terms continue) — recorded per-file in the lock; any report using I–P must carry that attribution/citation and per-file provenance as provided by AITDCC.

**Firewall:** contents accessed so far only by the post-lock inventory workflow (fetch+hash+magic). No codec byte/timing evaluation, no tuning, no development use. Future use only via separately preregistered dispatches naming this adjudication; `promotion_authoritative=true` applies only within that scope.

## 6. Verdict

- **Gate B: PASSED-FOR-NEW-FAMILIES** (locked AITDCC Testing I–P), `promotion_authoritative=true` scoped as above.
- **Original Q1a graph: frozen `attestation_backed`/`CORPUS_BLOCKED`** (§2) — inadmissible, never promotion evidence.
- Frontier tuple unchanged (**435/28/5/0**); no crossing, timing, or candidate claim follows from Q2/Q8/Gate-B-verification evidence.
