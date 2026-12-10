# Gate B Acquisition Lock — AITDCC 2026 Testing Tranche (2026-12-10)

**Status:** LOCK. Merged/frozen before any contents use for design, tuning, or evaluation. Machine-readable lock: `GATEB-ACQUISITION-LOCK.json` (same directory). Acquisition staging is ephemeral GitHub Actions runner subject-root (fetch-by-URL + SHA-256 verify-before-use, uploaded manifest; no corpus blobs committed) — no operator storage decision required.

## Source & licence basis (evidence, accessed 2026-12-10)

- Official catalog: https://aitdcc.github.io/dataset.html — per-file bytes + SHA-256 for A–P; download pattern `https://aitdcc.github.io/data/{file}`; catalog file `SHA256SUMS`.
- Reuse terms on that page: files A–P may be used for independent reproducibility studies, lossless-compression benchmarking, scientific evaluation, and commercial-validation reports, with mandatory AITDCC attribution and citation of "The 2026 Algorithmic Information Theory Data Compression Challenge" (arXiv:2606.17712); underlying third-party source terms continue to apply; no endorsement implied.
- This lock cites that page as the licence basis; inventory records must retain AITDCC attribution + paper citation in any future report using these files.

## Tranche

- **Primary (sealed_test):** Testing set I–P — hidden during competition, released for reproducibility. 8 files, 25,153,011 B total. Per-file bytes/SHA-256 pinned in the JSON lock from the official catalog.
- **Fallback (only on documented pin failure, follow-up dispatch naming the failed pin):** Training set A–H (13,136,308 B), pinned likewise. Silent substitution in the same run is forbidden; pins are never weakened.
- **Firewall:** lock merged before contents use; verification workflow is fetch+hash+inventory only (zero codec); overlap exclusion vs consumed CHECKSUMS hashes + enwik8 MD5/size + V1 size recorded per file; synthetic/dev corpora inadmissible as held-out. `promotion_authoritative=false` until Gate B passes (byte-verified c9 **and** locked families).

## c9 scope honesty

This acquisition byte-verifies the *new* staged subject root against its lock. It does not retroactively byte-verify the frozen 24-object Q1a graph (its subjects/lock/tombstone remain absent from the checkout — see `GATEB-C9-INVENTORY-2026-12-10.md`). The original graph stays `attestation_backed` until staged and computed; this lock's tree verdict is reported separately and never conflated with it.
