# ELF Screen Results — Fresh-Corpus Prize Hypothesis Closed (2026-12-10)

**Status:** SCREEN COMPLETE (byte-only). ANVIL byte wins vs best reference: **0/10**. No preregistration follows. Frontier tuple unchanged **435/28/5/0**; LOCKED partition untouched.

Run `48747417164` (success, head `10d0150c…`, PR #106 cmake recipe): ANVIL_BUILD=PASS (clang 18.1.3, anvil sha recorded in provenance). Custody-report SHA-256 identical across all three runs (`3ae7959d…` — archive pin `d4e6fd67…` MATCH, 10 SCREEN / 7 LOCKED). Screen-report SHA-256 `ef4e0461f192a4e43e7e14562d0b86d6baffb4339b8902c4dea5bb3e794bcae0b`; provenance `2384bb7b3b29cad7ce7fc5e0f1ec69cfe8f1a3e61253a08641b3ad7d5b51065e` (recomputed locally from downloaded artifacts).

Per-file prize (best reference − min(ANVIL modes); negative = ANVIL larger): getent −3,119 B; iconv −1,147; scanelf −5,192; libz −6,867; libcrypto −366,025; afalg −1,034; getconf −1,906; libssl −68,412; loader_attic −2,903; capi −180. Best reference is xz -9e on all 10 files. ANVIL archival beats brotli-q1 on all 10 but loses to q11/xz-9e class on all 10; fastlz loses to archival on all 10. All ANVIL roundtrips verified true (both modes, all files).

Disposition: the fresh-corpus prize bound is **negative on every SCREEN subject** — no named non-C1-C5 cell shows a byte prize, so no elements-(1)-(4) preregistration is drafted and the fresh-corpus-prize hypothesis is closed for this family. LOCKED partition (7 subjects) remains hashed-only custody, zero codec runs, zero staging across runs 48743120429/48746792439/48747417164 (screen step reads only the SCREEN staging dir by construction).
