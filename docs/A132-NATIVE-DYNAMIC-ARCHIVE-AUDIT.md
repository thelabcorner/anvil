# A132 — independent A129 dynamic two-way archive reconciliation

## Scope and disposition

Continue A131's independently verified static archive reconciliation with the two completed X-ray dynamic A129 shards of run 46715667363. MR dynamic-1 and the exact-reference MR dynamic-2 repair are not yet complete at the time these archives are frozen; do not treat them as passes or replace the failed original MR dynamic-2 archive. Reconcile those separate immutable artifacts after completion.

Exact source artifact IDs and ZIP SHA-256:
- x-ray-dynamic-1: 15524434208, c0dfde5fbeded058b873e7ef4654ebf0a63f9ab81a01e4ac8b47b140ba39157f
- x-ray-dynamic-2: 15526830388, 18d353f5787506782456ba797ddbf6639d0e559ff754892679b171c4595cf65b

## Audit

Adapt A131 verifier at 3b589035210d52d633f893d5ad0ac14036396135, preserving the A104 estimator and exact A129 frozen reference lock. Verify archived actual compressed wires, ELF identities and dependency closure, frozen reference version receipts, exact fixture modes and process receipts, every completed paired session (including its identity, nulls, estimator and declared gates), all observed RSS samples and computed resource eligibility. Reconstruct byte-first, decode-first and conditional encode phase coverage rather than assuming all stock arms were timed; verify every crossing, including false and invalid outcomes. Never execute archived binaries. Preserve partial evidence. No new scientific runs, threshold changes, local computational validation, production merges or generalized claims. This is archive reconciliation, not native replay, complete deployment capability or genuine transfer.
