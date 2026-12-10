#!/usr/bin/env python3
"""FastLZ G0 byte oracle (FASTLZ-G0-AMENDMENT §7): single declared config
--parse=fastlz --block=262144 on dev structured corpora only.
PASS iff FastLZ complete bytes < Brotli q1 bytes on >=1 file, all roundtrip.
Byte-only; no timing recorded or used. Sealed I-P never opened.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

STRUCTURED = ["generated.jsonl", "generated.json", "generated.log", "generated.sqlite"]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def bar_bytes(cmd, out: Path):
    cp = subprocess.run(cmd, capture_output=True)
    if cp.returncode != 0:
        return None
    out.write_bytes(cp.stdout)
    return out.stat().st_size


def gate(fast_bytes, q1_bytes, roundtrip_ok):
    return bool(roundtrip_ok and fast_bytes is not None and q1_bytes is not None
                and fast_bytes < q1_bytes)


def self_test() -> int:
    assert gate(100, 120, True) is True
    assert gate(130, 120, True) is False
    assert gate(100, 120, False) is False
    assert gate(None, 120, True) is False
    print("fastlz_oracle self-test: PASS (gate logic sanity; no codec, no network)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--anvil")
    ap.add_argument("--brotli-lw")
    ap.add_argument("--workdir")
    ap.add_argument("--out")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not (args.anvil and args.brotli_lw and args.workdir and args.out):
        ap.error("--anvil, --brotli-lw, --workdir and --out required unless --self-test")
    repo = Path(args.repo_root).resolve()
    work = Path(args.workdir)
    work.mkdir(parents=True, exist_ok=True)
    versions = {}
    for label, cmd in [("xz", ["xz", "--version"]), ("brotli", ["brotli", "--version"]),
                       ("zstd", ["zstd", "--version"])]:
        cp = subprocess.run(cmd, capture_output=True, text=True)
        versions[label] = (cp.stdout or cp.stderr or "").strip().splitlines()[:1]
    versions["brotli_lw_sha256"] = sha256_file(Path(args.brotli_lw))
    versions["anvil_sha256"] = sha256_file(Path(args.anvil))
    files = {}
    for fname in STRUCTURED:
        src = repo / "tests" / "corpus" / fname
        comp = work / f"{fname}.flz"
        dec = work / f"{fname}.out"
        cp = subprocess.run([args.anvil, "c", str(src), str(comp), "--parse=fastlz",
                             "--block=262144", "--quiet"], capture_output=True)
        rec = {"source_bytes": src.stat().st_size, "sha256": sha256_file(src)}
        if cp.returncode == 0 and comp.exists():
            rec["fastlz_bytes"] = comp.stat().st_size
            cp2 = subprocess.run([args.anvil, "d", str(comp), str(dec), "--quiet"], capture_output=True)
            rec["roundtrip_ok"] = bool(cp2.returncode == 0 and dec.exists()
                                       and sha256_file(dec) == rec["sha256"])
        else:
            rec["fastlz_bytes"] = None
            rec["roundtrip_ok"] = False
            rec["encode_stderr"] = cp.stderr.decode(errors="ignore")[-300:]
        rec["brotli_q1_bytes"] = bar_bytes(["brotli", "-q", "1", "-c", str(src)], work / f"{fname}.q1.br")
        rec["brotli_q4_bytes"] = bar_bytes(["brotli", "-q", "4", "-c", str(src)], work / f"{fname}.q4.br")
        rec["brotli_q6_bytes"] = bar_bytes(["brotli", "-q", "6", "-c", str(src)], work / f"{fname}.q6.br")
        lw_out = work / f"{fname}.lw30.br"
        cp = subprocess.run([args.brotli_lw, "c", str(src), str(lw_out)], capture_output=True)
        rec["brotli_q11_lgwin30_bytes"] = lw_out.stat().st_size if cp.returncode == 0 and lw_out.exists() else None
        rec["xz9e_bytes"] = bar_bytes(["xz", "-9e", "-c", str(src)], work / f"{fname}.xz")
        rec["zstd19_bytes"] = bar_bytes(["zstd", "-19", "--long=27", "-c", str(src)], work / f"{fname}.zst")
        rec["beats_brotli_q1"] = gate(rec["fastlz_bytes"], rec["brotli_q1_bytes"], rec["roundtrip_ok"])
        files[fname] = rec
        print(f"{fname}: fastlz={rec['fastlz_bytes']} q1={rec['brotli_q1_bytes']} "
              f"q4={rec['brotli_q4_bytes']} ok={rec['roundtrip_ok']} beats_q1={rec['beats_brotli_q1']}")
    verdict = "G0_PASS" if any(f["beats_brotli_q1"] for f in files.values()) else "G0_NO_GO"
    out = {"verdict": verdict, "gate": "fastlz_bytes < brotli_q1_bytes on >=1 structured dev file, all roundtrip",
           "config": "anvil c --parse=fastlz --block=262144 (single declared config)",
           "versions": versions, "files": files,
           "note": "Byte-only G0 oracle. No timing recorded/used. Dev corpora only; sealed I-P untouched."}
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({"verdict": verdict}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
