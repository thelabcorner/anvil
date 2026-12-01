"""Hosted-only A100 protocol acceptance; no codec benchmark or speed claim."""
from __future__ import annotations
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

if os.environ.get("GITHUB_ACTIONS") != "true":
    raise unittest.SkipTest("A100 executes only on GitHub Actions")

ROOT=Path(__file__).resolve().parents[1]
A70=Path(os.environ["A70_ROOT"]).resolve()
sys.path.insert(0,str(ROOT/"tools"))
from a100_cross_codec_capture import run_capture,PINNED_RUNNER_SHA256
spec=importlib.util.spec_from_file_location("a100_frozen_fixtures",A70/"tests/test_a70_capture_protocol.py")
fixture=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=fixture
spec.loader.exec_module(fixture)
RUNNER=A70/"tools/paired_bench.py"
PAYLOADS={"control":fixture.PAYLOAD,"candidate":b"distinct reference wire representation\x00\x01\xff"}
HASHES={arm:hashlib.sha256(data).hexdigest() for arm,data in PAYLOADS.items()}

class DistinctProcesses(fixture.FakeProcesses):
    def __init__(self, *, swap=False, **kw):
        super().__init__(**kw)
        self.swap=swap
    def run(self,argv,**kw):
        index=len(self.calls)
        result=super().run(argv,**kw)
        if result.returncode==0 and index!=self.fail_call:
            arm=argv[0]
            if self.swap and index>=4: arm="candidate" if arm=="control" else "control"
            Path(argv[1]).write_bytes(PAYLOADS[arm])
        return result

def args_for(work,reps=9):
    args=fixture.runner_arguments(work,reps)
    args[args.index("--expected-sha256")+1]=HASHES["control"]
    return args

def invoke(work,reps=9,*,fake=None,expected=None,args=None):
    fake=fake or DistinctProcesses()
    module=fixture.load_module("a100_frozen_driver_"+str(id(fake)),RUNNER)
    args=args if args is not None else args_for(work,reps)
    expected=HASHES if expected is None else expected
    with fixture.fixture_environment(module,fake):
        return run_capture(RUNNER,PINNED_RUNNER_SHA256,work/"events.jsonl",work/"state.json",args,
                           expected_hashes=expected,module=module)

def read(work,name):
    return json.loads((work/name).read_text())
def events(work):
    return [json.loads(x) for x in (work/"events.jsonl").read_text().splitlines()]

