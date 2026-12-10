#!/usr/bin/env python3
"""Q8 E19-1 probe generator (deterministic, GitHub-Actions-only heavy run).

Builds hand-finished rev-1 ANVIL files whose declared `total` sits exactly at
the format-legal amplification ceiling ((in.size()/7 + 2) * 64 MiB), from real
encoder output over deterministic originals (seeded filler + zeros). The block
payloads are genuine encoder blocks (CRC-valid by construction); only the
header `total` uvar is rewritten. Produced-before-abort is therefore
construction-known (sum of encoder block lengths) when the decoder aborts by
truncation at EOF after the last valid block.

Local use is limited to --self-test (synthetic in-memory header rewrite).
The heavy generation (GiB-scale originals) runs only in the manual workflow.
"""
import argparse
import hashlib
import json
import random
import subprocess
import sys
from pathlib import Path

MAX_BLOCK_REV1 = 64 << 20
CHUNK = 1 << 20


def uvar_encode(x: int) -> bytes:
    out = bytearray()
    while True:
        b = x & 0x7F
        x >>= 7
        if x:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def uvar_decode(data: bytes, pos: int):
    x = 0
    shift = 0
    while True:
        if pos >= len(data):
            raise ValueError("truncated uvar")
        b = data[pos]
        pos += 1
        x |= (b & 0x7F) << shift
        if not (b & 0x80):
            return x, pos
        shift += 7
        if shift > 63:
            raise ValueError("uvar overflow")


def parse_header(data: bytes):
    if data[:4] != b"ANV0" or data[4] != 1:
        raise ValueError("not a rev-1 ANVIL file")
    block_size, p = uvar_decode(data, 5)
    total, p = uvar_decode(data, p)
    return block_size, total, p  # p = start of first block


def rewrite_total(data: bytes, declared: int) -> bytes:
    block_size, _total, rest = parse_header(data)
    return data[:5] + uvar_encode(block_size) + uvar_encode(declared) + data[rest:]


def ceiling(size: int) -> int:
    return ((size // 7) + 2) * MAX_BLOCK_REV1


def to_ceiling_fixed_point(data: bytes) -> bytes:
    cur = data
    for _ in range(5):
        declared = ceiling(len(cur))
        nxt = rewrite_total(cur, declared)
        if nxt == cur:
            return cur
        cur = nxt
    raise ValueError("ceiling fixed point did not converge")


def make_original(path: Path, filler_bytes: int, zeros_bytes: int, seed: int) -> str:
    rng = random.Random(seed)
    h = hashlib.sha256()
    remaining = filler_bytes
    with path.open("wb") as f:
        while remaining > 0:
            n = min(CHUNK, remaining)
            chunk = rng.randbytes(n)
            f.write(chunk)
            h.update(chunk)
            remaining -= n
        remaining = zeros_bytes
        zero_chunk = b"\x00" * CHUNK
        while remaining > 0:
            n = min(CHUNK, remaining)
            f.write(zero_chunk[:n])
            remaining -= n
    return h.hexdigest()


PROBES = [
    {"name": "p64k", "filler_bytes": 48 * 1024, "zeros_bytes": 1 << 30, "seed": 0x8192},
    {"name": "p1m", "filler_bytes": 768 * 1024, "zeros_bytes": 2 << 30, "seed": 0x8193},
    {"name": "p8m", "filler_bytes": 6 * 1024 * 1024, "zeros_bytes": 8 << 30, "seed": 0x8194},
]


def self_test() -> int:
    # Synthetic rev-1 framing in memory: header + one fake block trail.
    fake = b"ANV0" + bytes([1]) + uvar_encode(1024) + uvar_encode(10) + b"BLOCKBYTES"
    out = to_ceiling_fixed_point(fake)
    block_size, total, rest = parse_header(out)
    assert block_size == 1024
    assert total == ceiling(len(out)), (total, ceiling(len(out)))
    assert out[rest:] == b"BLOCKBYTES"
    assert to_ceiling_fixed_point(out) == out  # idempotent
    print("Q8 generator self-test: PASS (header rewrite, ceiling fixed point, payload preserved)")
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
            [anvil, "c", str(orig), str(comp), "--parse=greedy", "--entropy=rans",
             f"--block={MAX_BLOCK_REV1}", "--quiet"],
            check=True,
        )
        orig.unlink()
        data = comp.read_bytes()
        block_size, orig_total, _rest = parse_header(data)
        finished = to_ceiling_fixed_point(data)
        probe_path = out_dir / f"{name}.probe.anv"
        probe_path.write_bytes(finished)
        _bs, declared, _r = parse_header(finished)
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
        })
        print(f"{name}: input={len(finished)} declared={declared} constructed={entries[-1]['produced_constructed']}")
    (out_dir / "probes.json").write_text(json.dumps({"probes": entries}, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
