# FastLZ G0 Implementation Amendment — Frozen Pins, Parameters & Accounting

**Status:** IMPLEMENTATION AMENDMENT, frozen before code. Amends `FASTLZ-PREREG-2026-12-10.md` operationally only. No compute is dispatched by merging this document; implementation + G0 oracle follow under §7 sequencing.

## 1. Provenance close (brief)

Merged main `8810b94c4c4f3ef3ab4cd02bc9460fb3bbedf8f0` (PR #56). Blobs recomputed from merged main: preregistration `643cc2d7…`, evidence index `73aaa93c…` (pre-row). Prior anchors unchanged: inventory `6c87b9dc…` (run 48528150259), S0 `e463c3f9…` (run 48530788683). Q7 remains STOPPED (R2Q7X); sealed I–P untouched.

## 2. Frozen upstream pins

- **PivCo-Huffman (vendored, adopt-class):** `MarcinZukowski/pivco-huffman` @ `16b48fcfcbd5cd71d945eb48e2702eec398bb36b` (main HEAD at freeze, Apache-2.0). Vendored file set: `include/pivco_huffman.h`, `include/pivcohuf_file.h` (only if the public API requires), and the `src/` core (`pivco_huffman*.{c,h}`, `pivco_cpu.*`, `pivco_common/wire/prims` headers, `prims/{scalar,x86,avx2_pack,avx512*}.h`, `prims/tables.c`, `prims/x86_tables.c`, `pivco_k{1,2}.c`, `pivco_fse*`, `huffman_table.c`, `traditional_huffman.c`, `joint_lengths.c`, `shake_lengths.c`, `pivco_nph.*`, `pivco_snph_tables.h`, `fse_xy_codec.h`, `node_memo.h`, `pivco_check.h`, `pivco_huffman_hist_scalar.h`, `pivco_huffman_vertical.h`, `pivco_prof.*` only if referenced by the codec objects). Bench/examples/extras/fuzz trees are NOT vendored. `LICENSE` copied verbatim; vendoring commit records per-file SHA-256 in provenance. NEON files excluded on x86-64 build (arch guards in upstream headers decide; excluded files listed in the implementation PR, any deviation from this list requires amendment).
- **Bucketed offsets (reimplemented, not vendored):** algorithm per OpenZL blog 2026-09-29 (V-optimal histogram partition into 16/32 buckets; bucket-id bitpacked 4/5 bits; position-in-bucket minimum-bits concept). ANVIL-specific frozen instantiation in §4 (position as uvarint byte-stream — deviates from OpenZL min-bits packing, stated openly; still occupied-mechanism adoption, no novelty claim). OpenZL source code is not copied.

## 3. Single declared configuration (no post-hoc selection)

- CLI: `anvil c <in> <out> --parse=fastlz --block=262144` (chain 48, max-match 65535 = current binary defaults, recorded by binary SHA at dispatch). One new rev-1 block mode (**18**, verified free: modes in use end at 17). Existing modes/wires untouched.
- Parse: single-pass greedy hash-chain over the existing match finder (hash4, `kHashBits` as in tree), literals merged into runs. No DP/MDL/shape/suite trials anywhere in the encode path.
- Streams (each PivCo-Huffman coded over byte alphabets): literal bytes; token/length varint-bytes (litlen, matchlen); bucket-id bytes; bucket-position varint bytes. Bucket count K ∈ {1, 16, 32}: encoder evaluates exact modeled bit sums (bucket-id bits + varint-byte costs + header bytes) for K=1/16/32 and writes the minimizer; selection cost is zero extra passes (counts only) and all header bytes are inside complete output bytes.

## 4. Wire & decoder semantics (frozen)

Block payload: header {K uvar, K−1 bucket-boundary uvar deltas (strictly increasing lo bounds), stream lengths} then PivCo streams in fixed order. Decoder reconstructs tokens in order: literal run copy, match copy (offset = bucket_lo + position; require 1 ≤ offset ≤ current output position, overlap allowed per LZ77 semantics), exact total = blen, per-block CRC (existing framing). Reject fail-closed: unknown mode, K∉{1,16,32}, non-monotonic boundaries, position ≥ bucket span, offset out of range, stream length mismatches, decoded-length mismatch, CRC mismatch, trailing bytes. Worst-case bounds: existing rev-1 declared-total rule `total ≤ (in/7+2)·64MiB` plus harness rlimit/timeout caps in oracle/G1 drivers; no unbounded allocation paths (stream sizes bounded by block length multiples checked before decode).

## 5. Accounting (complete bytes)

Complete bytes = final output file size (header incl. bucket boundaries + all streams + framing + CRC). No side tables. Encoder modeled-bit choice (§3) never alters charged bytes — actual file size is the metric.

## 6. Novelty adjudication (honest)

No new decoder semantics are claimed: greedy LZ (occupied), V-optimal bucketed offsets (OpenZL occupied), PivCo layout (Żukowski occupied), Huffman-class entropy (occupied). FastLZ proceeds **only** as a preregistered adopt-class Pareto candidate under the frozen gates of `FASTLZ-PREREG`. If G0/G1 fail, the lane stops; no backend swap (PivCo→table-Huffman) after seeing paired data — swap requires a new amendment before that compute.

## 7. Sequencing after this amendment merges

1. Implementation branch from merged main: vendor pivco files at pin (record per-file SHA-256), wire mode 18 encode/decode in `src/anvil.cpp` + `FORMAT.md` spec + CMake source list. Local static verification only (compile + tiny roundtrip self-checks; no timing/byte claims locally).
2. Exactly ONE G0 byte-oracle dispatch (manual-only, `contents: read`, SHA-pinned actions, full fingerprint, always-upload): dev structured files only, complete bytes vs Brotli q1 (gate) + q4/q6/q11-lgwin30/xz/zstd context bars, roundtrip required per arm. PASS iff FastLZ bytes < Brotli q1 bytes on ≥1 file. Download, recompute hashes, index the verdict.
3. G1 paired timing only on G0 PASS, under the preregistered epsilons (bytes exact / time 2% / RSS 5%); G2 sealed amendment only after G1 PASS.
