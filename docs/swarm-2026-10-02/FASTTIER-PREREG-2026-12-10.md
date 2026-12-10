# Fast Production Tier — Candidate Selection, Lineage & Oracle Preregistration (2026-12-10)

**Status:** PREREGISTERED candidate-selection + byte-only oracle gate. No sealed I–P contents are opened. No timing/frontier claim is authorized by the oracle.
**Provenance close:** main `0415c48c…` (PR #51 adjudication merge); Q7 STOPPED at S1/S2-design (R2Q7X) — Q7 lesson binding here: a win vs an internal baseline alone is NOT a pass; whole-task dual bars decide.

## 1. Branch definition (kept separate from archival ratio tier)

The fast tier is a *separate operating point*: rev-1 token modes (`--parse=sparse|shape|hotop|auto`, modes 11/12/15 + stream suite) aimed at decode-throughput space. It does not share the canonical `--parse=ratio` BWT/Brotli archival path (which bypasses the token parser), and its decode/RSS price is stated wherever results are reported. Current retained fast-mode state (dev corpus, historical Windows measurements, directional only): decode ≈200 MB/s vs Brotli q9 ≈800 MB/s — i.e. today's fast tier is **dominated**, and this preregistration exists to test whether any credible byte prize justifies a paired-timing attempt at all.

## 2. Prior-art lineage mapping (verified 2026-12-10)

| Mechanism | Occupied prior art | ANVIL status |
|---|---|---|
| V-optimal bucketed offset encoding (16/32 buckets, bucket-id bitpacked, position min-bits, no entropy codec for offsets) | OpenZL native LZ (OpenZL blog 2026-09-29, v0.2.0+; trainer-built Pareto configs; external-reported >2× decode vs Zstd at comparable ratios, AMD Turin/clang-21) | Not in ANVIL fast tier today; adopting = adopt-class |
| PivCo-Huffman / PHA (wavelet-tree bitmap layout, bottom-up SIMD bulk decode, flat-subtree fast path, selective ANS on skewed bitmaps) | Żukowski, arXiv:2606.05765; OpenZL v0.3.0 ships it as default LZ entropy backend; upstream repo self-describes WIP/not-production-ready | Not in ANVIL today; adopting = adopt-class |
| Sparse-corrected phrase copy (COPY_PATCH) | VCDIFF/RFC3284 COPY+ADD/RUN, bsdiff, Zdelta (R2/ledger C1 scoping) | ANVIL mode 11 exists; separator narrow, no new claim |
| Precision/work-adaptive stream suite + J-selection | zstd block types, OpenZL graph selection, BtrBlocks portfolios | ANVIL modes exist (validated infra, ledger C7); occupied as novelty |
| Context-clustered literals | Brotli RFC 7932 context maps (prior-art honesty, ledger Exp. J) | Infrastructure only, never novelty |
| Grammar/program-synthesis decoders (Brevis), graph codecs (OpenZL) | Occupied comparators (Pareto strategy §F/I) | Not ANVIL fast-tier mechanisms |

## 3. Novelty adjudication (gate item 2, honest)

**No new decoder semantics are identified for the fast tier.** Bucketed offsets, PivCo layout, stream-suite selection, and sparse-copy are each occupied or previously adjudicated narrow/infra. The candidate is therefore preregistered strictly as **adopt-class engineering**: the only claim an eventual paired run could support is a measured complete-vector Pareto point (or its absence), never mechanism novelty. Any future semantics claim requires a separate preregistration with a structural separator stated *before* compute (R2 §2.2 rule).

## 4. Named target cell (hypothetical, for oracle screening)

Escape the FRONT-GAP rectangle between **Brotli q1** (fast, larger) and **Brotli q4** (smaller, slower-encode) in the (complete bytes, decode time) plane, at declared geometry (ANVIL rev-1 blocks vs reference windows recorded per-file; Q2 showed gate-ON geometry effect ≈ +0.159% aggregate, so geometry is declared, not assumed equal). A candidate escapes only if it is non-dominated vs the dense local front {q1, q4, q6, q11-lgwin30, zstd tiers, xz −9e where applicable} on complete bytes **and** paired decode timing — bytes alone never suffice.

## 5. Byte-only oracle gate (frozen; dev/consumed corpora only)

Sources: tracked dev structured files `generated.jsonl`, `generated.json`, `generated.log`, `generated.sqlite` (consumed development corpus; **never** held-out evidence). Arms: ANVIL `--parse=sparse|shape|hotop|auto` (complete output bytes incl. all framing, roundtrip-verified) vs whole-task dual bars on identical bytes: Brotli q1/q4/q6 (CLI, versions recorded), Brotli q11-lgwin30 via repo `brotli_lw`, xz −9e, zstd-19. Timing is not recorded or used.

**PASS (to paired-design only):** on ≥1 structured dev file, best fast-mode complete bytes < Brotli q1 complete bytes.
**NO-GO:** otherwise — record, stop, return to candidate selection. Beating only internal baselines (e.g. dp-rans) or tool baselines is explicitly NO-GO criterion, per the Q7 lesson. Oracle PASS authorizes only a follow-up paired-timing preregistration amendment; it is not a frontier result.

## 6. Contingent paired protocol (frozen skeleton; numeric epsilon fixed in S1 amendment before timing data)

Manual-only `contents:read` workflow; SHA-pinned actions/producers/corpora; full runner/toolchain fingerprint; taskset affinity; symmetric warmups (2–3); ≥7 interleaved paired reps same job/VM (candidate vs binding references in-job); raw reps retained; median/MAD, paired log-ratios, seeded bootstrap 95% CIs vs predeclared practical epsilon; CV ≤15% + ambient gate; no outlier deletion; A/A nulls must span 1.0; roundtrip + fuzz/malformed rejection per mode; complete accounting (bytes incl. headers/tables/framing/selection, encode/decode time, peak RSS, decoder binary size); explicit caller output/work ceilings. Cross-job absolute MB/s comparisons forbidden. Sealed I–P evaluation only under a further amendment after oracle PASS, with same-transform controls where applicable (transform→Brotli q11/lgwin30, transform→xz −9e).

## 7. Stop rules

Oracle NO-GO ⇒ fast-tier candidate stops at selection (no paired spend). Any pin drift, roundtrip failure, or budget breach in a future paired run ⇒ fail-closed stop and recorded verdict. Closed R2 lanes receive zero compute under this preregistration.
