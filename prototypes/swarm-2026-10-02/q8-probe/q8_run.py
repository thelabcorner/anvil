#!/usr/bin/env python3
"""Q8 E19-1 probe runner: decode each ceiling probe under a 2 GiB address-space
rlimit and 60 s wall clock; record input, declared total, produced (with its
evidence label), peak RSS (children cumulative max), wall time, exit class.
Evaluates the frozen K1-K4/P1 thresholds from Q8-PROBE-PREREG-2026-12-10.md.
Runs only inside the manual GitHub Actions workflow.
"""
import argparse
import json
import resource
import subprocess
import sys
import time
from pathlib import Path

RLIMIT_AS = 2 << 30  # 2 GiB
TIMEOUT_S = 60


def limit_as():
    resource.setrlimit(resource.RLIMIT_AS, (RLIMIT_AS, RLIMIT_AS))


def run_one(anvil: str, probe: Path, out_path: Path):
    before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    t0 = time.monotonic()
    exit_class = "CLEAN"
    stderr = ""
    rc = None
    try:
        cp = subprocess.run(
            [anvil, "d", str(probe), str(out_path), "--quiet"],
            capture_output=True, text=True, timeout=TIMEOUT_S, preexec_fn=limit_as,
        )
        rc = cp.returncode
        stderr = (cp.stderr or "")[-2000:]
        if rc == 0:
            exit_class = "CLEAN"
        elif rc < 0:
            exit_class = f"SIGNALED_{-rc}"
        elif "truncated" in stderr:
            exit_class = "TRUNCATED_AFTER_BLOCKS"
        elif "bad_alloc" in stderr or "std::bad_alloc" in stderr or "Cannot allocate" in stderr:
            exit_class = "OOM"
        else:
            exit_class = "CLEAN_REJECT"
    except subprocess.TimeoutExpired:
        exit_class = "TIMEOUT"
    wall = time.monotonic() - t0
    after = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    rss_kib = after  # Linux ru_maxrss is KiB; cumulative child max (labelled in output)
    produced_file = out_path.stat().st_size if out_path.exists() else 0
    if out_path.exists():
        out_path.unlink()
    return {
        "exit_class": exit_class,
        "returncode": rc,
        "wall_seconds": round(wall, 3),
        "peak_rss_kib_children_cummax": int(rss_kib),
        "rss_before_kib": int(before),
        "output_file_bytes_if_clean": produced_file,
        "stderr_tail": stderr.strip()[-500:],
    }


def evaluate(results):
    by_name = {r["name"]: r for r in results}
    verdicts = {}
    p64 = by_name.get("p64k", {})
    k1 = bool(
        p64.get("input_bytes", 1 << 60) <= 64 * 1024
        and p64.get("produced", 0) >= (1 << 30)
        and p64.get("produced_evidence") == "CONSTRUCTED_CRC_VALID_BLOCKS"
    )
    verdicts["K1_slack_confirmed"] = k1
    k2 = any(r.get("peak_rss_kib_children_cummax", 0) > 2 * 1024 * 1024 or r["run"]["exit_class"] == "OOM"
             for r in results)
    verdicts["K2_memory_exposure"] = bool(k2)
    p8 = by_name.get("p8m", {})
    verdicts["K3_projection_retracts"] = bool(
        p8.get("produced_evidence") == "CONSTRUCTED_CRC_VALID_BLOCKS"
        and p8.get("produced", 0) < (8 << 30)
    )
    inconclusive = any(r["run"]["exit_class"] in ("TIMEOUT", "OOM") or r.get("produced_evidence") != "CONSTRUCTED_CRC_VALID_BLOCKS"
                       for r in results)
    verdicts["K4_blocked_infra_for_inconclusive_legs"] = bool(inconclusive)
    verdicts["P1_ceiling_pilot_earned"] = bool(k1 and k2)
    verdicts["overall"] = (
        "BLOCKED_INFRA" if verdicts["K4_blocked_infra_for_inconclusive_legs"] and not k1
        else "SLACK_CONFIRMED" if k1 else "INCONCLUSIVE"
    )
    return verdicts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--anvil", required=True)
    ap.add_argument("--probes", required=True, help="probes.json from q8_generate.py")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    spec = json.loads(Path(args.probes).read_text())
    results = []
    for e in spec["probes"]:
        probe = Path(args.probes).parent / e["probe"]
        run = run_one(args.anvil, probe, Path(args.probes).parent / (e["name"] + ".out"))
        if run["exit_class"] == "TRUNCATED_AFTER_BLOCKS":
            produced, evidence = e["produced_constructed"], "CONSTRUCTED_CRC_VALID_BLOCKS"
        elif run["exit_class"] == "CLEAN":
            produced, evidence = e["declared_total"], "CLEAN_DECODE"
        else:
            produced, evidence = 0, "UNKNOWN_PARTIAL"
        row = {
            "name": e["name"],
            "input_bytes": e["input_bytes"],
            "declared_total": e["declared_total"],
            "produced": produced,
            "produced_evidence": evidence,
            "produced_constructed": e["produced_constructed"],
            "run": run,
        }
        results.append(row)
        print(f"{e['name']}: class={run['exit_class']} wall={run['wall_seconds']}s "
              f"rss_cummax_kib={run['peak_rss_kib_children_cummax']} produced={produced} ({evidence})")
    verdicts = evaluate(results)
    out = {"results": results, "verdicts": verdicts,
           "limits": {"rlimit_as_bytes": RLIMIT_AS, "timeout_seconds": TIMEOUT_S}}
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(verdicts, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
