# A70/A91-Style Decode Diagnostic — Preregistration + Analytic Preflight (2026-12-10)

**Status:** PREREGISTERED DESIGN RECORDED; **PREFLIGHT FAILS on retained numbers — no dispatch authorized or made.** Docs-only cycle; frontier tuple unchanged **435/28/5/0**; locked subjects untouched. A decode-only diagnostic cannot by itself claim a crossing.

## 1. Retained diagnostic numbers (extracted before proposing any dispatch)

Search set: `RESEARCH_LEDGER.md`, `docs/audit-2026-09-07/09-inside-outside-the-box.md`, objective A70/A91 references. Findings:

- **No retained measured A70/A91 artifact found** (labels occur only inside unrelated SHA substrings); no retained `p>0.1532` preflight record found. Encoder early-exit exists only as unmeasured proposal O5 (compression cascade sketch, audit doc lines 184-199) — no numbers.
- **libsais share of decode: 63-69%** (ledger §A8/A10 region: "even a perfect postcoder leaves `libsais_unbwt` at 63-69% of decode"); non-unbwt (post) share therefore 31-37%.
- **Postcoder measured aggregate 1.179x** (bytes-weighted, same-job paired arbiter) vs ~1.4x aggregate requirement — target falsified; raw postcoder is 5-6.6x faster but costs +52-101% bytes.
- **Wire-invisible decode route EXHAUSTED** (ledger verbatim): "CRC DECODE-SHORT (A3), postcoder cheap edges DECODE-SHORT (A8), MAT retired (A9), ALLOC near-cap insufficient (A10/A12), leg 4 falsified (A15). ... the decode axis is closed for I9 without a format change."
- **libsais decode critical path is algorithmic:** `libsais_unbwt_decode_8` executes n/2 dependent LF accesses for every walk budget r (8-way interleave = memory-level parallelism already supplied); measured W 8192->16384 made decode *worse* (1.2866 -> 1.3986 ANVIL/xz) while charging +419,744 B (same-job paired, runs 39670431362/39670483057).
- **Reciprocal division:** measured slower than hardware divide (retained do-not-reburn note); zero recovery available there.
- **Q4b stage shares (GHA measured, run 48546275377):** BWT-decode post share dickens 72.88%, webster 54.77% (LF 27.12%/45.23%) — complementary accounting on Silesia geometry, used below as the most favorable eliminable-share bound for the diagnostic hypothesis.

## 2. Hypothesis + geometry (retained data only)

H: part of the 3.6-5.8x decode-leg gap on the exact recovered generated.json cells (B-05 audit: dec 112.815-180.362 MB/s vs q11-class 651.755 MB/s required; needed speedup S = 651.755/180.362 = **3.61x** best cell to 651.755/112.815 = **5.78x** worst) is implementation-bound (libsais/postcoder/auxiliary-walk tuning) rather than algorithmic. Geometry: generated.json mdl-rans/shape-rans wire formats only, discovery role, no held-out subjects.

## 3. Analytic preflight (decisive on retained numbers)

Amdahl bound: eliminating a share p of decode entirely yields speedup at most 1/(1-p).

- Ledger shares (p = 0.31-0.37 non-unbwt): cap = 1.45-1.59x **< 3.61x required → FAIL**.
- Most favorable retained share (Q4b webster post p = 0.5477): cap = 2.21x **< 3.61x → FAIL**.
- Required eliminable share for best cell: p > 1 - 1/3.61 = **0.723**. No retained measurement shows an implementation-eliminable share above 0.5477, and the largest measured component (libsais unbwt, 63-69%) is algorithmically fixed at n/2 dependent accesses with MLP already supplied (budget increases measured worse).
- Auditor preflight threshold p>0.1532: even granting that threshold as the eliminable fraction, cap = 1/(1-0.1532) = 1.18x (coinciding with the measured postcoder 1.179x) — an order below required recovery.

**Preflight verdict: FAIL.** The decode gap is predominantly algorithmic (dependent-access critical path) on retained evidence; the implementation-bound residue is already measured insufficient (1.179x achieved vs 1.4x falsified vs 3.61x required).

## 4. Preregistered design (preserved for any future dispatch under new evidence)

- Kill thresholds (predeclared): diagnostic succeeds only if same-job paired decode geo >= 3.61x on the best generated.json cell geometry with bit-exact output bytes, RSS delta <= +5% (frozen eps), encode geo <= 2.0x vs q1-class reference; anything less kills the implementation-bound hypothesis.
- Protocol if ever dispatched: manual-only `contents: read`, SHA-pinned workflow/producer/corpora, full fingerprint, taskset, symmetric warmups, >=7 interleaved paired reps in one job/VM, raw reps retained, seeded bootstrap 95% CIs on paired log-ratios, CV/ambient gates, no outlier deletion, roundtrip/fuzz/malformed rejection, always-uploaded manifest/raw artifacts; same-transform control (identical wire format, baseline decoder) plus transform->Brotli q11/lgwin30 and transform->xz -9e dual bars where applicable, all header/index/framing charged.
- Accounting: serial Brotli+BWT dual-evaluation encode cost charged in full to any candidate (lower-bounded by constituents; see FRONTGAP-MAP §2); fast tier vs archival tier decode/RSS prices kept separate; worst-case amplification bounded by explicit caller ceilings (output <= input + declared header bound; no unbounded aux allocation).

## 5. Reopening evidence (specific)

Revisiting requires one of: (i) a same-job stage profile on generated.json geometry showing implementation-eliminable share > 0.723 at RSS delta <= 5%; or (ii) a libsais-independent inverse-BWT implementation demonstrating >= 3.61x decode geo same-job with bit-exact bytes. Absent either, the diagnostic stays preregistered-but-not-dispatched and the decode leg of R-A remains closed on retained evidence.
