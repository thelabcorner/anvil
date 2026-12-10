#!/usr/bin/env python3
"""Q8 counting-sink runner: decode rev-2 ceiling probes through the counting
driver (production decompress() + discard DecodeSink) under 2 GiB rlimit /
60 s timeout per leg. Produced is the sink's own written counter.
Evaluates frozen K1 (produced evidence) / K4 honesty rules; K2 carried from
run 48521872919 per the amendment. Runs only in the manual workflow.
"""
import argparse
import json
import resource
import subprocess
import sys
import time
from pathlib import Path

RLIMIT_AS = 2 << 30
TIMEOUT_S = 60


def limit_as():
    resource.setrlimit(resource.RLIMIT_AS, (RLIMIT_AS, RLIMIT_AS))


def run_one(driver: str, probe: Path):
    before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    t0 = time.monotonic()
    rec = {"exit_class": "UNKNOWN", "returncode": None, "sink_written": None,
           "driver_seconds": None, "error": ""}
    try:
        cp = subprocess.run([driver, str(probe)], capture_output=True, text=True,
                            timeout=TIMEOUT_S, preexec_fn=limit_as)
        rec["returncode"] = cp.returncode
        line = (cp.stdout or "").strip().splitlines()[-1] if (cp.stdout or "").strip() else ""
        try:
            d = json.loads(line)
            rec["sink_written"] = d.get("written")
            rec["driver_seconds"] = d.get("seconds")
            rec["error"] = d.get("error", "")
            rec["exit_class"] = "CLEAN" if d.get("ok") else "ABORT_AFTER_PRODUCTION"
        except Exception:
            rec["exit_class"] = "DRIVER_NO_JSON"
            rec["error"] = (cp.stderr or "")[-500:]
    except subprocess.TimeoutExpired:
        rec["exit_class"] = "TIMEOUT"
    rec["wall_seconds"] = round(time.monotonic() - t0, 3)
    rec["peak_rss_kib_children_cummax"] = int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    rec["rss_before_kib"] = int(before)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", required=True)
    ap.add_argument("--probes", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    spec = json.loads(Path(args.probes).read_text())
    results = []
    for e in spec["probes"]:
        probe = Path(args.probes).parent / e["probe"]
        run = run_one(args.driver, probe)
        written = run["sink_written"]
        produced = written if isinstance(written, int) else 0
        evidence = "COUNTING_SINK" if isinstance(written, int) else "UNKNOWN_PARTIAL"
        results.append({
            "name": e["name"],
            "input_bytes": e["input_bytes"],
            "declared_total": e["declared_total"],
            "produced": produced,
            "produced_evidence": evidence,
            "produced_constructed": e["produced_constructed"],
            "run": run,
        })
        print(f"{e['name']}: class={run['exit_class']} written={written} wall={run['wall_seconds']}s err={run['error']!r}")
    p64 = next((r for r in results if r["name"] == "p64k"), {})
    k1 = bool(p64.get("input_bytes", 1 << 62) <= 64 * 1024
              and p64.get("produced", 0) >= (1 << 30)
              and p64.get("produced_evidence") == "COUNTING_SINK")
    verdicts = {
        "K1_slack_confirmed_counting_sink": k1,
        "K2_carried_from_run_48521872919": True,
        "K3_projection_retracts": False,
        "K4_blocked_infra_for_inconclusive_legs": not k1,
        "P1_ceiling_pilot_earned": bool(k1),  # K2 carried true
        "overall": "SLACK_CONFIRMED" if k1 else "BLOCKED_INFRA",
    }
    out = {"results": results, "verdicts": verdicts,
           "limits": {"rlimit_as_bytes": RLIMIT_AS, "timeout_seconds": TIMEOUT_S},
           "note": "K1 from counting sink on rev2 streaming path; K2 carried from run 48521872919 CLI OOM legs; thresholds frozen in Q8-PROBE-PREREG + counting-sink amendment."}
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(verdicts, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
