"""A98 admission tests; synthetic declarations only, never performance evidence."""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from a98_promotion_admission import audit,main,REFS,PHASES,GATES,POSITIVE,REJECTED,INCOMPLETE,INVALID
LOCK_BYTES=(ROOT/"tests/reference-locks/a98-high-ratio-v1.json").read_bytes()
LOCK=json.loads(LOCK_BYTES)
LOCK_SHA=hashlib.sha256(LOCK_BYTES).hexdigest()
def h(v):return hashlib.sha256(v.encode()).hexdigest()
def manifest():
    identity={"run_id":101,"run_attempt":1,"job_id":202,"input_sha256":h("source")}
    scope={**identity,"input_bytes":12345,"file":"fixture-only","candidate_commit":"a"*40,"runner_provenance_sha256":h("host"),"benchmark_protocol_sha256":h("protocol")}
    arms={}
    for name in ("candidate",*REFS):
        c=name=="candidate"
        a={"identity":dict(identity),"codec":"anvil" if c else name,"decoded_sha256":identity["input_sha256"],"complete_wire_bytes":100 if c else 120,"decoder_distribution_bytes":1000 if c else 1200,
           "decoder_footprint_includes_dependencies":True,"capabilities":{"streaming":True,"random_access":False,"evidence_sha256":h(name+"cap")},
           "hard_gates":{g:{"status":"pass","evidence_sha256":h(name+g)} for g in GATES},
           "rss":{p:{"identity":dict(identity),"peak_samples_bytes":[200,201,202] if c else [300,301,302],"raw_evidence_sha256":h(name+p+"rss")} for p in PHASES}}
        for f in ("wire_sha256","encoder_binary_sha256","decoder_binary_sha256","build_provenance_sha256","decoder_distribution_manifest_sha256","command_evidence_sha256"):a[f]=h(name+f)
        if c:a.update(source_commit=scope["candidate_commit"],operating_point="fixed synthetic test")
        else:a["reference_spec"]=copy.deepcopy(LOCK["references"][name])
        arms[name]=a
    pairs={}
    for name in REFS:
        pairs[name]={}
        for p in PHASES:
            c,r=arms["candidate"],arms[name]
            t={"identity":dict(identity),"raw_pairs":9,"timing_valid":True,"ci95":[0.8,0.9],"raw_evidence_sha256":h(name+p+"AB")}
            t.update(candidate_input_sha256=identity["input_sha256"] if p=="encode" else c["wire_sha256"],reference_input_sha256=identity["input_sha256"] if p=="encode" else r["wire_sha256"],candidate_output_sha256=c["wire_sha256"] if p=="encode" else identity["input_sha256"],reference_output_sha256=r["wire_sha256"] if p=="encode" else identity["input_sha256"])
            for n in ("null_pre","null_post"):t[n]={"identity":dict(identity),"raw_pairs":9,"timing_valid":True,"ci95":[0.99,1.01],"raw_evidence_sha256":h(name+p+n)}
            pairs[name][p]=t
    return {"schema":2,"reference_lock_sha256":LOCK_SHA,"scope":scope,"arms":arms,"paired":pairs}

