#!/usr/bin/env python3
"""Q7 S0 byte-only oracle: DEFLATE prevalence + prize ceiling vs dual bars,
producer-known fixtures only (locked I-P contents are never opened here).
Fail-closed on pins. Zero timing claims.
Usage: q7_s0.py --preflate BIN --workdir DIR --out s0.json [--self-test]
"""
import argparse
import gzip
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

SILESIA_MOZILLA_URL = "https://raw.githubusercontent.com/MiloszKrajewski/SilesiaCorpus/master/mozilla"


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


def mozilla_pin(repo_root: Path):
    src = (repo_root / "tools" / "bench_ratio.py").read_text()
    m = re.search(r'"mozilla":\s*\((\d+),\s*"([0-9a-f]{32})"\)', src)
    if not m:
        raise SystemExit("mozilla pin not found in tools/bench_ratio.py (fail closed)")
    return int(m.group(1)), m.group(2)


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def dual_bar_sizes(plain: Path, work: Path, name: str):
    out = {}
    xz_path = work / f"{name}.xz"
    cp = subprocess.run(["xz", "-9e", "-c", str(plain)], capture_output=True)
    if cp.returncode == 0:
        xz_path.write_bytes(cp.stdout)
        out["xz9e_bytes"] = xz_path.stat().st_size
    br_path = work / f"{name}.br"
    cp = subprocess.run(["brotli", "-q", "11", "--lgwin", "30", "-c", str(plain)], capture_output=True)
    if cp.returncode == 0:
        br_path.write_bytes(cp.stdout)
        out["brotli_q11_lgwin30_bytes"] = br_path.stat().st_size
    return out


def measure(preflate: str, work: Path, name: str, container: Path, plaintext: Path):
    rec = {"source": name, "container_bytes": container.stat().st_size,
           "container_sha256": sha256_file(container)}
    out_path = work / f"{name}.preflate.gz"
    cp = run([preflate, str(container), str(out_path)])
    rec["preflate_rc"] = cp.returncode
    rec["preflate_stderr_tail"] = (cp.stderr or "")[-300:]
    if cp.returncode == 0 and out_path.exists():
        rec["preflate_bytes"] = out_path.stat().st_size
        rec["prize_bytes"] = rec["container_bytes"] - rec["preflate_bytes"]
        try:
            inflated = gzip.decompress(out_path.read_bytes())
            rec["replay_lossless"] = hashlib.sha256(inflated).hexdigest() == sha256_file(plaintext)
        except Exception as e:  # noqa: BLE001 - recorded, not hidden
            rec["replay_lossless"] = False
            rec["inflate_error"] = str(e)[:200]
    else:
        rec["preflate_bytes"] = None
        rec["prize_bytes"] = None
        rec["replay_lossless"] = False
    rec.update(dual_bar_sizes(plaintext, work, name))
    bars = [rec.get("xz9e_bytes"), rec.get("brotli_q11_lgwin30_bytes")]
    bars = [b for b in bars if b is not None]
    rec["best_dual_bar_bytes"] = min(bars) if bars else None
    return rec


def self_test() -> int:
    plain = b"hello deflate world " * 5000
    comp = gzip.compress(plain, compresslevel=9, mtime=0)
    assert gzip.decompress(comp) == plain
    assert len(comp) < len(plain)
    print("q7_s0 self-test: PASS (gzip roundtrip sanity; no network, no preflate)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preflate")
    ap.add_argument("--workdir")
    ap.add_argument("--out")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not (args.preflate and args.workdir and args.out):
        ap.error("--preflate, --workdir and --out required unless --self-test")
    repo = Path(args.repo_root).resolve()
    work = Path(args.workdir)
    work.mkdir(parents=True, exist_ok=True)
    versions = {}
    for label, cmd in [("preflate_help_rc", None), ("xz", ["xz", "--version"]),
                       ("brotli", ["brotli", "--version"]), ("gzip", ["gzip", "--version"])]:
        if cmd:
            cp = run(cmd)
            versions[label] = (cp.stdout or cp.stderr or "").strip().splitlines()[0:1]
    sources = []
    # Fixture 1+2: producer-known gzip streams over deterministic plaintext.
    plain = work / "fixture-plain.txt"
    plain.write_bytes((b"The quick brown fox jumps over the lazy dog. 0123456789\n" * 40000))
    for level in (6, 9):
        cont = work / f"fixture-gz{level}.gz"
        cont.write_bytes(gzip.compress(plain.read_bytes(), compresslevel=level, mtime=0))
        sources.append(measure(args.preflate, work, f"fixture-gz{level}", cont, plain))
    # Consumed canonical source: Silesia mozilla (pinned size+MD5, fail closed).
    want_size, want_md5 = mozilla_pin(repo)
    moz = work / "mozilla"
    cp = run(["curl", "-fL", "-o", str(moz), SILESIA_MOZILLA_URL])
    pin_ok = cp.returncode == 0 and moz.exists() and moz.stat().st_size == want_size \
        and md5_file(moz) == want_md5
    moz_rec = {"source": "silesia-mozilla", "pin_ok": pin_ok,
               "expected_bytes": want_size, "expected_md5": want_md5}
    if pin_ok:
        moz_rec.update(measure(args.preflate, work, "silesia-mozilla", moz, moz))
    sources.append(moz_rec)
    fixtures_ok = all(s.get("replay_lossless") for s in sources if s["source"].startswith("fixture"))
    prize_ok = any((s.get("prize_bytes") or 0) > 0 and s.get("preflate_bytes") is not None
                   and s.get("best_dual_bar_bytes") is not None
                   and s["preflate_bytes"] < s["best_dual_bar_bytes"]
                   for s in sources)
    verdict = "S0_PASS" if (fixtures_ok and prize_ok) else "S0_NO_GO"
    out = {"verdict": verdict, "fixtures_replay_lossless_all": fixtures_ok,
           "any_prize_beats_dual_bars": bool(prize_ok), "versions": versions,
           "sources": sources, "mozilla_pin_ok": pin_ok,
           "note": "Byte-only oracle (S0). No timing/frontier claim. Locked I-P contents not opened."}
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({k: out[k] for k in ("verdict", "fixtures_replay_lossless_all",
                                            "any_prize_beats_dual_bars", "mozilla_pin_ok")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
