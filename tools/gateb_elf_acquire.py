#!/usr/bin/env python3
"""Acquire the Alpine ELF family under publisher pin; custody + partition.

Partition rule (PREDECLARED, path-derived, committed before any codec run):
SCREEN iff sha256(entry_path_utf8)[0] is even, else LOCKED. Only SCREEN
subjects are staged to --out; LOCKED subjects are hashed for custody then
their bytes are discarded (never staged, never available to the screen step).
Zero codec evaluations; zero sealed access.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import tarfile
import tempfile
import urllib.request
from pathlib import Path

ARCHIVE_URL = "https://dl-cdn.alpinelinux.org/alpine/v3.20/releases/x86_64/alpine-minirootfs-3.20.3-x86_64.tar.gz"
ARCHIVE_SIZE = 3490290
ARCHIVE_SHA256 = "d4e6fd67dcf75e40c451560ac7265166c2b72a0f38ddc9aae756a7de3d1efa0c"
PIN_EVIDENCE = "official alpine-minirootfs-3.20.3-x86_64.tar.gz.sha256 fetched 2026-12-11"


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def partition_of(entry: str) -> str:
    return "SCREEN" if hashlib.sha256(entry.encode()).digest()[0] % 2 == 0 else "LOCKED"


def download(url: str, dst: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "Project-ANVIL-CI/1"})
    with urllib.request.urlopen(req, timeout=600) as src, dst.open("wb") as out:
        shutil.copyfileobj(src, out, length=1 << 20)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True, help="SCREEN staging dir")
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    import json

    subjects = []
    counts = {"SCREEN": 0, "LOCKED": 0}
    archive_sha = ""
    status = ""
    detail = ""
    try:
        with tempfile.TemporaryDirectory(prefix="anvil-elf-acq-") as td:
            archive = Path(td) / "minirootfs.tar.gz"
            download(ARCHIVE_URL, archive)
            archive_sha = sha256_hex(archive.read_bytes())
            if archive.stat().st_size != ARCHIVE_SIZE or archive_sha != ARCHIVE_SHA256:
                status = "MISMATCH"
                detail = "archive size/sha256 mismatch vs publisher pin"
            else:
                with tarfile.open(archive, "r:gz") as tf:
                    for member in tf.getmembers():
                        if not member.isfile():
                            continue
                        src = tf.extractfile(member)
                        if src is None:
                            continue
                        head = src.read(4)
                        if head != b"\x7fELF":
                            continue
                        # custody needs full-content hash; read remainder
                        blob = head + src.read()
                        part = partition_of(member.name)
                        counts[part] += 1
                        subjects.append({
                            "entry": member.name,
                            "size": len(blob),
                            "sha256": sha256_hex(blob),
                            "partition": part,
                        })
                        if part == "SCREEN":
                            staged = args.out / f"{sha256_hex(blob)[:8]}__{Path(member.name).name}"
                            staged.write_bytes(blob)
                status = "ACQUIRED" if subjects else "NOT-RETRIEVABLE"
                if not subjects:
                    detail = "no ELF entries in pinned archive"
    except Exception as ex:
        status = "FETCH_FAIL"
        detail = f"{type(ex).__name__}: {ex}"[:300]

    subjects.sort(key=lambda s: s["entry"])
    report = {
        "family": "E-ALPINE-MINIROOTFS-3.20.3-ELF",
        "archive_url": ARCHIVE_URL,
        "archive_size": ARCHIVE_SIZE,
        "archive_sha256_expected": ARCHIVE_SHA256,
        "archive_sha256_got": archive_sha,
        "pin_evidence": PIN_EVIDENCE,
        "partition_rule": "SCREEN iff sha256(entry_path_utf8)[0] even, else LOCKED (predeclared, path-derived)",
        "status": status,
        "detail": detail,
        "counts": counts,
        "subjects": subjects,
        "counters": {"codec_invocations": 0, "sealed_byte_reads": 0, "sealed_network_fetches": 0,
                     "public_fetches": [ARCHIVE_URL]},
        "promotion_authoritative": False,
        "note": "LOCKED subjects hashed for custody only; bytes discarded, never staged. SCREEN subjects are explicitly not held-out evidence.",
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"status={status} counts={counts} failures_detail={detail}")
    print(f"report={args.report} sha256={sha256_hex(args.report.read_bytes())}")
    if status != "ACQUIRED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
