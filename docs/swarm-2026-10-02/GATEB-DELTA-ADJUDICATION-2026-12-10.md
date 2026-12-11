# Delta Adjudication — Post-PR103 Empirical Rows + Reopening Decision (2026-12-10)

**Status:** DELTA ADJUDICATION RECORDED. Zero dispatches this cycle; frontier tuple unchanged **435/28/5/0**; no candidate preregistered; all LOCKED partitions untouched.

## 1. Reconciliation

Main `89bc4576…` (PR #109). Blobs verified on origin/main: numeric results `36caa2e8…`, ELF screen results `bf7c2384…`, index `a77f0386…`, tools `8b762151…`/`c1128c08…`/`a1560281…`/`47c0804f…`, final exhaustion `8e7d8bd3…`. Latest runs: 48750583361 (numeric screen, success), 48747417164 (ELF screen run 3, success); zero dispatches since.

## 2. Gate B coverage by named type (custody records on main)

| Named type | Family | Custody / pin | Partition + firewall | Codec-screen status |
|---|---|---|---|---|
| Structured | SS12 OPEN pair-set (countries x2, chinook sqlite x2) | commit-ref pins, SS12-LOCK `c2dd69ee…` | OPEN audit subjects (byte-audited, PR #93); never held-out | c9 decided (1 containment); codec prize screened only via dev analogues (negative, PR #96-102) |
| Structured | S-JSONSUITE (100 json) | commit-ref @c03f61e2, archive `a29c272c…` | LOCKED (hash-locked pre-codec, PR #82) | never codec-screened; untouched |
| Numeric (CSV text) | S-PLOTLY-NUMERIC (1,086 csv/tsv) | commit-ref @0c447c47, archive `d0c41a74…` | LOCKED (PR #82) | never codec-screened; untouched |
| Numeric (binary int16) | N-MITBIH (6 records) | publisher SHA256SUMS pins, sums-file `b61158a9…` | 3 SCREEN screened / 3 LOCKED hashed-only (PR #109) | **SCREENED: 0/3 wins** (below) |
| Executable (PE) | E-CMAKE + E-MINGIT (97) | publisher/API pins (PR #80) | LOCKED | never codec-screened; untouched |
| Executable (ELF) | E-ALPINE-MINIROOTFS (17) | publisher pin `d4e6fd67…` | 10 SCREEN screened / 7 LOCKED hashed-only (PR #107) | **SCREENED: 0/10 wins** (below) |

## 3. Empirical rows added to PR #103 logic

- **ELF (PR #107, run 48747417164):** ANVIL archival+fastlz lose to best reference (xz -9e every file) on 10/10 SCREEN files; deficits −180…−366,025 B = **+15.8%…+26.1% over best reference** (exact-eps: fail by 2-3 orders beyond epsilon; no timing rescue exists on the byte axis). Fresh-corpus prize closed for executable type.
- **MIT-BIH numeric-binary (PR #109, run 48750583361):** 0/3 wins under predeclared dual-bar rule; deficits vs best raw **+33.2%…+45.8%** (273,835/823,580; 468,478/1,023,392; 276,238/835,552) and vs best same-transform control **+19.7%…+32.4%**. Transform controls themselves lose to raw refs. Fresh-corpus prize closed for numeric-binary type.
- Combined with PR #103 (mapped-space exhaustion on retained evidence), every Gate B named type now has either a negative empirical screen (executable-ELF, numeric-binary) or custody-only locked status with no surviving semantics to evaluate (structured, numeric-CSV, executable-PE). Margins are 15-46% on the byte axis alone — orders beyond frozen epsilons (bytes exact, time 2%, RSS 5%) and beyond any timing/RSS rescue, since byte defeat is prerequisite-fatal under the complete vector.

## 4. Reopening decision (explicit, per instruction step 2)

**No separator survives elements (1)-(4) without recycling a closed lane or tweak; none is preregistered.** Specifically: (1) lineage — every semantics attempted A-H+snapshot and the PR #103 sweep decomposes into Brotli context maps, BCJ/Courgette, VCDIFF/bsdiff, grammar synthesis, entropy substitution, BWT/delta/columnar placement, or closed lanes; (2) no new decoder semantics outside that decomposition was found; (3) no named cell shows admissible headroom (PR #101/#102 arithmetic + §3 margins); (4) no ablation design can be stated honestly without a (2).

Precise external decisions that would reopen: (i) user authorization of a new semantics direction outside the mapped lineage (with §12 freeze-change recording if it revisits any closed lane), or (ii) new measured evidence meeting a stated reopening threshold already on record (A70: >72.3% eliminable share same-job profile, or libsais-independent inverse >= 3.61x bit-exact), or (iii) acceptance of this consolidated exhaustion as closeout. Until one occurs, no compute is authorized and no further separator invention will be manufactured.
