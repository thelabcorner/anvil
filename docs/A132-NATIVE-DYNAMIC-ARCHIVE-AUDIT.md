# A132 — independent A129 dynamic two-way archive reconciliation

## Frozen scope

All four completed dynamic A129 strata, including the isolated MR dynamic-2 reference-environment repair. Freeze exact artifacts before validation; retain the failed original MR dynamic-2 as a distinct pre-experiment failure, never replace its history.

| Stratum | Run | Artifact | ZIP SHA-256 |
|---|---:|---:|---|
| MR dynamic 1 | 46715667363 | 15525932296 | f47f6225410313f8d5677c250e9dd528bf28849ef8f46c4e0439a746e1d9f889 |
| MR dynamic 2 repair | 46716509756 | 15526866944 | b4815678c328712c481e87fa205bf0b6ff920b7d0b187f49155fb46b3174796b |
| X-ray dynamic 1 | 46715667363 | 15524434208 | c0dfde5fbeded058b873e7ef4654ebf0a63f9ab81a01e4ac8b47b140ba39157f |
| X-ray dynamic 2 | 46715667363 | 15526830388 | 18d353f5787506782456ba797ddbf6639d0e559ff754892679b171c4595cf65b |
| Failed original MR dynamic 2 | 46715667363 | 15522074998 | 687e7233338345e326b6cd69434699c5cb8b22a32e7343bc8b82db01a767902e |

Repair additionally binds A120 prior Zstd archive 15515003923 (e1693fbeab0834c566e402e1456d724fc9fe9e1e8b2b0c8825557524031c2bdc), independently audited by A123, and compares actual archived executable and linked dependency bytes with the repaired archive. Confirm the original failure rejected v1.6.0 before benchmark sessions and the successful repair used the pinned v1.5.7 executable and identical dependency closure.

## Independent audit contract

Adapt A131 verifier at 3b589035210d52d633f893d5ad0ac14036396135 and preserve the A104 estimator and exact A129 frozen reference lock. Verify actual compressed wires, ELF identities and dependency closure, frozen reference version receipts, exact fixture modes and process receipts, every completed paired session (including identity, nulls, estimator and declared gates), all observed RSS samples and computed resource eligibility. Reconstruct byte-first, decode-first and conditional encode phase coverage; verify every crossing including false and invalid outcomes. Never execute archived binaries. Preserve partial evidence. No new scientific runs, changed thresholds, local computational validation, production merges or generalized claims. This is archive reconciliation, not native replay, complete deployment capability or genuine transfer.

## Execution

Four manual standard public Ubuntu 24.04 jobs, max 15 minutes, fail-fast false, immutable campaign/auditor/lock refs and always-upload evidence. Workflow registration must succeed before dispatch. A 404 on workflow registration is a blocker, not a successful validation.
