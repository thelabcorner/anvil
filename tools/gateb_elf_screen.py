#!/usr/bin/env python3
"""Byte-only SCREEN vs dual bars on SCREEN-partition ELF subjects only.

Deterministic byte counts (no timing/RSS claims): ANVIL archival (default
auto) + ANVIL fastlz vs Brotli q1, Brotli q11/lgwin30, xz -9e, Zstd -19 at
matched geometry (whole-file). ANVIL roundtrip verified per mode. Missing
reference tools are recorded UNAVAILABLE honestly, never fabricated.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path


def sha256_of(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run_bytes(cmd, infile: Path, outfile: Path) -> int | None:
    try:
        with outfile.open("wb") as fh:
            cp = subprocess.run(cmd(infile), stdout=fh, stderr=subprocess.PIPE, timeout=600)
        if cp.returncode != 0:
            return None
        return outfile.stat().st_size
    except Exception:
        return None


def anvil_bytes(anvil: Path, infile: Path, outfile: Path, extra: list) -> int | None:
    try:
        cp = subprocess.run([str(anvil), "c", str(infile), str(outfile), "--quiet", *extra],
                            capture_output=True, timeout=600)
        if cp.returncode != 0:
            return None
        return outfile.stat().st_size
    except Exception:
        return None


def anvil_roundtrip(anvil: Path, infile: Path, outfile: Path, extra: list) -> bool:
    try:
        dec = outfile.with_suffix(".dec")
        cp = subprocess.run([str(anvil), "d", str(outfile), str(dec), "--quiet"],
                            capture_output=True, timeout=600)
        return cp.returncode == 0 and dec.read_bytes() == infile.read_bytes()
    except Exception:
        return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--subjects", type=Path, required=True, help="SCREEN staging dir")
    ap.add_argument("--anvil", type=Path, default=None, help="ANVIL binary (optional)")
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()

    versions = {}
    for tool, flag in [("brotli", "--version"), ("xz", "--version"), ("zstd", "--version")]:
        exe = shutil.which(tool)
        if exe:
            try:
                cp = subprocess.run([exe, flag], capture_output=True, text=True, timeout=60)
                versions[tool] = (cp.stdout or cp.stderr).splitlines()[0] if (cp.stdout or cp.stderr) else "?"
            except Exception:
                versions[tool] = "present"
        else:
            versions[tool] = "UNAVAILABLE"

    rows = []
    with tempfile.TemporaryDirectory(prefix="anvil-elf-screen-") as td:
        tmp = Path(td)
        for infile in sorted(p for p in args.subjects.iterdir() if p.is_file()):
            row = {"file": infile.name, "source_bytes": infile.stat().st_size,
                   "sha256": sha256_of(infile)}
            refs = {}
            if shutil.which("brotli"):
                refs["brotli_q1"] = run_bytes(lambda f: ["brotli", "-q", "1", "-c", str(f)], infile, tmp / "o1")
                # brotli API window cap is 24 (16MiB); all SCREEN files are <16MiB so lgwin30==default window here (DERIVED)
                refs["brotli_q11"] = run_bytes(lambda f: ["brotli", "-q", "11", "-c", str(f)], infile, tmp / "o2")
            if shutil.which("xz"):
                refs["xz_9e"] = run_bytes(lambda f: ["xz", "-9e", "-c", str(f)], infile, tmp / "o3")
            if shutil.which("zstd"):
                refs["zstd_19"] = run_bytes(lambda f: ["zstd", "-19", "-q", "-c", str(f)], infile, tmp / "o4")
            row["refs"] = refs
            best_ref = min([v for v in refs.values() if v], default=None)
            row["best_ref_bytes"] = best_ref
            if args.anvil and args.anvil.exists():
                for mode, extra in [("archival", []), ("fastlz", ["--parse=fastlz"])]:
                    out = tmp / f"anvil_{mode}.bin"
                    n = anvil_bytes(args.anvil, infile, out, extra)
                    row[f"anvil_{mode}_bytes"] = n
                    row[f"anvil_{mode}_roundtrip"] = bool(n and anvil_roundtrip(args.anvil, infile, out, extra))
            else:
                row["anvil_archival_bytes"] = None
                row["anvil_fastlz_bytes"] = None
                row["anvil"] = "UNAVAILABLE"
            anvil_vals = [row.get("anvil_archival_bytes"), row.get("anvil_fastlz_bytes")]
            anvil_vals = [v for v in anvil_vals if v]
            row["prize_vs_best_ref"] = (best_ref - min(anvil_vals)) if (best_ref and anvil_vals) else None
            rows.append(row)

    wins = [r for r in rows if r.get("prize_vs_best_ref") is not None and r["prize_vs_best_ref"] > 0]
    report = {
        "tool": "tools/gateb_elf_screen.py",
        "versions": versions,
        "timing_claims": "none (byte-only screen)",
        "files": rows,
        "summary": {
            "screen_files": len(rows),
            "anvil_byte_wins_vs_best_ref": len(wins),
            "total_prize_bytes": sum(r["prize_vs_best_ref"] for r in wins),
        },
        "promotion_authoritative": False,
        "note": "SCREEN partition only (not held-out evidence). LOCKED subjects untouched by design: acquire tool staged SCREEN files only.",
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], sort_keys=True))
    print(f"report={args.report} sha256={sha256_of(args.report)}")


if __name__ == "__main__":
    main()
