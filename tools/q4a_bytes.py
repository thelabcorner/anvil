#!/usr/bin/env python3
"""Q4a byte-only cross-product driver (frozen in Q4A-PREMISE-ADJUDICATION).

Fetches Silesia F1 files (mozilla/sao/ooffice/samba) from the pinned mirror,
verifies size+MD5 fail-closed vs tools/bench_ratio.py manifest, encodes each
with the BWT+aux backend under the 4 existing transform combinations, and
records complete bytes + roundtrip. No timing is recorded or used.
Verdict rule (frozen): POSITIVE iff prize>0 on mozilla AND >=1 other file.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

SILESIA_BASE = "https://raw.githubusercontent.com/MiloszKrajewski/SilesiaCorpus/master/{name}.zip"
FILES = ["mozilla", "sao", "ooffice", "samba"]
ARMS = [
    ("direct", "off", "off"),
    ("ctx1", "on", "off"),
    ("lines", "off", "on"),
    ("ctx1_lines", "on", "on"),
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def md5_file(p: Path) -> str:
    h = hashlib.md5()
    h.update(p.read_bytes())
    return h.hexdigest()


def silesia_pin(repo: Path, name: str):
    src = (repo / "tools" / "bench_ratio.py").read_text()
    m = re.search(rf'"{name}":\s*\((\d+),\s*"([0-9a-f]{{32}})"\)', src)
    if not m:
        raise SystemExit(f"silesia pin for {name} not found (fail closed)")
    return int(m.group(1)), m.group(2)


def prize_verdict(prizes: dict) -> str:
    pos = [f for f, p in prizes.items() if p is not None and p > 0]
    return "Q4A_POSITIVE" if ("mozilla" in pos and len(pos) >= 2) else "Q4A_NEGATIVE"


def self_test() -> int:
    assert prize_verdict({"mozilla": 5, "sao": 3, "ooffice": -1, "samba": 0}) == "Q4A_POSITIVE"
    assert prize_verdict({"mozilla": 5, "sao": 0, "ooffice": 0, "samba": 0}) == "Q4A_NEGATIVE"
    assert prize_verdict({"mozilla": -1, "sao": 5, "ooffice": 5, "samba": 5}) == "Q4A_NEGATIVE"
    print("q4a_bytes self-test: PASS (verdict logic; no codec, no network)")
    return 0


def fetch(repo: Path, work: Path, name: str) -> Path:
    want_size, want_md5 = silesia_pin(repo, name)
    zpath = work / f"{name}.zip"
    cp = subprocess.run(["curl", "-fL", "-o", str(zpath), SILESIA_BASE.format(name=name)],
                        capture_output=True, text=True)
    if cp.returncode != 0:
        raise SystemExit(f"fetch failed for {name}: {(cp.stderr or '')[-300:]} (fail closed)")
    with zipfile.ZipFile(zpath) as zf:
        data = zf.read(name)
    out = work / name
    out.write_bytes(data)
    if len(data) != want_size or md5_file(out) != want_md5:
        raise SystemExit(f"{name}: pin mismatch got {len(data)}/{md5_file(out)} want {want_size}/{want_md5} (fail closed)")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--anvil")
    ap.add_argument("--workdir")
    ap.add_argument("--out")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not (args.anvil and args.workdir and args.out):
        ap.error("--anvil, --workdir and --out required unless --self-test")
    repo = Path(args.repo_root).resolve()
    work = Path(args.workdir)
    work.mkdir(parents=True, exist_ok=True)
    files = {}
    prizes = {}
    for name in FILES:
        src = fetch(repo, work, name)
        rec = {"source_bytes": src.stat().st_size, "sha256": sha256_file(src), "arms": {}}
        for label, ctx, lines in ARMS:
            comp = work / f"{name}.{label}.anv"
            dec = work / f"{name}.{label}.out"
            cp = subprocess.run(
                [args.anvil, "c", str(src), str(comp), "--parse=ratio", "--ratio-backend=bwt",
                 "--bwt-aux=on", f"--ratio-context={ctx}", f"--ratio-lines={lines}", "--quiet"],
                capture_output=True, text=True)
            arm = {"returncode": cp.returncode}
            if cp.returncode == 0 and comp.exists():
                arm["bytes"] = comp.stat().st_size
                cp2 = subprocess.run([args.anvil, "d", str(comp), str(dec), "--quiet"],
                                     capture_output=True, text=True)
                arm["roundtrip_ok"] = bool(cp2.returncode == 0 and dec.exists()
                                           and sha256_file(dec) == rec["sha256"])
            else:
                arm["bytes"] = None
                arm["roundtrip_ok"] = False
                arm["stderr"] = (cp.stderr or "")[-300:]
            rec["arms"][label] = arm
        direct = rec["arms"]["direct"]["bytes"]
        typed = [rec["arms"][l]["bytes"] for l in ("ctx1", "lines", "ctx1_lines")
                 if rec["arms"][l]["bytes"] is not None]
        best_typed = min(typed) if typed else None
        rec["best_typed_bytes"] = best_typed
        prizes[name] = (direct - best_typed) if (direct is not None and best_typed is not None) else None
        rec["prize_bytes"] = prizes[name]
        files[name] = rec
        print(f"{name}: direct={direct} best_typed={best_typed} prize={prizes[name]}")
    verdict = prize_verdict(prizes)
    out = {"verdict": verdict, "prizes_bytes": prizes,
           "rule": "POSITIVE iff prize>0 on mozilla AND >=1 other F1 file (direct minus best typed, complete bytes)",
           "config": "anvil c --parse=ratio --ratio-backend=bwt --bwt-aux=on --ratio-context=<on|off> --ratio-lines=<on|off> --quiet",
           "files": files,
           "note": "Byte-only discovery (Q4a). No timing/frontier/novelty claim. Consumed canonical files only; sealed I-P untouched."}
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "prizes_bytes": prizes}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
