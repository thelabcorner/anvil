# ANVIL — Research Evidence Index and Publication Claim Register

**As-of:** 2026-10-07. **Status:** navigation and interpretation, **not** a frozen experiment, proof of independent replication, or substitute for downloaded artifacts.
**Canonical priority:** pinned CI source + outputs → specific experiment prereg/ruling → original ledger entry → paper-style synthesis → README → historical handoffs.
**Default claim:** **0 confirmed general-purpose complete Pareto crossings** in the last frozen Class-A matrix (435 dominated, 28 degenerate, 5 unresolved of 468). R2 Gate A Q1a-XRUN **PASS** does not imply R2 Gate B corpus admission or I19 efficacy.

## Quick map — what may be cited

| ID | Experiment and location | Exact source of record | What evidence supports | What it does not support |
|---|---|---|---|---|
| H9 | I9 Silesia/enwik8 [results](anvil-i9-findings.md) | Original frozen I9 canonical ledger/corpus manifests | Selected archive-byte lead over named q11/xz configurations | Whole speed/memory frontier crossing |
| H10 | I10 BWT [results](I10-AUX-UNBWT-RESULTS.md) | Same-runner frozen I10 results | Auxiliary-index inverse BWT improves ANVIL decode for charged bytes | External-codec dominance |
| HG | I10 Grotli [G1](I10-GROTLI-G1-RESULTS.md), [G3](I10-GROTLI-G3-RESULTS.md), [G5A](I10-GROTLI-G5A-RESULTS.md), [G5B](I10-GROTLI-G5B-ORDINAL-RESULTS.md) | Experiment-specific frozen matrix and artifacts | Causal locality ordering on selected structured discovery data | Generality, G4 planner win, generic ordinal superiority |
| R2A | Q1a-XRUN | [Run 37694740386](https://github.com/thelabcorner/anvil/actions/runs/37694740386), `c93ce7b5ebff801bd0088b10a13a2cb962f7ebc3` | Attested pipeline Gate A PASS; 135/135 Q1a checks | Gate B / admissible independent Class-A corpus |
| R2A2 | Q1a-XRUN re-attestation on current main | [Run 48509226485](https://github.com/thelabcorner/anvil/actions/runs/48509226485), `2b9074248a3e9090e5fb2502dd4d0c0150c03493`, artifact **16385054944** (`sha256:074d94fcd3d5e751a00d95283211977e40f68b34c701f2ae4476f247565cc7c9`), workflow blob `2e7208cc78449d8d2b9026a922f1de11f0c18fd2` | Independently recomputed from downloaded artifacts: manifest `feaa7848…`, summary `112add22…`, 135/135, `CORPUS_BLOCKED`/`attestation_backed`, promotion_authoritative=false — Gate A re-confirmed at current HEAD (2026-12-10) | Gate B; any codec efficacy (zero-codec run). Failed run 37694602749 remains failed (0 artifacts) |
| R2Q2 | Q2 block/window parity 2x2 (byte-only) | [Run 48519807521](https://github.com/thelabcorner/anvil/actions/runs/48519807521), `3da0f0a2cb5efd8b9e97eefb5dcb12837fbc3e02`, artifact **16392100978** (GitHub-reported digest `sha256:b89b84e7…`), workflow blob `8d04443b5396398f3c154a2d9242cdd88bdcf889` | G-S PASS 55/55; `PARITY-GEOMETRY-REPORTED`; contrasts.json SHA-256 `4e53968d8b96624df02de2ab8c85e4372c307acc5b4a4e4d7073785174f8f8f8` recomputed locally, identical across runs 48517260619/48519807521; stratum-A geometry gate-ON +0.159%, gate-OFF -8.399%; D_ref WITHHELD | Timing/frontier/promotion evidence (byte-only by preregistration); failed precursor runs 48511308688/48515093261/48515724745/48517260619 remain failed runs with retained artifacts |
| R2Q8 | Q8 declared-total probe E19-1/E19-2 | [Run 48521872919](https://github.com/thelabcorner/anvil/actions/runs/48521872919), `a85869808f42c8746bbe83a17f23196ca9f1276c`, artifact **16393376158** (GitHub-reported digest `sha256:7c6cb12f…`), workflow blob `6027c04140d7162243dd86235265cc8da8fd8058` | q8-results.json SHA-256 `20628f1e2a372f5d7feb658be83ff163e6d8882b3a8e8b43b8425998592a00c3`, zz-results.txt `74672837e0f5c47be54c699d8020e12d9c3a7c378e30ec715304092488992f15` (recomputed locally); ceiling totals accepted then OOM legs; verdicts K1=false/K2=true/K3=false/K4=true overall BLOCKED_INFRA; zz cur Z2 aliases Z1, Z3 UBSan signed-overflow (standalone replication) | Any frontier/novelty claim (security infrastructure only); K1 produced>=1GiB not evidenced via CLI sink |
| R2Q8C | Q8 counting-sink iteration (amendment) | [Run 48526078128](https://github.com/thelabcorner/anvil/actions/runs/48526078128), `84b8f5a1a6ba47d899d594a153c0d626c08ec463` | q8c-results.json SHA-256 `845d02561b5f2259d378d5eae7f3092fc5f046b65f345135a39fe218c812d267` (recomputed locally); rev2 streaming counting sink: p64k 50,341 B in -> 1,073,790,976 B produced COUNTING_SINK, K1=true; K2 carried from R2Q8; overall SLACK_CONFIRMED under frozen amendment | Any frontier/novelty claim (security only); declared ceiling itself not reached (EOF truncation after encoder blocks); rev1 CLI whole-buffer leg remains R2Q8 evidence |
| R2GB1 | Gate B AITDCC acquisition verification (fetch+hash+inventory only) | [Run 48528150259](https://github.com/thelabcorner/anvil/actions/runs/48528150259), `dd9011f0e9692675c162d6708319e71eb0768999`, artifact **16398446920** (GitHub-reported digest `sha256:f88a70e1…`) | inventory.json SHA-256 `6c87b9dc94936baf505e7a5ea023ec4c3a6d270f809e595970790f2b9684d2c1` recomputed locally; verdict PINS_VERIFIED 8/8 Testing I-P files (25,153,011 B), overlap_excluded_files=[]; lock merged before use (PR #41, `b8da3244…`); failed precursor run 48527738070 (argparse) remains failed, fixed by PR #42 | Gate B pass / promotion_authoritative=false; original 24-object Q1a graph remains attestation_backed (subjects absent); zero codec evaluation on families |
| R2GB2 | Gate B adjudication (scoped pass) | PR #44 merge `ce5537f5b0a5de581142e45e78ccfd6b192e4885`, doc blob `ba932102605291c15fd9d27ce3ad52ac370ca670` | Bounded Q1a staging attempt frozen attestation_backed/CORPUS_BLOCKED; containment empty vs CHECKSUMS-24/Silesia-12/enwik8/V1-size (recomputed); family coverage I-P complete; verdict PASSED-FOR-NEW-FAMILIES scoped promotion_authoritative=true to locked I-P only | Original-graph promotion; any codec evaluation (none run) |
| R2Q7P | Q7 preregistration (conditional candidate) | PR #45 merge `27821e1a2c3aaf0f5df85f2789aab5252fe154e4`, doc blob `e0c1e1b3b6324839d11d8c8b8216d07975925f17` | Adopt-class DEFLATE reconstruction; S0 oracle-first NO-GO gates, dual bars xz -9e + Brotli q11/lgwin30 `ed738e84…`, sealed_test firewall; no compute dispatched at preregistration | Any S1/S2 claim until S0 pin amendment + oracle pass |
| R2Q7S0 | Q7 S0 byte-only oracle (v4 harness) | [Run 48530788683](https://github.com/thelabcorner/anvil/actions/runs/48530788683), `f9485afd7d023cc8c8ce05b1ad9eb4e816a3bec7`, artifact **16398479502** (GitHub-reported digest `sha256:d3c82ac4…`) | s0.json SHA-256 `e463c3f9e9909778834aa4412a09ced746cb48e29ac75b87e08822bd22e3145b` recomputed locally; verdict S0_PASS by frozen v2/v4 rule: fixtures replay lossless (tool-internal verify), mozilla prize +35,395,764 B (deflate 51,220,480 -> zstd 15,824,716 < baseline 16,813,021); preflate pin `3bcd3344…` binary `0d694a70…` | Cell-escape vs whole-file dual bars NOT shown (xz 13,376,240 / brotli_lw 13,806,141 < preflate stream 15,824,716 on mozilla); no timing/frontier claim; failed precursors 48529353402/48529830536 retained failed (harness bugs, pre-data) |
| R2Q7X | Q7 S1/S2-design adjudication (NO-GO) | Runs 48529353402/48529830536 (failed, harness) + 48530788683 (S0_PASS vs tool baseline) | Dual-bar cell verdict: preflate stream loses to whole-file xz -9e and Brotli q11/lgwin30 on every measured source (mozilla 15,824,716 vs 13,376,240/13,806,141 B; fixtures 338 vs Brotli 78 B); S1 external-replay protocol frozen but NOT dispatched (cannot change byte ordering); Q7 STOPPED at design, no S1/S2/I-P spend | Any Q7 revival without fresh preregistration + new measured prize vs whole-task dual bars |
| R2FT0 | Fast-tier candidate selection + oracle preregistration | This PR (lineage verified 2026-12-10: OpenZL blog 2026-09-29, PivCo arXiv:2606.05765) | Novelty adjudication: no new decoder semantics (bucketed offsets/PivCo/stream-suite/sparse-copy all occupied or adjudicated infra) - adopt-class engineering only; named hypothetical cell = escape Brotli q1/q4 rectangle in (bytes, decode) plane; byte-only oracle PASS iff fast_best < Brotli q1 on >=1 structured dev file | Paired timing / sealed I-P evaluation until oracle PASS + S1 amendment |
| N16 | I16 residual fusion [adjudication](I17-I18-SOURCE-ATTESTED-EXPERIMENT-ADJUDICATION-2026-10-07.md) | [Run 37701888318](https://github.com/thelabcorner/anvil/actions/runs/37701888318), `9ca860f45d7dad1b617267372e378f18a93f2721` | Synthetic time-series AVI6 120,884 B vs q11 134,718 B | Beats q5 (q5 120,594 B); mechanism novelty |
| N17 | I17 fast profile [prereg](I17-FAST-PROFILE-PREREG-2026-10-07.md) | [Run 37701773624](https://github.com/thelabcorner/anvil/actions/runs/37701773624), `a26d770c400cd05b26195180ee4da157a8ee9c73` | Work/ratio tradeoff, synthetic 7-file results and 14 roundtrips | General-purpose domination or byte equivalence on q11-friendly inputs |
| N18a | I18 failed first run | [Run 37702906749](https://github.com/thelabcorner/anvil/actions/runs/37702906749), `40cdb8412dc4ff86c6171583a9d26f7c97c96196` | Compile-path regression / **invalid premeasurement** | Any codec efficacy |
| N18 | I18 [complete closeout](I18-BUDGET-GATED-FUSION-RESULTS-2026-10-07.md) | [Run 37703141058](https://github.com/thelabcorner/anvil/actions/runs/37703141058), `7ec50e8dadd1b3cc12d815c80007a9fcc2bfd490`, artifact **11518358032** | AVH2 19,445 B synthetic arithmetic; exact 21 roundtrips, paired speed comparisons and limited RSS | Fresh real-source efficacy, independent generality, decoder-only binary parity, statistical frontier certification |
| N19-0 | I19 Phase 0 [protocol](I19-PHASE0-FOUR-ORIGIN-SNAPSHOT-PROTOCOL-2026-10-07.md) | [Run 37704571734](https://github.com/thelabcorner/anvil/actions/runs/37704571734), `c7e423e24ab94e1156f1245c1a4a06397ef15a70`, artifact **11519365364** | Four HTTP original entity bodies acquired and SHA-verified | Immutable upstream database identity, permanent archival, holdout blindness |
| N19-0b | I19 Phase 0b [closeout](I19-PHASE0-SOURCE-ATTESTATION-CLOSEOUT-2026-10-07.md) | [Run 37704897319](https://github.com/thelabcorner/anvil/actions/runs/37704897319), `c09375511cc56f582c5147204bdaa2a2450e3e4f`, artifact **11518883939** | Four exact typed projections totalling 112,620 B; independent content audit | Parent DLY/JSON exact reconstruction, heldout validation, ANY I19 compression result |

**Artifact expiration:** I19 acquisition and semantics artifacts scheduled **2027-01-05**; preserve original bytes under independently attestable, durable custody before claiming long-term replication. Record the SHA of each archive *and internal content*, not merely the workflow UI. When a GitHub artifact metadata digest is quoted, label it as GitHub-reported rather than independently computed.

## Science vs implementation inventory

- **Main checkout:** `i10-aux-unbwt` is a legacy active research branch with substantial unrelated dirty files and build outputs; do not reset or try to merge all branches to make the latest experiment “current.” The main `src/anvil.cpp` executable is not assumed to contain AVI6/AVH2.
- **Frozen I16:** `research/anvil-i16-residual-fusion-20261007` (source at N16).
- **Frozen I17:** `research/anvil-i17-fast-profile-20261007` (source at N17).
- **I18 documentation:** `research/anvil-i18-budgeted-fusion-20261007`, research branch head reported `c943ae3`; **measured** codec source is N18, not necessarily the documentation head.
- **I19 provenance + admission tooling:** `research/anvil-i19-origin-lock-20261007`, latest audited doc/tool checkpoint `0509898` prior to this documentation campaign. Branch-local replacement of the registered `anvil-i18-budgeted-fusion.yml` is a **dispatch bridge** and must **never** be merged over canonical I18 CI.
- **Current synthesis:** [ANVIL research synthesis](ANVIL-RESEARCH-SYNTHESIS-AND-OPEN-QUESTIONS-2026-10-07.md) — narrative with methods, limits, precise hypotheses and references.
- **Experimental controls:** [remote benchmark protocol](github-actions-benchmark-protocol.md), [operational GitHub Actions guide](GITHUB-ACTIONS-BENCHMARKING.md), [I19 design](I19-REAL-NUMERIC-WORK-BUDGET-EXPERIMENT-DESIGN-2026-10-07.md), [oracle draft](I19-PHASE1-DECODER-CHEAP-RECONSTRUCTION-ORACLE-DRAFT-2026-10-07.md), [admission validator](../tools/i19_validate_efficacy_admission.py).
- **Historical experiments:** [RESEARCH_LEDGER](../RESEARCH_LEDGER.md) is append-only in spirit, [CONTEXT](CONTEXT.md) is historical, [Pareto strategy](ANVIL-PARETO-FRONTIER-RESEARCH-STRATEGY-2026-10-07.md) is ideation, [frontier composition map](ANVIL-FRONTIER-COMPOSITION-RESEARCH-MAP-2026-10-07.md) contains time-of-writing I14 intentions.
- **Copyright and source-attribution:** [I19 source closeout](I19-PHASE0-SOURCE-ATTESTATION-CLOSEOUT-2026-10-07.md), [source shortlist](I19-REAL-CORPUS-SOURCE-SHORTLIST-2026-10-07.md).

## Machine-checkable experimental identity (next release requirement)

Each future efficacy bundle should provide a single versioned machine-readable **experiment descriptor** in its artifact, with:
- `experiment_id`, `stage`, `status`, prereg commit/blob hash and immutable decision rule;
- exact code commit/tree hash and compiler/flags, linked dependency identities, runner architecture;
- source `origin_id`, publisher, release, original HTTP response SHA/size and conversion script SHA;
- typed `dtype/endian/shape/missingness`, data bytes SHA, and source-to-typed lossless reconstruction policy;
- unique split and contamination/exposure state; explicit `heldout_sealed=false` unless independently attested;
- baseline codec *version* plus window/block/frame and optimized or reference implementation identity;
- encoded format, mode, complete byte-count source, archive and decoded output hashes;
- individual raw paired timing samples, digest-observation method, workload selection, RSS method, decoder-only footprint and uncertainty;
- GitHub workflow run/attempt/jobs/artifact IDs and archive hash, retention/archival custodian, license and citation.

No claimed frontier status may be inferred solely from the descriptor, by a metadata schema validator, or from CI `success`. The descriptor must pass an independent reader-side recomputation against archived bytes.

## Reproduction sequence (lightweight developer; expensive steps only in Actions)

1. Checkout exact measured source commit; read its frozen prereg and original source-ID map. **Do not assume the latest research branch head is identical to tested source.**
2. Download the named run artifact, verify archive digest **if accessible**, internal file hashes, provenance and exact source/corpus hashes.
3. Execute the experiment-specific independent evidence auditor; distinguish whether it verifies source hashes, typed projections, roundtrips, or actual codec outcome.
4. Inspect `benchmark.tsv` / `decision.json` / raw per-repetition evidence for the original complete-wire and runtime claims. A narrative Markdown summary cannot supply missing paired samples.
5. For a rerun, use the frozen Action with matching source and dependencies; compare deterministic bytes/hashes first, then timing **within** that same run under the statistical protocol. Do not substitute cross-run MB/s.
6. Re-adjudicate based on preregistered acceptance gates, record failed attempts, contradictions and all non-wins. Protect origin splits and heldout custody.
7. Publish a versioned erratum rather than editing a signed historical result in place.

## Submission readiness checklist

| Item | Status as of this document |
|---|---|
| Historical frozen Class-A ruling | CLOSED: 0 complete crossings |
| I18 independent source / CI evidence on synthetic seven | CLOSED (discovery only) |
| I18 broad fuzz and sanitizer/malformed-wire hardening | OPEN |
| I18 matched memory + decoder-only binary/reference comparisons | OPEN |
| I19 original response hash/typed projection check | CLOSED (Phase 0/0b only) |
| I19 rights/source release attribution and immutable long-term original archival | OPEN |
| I19 unexposed independent sealed heldout and multiple discovery origins | OPEN |
| I19 preregistered typed-codec benchmark with matched execution budget | NOT RUN / BLOCKED |
| I19 independent validation and heldout efficacy | NOT RUN |
| Novel mechanism beyond crowded numerical-transform prior art | NOT ESTABLISHED |

**Internal publication stance:** write “source-attested synthetic discovery” for I18; “reproducible data preparation” for I19; **never** “world-leading lossless compression,” “general-purpose Pareto victory,” or “novel mathematical codec” without later source-controlled independent evidence.
