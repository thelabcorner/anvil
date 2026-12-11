#!/usr/bin/env python3
"""A70 reopening profile diagnostic (diagnostic only; no implementation).

Profiles the CURRENT aux-BWT decode path on consumed Silesia dickens/webster
with the ANVIL_STAGE_PROFILE binary, interleaved against the plain binary.
Primary predeclared candidate share (upper bound a libsais-independent
inverse could remove) = (index_ns + lf_ns) / total_ns per rep, denominator
total_ns = whole bwt_backend_decode profiled time. Post share is reported
separately and is NOT part of the primary numerator. Reopening profile
criterion: median candidate share > 0.723 AND seeded-bootstrap 95% CI lower
bound > 0.723 on BOTH files. This diagnostic tests only the profile branch
of the A70 reopening evidence; it does not implement an inverse and cannot
by itself claim a crossing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from q4b_run import FILES, fetch_silesia, parse_stage, robust_cv  # noqa: E402

REPS = 7
WARMUPS = 2
THRESHOLD = 0.723
CV_GATE = 0.15
BOOT_N = 10000
BOOT_SEED = 20261211


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def bootstrap_median_ci(xs, seed: int):
    rng = random.Random(seed)
    n = len(xs)
    medians = []
    for _ in range(BOOT_N):
        sample = [xs[rng.randrange(n)] for _ in range(n)]
        medians.append(statistics.median(sample))
    medians.sort()
    lo = medians[int(0.025 * (len(medians) - 1))]
    hi = medians[int(0.975 * (len(medians) - 1))]
    return [lo, hi]


def self_test() -> int:
    s = parse_stage("STAGE_PROFILE index_ns=1 post_ns=2 lf_ns=3 total_ns=10 calls=1")
    assert s is not None and s["total_ns"] == 10
    ci = bootstrap_median_ci([0.1 * i for i in range(1, 8)], BOOT_SEED)
    assert len(ci) == 2 and ci[0] <= ci[1]
    assert bootstrap_median_ci([0.1 * i for i in range(1, 8)], BOOT_SEED) == ci
    print("gateb_a70_profile self-test: PASS (parse + deterministic bootstrap; no codec timing)")
    return 0


def decode_once(binary: Path, comp: Path, dec_out: Path, src_hash: str, profile: bool):
    start = time.perf_counter_ns()
    cp = subprocess.run(
        ["taskset", "-c", "0", str(binary), "d", str(comp), str(dec_out), "--quiet"],
        capture_output=True, text=True,
    )
    wall_ns = time.perf_counter_ns() - start
    stage = parse_stage(cp.stderr) if profile else None
    ok = cp.returncode == 0 and dec_out.exists() and sha256_file(dec_out) == src_hash
    if profile:
        ok = ok and stage is not None
    return {"wall_ns": wall_ns, "stage": stage, "ok": bool(ok)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--anvil-profile")
    ap.add_argument("--anvil-plain")
    ap.add_argument("--workdir")
    ap.add_argument("--out")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not (args.anvil_profile and args.anvil_plain and args.workdir and args.out):
        ap.error("--anvil-profile, --anvil-plain, --workdir and --out required unless --self-test")

    repo = Path(args.repo_root).resolve()
    work = Path(args.workdir)
    work.mkdir(parents=True, exist_ok=True)
    plain_bin = Path(args.anvil_plain).resolve()
    prof_bin = Path(args.anvil_profile).resolve()

    files = {}
    sequence = 0
    blocked_any = False

    for name in FILES:
        src = fetch_silesia(repo, work, name)
        src_hash = sha256_file(src)
        comp = work / f"{name}.aux.anv"
        cp = subprocess.run(
            [str(plain_bin), "c", str(src), str(comp), "--parse=ratio",
             "--ratio-backend=bwt", "--bwt-aux=on", "--quiet"],
            capture_output=True, text=True,
        )
        if cp.returncode != 0:
            raise SystemExit(f"encode failed for {name}: {(cp.stderr or '')[-300:]} (fail closed)")
        files[name] = {
            "source_bytes": src.stat().st_size,
            "sha256": src_hash,
            "encoded_bytes": comp.stat().st_size,
            "encoded_sha256": sha256_file(comp),
            "reps": [],
            "_comp": comp,
        }

    def run_pair(rnd: int, warmup: bool):
        nonlocal sequence
        order = FILES if rnd % 2 == 0 else list(reversed(FILES))
        profile_first = (rnd % 2 == 0)
        for name in order:
            info = files[name]
            dec_out = work / f"{name}.dec.out"
            pair = {}
            kinds = [("profile", prof_bin, True), ("plain", plain_bin, False)]
            if not profile_first:
                kinds.reverse()
            for kind, binary, is_prof in kinds:
                res = decode_once(binary, info["_comp"], dec_out, info["sha256"], is_prof)
                pair[kind] = res
                pair[f"{kind}_sequence"] = sequence
                sequence += 1
            if warmup:
                continue
            stage = pair["profile"]["stage"]
            total = stage["total_ns"] if stage else 0
            idx = (stage["index_ns"] / total) if stage and total else 0.0
            post = (stage["post_ns"] / total) if stage and total else 0.0
            lf = (stage["lf_ns"] / total) if stage and total else 0.0
            candidate = idx + lf
            ok = pair["profile"]["ok"] and pair["plain"]["ok"]
            rep = {
                "round": rnd,
                "sequence_profile": pair["profile_sequence"],
                "sequence_plain": pair["plain_sequence"],
                "ok": bool(ok),
                "stage": stage,
                "wall_profile_ns": pair["profile"]["wall_ns"],
                "wall_plain_ns": pair["plain"]["wall_ns"],
                "wall_overhead_ratio": (pair["profile"]["wall_ns"] / pair["plain"]["wall_ns"]) if pair["plain"]["wall_ns"] else None,
                "share_index": idx,
                "share_post": post,
                "share_lf": lf,
                "share_candidate_index_plus_lf": candidate,
                "share_residual": max(0.0, 1.0 - idx - post - lf),
            }
            files[name]["reps"].append(rep)

    for w in range(WARMUPS):
        run_pair(w, warmup=True)
    for r in range(REPS):
        run_pair(r, warmup=False)

    for fi, name in enumerate(FILES):
        info = files[name]
        reps = info.pop("reps")
        comp = info.pop("_comp")
        cand = [r["share_candidate_index_plus_lf"] for r in reps]
        post = [r["share_post"] for r in reps]
        lf = [r["share_lf"] for r in reps]
        cand_med = statistics.median(cand)
        post_med = statistics.median(post)
        cand_ci = bootstrap_median_ci(cand, BOOT_SEED + 1000 * fi)
        post_ci = bootstrap_median_ci(post, BOOT_SEED + 1000 * fi + 1)
        totals = [r["stage"]["total_ns"] for r in reps if r["stage"]]
        walls = [r["wall_profile_ns"] for r in reps]
        cv_total = robust_cv(totals) if totals else float("inf")
        cv_wall = robust_cv(walls) if walls else float("inf")
        file_blocked = (
            cv_total > CV_GATE or cv_wall > CV_GATE
            or not all(r["ok"] for r in reps)
            or len(reps) != REPS
        )
        blocked_any = blocked_any or file_blocked
        info.update({
            "reps": reps,
            "median_candidate_index_plus_lf": cand_med,
            "candidate_bootstrap_ci95": cand_ci,
            "median_post": post_med,
            "post_bootstrap_ci95": post_ci,
            "median_lf": statistics.median(lf),
            "amdahl_cap_candidate_eliminated": (1.0 / (1.0 - cand_med)) if cand_med < 1 else None,
            "amdahl_cap_post_eliminated": (1.0 / (1.0 - post_med)) if post_med < 1 else None,
            "total_ns_cv": cv_total,
            "wall_profile_cv": cv_wall,
            "blocked": file_blocked,
            "threshold_pass": bool(cand_med > THRESHOLD and cand_ci[0] > THRESHOLD),
        })

    if blocked_any:
        verdict = "DIAGNOSTIC_BLOCKED_INFRA"
    elif all(files[n]["threshold_pass"] for n in FILES):
        verdict = "REOPEN_PROFILE_THRESHOLD_MET"
    else:
        verdict = "PROFILE_THRESHOLD_NOT_MET"

    out = {
        "verdict": verdict,
        "diagnostic": "A70 profile-only (current aux-BWT decode path; no implementation, no wire change)",
        "threshold": THRESHOLD,
        "primary_candidate_definition": "(index_ns + lf_ns) / total_ns per rep; denominator total_ns = whole bwt_backend_decode profiled time",
        "reps_scored": REPS,
        "warmups": WARMUPS,
        "bootstrap": {"seed": BOOT_SEED, "resamples": BOOT_N, "statistic": "median", "interval": "percentile 95%"},
        "cv_gate": CV_GATE,
        "files": files,
        "note": "Consumed Silesia diagnostic corpora only. No held-out/promotion/crossing claim. A profile pass would only justify preregistering an A70 scout; a fail converts to the next decision step in the amendment.",
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({
        "verdict": verdict,
        "candidate_medians": {n: files[n]["median_candidate_index_plus_lf"] for n in FILES},
        "candidate_ci95": {n: files[n]["candidate_bootstrap_ci95"] for n in FILES},
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
