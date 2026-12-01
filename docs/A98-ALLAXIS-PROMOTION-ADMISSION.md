# A98 — all-axis promotion admission (not a performance result)

The existing draft PR #23 secondary validator is scoped to one file/run but accepts a single RSS vector and does not distinguish separate matrix jobs or rerun attempts. The A98 schema is intentionally separate and leaves previous scientific contracts unchanged. The original strict Pareto objective requires BOTH encode and decode memory, complete charged wire and decoder distribution footprint, separately paired elapsed-time ratios, exact reconstruction, compatibility/safety and streaming/access capability evidence. A speedup against another ANVIL version cannot establish external dominance.

## Frozen initial comparator set

`tests/reference-locks/a98-high-ratio-v1.json` was committed at b56ea8cb2028a07f4272f6676e12588f215f765c before any future A98 comparative measurements. It preserves the actual high-ratio reference modes and versions seen in A92 reference-versions.txt: pinned repo Brotli q11/lw30 helper (library package 1.1.0-2ubuntu0.1), xz 5.4.5 -9e single thread, zstd 1.5.7 -19. This is a fixed three-mode reference floor, NOT a complete mainstream reference frontier. Actual tool binaries, shared libraries, version verification and provenance still must be recorded independently; unavailable versions fail closed. The legacy verifier remains untouched and the existing drafts remain unmerged.

## Schema 2 declaration contract

- Scope: exact run ID, attempt, job ID, input SHA-256/size, file, candidate commit, runner provenance and benchmark protocol hashes. Every arm and RSS/timing/null record identifies that exact job and source.
- Arms: exactly candidate ANVIL and the three named locked references, exact operating point/reference spec, actual full wire SHA-256/length, original reconstruction SHA, encoder/decoder executable identity, full charged decoder distribution manifest, build/command evidence hashes, raw hard-gate and capability evidence hashes.
- Both encode and decode RSS require at least three separate process peak observations and separate raw evidence identities. Observed max(candidate) <= min(reference) required for memory nonregression; overlap remains inconclusive.
- Each reference needs separate encode/decode paired comparison, 9 or 13 pairs, valid pre and post nulls of the same count, separate raw evidence hashes, exact respective input and output hashes for both arms. Cross-codec encoding outputs will normally differ; candidate and reference must each match their own frozen wire. The current A70 single-output-hash capture cannot establish this cross-codec encode contract without a new independently verified per-arm extension. Do not use one hash to validate distinct codec wires.
- Upper time CI <= 1 required, lower > 1 indicates a regression. A known regression cannot be hidden by unrelated missing evidence. Do not relax the threshold to the old 2x gate.
- Positive result is **DECLARED_SCOPE_ELIGIBLE_FOR_INDEPENDENT_AUDIT** only. Hash strings and booleans do not authenticate artifacts, prove the declared reference options were used, establish multiple-testing guarantees, or certify resource/format claims. Independent raw archive/command reconciliation, actual output checks, frozen source-family holdouts, multiple jobs and the full reference frontier remain necessary. This validator does not produce any benchmark data.
- CLI checks the separately supplied reference lock SHA against actual bytes. In the real evaluator that SHA must be derived from the independently pinned lock commit, not self-supplied by a candidate. Exit 0 admits the declaration for audit; 1 rejects or marks incomplete; 2 is invalid contract.

Hosted scalar tests only. No new performance job, no local tests, no modification of active A97, no integration or Pareto claim.
