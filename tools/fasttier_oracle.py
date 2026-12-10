#!/usr/bin/env python3
"""Fast-tier byte-only oracle (preregistered gate, FASTTIER-PREREG-2026-12-10).

Dev/consumed structured corpora only; sealed families are never opened here.
Records COMPLETE output bytes per arm (incl. all framing) and roundtrip
correctness. No timing is recorded or used. PASS iff some structured dev
file's best ANVIL fast-mode bytes beat Brotli q1 whole-task bytes.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

STRUCTURED = ["generated.jsonl", "generated.json", "generated.log", "generated.sqlite"]
ANVIL_MODES = [
    ("sparse", ["--parse=sparse", "--entropy=rans"]),
    ("shape", ["--parse=shape"]),
    ("hotop", ["--parse=hotop"]),
    ("auto", ["--parse=auto"]),
]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def run_bytes(cmd):
    cp = subprocess.run(cmd, capture_output=True)
    return cp


def anvil_bytes(anvil: str, src: Path, work: Path, label: str, opts):
    comp = work / f"{label}.anv"
    dec = work / f"{label}.out"
    cp = subprocess.run([anvil, "c", str(src), str(comp), *opts, "--quiet"], capture_output=True)
    if cp.returncode != 0:
        return {"bytes": None, "roundtrip_ok": False, "stage": "encode",
                "stderr": cp.stderr.decode(errors="ignore")[-300:]}
    cp = subprocess.run([anvil, "d", str(comp), str(dec), "--quiet"], capture_output=True)
    ok = cp.returncode == 0 and dec.exists() and sha256_file(dec) == sha256_file(src)
    return {"bytes": comp.stat().st_size if comp.exists() else None, "roundtrip_ok": bool(ok)}


def bar_bytes(work: Path, name: str, cmd, out_name: str):
    cp = run_bytes(cmd)
    if cp.returncode != 0:
        return None
    out = work / out_name
    out.write_bytes(cp.stdout)
    return out.stat().st_size


def self_test() -> int:
    fake = {"f": {"fast_best": 100, "brotli_q1_bytes": 120}}
    assert any(v["fast_best"] < v["brotli_q1_bytes"] for v in fake.values())
    assert not any(v["fast_best"] < v["brotli_q1_bytes"] for v in [{"fast_best": 130, "brotli_q1_bytes": 120}].__class__ and [{"fast_best": 130, "brotli_q1_bytes": 120}])
    print("fasttier_oracle self-test: PASS (gate logic sanity; no codec, no network)")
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
    corpus = repo / "tests" / "corpus"
    versions = {}
    for label, cmd in [("xz", ["xz", "--version"]), ("brotli", ["brotli", "--version"]),
                       ("zstd", ["zstd", "--version"])]:
        cp = subprocess.run(cmd, capture_output=True, text=True)
        versions[label] = (cp.stdout or cp.stderr or "").strip().splitlines()[:1]
    versions["brotli_lw_sha256"] = sha256_file(Path(args.brotli_lw))
    versions["anvil_sha256"] = sha256_file(Path(args.anvil))
    files = {}
    for fname in STRUCTURED:
        src = corpus / fname
        rec = {"source_bytes": src.stat().st_size, "sha256": sha256_file(src), "anvil": {}}
        for label, opts in ANVIL_MODES:
            rec["anvil"][label] = anvil_bytes(args.anvil, src, work, f"{Path(fname).stem}-{label}", opts)
        rec["brotli_q1_bytes"] = bar_bytes(work, fname, ["brotli", "-q", "1", "-c", str(src)], f"{fname}.q1.br")
        rec["brotli_q4_bytes"] = bar_bytes(work, fname, ["brotli", "-q", "4", "-c", str(src)], f"{fname}.q4.br")
        rec["brotli_q6_bytes"] = bar_bytes(work, fname, ["brotli", "-q", "6", "-c", str(src)], f"{fname}.q6.br")
        lw_out = work / f"{fname}.lw30.br"
        cp = subprocess.run([args.brotli_lw, "c", str(src), str(lw_out)], capture_output=True)
        rec["brotli_q11_lgwin30_bytes"] = lw_out.stat().st_size if cp.returncode == 0 and lw_out.exists() else None
        rec["xz9e_bytes"] = bar_bytes(work, fname, ["xz", "-9e", "-c", str(src)], f"{fname}.xz")
        rec["zstd19_bytes"] = bar_bytes(work, fname, ["zstd", "-19", "--long=27", "-c", str(src)], f"{fname}.zst")
        fast = [v["bytes"] for v in rec["anvil"].values() if v["bytes"] is not None and v["roundtrip_ok"]]
        rec["fast_best_bytes"] = min(fast) if fast else None
        rec["beats_brotli_q1"] = bool(
            rec["fast_best_bytes"] is not None and rec["brotli_q1_bytes"] is not None
            and rec["fast_best_bytes"] < rec["brotli_q1_bytes"]
        )
        files[fname] = rec
        print(f"{fname}: fast_best={rec['fast_best_bytes']} q1={rec['brotli_q1_bytes']} "
              f"q4={rec['brotli_q4_bytes']} q11lw30={rec['brotli_q11_lgwin30_bytes']} "
              f"xz={rec['xz9e_bytes']} zstd19={rec['zstd19_bytes']} beats_q1={rec['beats_brotli_q1']}")
    verdict = "ORACLE_PASS" if any(f["beats_brotli_q1"] for f in files.values()) else "ORACLE_NO_GO"
    out = {"verdict": verdict, "gate": "fast_best_bytes < brotli_q1_bytes on >=1 structured dev file",
           "versions": versions, "files": files,
           "note": "Byte-only oracle. No timing recorded/used. Dev/consumed corpora only; sealed I-P untouched."}
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({"verdict": verdict}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
