# Gate B Replacement Executable Acquisition Results (2026-12-10)

**Status:** SINGLE AUTHORIZED ACQUISITION RUN COMPLETE. Hash-lock only; zero codec evaluations; zero sealed access; no promotion claim; frontier tuple unchanged **435/28/5/0**.

## 1. Run identity

- Workflow `anvil-gateb-acquire-exe.yml` (blob `e3af662c...`), main `d0a034275b2f7fe9a77789aae40f240a16caaa11` (PR #79).
- Run `48725600386`, conclusion `success`, head `d0a03427...`.
- Artifact re-hashed locally from downloaded files: `acquire-report.json` SHA-256 `b7aa699ade691409d84ac989397c7ab71d949bf42bb3e935c217d53106888852`; `provenance.txt` SHA-256 `17c7270490c57db815221c33de8fd07e4a106dd1dbbe43c21382d1ea31a89f9c3`.
- Provenance `acquire_tool_sha256=f755a1e9...` and `lock_sha256=0637e5cd...` match committed blob bytes (recomputed from `git show origin/main:<path>`).

## 2. Per-family dispositions (publisher-pinned archives)

### E-CMAKE-3.30.5 -- MATCH

- Archive: 45,417,243 B, sha256 `5ab6e1faf20256ee4f04886597e8b6c3b1bd1297b58a68a58511af013710004b` (pin `5ab6e1faf20256ee4f04886597e8b6c3b1bd1297b58a68a58511af013710004b`) -- MATCH
- .exe entries extracted and hashed: 5

### E-MINGIT-2.56.1.2 -- MATCH

- Archive: 52,686,313 B, sha256 `e9a9cad9be796c049d2bf709aadb728d85615011675b8e0c67548bda66f30d28` (pin `e9a9cad9be796c049d2bf709aadb728d85615011675b8e0c67548bda66f30d28`) -- MATCH
- .exe entries extracted and hashed: 92

Primary subjects (full pins; hashes locked at acquisition, before any codec run):

- `E-CMAKE-3.30.5` `cmake-3.30.5-windows-x86_64/bin/cmake.exe` -- 11,710,416 B, sha256 `8c846b65810ba32a5197d0abc9748355b17508c7f887f7c43d273e46d9888c69`
- `E-CMAKE-3.30.5` `cmake-3.30.5-windows-x86_64/bin/cpack.exe` -- 11,841,488 B, sha256 `4f382eca0411d50bd53b0333eb9dd67a30f324b407fc742e4b6bf0991e0e88bc`
- `E-CMAKE-3.30.5` `cmake-3.30.5-windows-x86_64/bin/ctest.exe` -- 12,671,440 B, sha256 `4d23f25a110916b0f4bd25f47147f8f425ebd4bd905c76d2ada54c67e7745428`
- `E-MINGIT-2.56.1.2` `ucrt64/bin/git.exe` -- 5,374,808 B, sha256 `e7a4965b06aa75ac8f1ed6799e19567c30a268e4f12412e748d162c04414d0f0`
- `E-MINGIT-2.56.1.2` `ucrt64/bin/git-remote-https.exe` -- 3,575,656 B, sha256 `173f2e7c1811319773541d53120dd0db6363c6c57f6bc38f98b327606962befd`
- `E-MINGIT-2.56.1.2` `usr/bin/ssh.exe` -- 916,069 B, sha256 `820074025806692b298a46ed34dab02f92d925a12726ee7dc5ce0b31907bfe5f`

Total .exe subjects hashed: 97 (CMake 5, MinGit 92). Full enumeration with per-entry SHA-256 is in the run artifact `acquire-report.json` (hash above).

Counters: `codec_invocations=0 sealed_byte_reads=0 sealed_network_fetches=0`; public fetches = the two pinned publisher URLs.

## 3. Disposition

Replacement executable families are locked: both publisher archive pins verified on the runner, every extracted .exe hash-recorded before any codec use. Role remains `heldout_candidate_sealed_until_G1_PASS_plus_G2_amendment` -- acquisition is not Gate B passage and authorizes no codec evaluation. Structured/numeric held-out families remain un-locked (real-lock subjects are synthetic_control dev corpora; AITDCC families sealed/untouched). No further acquisition dispatch is authorized by this record.
