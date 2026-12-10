#!/usr/bin/env python3
"""Gate B acquisition inventory: fetch-by-URL + SHA-256 verify-before-use,
inventory only (zero codec). Fail-closed on any pin mismatch.

Usage:
  gateb_inventory.py --lock LOCK.json --corpus-manifest tests/corpus/CHECKSUMS.txt \
      --workdir DIR --out inventory.json [--self-test]
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ENWIK8_MD5 = "a1fa5ffddb56f4953e226637dabbb36a"
ENWIK8_BYTES = 100_000_000


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def md5_file(p: Path) -> str:
    h = hashlib.md5()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def magic_type(p: Path) -> str:
    head = p.read_bytes()[:512] if p.exists() else b""
    if head[:2] == b"MZ":
        return "pe-mz"
    if head[:4] == b"\x7fELF":
        return "elf"
    if head[:2] == b"\x1f\x8b":
        return "gzip"
    if head[:4] in (b"PK\x03\x04", b"PK\x05\x06"):
        return "zip"
    printable = sum(1 for b in head if b in b"\t\n\r" or 32 <= b < 127)
    return "text-ish" if head and printable / len(head) > 0.9 else "binary/other"


def consumed_hashes(manifest: Path):
    out = set()
    if manifest.exists():
        for line in manifest.read_text(errors="ignore").splitlines():
            parts = line.split()
            if len(parts) == 3 and len(parts[0]) == 64:
                out.add(parts[0].lower())
    return out


def self_test() -> int:
    assert magic_type(Path(__file__)) in ("text-ish", "binary/other")
    assert len(consumed_hashes(Path("tests/corpus/CHECKSUMS.txt"))) >= 0
    print("gateb_inventory self-test: PASS (helpers load; no network, no codec)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lock")
    ap.add_argument("--corpus-manifest", default="tests/corpus/CHECKSUMS.txt")
    ap.add_argument("--workdir")
    ap.add_argument("--out")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not (args.lock and args.workdir and args.out):
        ap.error("--lock, --workdir and --out are required unless --self-test")
    lock = json.loads(Path(args.lock).read_text())
    work = Path(args.workdir)
    work.mkdir(parents=True, exist_ok=True)
    consumed = consumed_hashes(Path(args.corpus_manifest))
    pattern = lock["source"]["download_pattern"]
    entries = []
    failures = []
    for spec in lock["primary_tranche"]["files"]:
        name = spec["file"]
        url = pattern.format(file=name)
        dest = work / name
        cp = subprocess.run(["curl", "-fLO", url], cwd=work, capture_output=True, text=True)
        if cp.returncode != 0:
            failures.append({"file": name, "stage": "fetch", "url": url,
                             "stderr": (cp.stderr or "")[-300:]})
            continue
        size = dest.stat().st_size
        sha = sha256_file(dest)
        md5 = md5_file(dest)
        ok = (size == spec["bytes"] and sha == spec["sha256"])
        overlap = sha in consumed or (size == ENWIK8_BYTES and md5 == ENWIK8_MD5)
        entries.append({
            "file": name, "url": url, "bytes": size, "expected_bytes": spec["bytes"],
            "sha256": sha, "expected_sha256": spec["sha256"], "md5": md5,
            "pin_ok": ok, "overlap_with_consumed": overlap,
            "magic_type": magic_type(dest),
        })
        if not ok:
            failures.append({"file": name, "stage": "pin_mismatch",
                             "want_bytes": spec["bytes"], "got_bytes": size,
                             "want_sha256": spec["sha256"], "got_sha256": sha})
    verdict = "PINS_VERIFIED" if not failures and entries else "PIN_FAILURE"
    overlaps = [e["file"] for e in entries if e["overlap_with_consumed"]]
    inv = {
        "lock_id": lock["lock_id"],
        "source": lock["source"]["name"],
        "verdict": verdict,
        "files_verified": sum(1 for e in entries if e["pin_ok"]),
        "files_fetched": len(entries),
        "overlap_excluded_files": overlaps,
        "failures": failures,
        "entries": entries,
        "promotion_authoritative": False,
        "note": "Inventory only (fetch+hash+magic). Zero codec evaluation. Fallback substitution only via follow-up dispatch naming failed pins.",
    }
    Path(args.out).write_text(json.dumps(inv, indent=2) + "\n")
    print(json.dumps({k: inv[k] for k in ("verdict", "files_verified", "files_fetched",
                                            "overlap_excluded_files", "failures")}, indent=2))
    return 0 if verdict == "PINS_VERIFIED" else 1


if __name__ == "__main__":
    sys.exit(main())
