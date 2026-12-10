#!/usr/bin/env python3
"""Q4b stage-attribution diagnostic driver (decision-only; no candidate claims).

Fetches Silesia dickens/webster from the pinned mirror (size+MD5 fail-closed
vs tools/bench_ratio.py manifest), encodes with the aux BWT backend, then
decodes >=7 reps with the ANVIL_STAGE_PROFILE binary under taskset and parses
STAGE_PROFILE counters. Shares = per-rep stage_ns / total_ns, median per file.
Frozen decision rule (Q4B-STAGE-PREREG): a stage >=50% on BOTH Silesia files
selects that follow-on lane; diffuse/mixed/CV-blocked stops or blocks.
"""
import argparse
import hashlib
import json
import re
import statistics
import subprocess
import sys
import zipfile
from pathlib import Path

SILESIA_BASE = "https://raw.githubusercontent.com/MiloszKrajewski/SilesiaCorpus/master/{name}.zip"
FILES = ["dickens", "webster"]
REPS = 7
WARMUPS = 1
DECISION_SHARE = 0.50
CV_GATE = 0.15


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
        raise SystemExit(f"silesia pin for {name} not found in bench_ratio.py (fail closed)")
    return int(m.group(1)), m.group(2)


def robust_cv(xs):
    med = statistics.median(xs)
    mad = statistics.median([abs(x - med) for x in xs])
    return (1.4826 * mad / med) if med else float("inf")


def parse_stage(stderr: str):
    m = re.search(r"STAGE_PROFILE index_ns=(\d+) post_ns=(\d+) lf_ns=(\d+) total_ns=(\d+) calls=(\d+)",
                  stderr or "")
    if not m:
        return None
    return {"index_ns": int(m.group(1)), "post_ns": int(m.group(2)),
            "lf_ns": int(m.group(3)), "total_ns": int(m.group(4)), "calls": int(m.group(5))}


def self_test() -> int:
    s = parse_stage("noise STAGE_PROFILE index_ns=10 post_ns=20 lf_ns=60 total_ns=100 calls=3 tail")
    assert s == {"index_ns": 10, "post_ns": 20, "lf_ns": 60, "total_ns": 100, "calls": 3}
    assert parse_stage("nothing") is None
    print("q4b_run self-test: PASS (stage-line parsing; no codec timing)")
    return 0


def fetch_silesia(repo: Path, work: Path, name: str) -> Path:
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
        raise SystemExit(f"{name}: size/MD5 pin mismatch got {len(data)}/{md5_file(out)} "
                         f"want {want_size}/{want_md5} (fail closed)")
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
    shares_by_stage = {"index": [], "post": [], "lf": []}
    blocked = False
    for name in FILES:
        src = fetch_silesia(repo, work, name)
        src_hash = sha256_file(src)
        comp = work / f"{name}.aux.anv"
        cp = subprocess.run([args.anvil, "c", str(src), str(comp), "--parse=ratio",
                             "--ratio-backend=bwt", "--bwt-aux=on", "--quiet"],
                            capture_output=True, text=True)
        if cp.returncode != 0:
            raise SystemExit(f"encode failed for {name}: {(cp.stderr or '')[-300:]} (fail closed)")
        reps = []
        for i in range(WARMUPS + REPS):
            dec = work / f"{name}.dec.out"
            cp = subprocess.run(["taskset", "-c", "0", args.anvil, "d", str(comp), str(dec), "--quiet"],
                                capture_output=True, text=True)
            st = parse_stage(cp.stderr)
            ok = cp.returncode == 0 and dec.exists() and sha256_file(dec) == src_hash and st is not None
            total = st["total_ns"] if st else 0
            idx = (st["index_ns"] / total) if st and total else 0.0
            post = (st["post_ns"] / total) if st and total else 0.0
            lf = (st["lf_ns"] / total) if st and total else 0.0
            reps.append({"warmup": i < WARMUPS, "ok": bool(ok), "stage": st,
                         "share_index": idx, "share_post": post, "share_lf": lf,
                         "share_residual": max(0.0, 1.0 - idx - post - lf)})
        timed = [r for r in reps if not r["warmup"]]
        med = {"index": statistics.median([r["share_index"] for r in timed]),
               "post": statistics.median([r["share_post"] for r in timed]),
               "lf": statistics.median([r["share_lf"] for r in timed])}
        for k in shares_by_stage:
            shares_by_stage[k].append(med[k])
        totals = [r["stage"]["total_ns"] for r in timed if r["stage"]]
        cv = robust_cv(totals) if totals else float("inf")
        file_blocked = cv > CV_GATE or not all(r["ok"] for r in timed)
        blocked = blocked or file_blocked
        files[name] = {"source_bytes": src.stat().st_size, "sha256": src_hash,
                       "encoded_bytes": comp.stat().st_size, "median_shares": med,
                       "total_ns_cv": cv, "blocked": file_blocked, "reps": reps}
        print(f"{name}: shares={ {k: round(v,3) for k,v in med.items()} } cv={cv:.3f} blocked={file_blocked}")
    if blocked:
        verdict = "BLOCKED_INFRA"
        lane = "none (inconclusive; no follow-on)"
    else:
        lane = "none (diffuse; archival-decode NO-GO)"
        for stage in ("index", "post", "lf"):
            if all(s >= DECISION_SHARE for s in shares_by_stage[stage]):
                verdict = "STAGE_DOMINANT"
                lane = stage
                break
        else:
            verdict = "DIFFUSE_NO_GO"
    out = {"verdict": verdict, "dominant_stage": lane,
           "decision_rule": "stage >=50% median share on BOTH silesia files selects that lane; diffuse => archival-decode NO-GO; CV>15% or roundtrip fail => BLOCKED_INFRA",
           "files": files,
           "note": "Diagnostic only (Q4b). No candidate PASS/frontier claim. Consumed corpora only; sealed I-P untouched."}
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({"verdict": verdict, "dominant_stage": lane}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
