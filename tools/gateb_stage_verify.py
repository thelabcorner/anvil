#!/usr/bin/env python3
"""Stage and hash-verify Gate B lock subjects (zero codec, zero sealed access).

- tracked: SHA-256 vs lock from the checkout (tests/corpus/<name>);
- regenerable: run the tracked deterministic generator into a temp subject
  root, then SHA-256 vs lock (proves byte-exact reproducibility on runner);
- fetchable-pinned: download the pinned public archive, extract the single
  named entry, verify size + MD5 fail-closed (tools/gha_fetch_corpus pins);
- not-retrievable-verified: recorded, never fetched, never fabricated.

Exit 0 iff every tracked/regenerable/fetchable subject MATCHes (or fetch was
explicitly skipped with --skip-fetch for local dry runs). The JSON report is
always written before exit so evidence survives failure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gha_fetch_corpus import download, extract_single, md5 as md5_of  # noqa: E402


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_hashed(path: Path, entry: dict) -> str:
    if not path.exists():
        return "ABSENT"
    if path.stat().st_size != entry["size"]:
        return "MISMATCH"
    return "MATCH" if sha256(path) == entry["sha256"] else "MISMATCH"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lock", type=Path, required=True)
    ap.add_argument("--repo-root", type=Path, default=Path.cwd())
    ap.add_argument("--out", type=Path, required=True, help="subject staging root (outside repo recommended)")
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--skip-fetch", action="store_true", help="local dry-run: record fetchable as SKIPPED")
    args = ap.parse_args()
    repo = args.repo_root.resolve()
    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)

    results: list[dict] = []
    public_fetches: list[str] = []
    hard_fail = False

    # regenerable subjects: one generator run into the staging root
    regen_names = [e["name"] for e in lock["subjects"] if e["class"] == "regenerable"]
    if regen_names:
        gen = repo / "tests" / "make_synth_corpus.py"
        cp = subprocess.run([sys.executable, str(gen), str(args.out)], capture_output=True, text=True)
        if cp.returncode != 0:
            hard_fail = True
            results.append({"step": "regenerate", "status": "GENERATOR_FAILED", "stderr_tail": cp.stderr[-500:]})

    for e in lock["subjects"]:
        name, cls = e["name"], e["class"]
        if cls == "tracked":
            status = verify_hashed(repo / "tests" / "corpus" / name, e)
            row = {"name": name, "class": cls, "status": status}
        elif cls == "regenerable":
            status = verify_hashed(args.out / name, e)
            row = {"name": name, "class": cls, "status": status}
        elif cls == "not-retrievable-verified":
            row = {"name": name, "class": cls, "status": "NOT-RETRIEVABLE-VERIFIED", "evidence": e["evidence"]}
        else:
            raise RuntimeError(f"unknown lock class {cls}")
        if row["status"] in ("MISMATCH", "ABSENT", "GENERATOR_FAILED"):
            hard_fail = True
        results.append(row)

    for e in lock["fetchable_pinned"]:
        name = e["name"]
        if args.skip_fetch:
            results.append({"name": name, "class": "fetchable-pinned", "status": "SKIPPED-LOCAL-DRYRUN"})
            continue
        dst = args.out / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        status, detail = "MATCH", ""
        try:
            with tempfile.TemporaryDirectory(prefix="anvil-gateb-stage-") as td:
                archive = Path(td) / "archive.zip"
                public_fetches.append(e["url"])
                download(e["url"], archive)
                extract_single(archive, Path(name).name, dst)
            if dst.stat().st_size != e["size"] or md5_of(dst).lower() != e["md5"].lower():
                status = "MISMATCH"
        except Exception as ex:  # recorded honestly; never fabricated as MATCH
            status, detail = "FETCH_FAIL", f"{type(ex).__name__}: {ex}"[:300]
        if status != "MATCH":
            hard_fail = True
        results.append({"name": name, "class": "fetchable-pinned", "status": status, "detail": detail})

    summary: dict[str, int] = {}
    for r in results:
        summary[r["status"]] = summary.get(r["status"], 0) + 1
    report = {
        "lock_sha256": sha256(args.lock),
        "skip_fetch": bool(args.skip_fetch),
        "summary": summary,
        "results": results,
        "counters": {
            "codec_evaluations": 0,
            "sealed_byte_accesses": 0,
            "sealed_network_fetches": 0,
            "public_fetches": public_fetches,
        },
        "promotion_authoritative": False,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))
    print(f"report={args.report} sha256={sha256(args.report)}")
    if hard_fail:
        print("STAGING_VERDICT=FAIL", file=sys.stderr)
        raise SystemExit(1)
    print("STAGING_VERDICT=PASS")


if __name__ == "__main__":
    main()
