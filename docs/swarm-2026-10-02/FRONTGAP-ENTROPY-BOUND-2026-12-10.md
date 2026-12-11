# Entropy-Rate Prize Bound on Retained Dev Corpora (2026-12-10)

**Status:** MEASURED BOUND RECORDED — no rectangle shows exploitable information headroom. Zero dispatches; frontier tuple unchanged **435/28/5/0**; locked subjects untouched.

## 1. Reconciliation + MECHANISM-SCREEN disposition

Main `ce4c56a2…` (PR #98); blobs verified (A70DIAG `d06a710b…`, index `4675f13d…`, map `432a685b…`, B05 audit `2a677ccf…`, G2 `a91738f4…`, papergates 3/4/5 `32a37392…`/`d392a2c6…`/`f872f7e9…`); latest run still 48739448777. MECHANISM-SCREEN disposition (explicit): `MECHANISM-SCREEN-2026-12-10.md` (blob `9723048d…`) merged narrowly on main via PR #73 content as docs-only screening with no candidate claim; branch `research/mechanism-screen` is fully contained in origin/main. Its synth H0 floors (221,465 / 201,941 B) are reproduced exactly by this cycle's independent computation (§2) and are retained only as labeled floors, not evidence. No orphan claims survive.

## 2. Measured entropy rates (retained dev bytes, local bounded computation)

Caveat (binding): H0/H1 are entropy-rate estimates, **not** certified lower bounds against LZ-based codecs — PRA-1 withdrawal (R2 §2.3): "empirical zero-order entropy is not a universal lower bound on Brotli/LZ output." Comparisons below are therefore structural (where retained bytes sit relative to order-1 modeling), not floor proofs.

| File | n | H0 floor | H1 floor | Best retained bytes (reference/ANVIL) |
|---|---:|---:|---:|---|
| generated.json | 827,664 | 486,584 | 254,819 | xz 76,952 / brotli-q11 79,172 (whole-file measured proxies) |
| generated.jsonl | 2,815,267 | 1,669,007 | 906,210 | brotli-q11 150,619 |
| generated.log | 1,942,280 | 1,214,967 | 488,846 | shape oracle 129,739 < q1 189,610 |
| generated.sqlite | 1,740,800 | 1,149,693 | 558,950 | shape oracle 323,014 < q1 398,026 |
| synth-timeseries.bin | 280,000 | 221,465 | 180,313 | brotli+delta14 80,650 (occupied) |
| synth-arith.bin | 256,000 | 201,941 | 169,310 | xz+delta 27,184 (occupied) |
| synth-jitter.bin | 974,920 | 729,123 | 102,617 | brotli-q11 raw 62,717 |
| random.bin | 262,144 | 262,124 | 255,905 | ~identity (sanity: incompressible) |

## 3. Rectangle interpretation

On every retained family, retained best bytes sit **2.6x-12x below the order-1 entropy rate** — retained compressors already exploit long-range match structure far beyond order-1/context modeling. Consequently:

- **R-A** (generated.json encode plane): byte leg needs ratio <= 0.096 (79,464 B); references already achieve 76,952-79,172 B via match exploitation. No order-1 modeling headroom exists to harvest (H1 floor is 254,819 B, 3.2x *above* the bar); the binding walls remain encode (47-214x) and decode (3.6-5.8x short), both falsified as implementation-recoverable last cycle.
- **R-B/R-C/R-D:** same structure — bytes leg is match-dominated and already at/below every entropy estimate; encode/decode work legs are the binding constraints, with required recoveries (8.9x encode, 3.61x decode) exceeding every retained Amdahl/measured bound.
- **Numeric synth families:** sub-H1 bytes exist only via the occupied delta transform (80,650 / 27,184 B), already killed element (2); jitter shows LZ below H1 with no delta prize (delta hurts, measured).

**Bound conclusion:** no retained dev family exhibits information headroom large enough to escape any named rectangle without the already-falsified encode/decode recoveries. This records exhaustion of the current families as a measured bound (comparative, PRA-1-caveated), not a paper assertion. Future reopening requires a semantics that beats LZ-match exploitation itself on the complete vector — none survived paper gates A-G.
