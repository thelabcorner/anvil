#!/usr/bin/env python3
"""Byte-only numeric SCREEN vs raw dual bars AND same-transform controls.

Prize rule (predeclared in amendment): win iff ANVIL complete bytes strictly
beat BOTH best raw reference AND best same-transform control on a SCREEN file.
Transforms (reversible, roundtrip-verified in-script): byte-delta and
stride-2 transpose, each fed to Brotli q11 and xz -9e. No timing claims.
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


def byte_delta(data: bytes) -> bytes:
    out = bytearray(len(data))
    prev = 0
    for i, b in enumerate(data):
        out[i] = (b - prev) & 0xFF
        prev = b
    return bytes(out)


def byte_delta_inv(data: bytes) -> bytes:
    out = bytearray(len(data))
    acc = 0
    for i, b in enumerate(data):
        acc = (acc + b) & 0xFF
        out[i] = acc
    return bytes(out)


def transpose2(data: bytes) -> bytes:
    return data[0::2] + data[1::2]


def transpose2_inv(data: bytes) -> bytes:
    half = (len(data) + 1) // 2
    evens, odds = data[:half], data[half:]
    out = bytearray(len(data))
    out[0::2] = evens
    out[1::2] = odds
    return bytes(out)


def cli_bytes(tool: str, infile: Path, outfile: Path) -> int | None:
    cmds = {
        "brotli_q1": ["brotli", "-q", "1", "-c", str(infile)],
        "brotli_q11": ["brotli", "-q", "11", "-c", str(infile)],
        "xz_9e": ["xz", "-9e", "-c", str(infile)],
        "zstd_19": ["zstd", "-19", "-q", "-c", str(infile)],
    }
    try:
        with outfile.open("wb") as fh:
            cp = subprocess.run(cmds[tool], stdout=fh, stderr=subprocess.PIPE, timeout=600)
        return outfile.stat().st_size if cp.returncode == 0 else None
    except Exception:
        return None


def anvil_bytes(anvil: Path, infile: Path, outfile: Path, extra: list) -> int | None:
    try:
        cp = subprocess.run([str(anvil), "c", str(infile), str(outfile), "--quiet", *extra],
                            capture_output=True, timeout=600)
        return outfile.stat().st_size if cp.returncode == 0 else None
    except Exception:
        return None


def anvil_roundtrip(anvil: Path, infile: Path, outfile: Path) -> bool:
    try:
        dec = outfile.with_suffix(".dec")
        cp = subprocess.run([str(anvil), "d", str(outfile), str(dec), "--quiet"],
                            capture_output=True, timeout=600)
        return cp.returncode == 0 and dec.read_bytes() == infile.read_bytes()
    except Exception:
        return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--subjects", type=Path, required=True)
    ap.add_argument("--anvil", type=Path, default=None)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()

    versions = {}
    for tool in ("brotli", "xz", "zstd"):
        exe = shutil.which(tool)
        if exe:
            try:
                cp = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60)
                versions[tool] = (cp.stdout or cp.stderr).splitlines()[0]
            except Exception:
                versions[tool] = "present"
        else:
            versions[tool] = "UNAVAILABLE"

    rows = []
    with tempfile.TemporaryDirectory(prefix="anvil-num-screen-") as td:
        tmp = Path(td)
        for infile in sorted(p for p in args.subjects.iterdir() if p.is_file()):
            data = infile.read_bytes()
            row = {"file": infile.name, "source_bytes": len(data), "sha256": sha256_of(infile)}
            refs = {}
            for key in ("brotli_q1", "brotli_q11", "xz_9e", "zstd_19"):
                refs[key] = cli_bytes(key, infile, tmp / f"r_{key}")
            row["refs"] = refs
            best_raw = min([v for v in refs.values() if v], default=None)
            row["best_raw_ref"] = best_raw

            # same-transform controls (roundtrip-verified transforms)
            controls = {}
            delta = byte_delta(data)
            assert byte_delta_inv(delta) == data
            dpath = tmp / "delta.bin"
            dpath.write_bytes(delta)
            controls["delta_brotli_q11"] = cli_bytes("brotli_q11", dpath, tmp / "o1")
            controls["delta_xz_9e"] = cli_bytes("xz_9e", dpath, tmp / "o2")
            trans = transpose2(data)
            assert transpose2_inv(trans) == data
            tpath = tmp / "trans.bin"
            tpath.write_bytes(trans)
            controls["transpose_brotli_q11"] = cli_bytes("brotli_q11", tpath, tmp / "o3")
            controls["transpose_xz_9e"] = cli_bytes("xz_9e", tpath, tmp / "o4")
            row["transform_controls"] = controls
            best_ctrl = min([v for v in controls.values() if v], default=None)
            row["best_transform_control"] = best_ctrl

            if args.anvil and args.anvil.exists():
                for mode, extra in [("archival", []), ("fastlz", ["--parse=fastlz"])]:
                    out = tmp / f"anvil_{mode}.bin"
                    n = anvil_bytes(args.anvil, infile, out, extra)
                    row[f"anvil_{mode}_bytes"] = n
                    row[f"anvil_{mode}_roundtrip"] = bool(n and anvil_roundtrip(args.anvil, infile, out))
            else:
                row["anvil_archival_bytes"] = None
                row["anvil_fastlz_bytes"] = None
                row["anvil"] = "UNAVAILABLE"
            anvil_vals = [v for v in (row.get("anvil_archival_bytes"), row.get("anvil_fastlz_bytes")) if v]
            best_anvil = min(anvil_vals) if anvil_vals else None
            row["best_anvil_bytes"] = best_anvil
            row["prize_vs_best_raw"] = (best_raw - best_anvil) if (best_raw and best_anvil) else None
            row["prize_vs_best_control"] = (best_ctrl - best_anvil) if (best_ctrl and best_anvil) else None
            row["win"] = bool(best_anvil and best_raw and best_ctrl
                              and best_anvil < best_raw and best_anvil < best_ctrl)
            rows.append(row)

    wins = [r for r in rows if r.get("win")]
    report = {
        "tool": "tools/gateb_num_screen.py",
        "versions": versions,
        "timing_claims": "none (byte-only screen)",
        "prize_rule_predeclared": "win iff ANVIL complete bytes strictly < best raw reference AND < best same-transform control",
        "files": rows,
        "summary": {"screen_files": len(rows), "wins": len(wins),
                    "win_files": [r["file"] for r in wins]},
        "promotion_authoritative": False,
        "note": "SCREEN partition only. Transforms byte-delta and stride-2 transpose, roundtrip-verified in-script. Brotli q11 default window (files <16MiB; window non-binding).",
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], sort_keys=True))
    print(f"report={args.report} sha256={sha256_of(args.report)}")


if __name__ == "__main__":
    main()
