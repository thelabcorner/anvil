# Numeric Family Acquisition + Screen Amendment (2026-12-10)

**Status:** SINGLE ACQUIRE+SCREEN DISPATCH AUTHORIZED. Custody before codec; SCREEN explicitly not held-out; LOCKED zero codec/staging. Frontier tuple unchanged **435/28/5/0**.

## 1. Coverage reconciliation (why numeric-binary)

Already locked: executable PE (97, screened negative as ELF-adjacent fresh corpus prize on SCREEN partition), structured JSON (100, locked unscreened), numeric CSV text (1,086, locked unscreened). Genuinely uncovered type: **numeric binary** (int16 signal records). This family is new-subject, not a re-screen of S-PLOTLY-NUMERIC CSVs.

## 2. Pins (publisher-verified 2026-12-11)

PhysioNet MIT-BIH Arrhythmia Database 1.0.0, official `SHA256SUMS.txt` + per-file HEAD sizes (1,950,000 B each):

| File | SHA-256 (publisher) |
|---|---|
| 100.dat | `b2ea3c250e56e48f4b7b90697832b8ecd1afa1e0bb31f2dcfea4ed6e1075a639` |
| 105.dat | `fcd0153dfea69c749194bb73de7db124588857cfa2f6aecb72754894c8afde02` |
| 108.dat | `229a4ef62679dc5c6ea781bfbaec2bd784151fc9f9517f4cdecd533a9431eb20` |
| 203.dat | `5ba7d2237fc838438efd8bb0a3baeffc5de2e70c76e3ab7e401e811ad82f43e0` |
| 205.dat | `8a513c39e6d9a1d732de0b3909a87aa1fcfd4bd55ab5f59a5b810967d252af36` |
| 215.dat | `9e28799b5733a2d60470653e6f6ca26610143303233a1b7559cff54e2ad26ef9` |

License: PhysioNet open data terms (recorded in custody report via sums-file hash; dataset redistribution per PhysioNet credentialed-access terms for mitdb public files — acquisition is measurement-only, bytes not redistributed beyond hashes).

## 3. Partition + prize rule (predeclared before any codec run)

Partition (in `tools/gateb_num_acquire.py`, committed before dispatch): **SCREEN iff sha256(filename)[0] even, else LOCKED.** LOCKED: hashed for custody, bytes discarded, never staged. SCREEN: staged, byte-screened, explicitly not held-out evidence.
Prize rule (predeclared): a SCREEN file is a **win** iff ANVIL complete bytes strictly beat BOTH best raw reference (Brotli q1/q11, xz -9e, Zstd -19) AND best same-transform control (byte-delta or stride-2 transpose -> Brotli q11 / xz -9e, roundtrip-verified). Zero wins ⇒ fresh-corpus prize hypothesis closed for this family, LOCKED untouched, no preregistration follows. >=1 win ⇒ only then draft elements (1)-(4) preregistration in a later cycle before any LOCKED use or paired timing dispatch.

Exactly one dispatch of `anvil-gateb-num-screen.yml` after this amendment merges (manual-only, `contents: read`, SHA-pinned actions, proven cmake build recipe, always-upload).