class AdmissionTests(unittest.TestCase):
    def result(self,change=None):
        m=manifest()
        if change:change(m)
        return audit(m,LOCK,LOCK_SHA)
    def expect(self,expected,change):
        self.assertEqual(self.result(change)["status"],expected)
    def test_positive_is_admission_only(self):
        r=self.result()
        self.assertEqual(r["status"],POSITIVE)
        self.assertIn("no all-axis Pareto certification",r["claim_limit"])
    def test_omitted_reference(self):
        self.expect(INVALID,lambda m:m["arms"].pop("zstd-19"))
    def test_omitted_pair(self):
        self.expect(INVALID,lambda m:m["paired"].pop("xz-9e"))
    def test_lock_mismatch(self):
        self.expect(INVALID,lambda m:m.update(reference_lock_sha256=h("other")))
    def test_modified_reference_mode(self):
        self.expect(INVALID,lambda m:m["arms"]["xz-9e"]["reference_spec"]["encode"].remove("-9e"))
    def test_changed_reference_version(self):
        self.expect(INVALID,lambda m:m["arms"]["zstd-19"]["reference_spec"].update(version="different"))
    def test_different_job_same_run(self):
        self.expect(INVALID,lambda m:m["arms"]["xz-9e"]["identity"].update(job_id=203))
    def test_different_attempt(self):
        self.expect(INVALID,lambda m:m["arms"]["xz-9e"]["identity"].update(run_attempt=2))
    def test_different_source(self):
        self.expect(INVALID,lambda m:m["arms"]["xz-9e"]["identity"].update(input_sha256=h("other")))
    def test_wrong_candidate_commit(self):
        self.expect(INVALID,lambda m:m["arms"]["candidate"].update(source_commit="b"*40))
    def test_missing_encode_rss(self):
        self.expect(INCOMPLETE,lambda m:m["arms"]["candidate"]["rss"].pop("encode"))
    def test_one_rss_sample(self):
        self.expect(INCOMPLETE,lambda m:m["arms"]["candidate"]["rss"]["decode"].update(peak_samples_bytes=[200]))
    def test_encode_rss_regression_even_with_decode_win(self):
        self.expect(REJECTED,lambda m:m["arms"]["candidate"]["rss"]["encode"].update(peak_samples_bytes=[500,501,502]))
    def test_decode_rss_regression_even_with_encode_win(self):
        self.expect(REJECTED,lambda m:m["arms"]["candidate"]["rss"]["decode"].update(peak_samples_bytes=[500,501,502]))
    def test_overlapping_memory(self):
        self.expect(INCOMPLETE,lambda m:m["arms"]["candidate"]["rss"]["decode"].update(peak_samples_bytes=[200,301,400]))
    def test_memory_from_wrong_job(self):
        self.expect(INCOMPLETE,lambda m:m["arms"]["candidate"]["rss"]["decode"]["identity"].update(job_id=999))
    def test_missing_distribution_assets(self):
        self.expect(INCOMPLETE,lambda m:m["arms"]["candidate"].update(decoder_footprint_includes_dependencies=False))
    def test_larger_distribution(self):
        self.expect(REJECTED,lambda m:m["arms"]["candidate"].update(decoder_distribution_bytes=1300))
    def test_larger_wire(self):
        self.expect(REJECTED,lambda m:m["arms"]["candidate"].update(complete_wire_bytes=130))
    def test_wire_regression_not_hidden_by_missing_evidence(self):
        def change(m):
            m["arms"]["candidate"].update(complete_wire_bytes=130)
            m["arms"]["candidate"]["rss"].pop("encode")
        self.expect(REJECTED,change)
    def test_cross_codec_encode_must_verify_distinct_wire(self):
        self.expect(INCOMPLETE,lambda m:m["paired"]["xz-9e"]["encode"].update(reference_output_sha256=m["arms"]["candidate"]["wire_sha256"]))
    def test_decode_wrong_input_wire(self):
        self.expect(INCOMPLETE,lambda m:m["paired"]["xz-9e"]["decode"].update(reference_input_sha256=h("unrelated wire")))
    def test_bad_decode_output(self):
        self.expect(REJECTED,lambda m:m["arms"]["candidate"].update(decoded_sha256=h("bad")))
    def test_missing_decode_output(self):
        self.expect(INCOMPLETE,lambda m:m["arms"]["candidate"].pop("decoded_sha256"))
    def test_no_null_validity(self):
        self.expect(INCOMPLETE,lambda m:m["paired"]["xz-9e"]["decode"]["null_pre"].update(timing_valid=False))
    def test_null_wrong_job(self):
        self.expect(INCOMPLETE,lambda m:m["paired"]["xz-9e"]["decode"]["null_pre"]["identity"].update(job_id=999))
    def test_reused_null(self):
        self.expect(INCOMPLETE,lambda m:m["paired"]["xz-9e"]["decode"]["null_post"].update(raw_evidence_sha256=m["paired"]["xz-9e"]["decode"]["null_pre"]["raw_evidence_sha256"]))
    def test_noisy_ci(self):
        self.expect(INCOMPLETE,lambda m:m["paired"]["xz-9e"]["decode"].update(ci95=[0.9,1.1]))
    def test_regressed_ci(self):
        self.expect(REJECTED,lambda m:m["paired"]["xz-9e"]["decode"].update(ci95=[1.01,1.1]))
    def test_boolean_ci(self):
        self.expect(INCOMPLETE,lambda m:m["paired"]["xz-9e"]["decode"].update(ci95=[True,True]))
    def test_fewer_pairs(self):
        self.expect(INCOMPLETE,lambda m:m["paired"]["xz-9e"]["decode"].update(raw_pairs=7))
    def test_missing_raw_gate(self):
        self.expect(INCOMPLETE,lambda m:m["arms"]["candidate"]["hard_gates"]["malformed_input"].pop("evidence_sha256"))
    def test_capability_regression(self):
        self.expect(REJECTED,lambda m:m["arms"]["zstd-19"]["capabilities"].update(random_access=True))
    def test_hard_fail(self):
        self.expect(REJECTED,lambda m:m["arms"]["candidate"]["hard_gates"]["malformed_input"].update(status="fail"))
    def test_malformed_top_level(self):
        self.assertEqual(audit([],LOCK,LOCK_SHA)["status"],INVALID)
    def test_cli_rejects_different_lock_hash(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);m=p/"m.json";l=p/"lock.json";out=p/"out.json"
            m.write_text(json.dumps(manifest()));l.write_bytes(LOCK_BYTES)
            with patch.object(sys,"argv",["a98",str(m),"--reference-lock",str(l),"--reference-lock-sha256",h("other"),"--out",str(out)]):
                self.assertEqual(main(),2)
            self.assertEqual(json.loads(out.read_text())["status"],INVALID)
if __name__=="__main__":unittest.main()
