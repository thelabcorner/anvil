#!/usr/bin/env python3
"""Build the Gate B real-corpus lock from tracked pins (zero codec, zero sealed access).

Inputs are tracked evidence only:
- tests/corpus/CHECKSUMS.txt (24 subjects: name, SHA-256, size);
- the per-subject re-acquisition attempt record (PR #74,
  docs/swarm-2026-10-02/GATEB-REACQUISITION-RECORD-2026-12-10.md), which
  byte-verified 16/24 subjects and itemized the remaining 8;
- tools/gha_fetch_corpus.py pins (Silesia-12 + enwik8 size/MD5 + public URLs).

Output: deterministic JSON lock classifying every subject as
tracked | regenerable | not-retrievable-verified, plus fetchable-pinned
public corpora. The lock authorizes staging/verification only; it does not
make the original Q1a graph promotion-authoritative.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gha_fetch_corpus import ENWIK8, ENWIK8_URL, SILESIA, SILESIA_BASE  # noqa: E402

REGENERABLE = {
    "synth-columnar-align.bin": "tests/make_synth_corpus.py (seeded deterministic generator)",
    "synth-drift-stride.bin": "tests/make_synth_corpus.py (seeded deterministic generator)",
    "synth-telemetry-f64.bin": "tests/make_synth_corpus.py (seeded deterministic generator)",
}

NOT_RETRIEVABLE = {
    "anvil.exe": "Windows build output; no canonical public byte source; CHECKSUMS drift note records old-hash bench bytes unrecoverable",
    "anvil_bench.exe": "Windows build output; no canonical public byte source; CHECKSUMS drift note records old-hash bench bytes unrecoverable",
    "pe-git.exe": "Windows system binary; no pinned byte-exact public source tracked in repo",
    "pe-ninja.exe": "Windows system binary; no pinned byte-exact public source tracked in repo",
    "pe-notepad.exe": "Windows system binary; no pinned byte-exact public source tracked in repo",
    "pe-python.exe": "Windows system binary; no pinned byte-exact public source tracked in repo",
    "pe-where.exe": "Windows system binary; no pinned byte-exact public source tracked in repo",
    "pe-winver.exe": "Windows system binary; no pinned byte-exact public source tracked in repo",
}


def parse_checksums(path: Path) -> list[dict]:
    subjects = []
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 3 and len(parts[0]) == 64:
            subjects.append({"name": parts[2], "sha256": parts[0], "size": int(parts[1])})
    return subjects


def build_lock(repo_root: Path) -> dict:
    corpus = repo_root / "tests" / "corpus"
    entries = []
    for s in parse_checksums(corpus / "CHECKSUMS.txt"):
        name = s["name"]
        if (corpus / name).exists():
            cls, evidence = "tracked", "present in checkout; verify SHA-256 vs CHECKSUMS"
        elif name in REGENERABLE:
            cls, evidence = "regenerable", REGENERABLE[name]
        elif name in NOT_RETRIEVABLE:
            cls, evidence = "not-retrievable-verified", NOT_RETRIEVABLE[name]
        else:
            raise RuntimeError(f"unclassified CHECKSUMS subject: {name} (fail closed)")
        entries.append({**s, "class": cls, "evidence": evidence})

    fetchable = []
    for name, (size, md5) in sorted(SILESIA.items()):
        fetchable.append({
            "name": f"silesia/{name}", "size": size, "md5": md5,
            "url": SILESIA_BASE.format(name=name), "class": "fetchable-pinned",
            "evidence": "tools/gha_fetch_corpus.py SILESIA manifest (MiloszKrajewski/SilesiaCorpus mirror)",
        })
    for name, (size, md5) in sorted(ENWIK8.items()):
        fetchable.append({
            "name": name, "size": size, "md5": md5, "url": ENWIK8_URL,
            "class": "fetchable-pinned",
            "evidence": "tools/gha_fetch_corpus.py ENWIK8 manifest (mattmahoney.net/dc/enwik8.zip)",
        })

    counts: dict[str, int] = {}
    for e in entries:
        counts[e["class"]] = counts.get(e["class"], 0) + 1
    return {
        "schema_version": 1,
        "purpose": "Gate B real-corpus staging lock (staging/verification only; not promotion authority)",
        "promotion_authoritative": False,
        "source_checksums": "tests/corpus/CHECKSUMS.txt",
        "attempt_record": "docs/swarm-2026-10-02/GATEB-REACQUISITION-RECORD-2026-12-10.md (PR #74)",
        "gateb_locked_families": "AITDCC 2026 Testing I-P sealed (docs/swarm-2026-10-02/GATEB-ACQUISITION-LOCK.json); untouched by this lock",
        "subject_counts": counts,
        "fetchable_pinned_count": len(fetchable),
        "subjects": entries,
        "fetchable_pinned": fetchable,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", type=Path, default=Path.cwd())
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    lock = build_lock(args.repo_root.resolve())
    text = json.dumps(lock, indent=2, sort_keys=True) + "\n"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(text.encode())  # bytes: no CRLF translation drift
    sha = hashlib.sha256(text.encode()).hexdigest()
    print(f"wrote {args.out} sha256={sha}")
    print(f"subjects={lock['subject_counts']} fetchable_pinned={lock['fetchable_pinned_count']}")


if __name__ == "__main__":
    main()
