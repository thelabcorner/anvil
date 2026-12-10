#!/usr/bin/env python3
"""Sparse-fast G0.5 work oracle (decision-only scout).

Frozen by SPARSEFAST-G05-AMENDMENT-2026-12-10.md: single declared config
--parse=sparse --entropy=rans --block=262144 vs Brotli q1 on the 4 structured
dev files. 1 warmup + 3 timed reps per arm/file, taskset -c 0, medians,
geometric-mean ratios aggregated across files. STOP if geo encode >2.0x or
geo decode >2.0x vs q1. No timing/frontier claims are made from this scout.
"""
import argparse
import hashlib
import json
import math
import statistics
import subprocess
import sys
import time
from pathlib import Path

FILES = ["generated.jsonl", "generated.json", "generated.log", "generated.sqlite"]
REPS = 3
WARMUPS = 1
STOP_RATIO = 2.0


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def timed(cmd):
    t0 = time.monotonic()
    cp = subprocess.run(["taskset", "-c", "0", *cmd], capture_output=True, text=True)
    return time.monotonic() - t0, cp.returncode


def geo_mean(xs):
    return math.exp(sum(math.log(x) for x in xs) / len(xs)) if xs else None


def self_test() -> int:
    assert abs(geo_mean([1.0, 4.0]) - 2.0) < 1e-9
    assert geo_mean([1.5, 1.5]) == 1.5
    print("sparsefast_g05 self-test: PASS (geo-mean logic; no codec timing)")
    return 0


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
    enc_ratios, dec_ratios = [], []
    all_roundtrip = True
    for fname in FILES:
        src = repo / "tests" / "corpus" / fname
        src_hash = sha256_file(src)
        rec = {"source_bytes": src.stat().st_size, "sha256": src_hash}
        arms = {}
        for arm in ("cand", "ref"):
            comp = work / f"{fname}.{arm}.cmp"
            dec = work / f"{fname}.{arm}.out"
            if arm == "cand":
                enc_cmd = [args.anvil, "c", str(src), str(comp), "--parse=sparse",
                           "--entropy=rans", "--block=262144", "--quiet"]
                dec_cmd = [args.anvil, "d", str(comp), str(dec), "--quiet"]
            else:
                enc_cmd = ["brotli", "-q", "1", "-f", "-o", str(comp), str(src)]
                dec_cmd = ["brotli", "-d", "-f", "-o", str(dec), str(comp)]

            def one_round():
                ew, erc = timed(enc_cmd)
                dw, drc = timed(dec_cmd)
                ok = erc == 0 and drc == 0 and dec.exists() and sha256_file(dec) == src_hash
                return {"enc_wall": ew, "dec_wall": dw, "roundtrip_ok": bool(ok),
                        "bytes": comp.stat().st_size if comp.exists() else None}

            for _ in range(WARMUPS):
                one_round()
            reps = [one_round() for _ in range(REPS)]
            arms[arm] = {
                "enc_median": statistics.median([r["enc_wall"] for r in reps]),
                "dec_median": statistics.median([r["dec_wall"] for r in reps]),
                "bytes": reps[0]["bytes"],
                "reps": reps,
            }
            if not all(r["roundtrip_ok"] for r in reps):
                all_roundtrip = False
        rec["cand"] = arms["cand"]
        rec["ref_q1"] = arms["ref"]
        rec["enc_ratio"] = arms["cand"]["enc_median"] / arms["ref"]["enc_median"]
        rec["dec_ratio"] = arms["cand"]["dec_median"] / arms["ref"]["dec_median"]
        enc_ratios.append(rec["enc_ratio"])
        dec_ratios.append(rec["dec_ratio"])
        files[fname] = rec
        print(f"{fname}: enc_ratio={rec['enc_ratio']:.3f} dec_ratio={rec['dec_ratio']:.3f} "
              f"cand_bytes={rec['cand']['bytes']} ref_bytes={rec['ref_q1']['bytes']}")
    geo_enc = geo_mean(enc_ratios)
    geo_dec = geo_mean(dec_ratios)
    if not all_roundtrip:
        verdict = "G05_INVALID"
    elif geo_enc > STOP_RATIO or geo_dec > STOP_RATIO:
        verdict = "G05_STOP"
    else:
        verdict = "G05_PASS"
    out = {"verdict": verdict, "geo_encode_ratio": geo_enc, "geo_decode_ratio": geo_dec,
           "stop_threshold": STOP_RATIO, "reps": REPS, "warmups": WARMUPS,
           "config": "anvil c --parse=sparse --entropy=rans --block=262144 --quiet vs brotli -q 1",
           "files": files,
           "note": "Decision-only scout (G0.5). No timing/frontier claim. Dev corpora only; sealed I-P untouched."}
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "geo_encode_ratio": geo_enc,
                      "geo_decode_ratio": geo_dec}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
