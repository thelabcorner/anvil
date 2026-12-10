#!/usr/bin/env python3
"""Q8 counting-sink probe generator (rev-2, Brotli backend).

Same deterministic originals as q8_generate.py (seeded filler + zeros), but
compressed --parse=ratio --ratio-backend=brotli (rev-2 streaming-sink decode
path) with the header total rewritten to the rev-2 ceiling
((in.size()/7 + 2) * 128 MiB) at its fixed point. Local use: --self-test only.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from q8_generate import make_original, uvar_decode, uvar_encode  # noqa: E402

MAX_BLOCK_REV2 = 128 << 20
PROBES = [
    {"name": "p64k", "filler_bytes": 48 * 1024, "zeros_bytes": 1 << 30, "seed": 0x8192},
    {"name": "p1m", "filler_bytes": 768 * 1024, "zeros_bytes": 2 << 30, "seed": 0x8193},
    {"name": "p8m", "filler_bytes": 6 * 1024 * 1024, "zeros_bytes": 8 << 30, "seed": 0x8194},
]


def parse_header2(data: bytes):
    if data[:4] != b"ANV0" or data[4] != 2:
        raise ValueError("not a rev-2 ANVIL file")
    block_size, p = uvar_decode(data, 5)
    total, p = uvar_decode(data, p)
    return block_size, total, p


def rewrite_total2(data: bytes, declared: int) -> bytes:
    block_size, _t, rest = parse_header2(data)
    return data[:5] + uvar_encode(block_size) + uvar_encode(declared) + data[rest:]


def ceiling2(size: int) -> int:
    return ((size // 7) + 2) * MAX_BLOCK_REV2


def to_ceiling_fixed_point2(data: bytes) -> bytes:
    cur = data
    for _ in range(5):
        nxt = rewrite_total2(cur, ceiling2(len(cur)))
        if nxt == cur:
            return cur
        cur = nxt
    raise ValueError("rev2 ceiling fixed point did not converge")


def self_test() -> int:
    fake = b"ANV0" + bytes([2]) + uvar_encode(2048) + uvar_encode(10) + b"BLOCKBYTES"
    out = to_ceiling_fixed_point2(fake)
    block_size, total, rest = parse_header2(out)
    assert block_size == 2048
    assert total == ceiling2(len(out)), (total, ceiling2(len(out)))
    assert out[rest:] == b"BLOCKBYTES"
    assert to_ceiling_fixed_point2(out) == out
    print("Q8 rev2 generator self-test: PASS (header rewrite, ceiling fixed point, payload preserved)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--anvil")
    ap.add_argument("--out")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.anvil or not args.out:
        ap.error("--anvil and --out required (or use --self-test)")
    anvil = str(Path(args.anvil).resolve())
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    entries = []
    for spec in PROBES:
        name = spec["name"]
        orig = out_dir / f"{name}.orig"
        comp = out_dir / f"{name}.anv"
        filler_sha = make_original(orig, spec["filler_bytes"], spec["zeros_bytes"], spec["seed"])
        subprocess.run(
            [anvil, "c", str(orig), str(comp), "--parse=ratio", "--ratio-backend=brotli",
             "--ratio-context=off", "--ratio-lines=off", "--block=67108864", "--quiet"],
            check=True,
        )
        orig.unlink()
        data = comp.read_bytes()
        block_size, orig_total, _r = parse_header2(data)
        finished = to_ceiling_fixed_point2(data)
        probe_path = out_dir / f"{name}.probe2.anv"
        probe_path.write_bytes(finished)
        _bs, declared, _r = parse_header2(finished)
        entries.append({
            "name": name,
            "probe": probe_path.name,
            "input_bytes": len(finished),
            "declared_total": declared,
            "produced_constructed": spec["filler_bytes"] + spec["zeros_bytes"],
            "encoder_total": orig_total,
            "nominal_block_size": block_size,
            "filler_bytes": spec["filler_bytes"],
            "zeros_bytes": spec["zeros_bytes"],
            "filler_sha256": filler_sha,
            "seed": spec["seed"],
            "revision": 2,
            "backend": "brotli",
        })
        print(f"{name}: input={len(finished)} declared={declared} constructed={entries[-1]['produced_constructed']}")
    (out_dir / "probes2.json").write_text(json.dumps({"probes": entries}, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
