#!/usr/bin/env python3
"""SS12 packet S2 acquisition: fresh OPEN structured pair-set subjects.

Downloads commit-pinned public tarballs (mledoze/countries, lerocha/chinook-database),
selects the packet-named subjects, asserts frozen distinct>=2 from bytes
(patched derive_record_set), screens independence vs CHECKSUMS-24 + Silesia/
enwik8 pins + locked-subject hash set, and writes SS12-LOCK.json. Hash-lock
only: zero codec evaluations, zero sealed access. Any failed assertion is
recorded FAIL and the run exits nonzero (report always written).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gha_fetch_corpus import ENWIK8, SILESIA  # noqa: E402

COUNTRIES_URL = "https://codeload.github.com/mledoze/countries/tar.gz/5d15c0ff8c87ef2f1f8e944093522d4b2de2dd5b"
CHINOOK_URL = "https://codeload.github.com/lerocha/chinook-database/tar.gz/7f67772503d71ba90f19283c38e93923addb43fa"
CHINOOK_SUBJECTS = [
    # ChinookData.json EXCLUDED v2: distinct=1 measured run 48738587435 (packet replacement rule)
    "ChinookDatabase/DataSources/Chinook_Sqlite.sqlite",
    "ChinookDatabase/DataSources/Chinook_Sqlite_AutoIncrementPKs.sqlite",
]


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def md5_hex(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def download(url: str, dst: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "Project-ANVIL-CI/1"})
    with urllib.request.urlopen(req, timeout=600) as src, dst.open("wb") as out:
        shutil.copyfileobj(src, out, length=1 << 20)


def load_patched(repo: Path):
    p = repo / "prototypes/swarm-2026-10-02/q1a-corpus-lock/space-bunny/q1a_corpus_lock_patched.py"
    spec = importlib.util.spec_from_file_location("q1a_patched", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_checksums(path: Path) -> dict:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) == 3 and len(parts[0]) == 64:
            out[parts[2]] = (parts[0], int(parts[1]))
    return out


def select_from_tar(archive: Path, wanted_suffixes, basename_fallback=None):
    """Yield (entry_name, bytes) for members whose path ends with a wanted suffix."""
    picked = []
    with tarfile.open(archive, "r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            for suf in wanted_suffixes:
                if member.name.endswith(suf):
                    picked.append((member.name, tf.extractfile(member).read()))
                    break
            else:
                if basename_fallback and Path(member.name).name == basename_fallback:
                    picked.append((member.name, tf.extractfile(member).read()))
    return picked


def license_evidence(archive: Path):
    ev = []
    with tarfile.open(archive, "r:gz") as tf:
        for member in tf.getmembers():
            base = Path(member.name).name.upper()
            if member.isfile() and base.startswith("LICENSE"):
                data = tf.extractfile(member).read()
                ev.append({"entry": member.name, "size": len(data), "sha256": sha256_hex(data)})
    return ev


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", type=Path, default=Path.cwd())
    ap.add_argument("--locked-hashes", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True, help="subject staging root")
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--lock-out", type=Path, required=True, help="SS12-LOCK.json output path")
    args = ap.parse_args()
    repo = args.repo_root.resolve()
    patched = load_patched(repo)
    checksums = parse_checksums(repo / "tests" / "corpus" / "CHECKSUMS.txt")
    checksum_shas = {v[0] for v in checksums.values()}
    consumed_size_md5 = {}
    for name, (size, md5) in list(SILESIA.items()) + list(ENWIK8.items()):
        consumed_size_md5.setdefault(size, set()).add(md5.lower())
    locked = json.loads(args.locked_hashes.read_text(encoding="utf-8"))
    locked_shas = set(locked["sha256_sorted"])

    args.out.mkdir(parents=True, exist_ok=True)
    subjects_out = []
    families_out = []
    failures = []

    plans = [
        ("mledoze-countries", COUNTRIES_URL, ["/countries.json"], None),  # v2: root + dist entries, both explicit subjects
        ("lerocha-chinook", CHINOOK_URL, CHINOOK_SUBJECTS, None),
    ]
    for fam_id, url, suffixes, fallback in plans:
        fam = {"id": fam_id, "url": url, "status": "", "detail": "", "license_evidence": []}
        try:
            with tempfile.TemporaryDirectory(prefix="anvil-ss12-") as td:
                archive = Path(td) / "archive.tar.gz"
                download(url, archive)
                fam["archive_size"] = archive.stat().st_size
                fam["archive_sha256"] = sha256_hex(archive.read_bytes())
                fam["license_evidence"] = license_evidence(archive)
                picked = select_from_tar(archive, suffixes, fallback)
                if not picked:
                    fam["status"] = "NOT-RETRIEVABLE"
                    fam["detail"] = "no packet-named subject entries in archive"
                    failures.append(fam_id)
                    families_out.append(fam)
                    continue
                fam["status"] = "ACQUIRED"
                for entry, blob in picked:
                    s256 = sha256_hex(blob)
                    det = patched._derive_record_set_detail(blob)
                    row = {
                        "family": fam_id,
                        "entry": entry,
                        "file": Path(entry).name,
                        "size": len(blob),
                        "sha256": s256,
                        "md5": md5_hex(blob),
                        "framing": det["framing"],
                        "record_count": det["record_count"],
                        "distinct_count": det["distinct_count"],
                        "record_set_sha256": det["record_set_sha256"],
                        "derive_error": det["error"],
                        "distinct_ge_2": det["distinct_count"] >= 2 and det["error"] is None,
                        "screen_checksum24_hit": s256 in checksum_shas,
                        "screen_consumed_size_md5_hit": md5_hex(blob) in consumed_size_md5.get(len(blob), set()),
                        "screen_locked1283_hit": s256 in locked_shas,
                    }
                    staged = args.out / f"{fam_id}__{s256[:8]}__{Path(entry).name}"
                    staged.write_bytes(blob)
                    if not row["distinct_ge_2"]:
                        failures.append(f"{fam_id}:{entry} distinct<2 or derive error")
                    if row["screen_checksum24_hit"] or row["screen_consumed_size_md5_hit"] or row["screen_locked1283_hit"]:
                        failures.append(f"{fam_id}:{entry} independence screen hit")
                    subjects_out.append(row)
        except Exception as ex:
            fam["status"] = "FETCH_FAIL"
            fam["detail"] = f"{type(ex).__name__}: {ex}"[:300]
            failures.append(fam_id)
        families_out.append(fam)

    lock_doc = {
        "schema_version": 1,
        "purpose": "SS12 OPEN structured pair-set lock (packet GATEB-SS12-PACKET-2026-12-10.md S2); subjects hash-locked before any audit/codec use",
        "promotion_authoritative": False,
        "role": "open_audit_subjects_not_heldout",
        "families": families_out,
        "subjects": subjects_out,
        "selection_rule": "distinct>=2 asserted from bytes at lock-build (frozen SS4.4 applicability, prospective)",
        "counters": {"codec_invocations": 0, "sealed_byte_reads": 0, "sealed_network_fetches": 0},
    }
    args.lock_out.parent.mkdir(parents=True, exist_ok=True)
    args.lock_out.write_text(json.dumps(lock_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    summary = {}
    for f in families_out:
        summary[f["status"]] = summary.get(f["status"], 0) + 1
    report = dict(lock_doc)
    report["summary"] = summary
    report["failures"] = failures
    report["ss12_lock_sha256"] = sha256_hex(args.lock_out.read_bytes())
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))
    print(f"subjects={len(subjects_out)} failures={failures}")
    print(f"report={args.report} sha256={sha256_hex(args.report.read_bytes())}")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
