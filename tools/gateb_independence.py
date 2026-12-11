#!/usr/bin/env python3
"""Gate B independence extension over locked held-out candidate families.

Re-downloads the publisher/commmit-pinned archives (exe + data locks),
hash-verifies every subject, screens SHA-256 equality against the consumed
CHECKSUMS-24 manifest, and derives c9 record sets (frozen section-4 semantics
via tools/c9_containment.py) for structured/numeric subjects, intersecting
against record sets derived from tracked dev corpora. Zero codec evaluations;
zero sealed access. One pass per subject; sets freed after each subject.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from c9_containment import derive_record_set  # noqa: E402

# Archive SHA-256 pins recorded at acquisition (PR #82, run 48726265912
# acquire-report.json); verified fail-closed on re-download.
EXPECTED_DATA_ARCHIVE_SHA256 = {
    "S-JSONSUITE": "a29c272c1e301389d0e8a512fddf5822d9b76202ec05eebe3b79a2008341ca19",
    "S-PLOTLY-NUMERIC": "d0c41a741d48c7b696fbd445456f664e14f8f50eb778f61ac8b987ffb663d34f",
}

DEV_FILES = ["generated.json", "generated.jsonl", "generated.repeat.jsonl",
             "generated.sqlite", "generated.log", "synth-ndjson-columnar.ndjson",
             "synth-counters.log"]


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


def parse_checksums(path: Path) -> dict:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        p = line.split()
        if len(p) == 3 and len(p[0]) == 64:
            out[p[2]] = (p[0], int(p[1]))
    return out


def iter_zip_subjects(archive: Path):
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            with zf.open(info) as src:
                yield info.filename, src.read()


def iter_tar_subjects(archive: Path, exts):
    with tarfile.open(archive, "r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            if exts and not member.name.lower().endswith(exts):
                continue
            src = tf.extractfile(member)
            if src is not None:
                yield member.name, src.read()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", type=Path, default=Path.cwd())
    ap.add_argument("--exe-lock", type=Path, required=True)
    ap.add_argument("--data-lock", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()
    repo = args.repo_root.resolve()

    checksums = parse_checksums(repo / "tests" / "corpus" / "CHECKSUMS.txt")
    checksum_shas = {v[0] for v in checksums.values()}

    dev_sets: dict[str, set] = {}
    for name in DEV_FILES:
        data = (repo / "tests" / "corpus" / name).read_bytes()
        dev_sets[name] = derive_record_set(data)["record_set"]
    dev_union: set = set().union(*dev_sets.values()) if dev_sets else set()

    families_out = []
    counters = {"codec_invocations": 0, "sealed_byte_reads": 0, "sealed_network_fetches": 0,
                "public_fetches": []}
    exe_lock = json.loads(args.exe_lock.read_text(encoding="utf-8"))
    data_lock = json.loads(args.data_lock.read_text(encoding="utf-8"))

    jobs = []
    for fam in exe_lock["families"]:
        jobs.append((fam["id"], fam["url"], "zip", fam.get("sha256"), fam.get("size"), None, True))
    for fam in data_lock["families"]:
        exts = tuple(e.lower() for e in fam.get("subject_extensions", []))
        jobs.append((fam["id"], fam["url"], "tar.gz", EXPECTED_DATA_ARCHIVE_SHA256.get(fam["id"]), fam.get("expected_size"), exts, False))

    for fid, url, fmt, exp_sha, exp_size, exts, is_exe in jobs:
        counters["public_fetches"].append(url)
        fam_out = {"id": fid, "status": "", "detail": "", "subjects": 0,
                   "hash_hits": [], "record_overlaps": []}
        try:
            with tempfile.TemporaryDirectory(prefix="anvil-ind-") as td:
                archive = Path(td) / "archive"
                download(url, archive)
                got_sha = sha256_of(archive)
                fam_out["archive_sha256"] = got_sha
                fam_out["archive_size"] = archive.stat().st_size
                if exp_sha and got_sha != exp_sha:
                    fam_out["status"] = "MISMATCH"
                    fam_out["detail"] = "archive sha256 mismatch vs lock pin"
                    families_out.append(fam_out)
                    continue
                if exp_size is not None and archive.stat().st_size != exp_size:
                    fam_out["status"] = "MISMATCH"
                    fam_out["detail"] = "archive size mismatch vs lock pin"
                    families_out.append(fam_out)
                    continue
                famsubj = 0
                if fmt == "zip":
                    items = iter_zip_subjects(archive)
                else:
                    items = iter_tar_subjects(archive, exts)
                for entry, blob in items:
                    if is_exe and not entry.lower().endswith(".exe"):
                        continue
                    famsubj += 1
                    s256 = hashlib.sha256(blob).hexdigest()
                    if s256 in checksum_shas:
                        fam_out["hash_hits"].append(entry)
                    if not is_exe:
                        rset = derive_record_set(blob)["record_set"]
                        overlap = len(rset & dev_union)
                        if overlap:
                            subset_of = [n for n, ds in dev_sets.items() if rset and rset <= ds]
                            fam_out["record_overlaps"].append({
                                "entry": entry, "distinct": len(rset),
                                "overlap_with_dev_union": overlap, "subset_of": subset_of})
                        del rset
                fam_out["subjects"] = famsubj
                fam_out["status"] = "MATCH" if exp_sha else "ACQUIRED"
                if famsubj == 0:
                    fam_out["status"] = "MISMATCH"
                    fam_out["detail"] = "no subjects enumerated"
        except Exception as ex:
            fam_out["status"] = "FETCH_FAIL"
            fam_out["detail"] = f"{type(ex).__name__}: {ex}"[:300]
        families_out.append(fam_out)

    summary: dict[str, int] = {}
    for f in families_out:
        summary[f["status"]] = summary.get(f["status"], 0) + 1
    report = {
        "tool": "tools/gateb_independence.py",
        "summary": summary,
        "families": families_out,
        "dev_record_union_size": len(dev_union),
        "counters": counters,
        "promotion_authoritative": False,
        "note": "Hash-equality vs CHECKSUMS-24 + c9 record-set intersection vs tracked dev corpora. Exe subjects: hash screen only (binary). Data subjects: record-set intersection reported per subject with overlap>0.",
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))
    print(f"report={args.report} sha256={sha256_of(args.report)}")
    if any(f["status"] in ("MISMATCH", "FETCH_FAIL") for f in families_out):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
