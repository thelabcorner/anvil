# Fast-Tier S1 Amendment — Declared Config, Cell, Epsilons & Paired Protocol (2026-12-10)

**Status:** DESIGN FREEZE. No timing dispatch is authorized by merging this document alone beyond the single frozen paired run it specifies; that dispatch happens only after this amendment merges. Amends `FASTTIER-PREREG-2026-12-10.md` (oracle gate passed, run `48535665564`).

## 1. Declared single production configuration

**Candidate = ANVIL `--parse=shape` exactly (single fixed mode, CLI defaults otherwise), binary pinned by SHA-256 at dispatch.**

Rationale (from oracle run `48535665564`, complete bytes on dev structured files): shape alone beats Brotli q1 bytes on all 4 files (jsonl 195,919 < 263,586; json 92,300 < 134,833; log 129,739 < 189,610; sqlite 358,011 < 398,026) and beats q4 bytes on jsonl/json. The oracle's post-hoc best-of-modes (`auto` router) is **not** declared: auto's encode-time cost (multi-parser trials per block) was unmeasured by the byte-only oracle, and its byte advantage over shape is small (3–10%). `auto` may be declared only by a future amendment with encode-cost accounting. Selection cost for shape = 0 (fixed mode; all framing/mode bytes already inside complete output bytes).

## 2. Target cell & classification rule (frozen)

Vector per file: `(complete_bytes, T_encode, T_decode, RSS_encode_peak, RSS_decode_peak)`; decoder binary size reported descriptively, non-classifying in S1 (no comparable decoder-only builds exist yet — recorded footprint only).

Front (in-job, identical source bytes/geometry declared per arm): Brotli q1, Brotli q4 (paired timing arms); Brotli q6, Brotli q11/lgwin30 (`brotli_lw`), zstd-19, xz −9e (byte context arms). Geometry: ANVIL rev-1 blocks (CLI default block size recorded at dispatch) vs Brotli default window (lgwin 22 unless `brotli_lw` arm) — declared, not assumed equal; Q2 measured gate-ON geometry effect ≈ +0.159% aggregate.

**Epsilons (frozen before any timing data):**
- Bytes: exact. No-worse = ≤; better = <.
- Encode/decode time: practical epsilon **2%**. No-worse iff paired bootstrap 95% CI upper bound of time ratio (candidate/reference) ≤ 1.02; better iff CI upper bound < 0.98.
- Peak RSS: no-worse iff CI upper ≤ 1.05; better iff CI upper < 0.95.

**PASS (dev stage, per file):** candidate is non-dominated vs **both** paired arms (q1 and q4) on all classifying axes under the epsilons above, strictly better (beyond epsilon) on ≥1 axis against the front, and not FRONT-GAP/DEGENERATE under the frozen I9 definitions (PART XIV PR-2/PR-3: DEGENERATE = own ratio ≥0.95 non-dominated rows excluded; FRONT-GAP = non-dominated but bracketed inside a reference gap rectangle on the relevant plane). PASS on ≥1 structured dev file authorizes only a *held-out design amendment* (sealed I–P evaluation preregistration), never a frontier claim by itself.

**NO-GO:** any classifying axis worse beyond epsilon vs either paired arm on all files, A/A null failure, CV/ambient block on all files, or roundtrip/fuzz failure ⇒ fast-tier candidate stops; record and return to selection. No post-hoc epsilon or arm changes.

Same-transform controls: candidate applies no reversible pre-transform, so whole-task dual bars above are the applicable controls; if a future transform is added, transform→Brotli q11/lgwin30 and transform→xz −9e bars become mandatory.

## 3. Frozen paired protocol (the one authorized timing dispatch, after merge)

Manual-only `workflow_dispatch`, `permissions: contents: read`, SHA-pinned actions, finite timeout, always-upload. Full fingerprint in provenance (commit SHA, runner image/`uname`/`lscpu`/CPU flags, clang/cmake/python versions, Brotli/xz/zstd versions, anvil + brotli_lw binary SHA-256, exact argv). Correctness gate first: Release build, roundtrip per arm/file, bounded fuzz (50 cases), malformed-input spot checks. Timing: 3 symmetric warmups/arm/file, ≥7 interleaved paired reps (seeded order, seed `20261210`) in the same job/VM per comparator (candidate-vs-q1 and candidate-vs-q4 as separate paired blocks), `taskset -c 0`, one thread, raw per-rep wall times + `/usr/bin/time -v` peak RSS retained, output SHA verified outside timing intervals. A/A null block first (candidate vs itself): CI must span 1.0 else `INVALID`. Ambient/CV gate: any arm robust CV >15% ⇒ that file `BLOCKED_AMBIENT` (neutral, rerun later; not a pass). Statistics: median/MAD, paired log-ratios, seeded bootstrap 95% CI (10,000 resamples) on geometric-mean ratio. No outlier deletion. Corpora: the 4 structured dev files only — sealed I–P untouched.

## 4. What PASS/NO-GO would and would not establish

PASS = dev-corpus paired timing evidence that the declared config is non-dominated vs q1/q4 on ≥1 file under frozen epsilons. It does **not** establish held-out replication, FRONT-CROSSING (requires independent held-out complete-vector replication + gap-rectangle escape vs the dense front incl. q6/q11/zstd/xz), or any promotion claim. NO-GO = fast-tier lane stops; no sealed-data spend.
