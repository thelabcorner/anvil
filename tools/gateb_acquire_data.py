#!/usr/bin/env python3
"""Acquire Gate B structured/numeric families under GATEB-DATA-LOCK pins.

Generalizes gateb_acquire_exe.py to tar.gz archives with extension-filtered
subjects. If a family lock carries expected_sha256 it is verified fail-closed
(MATCH/MISMATCH); commit-ref-pinned families without a publisher digest get
status ACQUIRED with the archive SHA-256 recorded as the lock pin (recorded
before any codec run). Zero codec evaluations; zero sealed access.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tarfile
import tempfile
import urllib.request
from pathlib import Path


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dst: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "Project-ANVIL-CI/1"})
    with urllib.request.urlopen(req, timeout=600) as src, dst.open("wb") as out:
        shutil.copyfileobj(src, out, length=1 << 20)


def acquire_family(fam: dict, stage_root: Path) -> dict:
    row = {"id": fam["id"], "lane": fam.get("lane"), "url": fam["url"],
           "ref_commit": fam.get("ref_commit"),
           "expected_sha256": fam.get("expected_sha256"),
           "status": "", "detail": "", "subjects": []}
    fam_dir = stage_root / fam["id"]
    fam_dir.mkdir(parents=True, exist_ok=True)
    exts = tuple(e.lower() for e in fam.get("subject_extensions", []))
    try:
        with tempfile.TemporaryDirectory(prefix="anvil-data-acq-") as td:
            archive = Path(td) / "archive.tar.gz"
            download(fam["url"], archive)
            got_sha = sha256_of(archive)
            row["archive_size"] = archive.stat().st_size
            row["archive_sha256"] = got_sha
            if fam.get("expected_sha256") and got_sha != fam["expected_sha256"]:
                row["status"] = "MISMATCH"
                row["detail"] = "archive sha256 mismatch vs lock pin"
                return row
            with tarfile.open(archive, "r:gz") as tf:
                for member in tf.getmembers():
                    if not member.isfile():
                        continue
                    if exts and not member.name.lower().endswith(exts):
                        continue
                    src = tf.extractfile(member)
                    if src is None:
                        continue
                    dest = fam_dir / Path(member.name).name
                    if dest.exists():
                        dest = fam_dir / ("dup_" + Path(member.name).name)
                    with dest.open("wb") as out:
                        shutil.copyfileobj(src, out, length=1 << 20)
                    row["subjects"].append({
                        "entry": member.name,
                        "size": dest.stat().st_size,
                        "sha256": sha256_of(dest),
                    })
            if row["subjects"]:
                row["status"] = "MATCH" if fam.get("expected_sha256") else "ACQUIRED"
            else:
                row["status"] = "MISMATCH"
                row["detail"] = "no subjects matching lock extensions in archive"
    except Exception as ex:
        row["status"] = "FETCH_FAIL"
        row["detail"] = f"{type(ex).__name__}: {ex}"[:300]
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lock", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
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
        "note": "Archive SHA-256s recorded here are pins locked before any codec run; subject hashes likewise.",
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))
    print(f"report={args.report} sha256={sha256_of(args.report)}")
    if any(r["status"] in ("MISMATCH", "FETCH_FAIL") for r in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