class PerArmCaptureTests(unittest.TestCase):
    def test_frozen_runner_identity(self):
        self.assertEqual(hashlib.sha256(RUNNER.read_bytes()).hexdigest(),PINNED_RUNNER_SHA256)
    def test_different_wire_hashes_same_schedule_and_estimator(self):
        for reps in (9,13):
            with self.subTest(reps=reps),tempfile.TemporaryDirectory() as td:
                old,new=Path(td)/"old",Path(td)/"new"
                base_fake=fixture.FakeProcesses()
                fixture.invoke_fixture(old,reps,wrapped=True,fake=base_fake)
                fake=DistinctProcesses()
                state=invoke(new,reps,fake=fake)
                self.assertTrue(state["complete"])
                self.assertEqual(state["expected_output_sha256_by_arm"],HASHES)
                self.assertEqual(state["verified_arms"],2*reps)
                self.assertEqual([x[0] for x in fake.calls],[x[0] for x in base_fake.calls])
                a,b=read(old,"summary.json"),read(new,"summary.json")
                for key in ("pairs","paired_ratio_ci95","paired_ratio_candidate_over_control","timing_valid","status","ambient"):
                    self.assertEqual(a[key],b[key],key)
                for arm,h in HASHES.items():
                    self.assertEqual(b["observed_outputs"][arm]["sha256"],h)
                    self.assertEqual(b["observed_outputs"][arm]["bytes"],len(PAYLOADS[arm]))
                ev=events(new)
                self.assertEqual(ev[0]["expected_output_sha256_by_arm"],HASHES)
                self.assertTrue(all(x["schema"]==2 for x in ev))
                for row in [x for x in ev if x["event"]=="VERIFIED"]:
                    self.assertEqual(row["expected_output_sha256"],HASHES[row["arm"]])
                    self.assertEqual(row["observation"]["sha256"],HASHES[row["arm"]])
                with (new/"raw.csv").open(newline="") as f:
                    rows=list(csv.DictReader(f))
                self.assertEqual(len(rows),2*reps)
                for row in rows:self.assertEqual(row["observed_sha256"],HASHES[row["arm"]])
    def test_equal_hash_compatibility(self):
        with tempfile.TemporaryDirectory() as td:
            work=Path(td)
            h=HASHES["control"]
            state=invoke(work,fake=fixture.FakeProcesses(),expected={"control":h,"candidate":h})
            self.assertTrue(state["complete"])
    def test_swapped_output_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            work=Path(td)
            fake=DistinctProcesses(swap=True)
            with self.assertRaises(RuntimeError):invoke(work,fake=fake)
            state=read(work,"state.json")
            self.assertFalse(state["complete"])
            self.assertEqual(state["verified_arms"],0)
            self.assertEqual(len(fake.calls),5)
    def test_bad_or_missing_output_never_accepted(self):
        for fault in ("wrong_hash","missing"):
            for call in (4,5,9):
                with self.subTest(fault=fault,call=call),tempfile.TemporaryDirectory() as td:
                    work=Path(td)
                    for arm in HASHES:(work/(arm+".out")).write_bytes(PAYLOADS[arm])
                    fake=DistinctProcesses(fail_call=call,failure=fault)
                    with self.assertRaises(RuntimeError):invoke(work,fake=fake)
                    state=read(work,"state.json")
                    self.assertFalse(state["complete"])
                    self.assertEqual(state["verified_arms"],call-4)
                    self.assertFalse((work/"summary.json").exists())
    def test_ambiguous_or_invalid_expectations_rejected_before_execution(self):
        for bad in ({},{"control":HASHES["control"]},{"control":HASHES["control"],"candidate":"not-a-hash"},{"control":HASHES["candidate"],"candidate":HASHES["candidate"]},{"control":HASHES["control"],"candidate":HASHES["candidate"],"extra":HASHES["control"]}):
            with self.subTest(bad=bad),tempfile.TemporaryDirectory() as td:
                work=Path(td);fake=DistinctProcesses()
                with self.assertRaises(ValueError):invoke(work,fake=fake,expected=bad)
                self.assertEqual(fake.calls,[])
                self.assertFalse((work/"events.jsonl").exists())
    def test_alias_rejected_before_execution(self):
        for symlink in (False,True):
            with self.subTest(symlink=symlink),tempfile.TemporaryDirectory() as td:
                work=Path(td);args=args_for(work)
                if symlink:
                    (work/"candidate.out").symlink_to(work/"control.out")
                else:
                    args[args.index("--candidate-observe")+1]=str(work/"control.out")
                fake=DistinctProcesses()
                with self.assertRaises(ValueError):invoke(work,fake=fake,args=args)
                self.assertEqual(fake.calls,[])
    def test_interrupted_command_no_positive_result(self):
        with tempfile.TemporaryDirectory() as td:
            work=Path(td)
            fake=DistinctProcesses(fail_call=7,failure="timeout")
            with self.assertRaises(subprocess.TimeoutExpired):invoke(work,fake=fake)
            state=read(work,"state.json")
            self.assertEqual(state["status"],"INCOMPLETE")
            self.assertFalse(state["timing_valid"])
            self.assertEqual(state["verified_arms"],3)
    def test_real_subprocess_distinct_wire_smoke(self):
        with tempfile.TemporaryDirectory() as td:
            work=Path(td);args=args_for(work)
            for arm in HASHES:
                command=[sys.executable,"-c","from pathlib import Path; import sys; Path(sys.argv[1]).write_bytes(bytes.fromhex(sys.argv[2]))",str(work/(arm+".out")),PAYLOADS[arm].hex()]
                args[args.index("--"+arm+"-json")+1]=json.dumps(command)
            state=run_capture(RUNNER,PINNED_RUNNER_SHA256,work/"events.jsonl",work/"state.json",args,expected_hashes=HASHES)
            self.assertTrue(state["complete"])
            self.assertEqual(state["verified_arms"],18)
            # No speed inference from synthetic subprocesses.
            for arm,h in HASHES.items():self.assertEqual(read(work,"summary.json")["observed_outputs"][arm]["sha256"],h)

if __name__=="__main__":unittest.main()
