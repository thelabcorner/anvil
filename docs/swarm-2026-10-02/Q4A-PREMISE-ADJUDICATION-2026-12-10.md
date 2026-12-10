# Q4a Premise Adjudication — Fair-Geometry Premise HOLDS; Byte-Only Cross-Product Frozen (2026-12-10)

**Status:** ADJUDICATED. Premise (a) holds (§2); Q4a byte-only discovery is frozen below ready for exactly one dispatch after this merges. No timing, novelty, frontier, or promotion claim is possible from Q4a.

## 0. Provenance close

Merged main `bd5eadf8…` (PR #68) verified descendant at adjudication time; candidate-selection adjudication blob `aac71bea…` recomputed from merged main. Run list: `anvil-q4b-stage` has exactly one run (`48546275377`) — no follow-on compute spent from the diagnostic verdict; PR #68 touched docs only (zero dispatch possible). Frontier tuple: **435 DOMINATED / 28 DEGENERATE / 5 FRONT-GAP / 0 FRONT-CROSSING** (unchanged).

## 1. R2 conditional text (verbatim anchors)

- Line 390: `Q4a frontend x BWT bytes | **CONDITIONAL** | GHA | interaction after fair geometry | fair-geometry premise + exact complete bytes | adopt-class discovery`
- Line 434: `Q4b/Q4a only when decisional`
- Line 479: `Q4a only after fair-geometry premise survives and its result is not a duplicate of Q2.`

## 2. Premise check (all three cited conditions)

1. **Fair-geometry premise survives:** Q2 completed (run `48519807521`, G-S PASS 55/55): at frozen gate-ON geometry the block-size effect is +0.159% aggregate (12,063 B on 7,590,183 B) — geometry confound measured negligible at the frozen geometry, so subsequent byte comparisons at declared geometry are interpretable. Ratio-path blocks here are rev-2 single blocks (files ≤51 MB < 128 MiB default), geometry declared in §3.
2. **Not a duplicate of Q2:** Q2 factors were block-geometry × incompressibility-gate over token parsers. Q4a factors are input-basis transform (existing ratio transforms ctx1/lines) × BWT backend — disjoint factor space, run sequentially (never co-instrumented with Q2, per R2/redteam rule).
3. **Exact complete bytes:** metric is output file size incl. aux indexes, framing, headers (QBYTES C7.2 accounting by construction of the metric).

Prize context (measured history, not a gate): the 664,307-B landscape gap concentrates in mozilla (429,893 B, 64.7%), sao (24.2%), ooffice (7.8%), samba (3.4%) — the four F1 files frozen below. Mozilla bytes are recorded against the ~430 KB P4.1 go/stop bar as context (§3 rule does not gate on it; that bar was specific to the P4.1 DEFLATE mechanism).

**Decision: premise (a) holds.** Q4a proceeds byte-only. The prior cycle's "conditional-not-authorized" line is superseded by this verbatim premise check (it had asserted no consumer without checking the premise against Q2's completed evidence).

## 3. Frozen Q4a design (this PR adds harness+workflow; no dispatch until merged)

- **Files (consumed canonical, pinned):** Silesia `mozilla`, `sao`, `ooffice`, `samba` — fetched from the pinned mirror zips, size+MD5 verified fail-closed against `tools/bench_ratio.py` manifest. Sealed I–P untouched.
- **Arms (single declared config, existing transforms only):** `anvil c --parse=ratio --ratio-backend=bwt --bwt-aux=on --ratio-context=<on|off> --ratio-lines=<on|off> --quiet` for the 4 combinations. Direct arm = (off,off). No new code paths, no backend shopping: BWT+aux is the sole backend (the I10 archival configuration whose worth is under decision).
- **Metric:** complete output bytes per arm/file; roundtrip SHA-256 equality required per arm (failure = arm invalid, recorded). No timing recorded or used.
- **Frozen verdict rule:** prize(file) = direct_bytes − best_typed_bytes. Q4a **POSITIVE** iff prize > 0 on mozilla **and** prize > 0 on ≥1 other F1 file. Otherwise **NEGATIVE** (Q4a closed; typed basis does not pay its aux+framing on this scope). POSITIVE authorizes only a follow-on design amendment (typed-basis candidate through novelty/Pareto gate); it is not a frontier result.
- **Execution:** exactly one dispatch of `.github/workflows/anvil-q4a-bytes.yml` (manual-only, `contents: read`, SHA-pinned actions, full fingerprint incl. src/binary/driver SHA-256, always-upload `q4a-results.json`). Driver `tools/q4a_bytes.py` frozen here; hashes recomputed from downloaded artifacts before the verdict row is recorded.

## 4. Boundaries

Byte-only discovery: no timing, no novelty claim (transforms are existing occupied mechanisms), no frontier token. Closed lanes receive zero compute under this document. Sealed I–P byte-access counters remain zero.
