#!/usr/bin/env python3
"""A99 independent exact-wire renormalization replication and dual RSS observations."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

p=argparse.ArgumentParser()
p.add_argument("--backend", choices=["bwt","brotli"], required=True)
p.add_argument("--file", required=True)
p.add_argument("--old", type=Path, required=True)
p.add_argument("--new", type=Path, required=True)
p.add_argument("--support", type=Path, required=True)
p.add_argument("--out", type=Path, required=True)
a=p.parse_args()
old=a.old.resolve()
new=a.new.resolve() if a.new else None
support=a.support.resolve()
out=a.out.resolve()
out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a99-work"
work.mkdir(exist_ok=False)
sys.path.insert(0,str(support/"tools"))
from gha_fetch_corpus import SILESIA,SILESIA_BASE,download,extract_single,verify
from a70_version_scout import paired,inspect_ratio_wire

cpu=min(os.sched_getaffinity(0))
state={"status":"INCOMPLETE","lane":"renorm-replication","backend":a.backend,"file":a.file,"cpu":cpu,"scope":"INDEPENDENT_RUNNER_REPLICATION_AND_ADDITIONAL_CANONICAL_STRATA_NOT_HELDOUT","observations":{}}
def sha(path):
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def checkpoint():
    tmp=out/"state.tmp"
    tmp.write_text(json.dumps(state,indent=2)+"\n",encoding="utf-8")
    os.replace(tmp,out/"state.json")
def invoke(label,argv,timeout=300,expect=0):
    argv=[str(x) for x in argv]
    start=time.monotonic()
    try:
        with (out/(label+".stdout")).open("wb") as so,(out/(label+".stderr")).open("wb") as se:
            proc=subprocess.run(["taskset","-c",str(cpu),"/usr/bin/time","-f","%M","-o",str(out/(label+".rss")),*argv],stdout=so,stderr=se,timeout=timeout)
        rec={"argv":argv,"seconds_one_shot":time.monotonic()-start,"returncode":proc.returncode,
             "peak_rss_kib_one_shot":int((out/(label+".rss")).read_text().splitlines()[-1])}
        state["observations"][label]=rec
        checkpoint()
        if proc.returncode!=expect: raise RuntimeError(label+" unexpected return code")
        return rec
    except BaseException as e:
        state["observations"].setdefault(label,{"argv":argv,"failure":repr(e)})
        checkpoint()
        raise
def enc(exe,src,dst,backend):
    return [exe,"c",src,dst,"--parse=ratio","--ratio-backend="+backend,
            "--ratio-context=off","--ratio-lines=off","--bwt-aux=on","--bwt-subblock=8388608","--quiet"]
def dec(exe,src,dst):
    return [exe,"d",src,dst,"--quiet"]
def verified_decode(label,exe,wire,expected):
    dst=work/(label+".decoded")
    rec=invoke(label,dec(exe,wire,dst))
    rec["output_sha256"]=sha(dst)
    if rec["output_sha256"]!=expected: raise RuntimeError(label+" roundtrip mismatch")
    dst.unlink()
    checkpoint()
def paired_triplet(label,control,candidate,left,right,expected):
    def replace_output(cmd):
        return [str(right) if str(x)==str(left) else str(x) for x in cmd]
    results={}
    for phase,lc,rc in (("null-pre",control,replace_output(control)),("ab",control,candidate),("null-post",control,replace_output(control))):
        results[phase]=paired(support/"tools",[str(x) for x in lc],[str(x) for x in rc],left,right,expected,label+"-"+phase,out,9)
        state["observations"][label+"-paired"]=results
        checkpoint()
    valid=all(results[k]["timing_valid"] and results[k]["paired_ratio_ci95"][0]<=1<=results[k]["paired_ratio_ci95"][1] for k in ("null-pre","null-post")) and results["ab"]["timing_valid"]
    return {"valid":valid,"ratio":results["ab"]["paired_ratio_candidate_over_control"],"ci95":results["ab"]["paired_ratio_ci95"]}
def wire_record(wire,n):
    return {"bytes":wire.stat().st_size,"sha256":sha(wire),"route":inspect_ratio_wire(wire,n)}
checkpoint()
try:
    size,md5=SILESIA[a.file]
    src=work/a.file
    archive=work/"source.zip"
    download(SILESIA_BASE.format(name=a.file),archive)
    extract_single(archive,a.file,src)
    verify(src,size,md5)
    archive.unlink()
    source_hash=sha(src)
    state.update(source_bytes=size,source_md5=md5,source_sha256=source_hash)
    checkpoint()
    if True:
        if new is None: raise RuntimeError("missing candidate executable")
        old_wire,new_wire=out/"old.anv",out/"new.anv"
        r=invoke("old-encode",enc(old,src,old_wire,a.backend)); r.update(wire_record(old_wire,size)); checkpoint()
        r=invoke("new-encode",enc(new,src,new_wire,a.backend)); r.update(wire_record(new_wire,size)); checkpoint()
        old_hash=sha(old_wire)
        if sha(new_wire)!=old_hash: raise RuntimeError("candidate encoder changed wire")
        for label,exe,wire in (("old-old-decode",old,old_wire),("new-old-decode",new,old_wire),("old-new-decode",old,new_wire),("new-new-decode",new,new_wire)):
            verified_decode(label,exe,wire,source_hash)
        truncated=work/"truncated.anv"
        with old_wire.open("rb") as f: truncated.write_bytes(f.read()[:-1])
        for name,exe in (("old",old),("new",new)):
            dest=work/(name+"-truncated.decoded")
            invoke(name+"-truncated",dec(exe,truncated,dest),expect=1)
            if dest.exists() or Path(str(dest)+".anvil-part").exists(): raise RuntimeError("truncation left output")
            if (out/(name+"-truncated.stderr")).read_text().strip()!="anvil: truncated block payload": raise RuntimeError("unexpected truncation diagnostic")
        state["byte_exact_four_way"]=True
        checkpoint()
        left,right=work/"timed-old.anv",work/"timed-new.anv"
        state["encode_effect"]=paired_triplet("encode",enc(old,src,left,a.backend),enc(new,src,right,a.backend),left,right,old_hash)
        checkpoint()
        left,right=work/"timed-old.decoded",work/"timed-new.decoded"
        state["decode_effect"]=paired_triplet("decode",dec(old,old_wire,left),dec(new,old_wire,right),left,right,source_hash)
        checkpoint()
        # Exact same input/output verification as the timing arms; RSS is
        # measured in separate fresh processes, not inferred from timings.
        rss={"encode":{"old":[],"new":[]},"decode":{"old":[],"new":[]}}
        for phase in ("encode","decode"):
            for rep in range(5):
                order=(("old",old),("new",new)) if rep%2==0 else (("new",new),("old",old))
                for name,exe in order:
                    target=work/f"rss-{phase}-{name}.out"
                    target.unlink(missing_ok=True)
                    cmd=enc(exe,src,target,a.backend) if phase=="encode" else dec(exe,old_wire,target)
                    record=invoke(f"rss-{phase}-{rep}-{name}",cmd)
                    expected=old_hash if phase=="encode" else source_hash
                    if sha(target)!=expected: raise RuntimeError("RSS repetition output identity")
                    target.unlink()
                    record["output_sha256"]=expected
                    rss[phase][name].append(record["peak_rss_kib_one_shot"]*1024)
                    state["rss_samples_bytes"]=rss;checkpoint()
        def memory_status(phase):
            o,n=rss[phase]["old"],rss[phase]["new"]
            if max(n)<=min(o): return "OBSERVED_NONREGRESSION"
            if min(n)>max(o): return "OBSERVED_REGRESSION"
            return "OVERLAP_INCONCLUSIVE"
        state["memory"]={phase:memory_status(phase) for phase in rss}
        state["ruling"]="REPLICATION_ONLY_EXTERNAL_REFERENCE_AND_FULL_RESOURCE_GATES_REMAIN"
    state["status"]="COMPLETE"
    checkpoint()
    print(json.dumps({k:v for k,v in state.items() if k!="observations"},sort_keys=True),flush=True)
except BaseException as e:
    state["failure"]=repr(e)
    checkpoint()
    raise
