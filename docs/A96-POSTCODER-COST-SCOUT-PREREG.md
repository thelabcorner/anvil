# A96 — C5 postcoder substitution feasibility (frozen before compute, 2026-12-01)

A92's independent profile artifact readback attributes 61–63% of forced-BWT decode instructions to inclusive AdaptiveDecModel::decode on 1 MiB prefixes. A93's exact reciprocal candidate regressed decode by 5.81–6.29% on full files; do not promote. C5 in RESEARCH_LEDGER.md is INCONCLUSIVE, not a negative experimental result. Reuse its existing evaluation-only prototype rather than ship a speculative postcoder.

## Fixed experiment
- Baseline and existing C5 prototype: 2c5eeb9e570b1e1162cbff98d29e0a978edeca92. A70 capture support: 407d84502471cf02c524862b6850f85900ffcfad. Driver: 301534b9882d3bd4e3bb77cf5a31dffdfe9e0b2c.
- Full canonical Silesia dickens, mr, osdb, x-ray, verified size/MD5 plus SHA-256. Four isolated standard Ubuntu 24.04 jobs. Discovery strata, not heldouts.
- Force direct BWT, aux on, 128 MiB cap, because C5 prototype only handles a single auxiliary BWT subblock. This is deliberately NOT the prior cap-8 production candidate. Require native baseline decode and C5 shipped-path decode to independently match original source hash.
- Existing default C5 grid, fixed 17 arms total including baseline: seven single-stream alternatives and nine fixed split-stream alternatives. Record every failure and verify complete modeled wire charge (including outer payload varint change) independently of prototype output. Prototype bodies are not production ANVIL wires.
- If no alternative has estimated complete wire bytes <= baseline, stop that file. Otherwise select exactly one smallest-byte alternative (lexical tie break); build its actual body, check body length/hash, verify original SHA-256, run nine paired decode repetitions bracketed by two A/A null sessions with frozen A70 capture. Compare shipped vs candidate inside same harness. The latter reads both baseline wire and sidecar body; thus this is a prototype signal, not production throughput, memory, compatibility, or decoder footprint evidence. Require valid nulls and upper CI <0.98 for a practical speed signal.
- No new format ID, no integration, no automatic promotion. Failure, byte regret, or an invalid null cannot establish strict Pareto. Even successful scout results require independently preregistered integration and broader all-axis reference comparison.

All computation on manual-only public-repository standard GitHub Actions runners, 25-minute cap per job, absolute 20-minute execution budget and artifact-upload reserve. Preserve completed and partial evidence. No local tests or paid runners.
