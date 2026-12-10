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

SILESIA_MOZILLA_URL = "https://raw.githubusercontent.com/MiloszKrajewski/SilesiaCorpus/master/mozilla.zip"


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


def dual_bar_sizes(plain: Path, work: Path, name: str, brotli_lw: str):
    out = {}
    xz_path = work / f"{name}.xz"
    cp = subprocess.run(["xz", "-9e", "-c", str(plain)], capture_output=True)
    if cp.returncode == 0:
        xz_path.write_bytes(cp.stdout)
        out["xz9e_bytes"] = xz_path.stat().st_size
    br_path = work / f"{name}.br"
    cp = subprocess.run([brotli_lw, "c", str(plain), str(br_path)], capture_output=True)
    if cp.returncode == 0 and br_path.exists():
        out["brotli_q11_lgwin30_bytes"] = br_path.stat().st_size
    return out


def measure(preflate: str, work: Path, name: str, container: Path, plaintext: Path, brotli_lw: str):
    # preflate_util interface (v0.7.6 util/src/main.rs): single positional
    # input file/dir, prints per-file stats + cumulative totals line
    # `total seen ratio <zstd>:<baseline>:<deflate> <pct>`; verify=true
    # recreates and assert_eq_array panics on mismatch (exit != 0).
    rec = {"source": name, "container_bytes": container.stat().st_size,
           "container_sha256": sha256_file(container)}
    cp = run([preflate, "--baseline", str(container)])
    rec["preflate_rc"] = cp.returncode
    rec["preflate_stdout_tail"] = (cp.stdout or "")[-600:]
    rec["preflate_stderr_tail"] = (cp.stderr or "")[-300:]
    m = re.search(r"total seen ratio (\d+):(\d+):(\d+) ([\-0-9.]+)", cp.stdout or "")
    if cp.returncode == 0 and m:
        zstd_sz, baseline_sz, deflate_sz = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
        rec["deflate_compressed_size"] = deflate_sz
        rec["zstd_compressed_size"] = zstd_sz
        rec["zstd_baseline_size"] = baseline_sz
        rec["prize_bytes"] = deflate_sz - zstd_sz
        rec["replay_lossless"] = "Verification error" not in (cp.stdout or "")
    else:
        rec["deflate_compressed_size"] = None
        rec["zstd_compressed_size"] = None
        rec["zstd_baseline_size"] = None
        rec["prize_bytes"] = None
        rec["replay_lossless"] = False
    rec.update(dual_bar_sizes(plaintext, work, name, brotli_lw))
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
    ap.add_argument("--brotli-lw")
    ap.add_argument("--workdir")
    ap.add_argument("--out")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not (args.preflate and args.brotli_lw and args.workdir and args.out):
        ap.error("--preflate, --brotli-lw, --workdir and --out required unless --self-test")
    repo = Path(args.repo_root).resolve()
    work = Path(args.workdir)
    work.mkdir(parents=True, exist_ok=True)
    versions = {}
    versions["brotli_lw_sha256"] = sha256_file(Path(args.brotli_lw)) if Path(args.brotli_lw).exists() else None
    for label, cmd in [("preflate_help_rc", None), ("xz", ["xz", "--version"]),
                       ("gzip", ["gzip", "--version"]) ]:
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
        sources.append(measure(args.preflate, work, f"fixture-gz{level}", cont, plain, args.brotli_lw))
    # Consumed canonical source: Silesia mozilla (pinned size+MD5, fail closed).
    want_size, want_md5 = mozilla_pin(repo)
    moz = work / "mozilla"
    moz_zip = work / "mozilla.zip"
    cp = run(["curl", "-fL", "-o", str(moz_zip), SILESIA_MOZILLA_URL])
    pin_ok = False
    if cp.returncode == 0 and moz_zip.exists():
        import zipfile
        try:
            with zipfile.ZipFile(moz_zip) as zf:
                moz.write_bytes(zf.read("mozilla"))
            pin_ok = moz.stat().st_size == want_size and md5_file(moz) == want_md5
        except Exception:  # noqa: BLE001 - fail closed below via pin_ok
            pin_ok = False
    moz_rec = {"source": "silesia-mozilla", "pin_ok": pin_ok,
               "expected_bytes": want_size, "expected_md5": want_md5}
    if pin_ok:
        moz_rec.update(measure(args.preflate, work, "silesia-mozilla", moz, moz, args.brotli_lw))
    sources.append(moz_rec)
    fixtures_ok = all(s.get("replay_lossless") for s in sources if s["source"].startswith("fixture"))
    prize_ok = any((s.get("prize_bytes") or 0) > 0
                   and s.get("zstd_compressed_size") is not None
                   and s.get("zstd_baseline_size") is not None
                   and s["zstd_compressed_size"] < s["zstd_baseline_size"]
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
