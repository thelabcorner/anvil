# SS12 Acquisition Amendment — Packet §2 Execution (2026-12-10)

**Status:** SINGLE ACQUISITION DISPATCH AUTHORIZED under SS12 packet §5 precondition 2. Hash-lock only; zero codec/sealed counters required; frontier tuple unchanged **435/28/5/0**.

Authority (SS12 packet §2/§5, paraphrased with pins verified 2026-12-11): fresh OPEN subject-root acquisition under packet §2 pins with lock-build distinct>=2 assertions and independence screens; audit dispatch only after acquisition + patched-source re-attestation (met, PR #89). This amendment executes packet step 2 only; the §5.3 audit dispatch is **deferred** pending Q1a-schema lock/tombstone construction for the new pair-set (next precondition, separate cycle) — no audit dispatch is authorized by this amendment.

## Executable pins (exact)

- `mledoze/countries` tarball `https://codeload.github.com/mledoze/countries/tar.gz/5d15c0ff8c87ef2f1f8e944093522d4b2de2dd5b` (GitHub API license ODbL-1.0; HEAD commit verified). Subject: `dist/countries.json` entry (basename fallback `countries.json`), enumerated at acquisition.
- `lerocha/chinook-database` tarball `https://codeload.github.com/lerocha/chinook-database/tar.gz/7f67772503d71ba90f19283c38e93923addb43fa` (HEAD commit verified 2026-12-11; GitHub license NOASSERTION — LICENSE.md entries hashed as evidence at acquisition, adjudicated in results PR). Subjects: `ChinookDatabase/DataSources/ChinookData.json`, `Chinook_Sqlite.sqlite`, `Chinook_Sqlite_AutoIncrementPKs.sqlite`.

## Assertions (fail-closed; any failure stops with evidence, no threshold relaxation)

1. Per-subject `distinct_count >= 2` and derivation error-free via patched `derive_record_set` (frozen §4.4 applicability, prospective).
2. Independence screens: subject SHA-256 ∩ CHECKSUMS-24 = ∅; subject (size,MD5) ∩ Silesia-12/enwik8 pins = ∅; subject SHA-256 ∩ locked-1283 set (`LOCKED-SUBJECT-HASHES.json`, generated from runs 48725600386+48726265912 reports, 1,283 hashes / 1,273 unique) = ∅.
3. Archive SHA-256s recorded in `SS12-LOCK.json` as acquisition pins before any audit/codec use (commit-ref immutability; publisher archive digest absent — element (e) limitation stands for these families too).

Tool `tools/gateb_ss12_acquire.py`, workflow `anvil-gateb-ss12-acquire.yml` (manual-only, `contents: read`, pinned actions, always-upload). Expected: 4 subjects ACQUIRED, screens empty, framings json-document/json-document/sqlite/sqlite.
