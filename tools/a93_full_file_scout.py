#!/usr/bin/env python3
"""A93 pre-outcome full-file causal scouts, not all-axis certification."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

p=argparse.ArgumentParser()
p.add_argument("--lane", choices=["arithmetic","routing"], required=True)
p.add_argument("--file", required=True)
p.add_argument("--old", type=Path, required=True)
p.add_argument("--new", type=Path)
p.add_argument("--support", type=Path, required=True)
p.add_argument("--out", type=Path, required=True)
a=p.parse_args()
old=a.old.resolve()
new=a.new.resolve() if a.new else None
support=a.support.resolve()
out=a.out.resolve()
out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a93-work"
work.mkdir(exist_ok=False)
sys.path.insert(0,str(support/"tools"))
from gha_fetch_corpus import SILESIA,SILESIA_BASE,download,extract_single,verify
from a70_version_scout import paired,inspect_ratio_wire

cpu=min(os.sched_getaffinity(0))
state={"status":"INCOMPLETE","lane":a.lane,"file":a.file,"cpu":cpu,"scope":"FULL_CANONICAL_DISCOVERY_NOT_HELDOUT","observations":{}}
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
    if a.lane=="arithmetic":
        if new is None: raise RuntimeError("missing candidate executable")
        old_wire,new_wire=out/"old.anv",out/"new.anv"
        r=invoke("old-encode",enc(old,src,old_wire,"bwt")); r.update(wire_record(old_wire,size)); checkpoint()
        r=invoke("new-encode",enc(new,src,new_wire,"bwt")); r.update(wire_record(new_wire,size)); checkpoint()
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
        state["encode_effect"]=paired_triplet("encode",enc(old,src,left,"bwt"),enc(new,src,right,"bwt"),left,right,old_hash)
        checkpoint()
        left,right=work/"timed-old.decoded",work/"timed-new.decoded"
        state["decode_effect"]=paired_triplet("decode",dec(old,old_wire,left),dec(new,old_wire,right),left,right,source_hash)
        state["ruling"]="CAUSAL_FULL_FILE_SCOUT_REQUIRES_INDEPENDENT_REPLICATION_AND_ALL_AXIS_VALIDATION"
    else:
        # Freeze a simple, deterministic shadow selector BEFORE observing results.
        # No filenames or fitted labels participate in the decision.
        auto=out/"auto.anv"
        auto_rec=invoke("auto",enc(old,src,auto,"auto")); auto_rec.update(wire_record(auto,size)); checkpoint()
        verified_decode("auto-roundtrip",old,auto,source_hash)
        sample_n=65536
        positions=[0,(size-sample_n)//2,size-sample_n]
        votes=[]
        started=time.monotonic()
        for i,offset in enumerate(positions):
            sample=work/f"sample-{i}.bin"
            with src.open("rb") as f:
                f.seek(offset); sample.write_bytes(f.read(sample_n))
            sample_hash=sha(sample)
            record={"offset":offset,"sha256":sample_hash,"bytes":sample_n,"wires":{}}
            for backend in ("bwt","brotli"):
                wire=work/f"sample-{i}-{backend}.anv"
                rec=invoke(f"sample-{i}-{backend}",enc(old,sample,wire,backend))
                record["wires"][backend]={"bytes":wire.stat().st_size,"sha256":sha(wire)}
            b,r=(record["wires"][k]["bytes"] for k in ("bwt","brotli"))
            # Exact integer threshold: smaller candidate must save >=2% of larger.
            vote="bwt" if b*100<=r*98 else "brotli" if r*100<=b*98 else "abstain"
            record["vote"]=vote
            votes.append(vote)
            state.setdefault("samples",[]).append(record)
            checkpoint()
        choice=votes[0] if len(set(votes))==1 and votes[0]!="abstain" else "auto"
        candidate=out/"selected.anv"
        rec=invoke("selected",enc(old,src,candidate,choice)); rec.update(wire_record(candidate,size))
        total=time.monotonic()-started
        state["decision"]={"backend":choice,"votes":votes,"selector_including_encode_seconds_one_shot":total,
            "auto_seconds_one_shot":auto_rec["seconds_one_shot"],
            "complete_wire_delta_bytes":candidate.stat().st_size-auto.stat().st_size,
            "exact_auto_bytes":sha(candidate)==sha(auto)}
        checkpoint()
        verified_decode("selected-roundtrip",old,candidate,source_hash)
        state["ruling"]="FROZEN_SELECTOR_DISCOVERY_ONLY_NO_PAIRED_SPEED_OR_HOLDOUT_CLAIM"
    state["status"]="COMPLETE"
    checkpoint()
    print(json.dumps({k:v for k,v in state.items() if k!="observations"},sort_keys=True),flush=True)
except BaseException as e:
    state["failure"]=repr(e)
    checkpoint()
    raise
