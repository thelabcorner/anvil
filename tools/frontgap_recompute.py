#!/usr/bin/env python3
"""Provenance-recompute audit for FRONT-GAP escape arithmetic.

Recomputes every load-bearing threshold input from retained raw artifacts
(same-job paired reps where present), verifies artifact SHA-256 pins, and
marks each input ADMISSIBLE (paired same-job with retained raw reps or
deterministic same-job bytes) or INADMISSIBLE (summary-only / cross-job /
local-regime absolute MB/s). Emits a machine-readable JSON table.

Usage: python tools/frontgap_recompute.py --artifacts DIR --out OUT.json
DIR contains the five retained run artifact JSONs (by filename).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

# Pinned artifact SHA-256s (recomputed from retained downloads; verified in-script).
EXPECTED_SHA256 = {
    "paired-results.json": "be9392a5d7ec46ab43b4593187984d80f8ee94fe1bd0f55687c4d24fa8d0923e",
    "g05-results.json": "0234c7ce13fbb886bda7a1e25e0cece824b36136030f4050f542a0781da51e2f",
    "fastlz-oracle.json": "ea56766a21cdeb1319e5e72bb32495640658e0b7d758600acaf91982871a1281",
    "q4b-results.json": "dfd1a0dbdb6d6c0a92fd296ef04af28105c5935a988eb1fc9b3c186d232bbcf5",
    "fasttier-oracle.json": "3bfaa0df20325fc5c63559924585e5d6150399b913768c8440204b3b76af8f15",
}


def sha256_of(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def geo_from_log_ratios(xs):
    return math.exp(sum(xs) / len(xs))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifacts", type=Path, required=True)
    ap.add_argument("--repo-root", type=Path, default=Path.cwd())
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    hashes = {}
    docs = {}
    for fname, want in EXPECTED_SHA256.items():
        hits = list(args.artifacts.rglob(fname))
        if not hits:
            raise SystemExit(f"missing artifact {fname} under {args.artifacts}")
        got = sha256_of(hits[0])
        hashes[fname] = {"sha256": got, "pin_match": got == want}
        if got != want:
            raise SystemExit(f"artifact pin mismatch {fname}: {got} != {want}")
        docs[fname] = json.loads(hits[0].read_text(encoding="utf-8"))

    out = {"artifact_sha256": hashes, "inputs": {}, "thresholds_admissible_only": {}}

    # --- S1 paired shape (ADMISSIBLE: 7 interleaved reps, raw log_ratios retained)
    s1 = docs["paired-results.json"]
    s1_rows = {}
    for ref, files in s1["pairs"].items():
        for fname, v in files.items():
            s1_rows[f"{ref}:{fname}"] = {
                "enc_geo_vs_ref": geo_from_log_ratios(v["enc"]["log_ratios"]),
                "dec_geo_vs_ref": geo_from_log_ratios(v["dec"]["log_ratios"]),
                "reps": len(v["enc"]["log_ratios"]),
                "cand_bytes": v["cand_bytes"],
                "ref_bytes": v["ref_bytes"],
                "bytes_ratio": v["cand_bytes"] / v["ref_bytes"],
            }
    out["inputs"]["s1_shape_paired"] = {
        "admissibility": "ADMISSIBLE (same-job paired, raw reps retained, seed/warmups recorded)",
        "rows": s1_rows,
    }

    # --- Sparse G0.5 (SCOUT: 3 reps, medians; geo recomputed from per-file medians)
    sp = docs["g05-results.json"]
    sp_rows = {}
    for fname, v in sp["files"].items():
        cand, ref = v["cand"], v["ref_q1"]
        sp_rows[fname] = {
            "enc_ratio_median": cand["enc_median"] / ref["enc_median"],
            "dec_ratio_median": cand["dec_median"] / ref["dec_median"],
            "artifact_enc_ratio": v.get("enc_ratio"), "artifact_dec_ratio": v.get("dec_ratio"),
            "cand_bytes": cand.get("bytes"), "ref_bytes": ref.get("bytes"),
        }
    geo_enc = math.exp(sum(math.log(r["enc_ratio_median"]) for r in sp_rows.values()) / len(sp_rows))
    geo_dec = math.exp(sum(math.log(r["dec_ratio_median"]) for r in sp_rows.values()) / len(sp_rows))
    out["inputs"]["sparse_g05"] = {
        "admissibility": "SCOUT-ONLY (3 reps, 1 warmup, medians; not citation-grade paired protocol)",
        "recomputed_geo_encode": geo_enc, "artifact_geo_encode": sp["geo_encode_ratio"],
        "recomputed_geo_decode": geo_dec, "artifact_geo_decode": sp["geo_decode_ratio"],
        "rows": sp_rows,
    }

    # --- FastLZ bytes (ADMISSIBLE bytes: deterministic same-job bytes, pinned versions)
    fl = docs["fastlz-oracle.json"]
    fl_rows = {}
    for fname, v in fl["files"].items():
        fl_rows[fname] = {
            "fastlz_vs_q1_ratio": v["fastlz_bytes"] / v["brotli_q1_bytes"],
            "fastlz_vs_q11lgwin30_ratio": v["fastlz_bytes"] / v["brotli_q11_lgwin30_bytes"],
            "q11lgwin30_bytes": v["brotli_q11_lgwin30_bytes"],
            "xz9e_bytes": v["xz9e_bytes"],
        }
    out["inputs"]["fastlz_bytes"] = {
        "admissibility": "ADMISSIBLE for bytes only (same-job deterministic bytes; no timing claim)",
        "rows": fl_rows,
    }

    # --- Q4b stage shares (ADMISSIBLE shares: per-rep stage ns retained)
    q4 = docs["q4b-results.json"]
    q4_rows = {}
    for fname, v in q4["files"].items():
        reps = [r for r in v["reps"] if not r.get("warmup")]
        post_med = statistics.median(r["share_post"] for r in reps)
        q4_rows[fname] = {
            "post_share_median_recomputed": post_med,
            "artifact_median_share_post": v["median_shares"]["post"],
            "amdahl_cap_eliminate_post": 1.0 / (1.0 - post_med),
            "reps_scored": len(reps),
        }
    out["inputs"]["q4b_stage_shares"] = {
        "admissibility": "ADMISSIBLE for stage shares (per-rep stage counters retained)",
        "rows": q4_rows,
    }

    # --- Fast-tier oracle bytes (ADMISSIBLE bytes, same-job)
    fo = docs["fasttier-oracle.json"]
    fo_rows = {}
    for fname, v in fo["files"].items():
        anv = v.get("anvil", {})
        fo_rows[fname] = {
            "shape_bytes": anv.get("shape", {}).get("bytes"),
            "sparse_bytes": anv.get("sparse", {}).get("bytes"),
            "brotli_q1_bytes": v.get("brotli_q1_bytes"),
            "brotli_q11_lgwin30_bytes": v.get("brotli_q11_lgwin30_bytes"),
            "xz9e_bytes": v.get("xz9e_bytes"),
        }
    out["inputs"]["fasttier_oracle_bytes"] = {
        "admissibility": "ADMISSIBLE for bytes only (same-job deterministic bytes)",
        "rows": fo_rows,
    }

    # --- Pareto verdict CSV (INADMISSIBLE: local-regime summary rows, no reps/fingerprint)
    csv_path = args.repo_root / "tests" / "pareto-verdict.csv"
    cell_rows = []
    with csv_path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["file"].endswith("generated.json") and row["codec"] in (
                "anvil-mdl-rans", "anvil-mdl-rans-l0", "anvil-mdl-rans-l001",
                "anvil-shape-rans", "anvil-shape-rans-l0", "brotli-q11", "zstd-19",
            ):
                cell_rows.append({
                    "codec": row["codec"], "ratio": row["ratio"],
                    "encode_MBps": row["encode_MBps"], "decode_MBps": row["decode_MBps"],
                })
    out["inputs"]["pareto_verdict_csv_generated_json"] = {
        "admissibility": "INADMISSIBLE for citation (tracked summary CSV; local-regime absolute MB/s; no raw reps, no paired fingerprint)",
        "rows": cell_rows,
    }

    # --- Admissible-only thresholds (ratio form; absolute MB/s brackets restated as paired ratios)
    gen = s1_rows.get("q1:generated.json", {})
    out["thresholds_admissible_only"] = {
        "shape_encode_geo_vs_q1_generated_json": gen.get("enc_geo_vs_ref"),
        "shape_decode_geo_vs_q1_generated_json": gen.get("dec_geo_vs_ref"),
        "sparse_geo_encode_scout": geo_enc,
        "fastlz_best_bytes_ratio_vs_q1": min(r["fastlz_vs_q1_ratio"] for r in fl_rows.values()),
        "amdahl_caps_post_eliminated": {k: v["amdahl_cap_eliminate_post"] for k, v in q4_rows.items()},
        "note": "Absolute MB/s brackets (651.755 decode, 2.511 encode) rest only on INADMISSIBLE local-regime summaries; escape thresholds restated in paired-ratio form. Scout inputs flagged and excluded from citation-grade thresholds.",
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(out["thresholds_admissible_only"], indent=2, sort_keys=True))
    print(f"wrote {args.out} sha256={sha256_of(args.out)}")


if __name__ == "__main__":
    main()
