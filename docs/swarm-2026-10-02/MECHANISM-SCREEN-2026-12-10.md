# Mechanism Screen — No Candidate Passes the Pre-Compute Gates (2026-12-10)

**Status:** SCREENING ADJUDICATION. No candidate is authorized for compute. This screens the remaining mechanism inventory against closed lanes and arithmetic ceilings derived from retained artifacts (zero new codec compute). Frontier tuple unchanged: **435 DOMINATED / 28 DEGENERATE / 5 FRONT-GAP / 0 FRONT-CROSSING**. Sealed I–P untouched.

## 0. Provenance & reconciliation (merged main `125493e1…`)

Blobs recomputed from merged main: exhaustion adjudication `efc511be…`, gap screen `641ddc0d…`, selection adjudication `aac71bea…`, index `c85649fe…` (pre-row). Run list: `anvil-q4b-stage` exactly one run (`48546275377`); PR #71/#72 merges touched docs only — zero dispatches since PR #68. Frozen-sequence dispositions (all with run/hash cites in the index): Gate A PASS · Q2 complete · Q8C complete · Gate B locked+scoped-adjudicated · Q7 stopped · shape stopped · FastLZ stopped · Sparse-fast stopped · Q4b diagnostic complete · postcoder stopped · Q4a closed NEGATIVE · screens R2SEL0/R2SEL1/R2EXH0 recorded. Genuinely pending: Q4a's sibling Q4 diagnostics are closed/consumed above; sealed families await a passing candidate. Swarm track docs (10/11/13/14/15/18) are **not** on merged main; this screen uses only merged-main evidence (handoff §6.1 inventory, ledger, retained run artifacts).

## 1. Gate B residue (precise remaining c9 work)

- **Done (byte-verified):** AITDCC Testing I–P fetched under merged lock, 8/8 SHA-256 pins verified (run `48528150259`, inventory `6c87b9dc…`); containment intersections recomputed empty vs CHECKSUMS-24 SHA-256, Silesia-12 MD5, enwik8 MD5/size, V1 size (adjudication §4). New-tree independence from consumed sets is byte-evidenced at hash level.
- **Remaining (frozen, unevaluated):** original 24-object Q1a graph — 204 conflict edges, 9 unevaluated c9 cases (R2 §3.2) whose subject bytes (11 local-only objects + git-ignored PE build outputs) are absent from the repo and cannot be staged from tracked pins. Substring-level containment inside sealed files was deliberately not computed (firewall: inventory/hash only). This residue is frozen `attestation_backed`/`CORPUS_BLOCKED` per PR #44; it does not block the scoped family adjudication and no promotion claim rests on it. No further c9 compute is authorized or possible from tracked inputs.

## 2. Mechanism screen (ceiling arithmetic from retained artifacts)

| Idea (source) | Closed-lane collision | Arithmetic ceiling from retained evidence | Verdict |
|---|---|---|---|
| Dual-timescale cross-block dictionary (ledger early list; track 15) | Occupied practice (preset dictionaries, Brotli/zstd dicts); not in handoff §6.1 as surviving mechanism | Prize bounded by Q2 gate-ON geometry effect: 64MiB vs 256KiB = +0.159% aggregate (12,063 B / 7,590,183 B, stratum A) — cross-block persistence prize is of block-locality-loss order, far below FastLZ's 3.7–9.2% bytes gap to q1 | NO-GO: ceiling ≪ required prize; work prize unmeasured and encode class unchanged |
| Numeric compiler lane (track 13) | Occupied (Gorilla/Chimp/ALP/FastLanes FOR/delta families) | H0 floors on consumed dev synthetics: synth-timeseries 221,465 B / 280,000 (6.328 b/B), synth-arith 201,941 / 256,000 — no retained Brotli-q1 comparator on these files, so even the entropy bound cannot be shown to beat q1; work prize unmeasured | NO-GO: no credible measured prize; sealed M-file contents may not be opened to prospect |
| Executable compiler / BCJ-class (track 14) | Closed territory (H2/TCOPY/PNRA-as-constituted, BCJ/Courgette occupied) | Q4b/postcoder caps already bound archival decode; ELF-lane historical gains were stale cross-host (handoff §6.3) | NO-GO (closed lane) |
| Span IR / orbit programs / correction topology (tracks 11/10/18) | Closed names (FLI, topology mode 13 NOT ADOPTED, SRR probe failed Exp T) | No retained artifact shows a complete-vector prize for any variant; topology modal accuracy measured 17–23% vs required >50% | NO-GO (closed lanes) |
| Fast-tier variants (lazy/shape-lite/sparse-lite) | Closed lanes (shape/FastLZ/Sparse-fast) | Encode geo 17.8–214× vs q1 measured on three implementations; no variant credibly ≤2.0× | NO-GO (work-axis gate) |

## 3. Verdict

**No un-dispositioned mechanism survives the screen.** Every candidate either collides with a closed lane, is occupied prior art with no new decoder semantics, or fails the arithmetic ceiling from retained evidence. This is the single final exhaustion record requested in place of further serial NO-GO docs: the frozen sequence is fully adjudicated, Gate B families remain locked and sealed, and reopening requires the §3 conditions of `EXHAUSTION-ADJUDICATION-2026-12-10.md` (measured ≤2.0× geo work prize + bytes < q1 on a non-sealed scout, or a new-semantics separator passing lineage) under a fresh preregistration. No compute is authorized by this document.
