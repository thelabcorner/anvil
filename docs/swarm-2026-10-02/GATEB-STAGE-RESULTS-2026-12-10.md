# Gate B Staging Run Results (2026-12-10)

**Status:** SINGLE AUTHORIZED STAGING RUN COMPLETE. Zero codec evaluations; zero sealed-byte/network access; no promotion claim; frontier tuple unchanged **435/28/5/0**.

## 1. Run identity

- Workflow: `anvil-gateb-stage.yml` (blob `06b85da6...` on main `c36819fb81c0fe63a5ea1ada31335ecc0e4c5643`, PR #75).
- Run: `48723700393`, conclusion `success`, head `c36819fb...`.
- Artifact downloaded and independently re-hashed locally: `staging-report.json` SHA-256 `1802b6f3037627c7b979f7162032ad30472f9947f21c70ebbaf3028e595d9ed9`; `provenance.txt` SHA-256 `1737a5970b59afe64a2aeca99a3da296a59c6ddc852d7fe261aaef6227681987`.

## 2. Results (staging-report.json, recomputed)

Summary: **MATCH 29 / NOT-RETRIEVABLE-VERIFIED 8 / MISMATCH 0 / FETCH_FAIL 0**.

- Tracked (13): all MATCH vs CHECKSUMS SHA-256/size from runner checkout.
- Regenerable (3): `synth-columnar-align.bin`, `synth-drift-stride.bin`, `synth-telemetry-f64.bin` regenerated on runner via tracked `tests/make_synth_corpus.py`; all MATCH. Deterministic regeneration now proven on two independent environments (local Windows PR #74 attempt + Linux runner).
- Fetchable-pinned (13): Silesia-12 (dickens, mozilla, mr, nci, ooffice, osdb, reymont, samba, sao, webster, x-ray, xml) + enwik8 all MATCH size+MD5 from pinned public URLs (13 public fetches listed in report; URLs are the `gha_fetch_corpus.py` mirror/mattmahoney pins).
- Not-retrievable-verified (8): anvil.exe, anvil_bench.exe, pe-git/ninja/notepad/python/where/winver recorded with PR #74 evidence; never fetched, never fabricated.
- Counters: `codec_evaluations=0`, `sealed_byte_accesses=0`, `sealed_network_fetches=0`; `promotion_authoritative=false`; `skip_fetch=false`.

## 3. Provenance reconciliation (line-ending note, corrected cite)

Runner provenance lock SHA-256 `d73480b049295959db29c5bd19f6d00e436bd8cf94cc13908e8628e88d4d78c3` equals the committed git blob bytes of `GATEB-REAL-LOCK.json` (blob `2725161b...`, CRLF line endings preserved by `autocrlf=false`). Tool SHA-256s in provenance also match blob bytes exactly (`build_real_lock dc8eec1f...`, `gateb_stage_verify b1e75460...`, `gha_fetch_corpus 075e9dfb...`) -- recomputed from `git show origin/main:<path>`. The R2GB4 index row cited `0df5a8ec...`, the LF-normalized re-emission; this PR fixes `build_real_lock.py` to write bytes explicitly (no CRLF translation), re-emits the lock LF-normalized (SHA-256 `0df5a8ecea18fbc680b77a55f274937e5d38ab4ec6df8959d73eaa7e9d607825`), and the parsed lock is verified identical to the merged blob. R2GB4's tooling claims are unaffected; only its lock-SHA cite is corrected here.

## 4. Disposition

Gate B staging infrastructure is now closed: every retrievable subject is byte-verified from tracked pins, and the 8 unrecoverable subjects are itemized with evidence. The original Q1a graph remains `attestation_backed` (its 8 subjects are unrecoverable, so the 9 c9 cases cannot be byte-closed) -- correctly frozen, not a staging failure. Locked AITDCC I-P remains sealed pending a G1-passing candidate + G2 amendment. No further staging dispatches are authorized by this record.
