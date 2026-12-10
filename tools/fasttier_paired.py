#!/usr/bin/env python3
"""Fast-tier S1 paired-timing driver (design frozen in
FASTTIER-S1-AMENDMENT-2026-12-10.md). Two-arm interleaved paired reps in one
process/job: candidate = anvil --parse=shape; reference = brotli CLI q1/q4.
3 warmups/arm, >=7 interleaved reps (seeded order), taskset -c 0, RSS via
/usr/bin/time -v, output SHA verified outside timing. Raw reps retained.
Bootstrap: seeded percentile CI on geometric-mean time ratio.
"""
import argparse
import hashlib
import json
import math
import random
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

SEED = 20261210
REPS = 7
WARMUPS = 3


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def timed(cmd, binary_out: Path):
    wrapped = ["/usr/bin/time", "-v", "taskset", "-c", "0", *cmd]
    t0 = time.monotonic()
    cp = subprocess.run(wrapped, capture_output=True, text=True)
    wall = time.monotonic() - t0
    m = re.search(r"Maximum resident set size \(kbytes\)\s*:\s*(\d+)", cp.stderr or "")
    rss = int(m.group(1)) if m else None
    return {"wall": wall, "rss_kib": rss, "rc": cp.returncode,
            "bytes": binary_out.stat().st_size if binary_out.exists() else None}


def arm_commands(arm, src: Path, work: Path, tag: str, anvil: str, ref_q: int):
    comp = work / f"{tag}.cmp"
    dec = work / f"{tag}.out"
    if arm in ("cand", "candnull"):
        enc = [anvil, "c", str(src), str(comp), "--parse=shape", "--quiet"]
        dec_cmd = [anvil, "d", str(comp), str(dec), "--quiet"]
    else:
        enc = ["brotli", "-q", str(ref_q), "-f", "-o", str(comp), str(src)]
        dec_cmd = ["brotli", "-d", "-f", "-o", str(dec), str(comp)]
    return enc, dec_cmd, comp, dec


def robust_cv(xs):
    med = statistics.median(xs)
    mad = statistics.median([abs(x - med) for x in xs])
    return (1.4826 * mad / med) if med else float("inf")


def bootstrap_ci(log_ratios, seed=SEED, n=10000):
    rng = random.Random(seed)
    vals = []
    k = len(log_ratios)
    for _ in range(n):
        sample = [log_ratios[rng.randrange(k)] for _ in range(k)]
        vals.append(math.exp(sum(sample) / k))
    vals.sort()
    return vals[int(0.025 * n)], vals[int(0.975 * n)]


def axis_verdict(ci, eps):
    lo, hi = ci
    if hi < 1.0 - eps:
        return "BETTER"
    if hi <= 1.0 + eps:
        return "NO_WORSE"
    return "WORSE"


