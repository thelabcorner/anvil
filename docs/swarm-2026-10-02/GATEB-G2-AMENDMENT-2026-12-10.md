# G2 Amendment — Locked-Family Eligibility for Preregistered Evaluation (2026-12-10)

**Status:** G2 RECORDED. Eligibility for preregistered evaluation only; **no codec evaluation is authorized by this amendment alone** (each candidate still requires its own preregistration through the novelty/Pareto gate). Frontier tuple unchanged **435/28/5/0**.

## 1. Reconciliation + orphan disposition

Main `81429485…` (PR #93). Blobs verified on origin/main: audit workflow `35960564…`, audit results `4ac41c55…`, index `11f2bfe9…`, patched source `8fde00e7…`, frozen source `0d2467c7…` (unchanged). Latest runs: 48739448777 (SS12 audit, job-failure = assert-script bug only), 48738994876 (v2 acquisition PASS) — no other dispatches since. MECHANISM-SCREEN disposition: `docs/swarm-2026-10-02/MECHANISM-SCREEN-2026-12-10.md` (blob `9723048d…`) is already merged on main via PR #73 content and `research/mechanism-screen` is fully contained in origin/main — merged narrowly as docs-only screening with no candidate claim; its H0 floor numbers are labeled floors there, not retained as evidence. No orphan candidate/NO-GO claims remain from that work.

## 2. Prospective scope (unchanged limits)

Gate B PASS (PR #93) is prospective-scope only: original dev-corpus element (a) FAIL unchanged (4 `not_evaluated_no_records` rows + frozen attestation_backed graph, by frozen design); element (e) pin-strength limitation stands for commit-ref data families. No promotion, generalization, or novelty claim follows from Gate B or this amendment (R2 §7 verbatim: "Gate B remains mandatory before any held-out promotion, mechanism-generalization, or novelty claim" — passage removes the block; it does not supply a claim).

## 3. Eligible locked families (exact enumeration)

Eligible **only** as held-out evaluation subjects for a future preregistered candidate that passes the novelty/Pareto gate (element 4 causal ablation incl. same-transform + dual-bar controls on these subjects, paired protocol):

| Family | Archive pin | Subjects | Locked by |
|---|---|---|---|
| E-CMAKE-3.30.5 | 45,417,243 B sha256 `5ab6e1faf20256ee…710004b` (official cmake.org SHA-256.txt) | 5 exes (cmake/cpack/ctest/cmcldeps/cmake-gui) | run 48725600386 (PR #80) |
| E-MINGIT-2.56.1.2 | 52,686,313 B sha256 `e9a9cad9be796c04…f30d28` (GitHub API asset digest) | 92 exes | run 48725600386 (PR #80) |
| S-JSONSUITE | 101,767 B sha256 `a29c272c1e301389…341ca19` (commit-ref @c03f61e2, recorded at acquisition) | 100 json subjects | run 48726265912 (PR #82) |
| S-PLOTLY-NUMERIC | 337,616,873 B sha256 `d0c41a741d48c7b6…663d34f` (commit-ref @0c447c47, recorded at acquisition) | 1,086 csv/tsv subjects | run 48726265912 (PR #82) |

Full subject SHA-256 enumeration: `docs/swarm-2026-10-02/LOCKED-SUBJECT-HASHES.json` (1,283 hashes / 1,273 unique) + per-run reports (exe `b7aa699a…`, data `9d58df9f…`). Independence vs consumed corpora: PASS (PR #84: 0 hash hits, no record containment).

NOT eligible under this amendment: AITDCC I-P (sealed; requires its own future amendment and remains untouched); SS12 pair-set subjects (OPEN audit subjects — discovery role only, never held-out evidence); all consumed/dev corpora (tests/corpus tracked + synth-*, Silesia-12, enwik8, V1/D1-D4-class material).

## 4. Firewall + use conditions

Locked subjects may be byte-read only inside (a) hash-verification/acquisition/audit jobs already consumed, or (b) a future candidate job whose preregistration (merged before dispatch) names the exact subjects, controls, and paired protocol. Any codec evaluation outside such a preregistration is prohibited. Eligibility creates no crossing claim; frontier tuple remains **435/28/5/0** until paired held-out evidence under the normative protocol actually earns a change.
