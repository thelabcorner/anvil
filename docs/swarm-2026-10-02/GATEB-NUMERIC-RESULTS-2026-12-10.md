# Numeric MIT-BIH Screen Results — Fresh-Corpus Prize Closed (2026-12-10)

**Status:** SCREEN COMPLETE — 0 wins under predeclared prize rule. No preregistration follows. Frontier tuple unchanged **435/28/5/0**; LOCKED untouched.

Run `48750583361` (head `98cf3d16…`, PR #108; status API rate-limited during polling — completion established by artifact retrieval). Custody: all 6 records pin-MATCH publisher SHA256SUMS (sums-file SHA-256 `b61158a96d5f2ca8…`), partition 3 SCREEN (100.dat, 205.dat, 215.dat) / 3 LOCKED (105.dat, 108.dat, 203.dat) by predeclared filename parity. Artifact hashes recomputed locally: `custody-report.json` SHA-256 `9ff2a6f20e32f602f64cde8b21faf463606869cf71b8db2419d5e21ea93fa3c6`; `screen-report.json` `1a7a915f54b9ac1cdd44884d3c891896191d208beb4a3a96ed7c03b863fcbbad`; `provenance.txt` `f9f0612a70fb98971db515c5e30174c16b846ec925dda4beeff622de4080b`. ANVIL_BUILD=PASS (cmake/clang-18 recipe first-try).

| SCREEN file | ANVIL archival | ANVIL fastlz | Best raw ref | Best transform control | Prize vs raw | Prize vs control | Win |
|---|---:|---:|---:|---:|---:|---:|---|
| 205.dat | 1,097,415 | 1,218,376 | 823,580 | 916,604 | −273,835 | −180,811 | no |
| 215.dat | 1,702,869 | 1,491,870 | 1,023,392 | 1,126,432 | −468,478 | −365,438 | no |
| 100.dat | 1,111,790 | 1,238,614 | 835,552 | 917,484 | −276,238 | −194,306 | no |

All ANVIL roundtrips verified true (both modes, all files); transform controls roundtrip-verified in-script. Note both transform controls themselves lose to best raw reference on this packed-format data.

Disposition: predeclared prize rule (strictly beat BOTH best raw reference AND best same-transform control) met on **0/3** SCREEN files → fresh-corpus prize hypothesis closed for the numeric-binary family; no elements-(1)-(4) preregistration drafted. LOCKED partition (105/108/203.dat): hashed-only custody, bytes discarded, never staged or codec-run in any step. SCREEN partition is discovery evidence only, not held-out.
