#!/usr/bin/env python3
"""Acquire replacement executable families under GATEB-EXE-LOCK pins.

Downloads each pinned public archive, verifies size + SHA-256 fail-closed,
extracts .exe entries only, and records per-executable SHA-256 (lock-before-
codec subject pins for the results PR). Zero codec evaluations; zero sealed
access. A family failure is recorded honestly and does not fabricate a pass.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dst: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "Project-ANVIL-CI/1"})
    with urllib.request.urlopen(req, timeout=300) as src, dst.open("wb") as out:
        shutil.copyfileobj(src, out, length=1 << 20)


def acquire_family(fam: dict, stage_root: Path) -> dict:
    row = {"id": fam["id"], "url": fam["url"], "expected_size": fam["size"],
           "expected_sha256": fam["sha256"], "status": "", "detail": "", "exes": []}
    fam_dir = stage_root / fam["id"]
    fam_dir.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix="anvil-exe-acq-") as td:
            archive = Path(td) / "archive.zip"
            download(fam["url"], archive)
            got_size = archive.stat().st_size
            got_sha = sha256_of(archive)
            row["archive_size"] = got_size
            row["archive_sha256"] = got_sha
            if got_size != fam["size"] or got_sha != fam["sha256"]:
                row["status"] = "MISMATCH"
                row["detail"] = "archive size/sha256 mismatch vs GATEB-EXE-LOCK pin"
                return row
            with zipfile.ZipFile(archive) as zf:
                exe_entries = [i for i in zf.infolist() if not i.is_dir() and i.filename.lower().endswith(".exe")]
                for info in exe_entries:
                    dest = fam_dir / Path(info.filename).name
                    # flatten by basename; record collisions honestly
                    if dest.exists():
                        dest = fam_dir / ("dup_" + Path(info.filename).name)
                    with zf.open(info) as src, dest.open("wb") as out:
                        shutil.copyfileobj(src, out, length=1 << 20)
                    row["exes"].append({
                        "entry": info.filename,
                        "size": dest.stat().st_size,
                        "sha256": sha256_of(dest),
                    })
            row["status"] = "MATCH" if row["exes"] else "MISMATCH"
            if not row["exes"]:
                row["detail"] = "no .exe entries in pinned archive"
    except Exception as ex:
        row["status"] = "FETCH_FAIL"
        row["detail"] = f"{type(ex).__name__}: {ex}"[:300]
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lock", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True, help="staging root for extracted .exe subjects")
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()
    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    results = [acquire_family(f, args.out) for f in lock["families"]]
    summary: dict[str, int] = {}
    for r in results:
        summary[r["status"]] = summary.get(r["status"], 0) + 1
    report = {
        "lock_sha256": sha256_of(args.lock),
        "summary": summary,
        "families": results,
        "counters": {"codec_invocations": 0, "sealed_byte_reads": 0, "sealed_network_fetches": 0,
                     "public_fetches": [f["url"] for f in lock["families"]]},
        "promotion_authoritative": False,
        "note": "Executable hashes recorded here are subject pins locked before any codec run.",
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))
    print(f"report={args.report} sha256={sha256_of(args.report)}")
    if any(r["status"] != "MATCH" for r in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
