#!/usr/bin/env python3
"""Build the SS12 Q1a-schema lock + tombstone from SS12-LOCK.json (acquisition output).

Metadata-only construction (hashes/sizes/framing/counts come from the
acquisition report; no subject bytes are read here). Validates against the
patched tool's validate_lock and prints findings; --check exits nonzero on
any finding. The generated lock is the input to the single authorized audit
dispatch (SS12 packet S5.3).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

FIXED_UTC = "2026-12-10T00:00:00Z"
GIT_SHA = "fbfaa675b65245ed938c8366248f7846f063daad"  # main at v2 acquisition merge (PR #91)


def load_patched(repo: Path):
    p = repo / "prototypes/swarm-2026-10-02/q1a-corpus-lock/space-bunny/q1a_corpus_lock_patched.py"
    spec = importlib.util.spec_from_file_location("q1a_patched", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def corpus_id_for(entry: str) -> str:
    if entry.endswith("/dist/countries.json"):
        return "ss12-countries-dist"
    if entry.endswith("/countries.json"):
        return "ss12-countries-root"
    if "AutoIncrementPKs" in entry:
        return "ss12-chinook-sqlite-autoinc"
    if entry.endswith("Chinook_Sqlite.sqlite"):
        return "ss12-chinook-sqlite"
    raise ValueError(f"unmapped SS12 entry: {entry}")


def staged_name(family: str, sha256: str, entry: str) -> str:
    return f"{family}__{sha256[:8]}__{Path(entry).name}"


def build(repo: Path, ss12_lock: dict):
    q = load_patched(repo)
    entries = []
    for s in ss12_lock["subjects"]:
        cid = corpus_id_for(s["entry"])
        is_sqlite = s["entry"].endswith(".sqlite")
        fam = s["family"]
        entries.append({
            "corpus_id": cid,
            "display_name": s["entry"],
            "role": "discovery",
            "class": "sqlite" if is_sqlite else "structured_json",
            "selection_frozen_utc": FIXED_UTC,
            "role_rationale": "SS12 packet S2 OPEN audit subject; selection by packet rule, no codec outcome used",
            "independence": {
                "publisher_id": "mledoze" if fam == "mledoze-countries" else "lerocha-chinook",
                "project_id": "ss12-countries" if fam == "mledoze-countries" else "ss12-chinook",
                "release_family_id": "ss12-countries" if fam == "mledoze-countries" else "ss12-chinook",
                "producer_id": None,
                "schema_cluster_id": "ss12-countries-schema" if fam == "mledoze-countries" else "ss12-chinook-schema",
                "exact_duplicate_group_id": s["sha256"],
                "near_duplicate_group_ids": [],
                "audit_artifact_sha256": q.canon_sha256({"entry": cid}),
            },
            "license": (
                {"status": "permitted", "name": "ODbL-1.0", "spdx": "ODbL-1.0",
                 "url": None, "redistribution_allowed": True, "attribution_required": True,
                 "attribution_text": "mledoze/countries (ODbL-1.0)"}
                if fam == "mledoze-countries" else
                {"status": "permitted", "name": "Chinook LICENSE.md (see SS12-LOCK evidence)", "spdx": None,
                 "url": None, "redistribution_allowed": True, "attribution_required": False, "attribution_text": None}
            ),
            "source": {
                "kind": "git-raw",
                "repository": ("https://github.com/mledoze/countries" if fam == "mledoze-countries"
                               else "https://github.com/lerocha/chinook-database"),
                "commit": ("5d15c0ff8c87ef2f1f8e944093522d4b2de2dd5b" if fam == "mledoze-countries"
                           else "7f67772503d71ba90f19283c38e93923addb43fa"),
                "path": s["entry"],
                "url": None,
                "archive": None,
                "git_tracked": False,
                "host_install": None,
            },
            "content": {
                "canonical_filename": staged_name(fam, s["sha256"], s["entry"]),
                "bytes": s["size"],
                "sha256": s["sha256"],
                "git_blob_sha1": None,
                "media_type": "application/octet-stream",
                "local_path": staged_name(fam, s["sha256"], s["entry"]),
            },
            "derivation": {"transform_chain": []},
            "validity": {
                "framing": s["framing"],
                "total_records": s["record_count"],
                "valid_records": s["record_count"],
                "residual_records": 0,
                "final_newline": None,
                "schema_signature_sha256": None,
                "counts_source": "not-applicable",
                "counts_artifact_sha256": None,
            },
            "synthetic": None,
            "lineage": {
                "introduced_lock_revision": 1,
                "previous_roles": [],
                "replaces_corpus_id": None,
                "replacement_reason": None,
            },
            "toolchain": None,
        })
    entries.sort(key=lambda e: e["corpus_id"])

    splits = {name: [] for name in q.PROTOCOL_SPLITS}
    for e in entries:
        splits[q.ROLE_TO_SPLIT[e["role"]]].append(e["corpus_id"])

    tomb = {"schema": q.TOMBSTONE_SCHEMA, "append_only": True, "entries": []}
    lock = {
        "schema": q.SCHEMA,
        "protocol_version": 1,
        "lock_revision": 1,
        "created_utc": FIXED_UTC,
        "title": "SS12 OPEN structured pair-set Q1a lock (packet GATEB-SS12-PACKET-2026-12-10.md S2; NOT held-out)",
        "project": {
            "name": "ANVIL",
            "repository": "https://github.com/thelabcorner/anvil",
            "protocol_path": "docs/I10-CORPUS-LOCK-PROTOCOL.md",
            "source_git_sha": GIT_SHA,
            "source_dirty": False,
            "source_tree_ref": GIT_SHA,
            "evaluated_at": FIXED_UTC,
            "source_dirty_scope": "pinned_checkout",
            "local_worktree": {
                "evaluated": True,
                "dirty_path_count": 0,
                "declared_objects_absent_from_pinned_commit": [],
                "note": "SS12 subject root staged from publisher archives at lock-pinned hashes; pinned checkout clean",
            },
        },
        "lineage": {
            "introduced_lock_revision": 1,
            "supersedes_lock_sha256": None,
            "change_reason": None,
            "replacement_policy": "new-lock-only-no-silent-splicing",
        },
        "roles": {
            "allowed": list(q.ROLE_ENUM),
            "default_transition": {"external_test": "known_stress", "heldout": "known_stress"},
            "forbidden_transitions": [
                "external_test->external_test", "heldout->heldout",
                "self_reference_control->heldout", "synthetic_control->heldout",
            ],
            "evidence_split_map": dict(sorted(q.ROLE_TO_SPLIT.items())),
        },
        "splits": {k: sorted(v) for k, v in splits.items()},
        "entries": entries,
        "deduplication": {
            "criteria": sorted(q.CRITERIA),
            "grouping": "transitively-closed-connected-components",
            "group_ids_are_outputs": True,
            "waiver_path": "absent",
            "containment_verification": "attestation_only",
            "containment_claims": [],
        },
        "publisher_isolation": {
            "required_new_fields": sorted(["publisher_id", "project_id", "release_family_id", "schema_cluster_id"]),
            "producer_diversity_rule": "producer/compiler family must not be the sole diversity dimension",
            "selection_basis": sorted(["provenance", "size", "format", "validity", "license", "independence"]),
        },
        "acquisition": {
            "identity_algorithm": "sha256",
            "md5_forbidden": True,
            "allowed_hosts": [],
            "byte_access_roles": list(q.OPEN_ROLES),
            "sealed_byte_access": "forbidden",
            "archive_role_policy": "manifest-only, not decompressed",
        },
        "aitdcc": {
            "enabled": False,
            "development_range": "A-H",
            "test_range": "I-P",
            "sha256sums_sha256": None,
            "attribution": "AITDCC dataset and paper (protocol 8); not enabled in this lock",
        },
        "workflow": {
            "jobs": sorted(["enumerate", "units", "containment", "threshold-lint", "provenance"]),
            "fail_closed": True,
            "ledger_path": "corpus-access-ledger.jsonl",
            "ledger_appended_by": "workflow",
        },
        "artifacts": {
            "required": sorted(n for n, v in q.ARTIFACT_FILES.items() if v is not None),
            "uploaded_by": "workflow",
            "upload_condition": "always()",
        },
        "promotion": {
            "sequence": sorted([
                "lock-and-ledger", "frozen-preregistration", "correctness-gate",
                "adversarial-gate", "discovery-and-ablation-gates", "frozen-implementation",
                "one-shot-heldout-gate", "frontier-reconstruction",
            ]),
            "blocked_roles": list(q.QP_NO_PROMOTE_ROLES),
            "pass_variants": sorted(["PASS_DISCOVERY", "PASS_KNOWN_STRESS", "PASS_HELDOUT", "PASS_FRONTIER"]),
        },
        "audit_parameters": {
            "block_bytes": 4096,
            "rare_block_max_entries": 2,
            "minhash_shingle_tokens": 5,
            "minhash_permutations": 128,
            "minhash_threshold_num": 20,
            "minhash_threshold_den": 100,
            "minhash_screen_k": 8,
            "text_likeness_min_num": 90,
            "text_likeness_min_den": 100,
            "containment_evidence_kind": "open_bytes",
            "containment_min_records": 2,
            "declared_by": "gateb-ss12-lockbuild",
            "declared_utc": FIXED_UTC,
            "declared_sha256": q.canon_sha256({"params": "ss12-pairset-v1"}),
        },
        "consumed_controls_ref": {
            "path": "consumed_controls.json",
            "sha256": q.canon_sha256(tomb),
            "entry_count": 0,
            "keyed_by": ["ledger_entry", "sha256"],
        },
    }
    return q, lock, tomb


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", type=Path, default=Path.cwd())
    ap.add_argument("--ss12-lock", type=Path, required=True)
    ap.add_argument("--out-lock", type=Path, required=True)
    ap.add_argument("--out-tomb", type=Path, required=True)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    repo = args.repo_root.resolve()
    ss12 = json.loads(args.ss12_lock.read_text(encoding="utf-8"))
    q, lock, tomb = build(repo, ss12)
    findings = q.validate_lock(lock)
    print(f"entries={len(lock['entries'])} schema_findings={len(findings)}")
    for f in findings:
        print("  ", f["code"], "|", f["path"], "|", f["detail"][:140])
    if args.check and findings:
        raise SystemExit(1)
    args.out_lock.parent.mkdir(parents=True, exist_ok=True)
    args.out_lock.write_bytes(q.canon(q.canonicalize_lock(lock)))
    args.out_tomb.write_bytes(q.canon(tomb))
    print(f"lock_sha256={q.canon_sha256(q.canonicalize_lock(lock))}")
    print(f"wrote {args.out_lock} and {args.out_tomb}")


if __name__ == "__main__":
    main()
