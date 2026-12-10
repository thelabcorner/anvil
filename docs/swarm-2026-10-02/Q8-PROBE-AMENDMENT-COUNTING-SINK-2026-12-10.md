# Q8 Amendment — Counting-Sink Produced-Evidence Leg (2026-12-10)

**Status:** PREREGISTERED AMENDMENT, frozen before compute. Amends only the *observation method* for produced-before-abort in `Q8-PROBE-PREREG-2026-12-10.md`; no threshold, limit, or claim ceiling changes.

## Why

Run 48521872919 (E19-1 v1): all three CLI legs ended `OOM`/`bad_alloc` under the 2 GiB rlimit with `produced_evidence=UNKNOWN_PARTIAL`, because the CLI decode path writes output only on success. Verdicts: K1=false, K2=true, K3=false, K4=true, overall `BLOCKED_INFRA`. K1 (≥1 GiB produced from ≤64 KiB input) was therefore *unevidenced*, not refuted.

## Amendment (frozen)

- **Unchanged:** K1–K4/P1 thresholds verbatim; 2 GiB address-space rlimit; 60 s per-leg timeout; input-size legs (≤64 KiB / ≤1 MiB / ≤8 MiB files); claim ceiling (security infrastructure only; no frontier/novelty/promotion vocabulary).
- **Changed observation leg:** rev-2 ratio probes (Brotli backend, encoder-produced blocks) with header `total` rewritten to the rev-2 ceiling `((in.size()/7)+2) * 128 MiB`, decoded through the **production streaming sink path** (`decompress_to_file` mechanism: `DecodeSink` with non-null discard counting stream). The sink's production `written` counter (`DecodeSink::write_only`) directly counts bytes handed over before the inevitable truncation abort at EOF. Driver includes `src/anvil.cpp` with `ANVIL_NO_MAIN` and calls the production `decompress()` — no decode logic is reimplemented.
- **K1 rule (unchanged threshold, new evidence channel):** K1 flips to true only if the sink counter evidences ≥1 GiB produced on the ≤64 KiB leg (`produced_evidence=COUNTING_SINK`). Otherwise the verdict stays `UNKNOWN_PARTIAL`/`BLOCKED_INFRA` — no inference from RSS or construction.
- **K2:** carried forward from run 48521872919 (OOM legs); this amendment does not re-measure memory exposure (discard sink intentionally does not accumulate). `P1` still requires K1∧K2.
- **Honesty labels:** rev-2 streaming-sink leg ≠ rev-1 CLI whole-buffer leg; results are reported per-leg with the sink evidence label. zz_probe legs remain standalone replications, labelled as such.

## Stop rules

Stop as `INVALID_INFRA` if: source blob drift vs pin (`08ce25f2…` at preregistration; re-pin recorded at dispatch), probe generation fails to reach the constructed totals, driver/script errors, or artifacts cannot be uploaded retrievably. Any anchor mismatch stops; thresholds are not recomputed to force a verdict.
