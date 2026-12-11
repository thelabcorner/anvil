#!/usr/bin/env python3
"""Acquire MIT-BIH numeric binary family under publisher SHA256SUMS pins.

Downloads the official SHA256SUMS.txt, verifies each named record file
(size + SHA-256 fail-closed), partitions by predeclared path-parity rule
(SCREEN iff sha256(filename)[0] even else LOCKED). Only SCREEN subjects are
staged; LOCKED subjects are hashed for custody then discarded. Zero codec
evaluations; zero sealed access.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
import urllib.request
from pathlib import Path

BASE = "https://physionet.org/files/mitdb/1.0.0/"
RECORDS = ["100.dat", "105.dat", "108.dat", "203.dat", "205.dat", "215.dat"]
EXPECTED_SIZE = 1950000


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def partition_of(name: str) -> str:
    return "SCREEN" if hashlib.sha256(name.encode()).digest()[0] % 2 == 0 else "LOCKED"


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

    subjects = []
    counts = {"SCREEN": 0, "LOCKED": 0}
    failures = []
    sums_sha = ""
    try:
        with tempfile.TemporaryDirectory(prefix="anvil-num-acq-") as td:
            sums_path = Path(td) / "SHA256SUMS.txt"
            download(BASE + "SHA256SUMS.txt", sums_path)
            sums_bytes = sums_path.read_bytes()
            sums_sha = sha256_hex(sums_bytes)
            pins = {}
            for line in sums_bytes.decode().splitlines():
                parts = line.split()
                if len(parts) == 2 and len(parts[0]) == 64:
                    pins[parts[1]] = parts[0]
            for name in RECORDS:
                fpath = Path(td) / name
                download(BASE + name, fpath)
                blob = fpath.read_bytes()
                got = sha256_hex(blob)
                part = partition_of(name)
                counts[part] += 1
                ok = (len(blob) == EXPECTED_SIZE and pins.get(name) == got)
                subjects.append({
                    "file": name, "size": len(blob), "sha256": got,
                    "publisher_pin": pins.get(name), "pin_match": ok, "partition": part,
                })
                if not ok:
                    failures.append(f"{name}: pin/size mismatch")
                elif part == "SCREEN":
                    (args.out / f"{got[:8]}__{name}").write_bytes(blob)
    except Exception as ex:
        failures.append(f"FETCH_FAIL {type(ex).__name__}: {ex}"[:300])

    subjects.sort(key=lambda s: s["file"])
    report = {
        "family": "N-MITBIH-ARF-1.0.0",
        "sums_file_sha256": sums_sha,
        "partition_rule": "SCREEN iff sha256(filename)[0] even, else LOCKED (predeclared, path-derived)",
        "status": "ACQUIRED" if not failures else "FAIL",
        "failures": failures,
        "counts": counts,
        "subjects": subjects,
        "counters": {"codec_invocations": 0, "sealed_byte_reads": 0, "sealed_network_fetches": 0,
                     "public_fetches": [BASE + "SHA256SUMS.txt"] + [BASE + n for n in RECORDS]},
        "promotion_authoritative": False,
        "note": "LOCKED subjects hashed for custody only; bytes discarded, never staged. SCREEN is explicitly not held-out evidence.",
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"status={report['status']} counts={counts} failures={failures}")
    print(f"report={args.report} sha256={sha256_hex(args.report.read_bytes())}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