def run_pair(anvil, src, work, ref_q, label, ref_is_cand=False):
    src_hash = sha256_file(src)
    orders_rng = random.Random(SEED)
    reps = []  # each: {cand_enc, ref_enc, cand_dec, ref_dec} dicts with wall/rss/bytes
    def one(arm, tag):
        effective = "candnull" if (arm == "ref" and ref_is_cand) else arm
        enc, dec_cmd, comp, dec = arm_commands(effective, src, work, tag, anvil, ref_q)
        e = timed(enc, comp)
        d = timed(dec_cmd, dec)
        ok = dec.exists() and sha256_file(dec) == src_hash
        return {"enc_wall": e["wall"], "enc_rss_kib": e["rss_kib"], "bytes": e["bytes"],
                "dec_wall": d["wall"], "dec_rss_kib": d["rss_kib"], "roundtrip_ok": bool(ok)}
    for i in range(WARMUPS):
        one("cand", f"warm{i}-cand")
        one("ref", f"warm{i}-ref")
    order = []
    for i in range(REPS):
        pair = ["cand", "ref"] if orders_rng.random() < 0.5 else ["ref", "cand"]
        order.append(pair)
    for i, pair in enumerate(order):
        got = {}
        for arm in pair:
            got[arm] = one(arm, f"r{i}-{arm}")
        reps.append({"order": pair, **got})
    def stats_for(axis):
        lr = [math.log(r["cand"][axis] / r["ref"][axis]) for r in reps
              if r["cand"][axis] and r["ref"][axis]]
        ci = bootstrap_ci(lr) if len(lr) == REPS else (None, None)
        return {"log_ratios": lr, "geo_ratio": math.exp(sum(lr) / len(lr)) if lr else None,
                "ci95": ci,
                "cand_median": statistics.median([r["cand"][axis] for r in reps]),
                "ref_median": statistics.median([r["ref"][axis] for r in reps]),
                "cand_cv": robust_cv([r["cand"][axis] for r in reps]),
                "ref_cv": robust_cv([r["ref"][axis] for r in reps])}
    enc = stats_for("enc_wall")
    dec = stats_for("dec_wall")
    enc_rss_lr = [math.log(r["cand"]["enc_rss_kib"] / r["ref"]["enc_rss_kib"]) for r in reps
                  if r["cand"]["enc_rss_kib"] and r["ref"]["enc_rss_kib"]]
    dec_rss_lr = [math.log(r["cand"]["dec_rss_kib"] / r["ref"]["dec_rss_kib"]) for r in reps
                  if r["cand"]["dec_rss_kib"] and r["ref"]["dec_rss_kib"]]
    cand_bytes = reps[0]["cand"]["bytes"]
    ref_bytes = reps[0]["ref"]["bytes"]
    all_ok = all(r["cand"]["roundtrip_ok"] and r["ref"]["roundtrip_ok"] for r in reps)
    blocked = any(s["cand_cv"] > 0.15 or s["ref_cv"] > 0.15 for s in (enc, dec))
    return {
        "file": src.name, "ref_q": ref_q, "label": label,
        "cand_bytes": cand_bytes, "ref_bytes": ref_bytes,
        "bytes_better": cand_bytes is not None and ref_bytes is not None and cand_bytes < ref_bytes,
        "roundtrip_all_ok": all_ok, "blocked_ambient_cv": blocked,
        "enc": enc, "dec": dec,
        "enc_rss_ci95": bootstrap_ci(enc_rss_lr) if len(enc_rss_lr) == REPS else None,
        "dec_rss_ci95": bootstrap_ci(dec_rss_lr) if len(dec_rss_lr) == REPS else None,
        "reps": reps,
        "verdicts_vs_ref": {
            "enc": axis_verdict(enc["ci95"], 0.02),
            "dec": axis_verdict(dec["ci95"], 0.02),
            "dec_rss": axis_verdict(bootstrap_ci(dec_rss_lr), 0.05) if len(dec_rss_lr) == REPS else "UNKNOWN",
        },
    }


def self_test() -> int:
    lo, hi = bootstrap_ci([0.0] * 7)
    assert lo <= 1.0 <= hi
    lo, hi = bootstrap_ci([-0.5] * 7)
    assert hi < 0.98, (lo, hi)
    assert axis_verdict((0.9, 0.97), 0.02) == "BETTER"
    assert axis_verdict((0.99, 1.01), 0.02) == "NO_WORSE"
    assert axis_verdict((1.0, 1.2), 0.02) == "WORSE"
    print("fasttier_paired self-test: PASS (bootstrap + axis verdicts; no codec timing)")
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
    files = ["generated.jsonl", "generated.json", "generated.log", "generated.sqlite"]
    # A/A null first: candidate vs candidate on first file must span 1.0.
    results = {"seed": SEED, "reps": REPS, "warmups": WARMUPS, "pairs": {}}
    null_res = run_pair(args.anvil, repo / "tests/corpus" / files[0], work, 1, "aa-null", ref_is_cand=True)
    lo, hi = null_res["dec"]["ci95"]
    results["aa_null"] = {"dec_ci95": [lo, hi], "spans_1": bool(lo <= 1.0 <= hi),
                          "enc_ci95": null_res["enc"]["ci95"]}
    if not (lo <= 1.0 <= hi):
        results["verdict"] = "INVALID_NULL"
        Path(args.out).write_text(json.dumps(results, indent=2) + "\n")
        print("INVALID_NULL: A/A decode CI does not span 1.0; stopping before comparator pairs", file=sys.stderr)
        return 1
    for q in (1, 4):
        results["pairs"][f"q{q}"] = {}
        for fname in files:
            src = repo / "tests/corpus" / fname
            results["pairs"][f"q{q}"][fname] = run_pair(args.anvil, src, work, q, f"q{q}-{fname}")
    Path(args.out).write_text(json.dumps(results, indent=2) + "\n")
    print("fasttier_paired: wrote", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
