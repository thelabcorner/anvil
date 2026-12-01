#!/usr/bin/env python3
"""A92 parallel discovery screens. Exploratory only; no Pareto certification."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

P = argparse.ArgumentParser()
P.add_argument("--lane", choices=["profile", "route", "representation"], required=True)
P.add_argument("--file", required=True)
P.add_argument("--base", type=Path, required=True)
P.add_argument("--support", type=Path, required=True)
P.add_argument("--build", type=Path, required=True)
P.add_argument("--out", type=Path, required=True)
A = P.parse_args()
base, support, build, out = (x.resolve() for x in (A.base,A.support,A.build,A.out))
out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(support / "tools"))
from gha_fetch_corpus import SILESIA, SILESIA_BASE, download, extract_single, verify
from a70_version_scout import paired, inspect_ratio_wire
cpu = min(os.sched_getaffinity(0))
exe = build / "anvil"
prefix_n = 1048576
manifest = {"lane":A.lane,"file":A.file,"status":"INCOMPLETE","prefix_bytes":prefix_n,
            "scope":"DISCOVERY_PREFIX_ONLY","cpu":cpu,"observations":{}}
def sha(p):
    return hashlib.file_digest(p.open("rb"),"sha256").hexdigest()
def checkpoint():
    tmp=out/"state.tmp"
    tmp.write_text(json.dumps(manifest,indent=2)+"\n")
    os.replace(tmp,out/"state.json")
def run(label, argv, seconds=180, stdout=None):
    argv = [str(x) for x in argv]
    start=time.monotonic()
    with (out/(label+".stderr")).open("wb") as err, (stdout or out/(label+".stdout")).open("wb") as log:
        p=subprocess.run(["taskset","-c",str(cpu),*argv],stdout=log,stderr=err,timeout=seconds)
    record={"argv":argv,"elapsed_s_diagnostic":time.monotonic()-start,"returncode":p.returncode}
    manifest["observations"][label]=record
    checkpoint()
    if p.returncode: raise RuntimeError(label+" failed")
    return record
def encode(label,flags):
    wire=out/(label+".anv")
    cmd=[exe,"c",src,wire,"--parse=ratio","--bwt-aux=on","--bwt-subblock=8388608","--quiet",*flags]
    rec=run(label+"-encode",["/usr/bin/time","-f","%M","-o",out/(label+"-encode.rss"),*cmd])
    rec.update(bytes=wire.stat().st_size,sha256=sha(wire),route=inspect_ratio_wire(wire,prefix_n))
    checkpoint()
    decoded=out/(label+".decoded")
    dcmd=[exe,"d",wire,decoded,"--quiet"]
    run(label+"-decode",["/usr/bin/time","-f","%M","-o",out/(label+"-decode.rss"),*dcmd])
    if sha(decoded)!=source_hash: raise RuntimeError(label+" roundtrip mismatch")
    decoded.unlink()
    rec["roundtrip"]=True
    checkpoint()
    return wire,cmd,rec
def sessions(label,control,candidate,control_output,candidate_output,expected):
    results={}
    for phase,left,right in (("null-pre",control,control),("ab",control,candidate),("null-post",control,control)):
        # The two commands must write distinct observation paths, including A/A.
        left=[str(control_output) if str(x)==str(control_output) else str(x) for x in left]
        right=[str(candidate_output) if str(x) in (str(control_output),str(candidate_output)) else str(x) for x in right]
        results[phase]=paired(support/"tools",left,right,control_output,candidate_output,expected,label+"-"+phase,out,9)
        manifest["observations"][label+"-paired"]=results
        checkpoint()
    nulls=[results[k] for k in ("null-pre","null-post")]
    valid=all(d["timing_valid"] and d["paired_ratio_ci95"][0]<=1<=d["paired_ratio_ci95"][1] for d in nulls) and results["ab"]["timing_valid"]
    return {"timing_valid_with_nulls":valid,"ab_ci":results["ab"]["paired_ratio_ci95"],"ab_ratio":results["ab"]["paired_ratio_candidate_over_control"]}
checkpoint()
try:
    size,md5=SILESIA[A.file]
    archive=out/"source.zip"
    full=out/"full-source"
    download(SILESIA_BASE.format(name=A.file),archive)
    extract_single(archive,A.file,full)
    verify(full,size,md5)
    full_sha=sha(full)
    src=out/"prefix.bin"
    with full.open("rb") as f: src.write_bytes(f.read(prefix_n))
    full.unlink(); archive.unlink()
    if src.stat().st_size!=prefix_n: raise RuntimeError("prefix length")
    source_hash=sha(src)
    manifest.update(canonical_size=size,canonical_md5=md5,canonical_sha256=full_sha,prefix_sha256=source_hash)
    checkpoint()
    direct=["--ratio-context=off","--ratio-lines=off"]
    if A.lane=="profile":
        wire,cmd,rec=encode("forced-bwt",["--ratio-backend=bwt",*direct])
        for phase,argv in (("encode",cmd),("decode",[exe,"d",wire,out/"profile.decoded","--quiet"])):
            target=out/(phase+".callgrind")
            run(phase+"-profile",["valgrind","--tool=callgrind","--callgrind-out-file="+str(target),*argv],seconds=300)
            run(phase+"-annotate",["callgrind_annotate","--inclusive=yes","--tree=both",target],seconds=60)
        if sha(out/"profile.decoded")!=source_hash: raise RuntimeError("profiled decode mismatch")
        if sha(wire)!=rec["sha256"]: raise RuntimeError("profiled encode changed bytes")
        (out/"profile.decoded").unlink()
        manifest["ruling"]="INSTRUCTION_ATTRIBUTION_ONLY_NO_WALL_TIME_AMDAHL"
    elif A.lane=="route":
        aw,ac,ar=encode("auto",["--ratio-backend=auto",*direct])
        bw,bc,br=encode("bwt",["--ratio-backend=bwt",*direct])
        rw,rc,rr=encode("brotli",["--ratio-backend=brotli",*direct])
        matches=[(n,w,c,r) for n,w,c,r in (("bwt",bw,bc,br),("brotli",rw,rc,rr)) if r["sha256"]==ar["sha256"]]
        manifest["exact_auto_matches"]=[m[0] for m in matches]
        checkpoint()
        if matches:
            n,w,c,r=matches[0]
            ao,co=out/"paired-auto.anv",out/"paired-forced.anv"
            ac=[str(ao) if str(x)==str(aw) else str(x) for x in ac]
            c=[str(co) if str(x)==str(w) else str(x) for x in c]
            manifest["route_oracle"]=sessions("exact-winner",ac,c,ao,co,ar["sha256"])
            manifest["ruling"]="ORACLE_UPPER_BOUND_NOT_A_DEPLOYABLE_SELECTOR"
        else:
            manifest["ruling"]="NO_EXACT_SINGLE_ROUTE_MATCH"
    else:
        # Freeze the reference operating points and compare complete files, not inner payloads.
        bw,bc,br=encode("direct",["--ratio-backend=auto",*direct])
        variants=[("context",["--ratio-backend=auto","--ratio-context=on","--ratio-lines=off"]),
                  ("lines",["--ratio-backend=auto","--ratio-context=off","--ratio-lines=on"])]
        refs={}
        for name,cmd,decode in [
            ("brotli",[build/"brotli_lw","c",src,out/"ref.br"],[build/"brotli_lw","d",out/"ref.br",out/"ref-br.decoded",str(prefix_n)]),
            ("zstd",["zstd","-19","-q","-f",src,"-o",out/"ref.zst"],["zstd","-d","-q","-f",out/"ref.zst","-o",out/"ref-zst.decoded"]),
            ("xz",["xz","-9e","--threads=1","-c",src],["xz","-d","-c",out/"ref.xz"])]:
            ext={"brotli":"br","zstd":"zst","xz":"xz"}[name]
            ref=out/("ref."+ext)
            run("ref-"+name+"-encode",cmd,stdout=ref if name=="xz" else None)
            dpath=out/("ref-"+ext+".decoded")
            run("ref-"+name+"-decode",decode,stdout=dpath if name=="xz" else None)
            if sha(dpath)!=source_hash: raise RuntimeError("reference roundtrip "+name)
            dpath.unlink()
            refs[name]={"bytes":ref.stat().st_size,"sha256":sha(ref)}
            manifest["references"]=refs
            checkpoint()
        for n,flags in variants:
            w,c,r=encode(n,flags)
            r["beats_direct_bytes"]=r["bytes"]<br["bytes"]
            r["beats_all_frozen_reference_bytes"]=all(r["bytes"]<q["bytes"] for q in refs.values())
            checkpoint()
        manifest["ruling"]="BYTE_SCREEN_ONLY_TIMING_AND_FEATURE_GATES_REQUIRED"
    manifest["status"]="COMPLETE"
    checkpoint()
except BaseException as e:
    manifest["failure"]=repr(e)
    checkpoint()
    raise
