#!/usr/bin/env python3
"""Gate B c9 cross-container containment over already-open, hash-verified bytes.

Implements the Q1A-C9 adjudication section 4 design (framing derived from
bytes, type-tagged canonicalization, strict-subset rule) as a standalone tool;
the frozen Q1a tool is not modified. Zero network, zero codec, zero archive
decompression, zero sealed bytes. SQLite is ingested only via :memory: +
deserialize(), cells read as CAST(col AS BLOB).

Encoding choices replicate the operator reference implementation so record-set
digests are comparable with adjudication section 7 cross-checks.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import struct
from itertools import combinations
from pathlib import Path

SQLITE_MAGIC = b"SQLite format 3\x00"

STRUCTURED = {
    "generated-json": "generated.json",
    "generated-jsonl": "generated.jsonl",
    "generated-repeat-jsonl": "generated.repeat.jsonl",
    "generated-sqlite": "generated.sqlite",
    "synth-ndjson-columnar": "synth-ndjson-columnar.ndjson",
}
CLAIMED_PAIR = tuple(sorted(("generated-json", "generated-sqlite")))
ATTESTED_RECORD_SET_SHA256 = "a51b59b1f9b7d68c757ce50d65049171651a6a2af06bf973890782442f0a9c94"


def canon(obj) -> bytes:
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return text.encode("utf-8") + b"\n"


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canon_sha256(obj) -> str:
    return sha256_hex(canon(obj))


def reject_constant(name):
    raise ValueError(f"non-finite JSON constant: {name}")


def reject_duplicate_keys(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate key: {k!r}")
        obj[k] = v
    return obj


def canonical_value(value) -> bytes:
    if value is True:
        return b"b1"
    if value is False:
        return b"b0"
    if value is None:
        return b"n"
    if isinstance(value, int):
        return b"i" + str(value).encode("ascii")
    if isinstance(value, float):
        return b"f" + struct.pack("<d", value).hex().encode("ascii")
    if isinstance(value, str):
        raw = value.encode("utf-8")
        return b"u" + str(len(raw)).encode("ascii") + b":" + raw
    if isinstance(value, (bytes, bytearray)):
        raw = bytes(value)
        return b"x" + str(len(raw)).encode("ascii") + b":" + raw
    if isinstance(value, list):
        return b"a[" + b"".join(canonical_value(v) for v in value) + b"]"
    if isinstance(value, dict):
        parts = []
        for key in sorted(value):
            key_raw = key.encode("utf-8")
            parts.append(
                b"u" + str(len(key_raw)).encode("ascii") + b":" + key_raw
                + b"=" + canonical_value(value[key])
            )
        return b"o{" + b"".join(parts) + b"}"
    raise TypeError(f"unsupported canonical type: {type(value)!r}")


def canonical_record(raw: bytes) -> bytes:
    raw = bytes(raw)
    try:
        parsed = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_constant,
        )
        return canonical_value(parsed)
    except Exception:
        return b"x" + str(len(raw)).encode("ascii") + b":" + raw


def json_parses(raw: bytes) -> bool:
    try:
        json.loads(raw.decode("utf-8"))
        return True
    except Exception:
        return False


def detect_framing(data: bytes) -> str:
    if data[:16] == SQLITE_MAGIC:
        return "sqlite"
    lead = data.lstrip(b" \t\r\n\f\v")
    if lead[:1] in (b"{", b"[") and json_parses(data):
        return "json-document"
    lines = [ln for ln in data.split(b"\n") if ln.strip()]
    if lines:
        return "ndjson" if all(json_parses(ln) for ln in lines) else "log-lines"
    return "none"


def quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def json_value_bytes(value) -> bytes:
    try:
        return json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    except UnicodeEncodeError:
        return json.dumps(value, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def derive_record_set(data: bytes) -> dict:
    framing = detect_framing(data)
    records: list = []
    sqlite_reads = 0
    sqlite_dbs = 0
    error = None
    if framing == "sqlite":
        con = sqlite3.connect(":memory:")
        try:
            if not hasattr(con, "deserialize"):
                raise RuntimeError("sqlite3.Connection.deserialize unavailable")
            con.deserialize(data)
            sqlite_dbs = 1
            tables = [r[0] for r in con.execute(
                "select name from sqlite_master where type='table' order by name")]
            for table in tables:
                qt = quote_ident(table)
                columns = sorted(r[1] for r in con.execute(f"pragma table_info({qt})"))
                if not columns:
                    continue
                projection = ", ".join(f"CAST({quote_ident(c)} AS BLOB)" for c in columns)
                for row in con.execute(f"select {projection} from {qt}"):
                    for cell in row:
                        sqlite_reads += 1
                        records.append(None if cell is None else bytes(cell))
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
        finally:
            con.close()
    elif framing == "json-document":
        try:
            parsed = json.loads(data.decode("utf-8"))
            records = list(parsed) if isinstance(parsed, list) else [parsed]
        except Exception:
            records = [data]
    elif framing == "ndjson":
        for line in data.split(b"\n"):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line.decode("utf-8")))
            except Exception:
                records.append(line)
    elif framing == "log-lines":
        records = [ln for ln in data.split(b"\n") if ln.strip()]

    record_set = set()
    if error is None:
        for rec in records:
            raw = bytes(rec) if isinstance(rec, (bytes, bytearray)) else json_value_bytes(rec)
            record_set.add(sha256_hex(canonical_record(raw)))
    return {
        "framing": framing,
        "record_set": record_set,
        "record_count": len(records),
        "distinct_count": len(record_set),
        "record_set_sha256": canon_sha256(sorted(record_set)),
        "sqlite_record_reads": sqlite_reads,
        "sqlite_databases_decoded": sqlite_dbs,
        "error": error,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus-dir", type=Path, required=True)
    ap.add_argument("--lock", type=Path, required=True, help="GATEB-REAL-LOCK.json (subject hash pins)")
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--min-records", type=int, default=2, help="containment_min_records (preregistered)")
    args = ap.parse_args()

    lock = json.loads(args.lock.read_text(encoding="utf-8"))
    pins = {e["name"]: e for e in lock["subjects"]}
    subjects: dict[str, dict] = {}
    counters = {
        "open_byte_reads": 0,
        "sqlite_record_reads": 0,
        "sqlite_databases_decoded": 0,
        "codec_invocations": 0,
        "network_ops": 0,
        "archive_decompressions": 0,
        "sealed_byte_reads": 0,
    }
    for cid, fname in sorted(STRUCTURED.items()):
        path = args.corpus_dir / fname
        pin = pins.get(fname)
        row = {"corpus_id": cid, "file": fname}
        if pin is None or not path.exists():
            row["status"] = "not_evaluated_no_bytes"
            subjects[cid] = row
            continue
        data = path.read_bytes()
        counters["open_byte_reads"] += 1
        got_sha = sha256_hex(data)
        if got_sha != pin["sha256"] or len(data) != pin["size"]:
            row["status"] = "not_evaluated_no_bytes"
            row["detail"] = "hash/size mismatch vs GATEB-REAL-LOCK pin; bytes not brokered"
            subjects[cid] = row
            continue
        detail = derive_record_set(data)
        counters["sqlite_record_reads"] += detail["sqlite_record_reads"]
        counters["sqlite_databases_decoded"] += detail["sqlite_databases_decoded"]
        row.update({
            "status": "computed" if detail["error"] is None else "not_evaluated_no_decoder",
            "sha256": got_sha,
            "framing": detail["framing"],
            "record_count": detail["record_count"],
            "distinct_count": detail["distinct_count"],
            "record_set_sha256": detail["record_set_sha256"],
            "error": detail["error"],
        })
        if row["status"] == "computed":
            row["_set"] = detail["record_set"]
        subjects[cid] = row

    sets = {cid: row["_set"] for cid, row in subjects.items() if "_set" in row}
    pairs = []
    for a, b in combinations(sorted(STRUCTURED), 2):
        sa, sb = subjects[a], subjects[b]
        pair = {"a": a, "b": b, "claimed": tuple(sorted((a, b))) == CLAIMED_PAIR,
                "size_a": sa.get("distinct_count"), "size_b": sb.get("distinct_count")}
        if a not in sets or b not in sets:
            pair["status"] = "not_evaluated_no_bytes" if "not_evaluated_no_bytes" in (sa["status"], sb["status"]) else "not_evaluated_no_decoder"
        else:
            ra, rb = sets[a], sets[b]
            contained = container = None
            if ra < rb and len(ra) >= max(2, args.min_records):
                contained, container = a, b
            elif rb < ra and len(rb) >= max(2, args.min_records):
                contained, container = b, a
            if contained:
                pair["status"] = "computed_containment"
                pair["contained_corpus_id"] = contained
                pair["container_corpus_id"] = container
            elif len(ra) < 2 or len(rb) < 2:
                pair["status"] = "not_evaluated_no_records"
            elif len(ra) < args.min_records or len(rb) < args.min_records:
                pair["status"] = "not_evaluated_below_min_records"
            else:
                pair["status"] = "computed_no_containment"
            if pair["claimed"]:
                computed_digest = subjects[contained]["record_set_sha256"] if contained else None
                pair["attestation_record_set_sha256"] = ATTESTED_RECORD_SET_SHA256
                pair["attestation_finding"] = (
                    "C9.ATTEST_MISMATCH" if computed_digest != ATTESTED_RECORD_SET_SHA256
                    else "C9.ATTEST_MATCH"
                )
        pairs.append(pair)

    for row in subjects.values():
        row.pop("_set", None)
    summary: dict[str, int] = {}
    for p in pairs:
        summary[p["status"]] = summary.get(p["status"], 0) + 1
    report = {
        "tool": "tools/c9_containment.py",
        "containment_min_records": args.min_records,
        "lock_sha256": sha256_hex(args.lock.read_bytes()),
        "subjects": [subjects[k] for k in sorted(subjects)],
        "pairs": pairs,
        "summary": summary,
        "counters": counters,
        "note": "Standalone section-4 computation; frozen Q1a tool untouched. Single derivation pass per subject; record sets retained in memory for pair evaluation.",
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))
    print(f"report={args.report} sha256={sha256_hex(args.report.read_bytes())}")


if __name__ == "__main__":
    main()
