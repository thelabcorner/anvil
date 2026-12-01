#!/usr/bin/env python3
"""A121 diagnostic stage budgets and exact compact-page inverse witnesses.
No paired-performance, peak-memory prediction, or codec promotion claim.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
import time
import zipfile

p=argparse.ArgumentParser()
p.add_argument("--key",choices=["mr16","mr64","xray64","mr-global","reymont-global"],required=True)
p.add_argument("--build",type=Path,required=True)
p.add_argument("--support",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--budget-seconds",type=int,required=True)
a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a121-work";work.mkdir(exist_ok=False)
build=a.build.resolve()
sys.path.insert(0,str(a.support.resolve()/"tools"))
from gha_fetch_corpus import SILESIA
PINS={
 "mr16":(15466816088,"ad3b8576ec683d39c6b6578d153da371be35c59aca9f0c33f992744ff8f158cc",46605683147),
 "mr64":(15466161818,"36668416582de65b93bd131b12863467854cb4ceb582e7f46704981e32bc099c",46605683147),
 "xray64":(15466891218,"2d75cf96670bf90a9641960ff495129b26059f2780df596c7436a954bbc1263e",46605683147),
 "mr-global":(15466200158,"7d839e1d33e2bb1c1ffb9c8f0ed18552563a1c4d5cb22f1afd5b7e86e5fc5189",46605211469),
 "reymont-global":(15466055514,"aee347cbd254dcba50ca027a3f5e27d4c4d28f70385b03efb039f4a45e094eba",46605211469),
 "reymont-ref":(15464194344,"5b186fbbfad0b4ada528fca88bafe2349900abbfe841fc0e7a21abe80f4020ba",46602982366)
}
REFS=("brotli-q11-lw30","xz-9e","zstd-19")
file="x-ray" if a.key=="xray64" else "reymont" if a.key=="reymont-global" else "mr"
global_block=a.key.endswith("-global")
ref_key={"mr-global":"mr64","reymont-global":"reymont-ref"}.get(a.key,a.key)
region=16384 if a.key=="mr16" else 65536
size,md5=SILESIA[file]
cpu=min(os.sched_getaffinity(0))
deadline=time.monotonic()+a.budget_seconds
lock_bytes=a.lock.read_bytes();lock=json.loads(lock_bytes)
s={"status":"INCOMPLETE","scope":"EXACT_PACKED_TABLE_WITNESS_AND_DIAGNOSTIC_STAGE_BUDGET_NOT_NATIVE_PARETO_OR_MEMORY_CLAIM",
   "key":a.key,"file":file,"source_bytes":size,"source_md5":md5,"region":region,"global_block":global_block,
   "cpu":cpu,"reference_lock_sha256":hashlib.sha256(lock_bytes).hexdigest(),"archives":{},"runs":{}}
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def save():
    tmp=out/"state.tmp";tmp.write_text(json.dumps(s,indent=2)+"\n");os.replace(tmp,out/"state.json")
def remaining(limit):
    n=min(limit,deadline-time.monotonic()-12)
    require(n>1,"budget exhausted");return n
def member(z,name):
    matches=[x for x in z.namelist() if x==name or x.endswith("/"+name)]
    require(len(matches)==1,"archive member "+name);return z.read(matches[0])
def archive(key):
    aid,pin,rid=PINS[key];path=work/(key+".zip")
    errors=[]
    for attempt in range(3):
        with path.open("wb") as f:
            r=subprocess.run(["gh","api",f"repos/thelabcorner/anvil/actions/artifacts/{aid}/zip"],
                 stdout=f,stderr=subprocess.PIPE,timeout=remaining(180))
        if r.returncode==0:break
        err=r.stderr.decode(errors="replace");errors.append(err)
        (out/(key+"-transport.json")).write_text(json.dumps(errors,indent=2))
        require("HTTP 503" in err or "HTTP 502" in err or "HTTP 504" in err,"nontransient archive retrieval failure "+err)
        if attempt<2:time.sleep(2*(attempt+1))
    require(r.returncode==0,"archive retrieval exhausted")
    require(sha(path)==pin,"archive SHA "+key)
    z=zipfile.ZipFile(path)
    require(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()),"archive integrity")
    dispatch=dict(line.split("=",1) for line in member(z,"dispatch.txt").decode().splitlines())
    require(dispatch["run"]==str(rid) and dispatch["attempt"]=="1","dispatch provenance")
    require(member(z,"reference-lock.json")==lock_bytes,"frozen lock")
    prev=json.loads(member(z,"state.json"))
    require(prev["status"]=="COMPLETE" and prev["file"]==file and prev["source_bytes"]==size,"prior source identity")
    (out/(key+"-prior-state.json")).write_bytes(member(z,"state.json"))
    (out/(key+"-prior-dispatch.txt")).write_bytes(member(z,"dispatch.txt"))
    s["archives"][key]={"id":aid,"sha256":pin,"run":rid,"source_sha256":prev["source_sha256"]};save()
    return z,prev,path
def import_wire(z,filename,wire_bytes,wire_sha):
    raw=member(z,filename)
    require(len(raw)==wire_bytes and digest(raw)==wire_sha,"wire identity "+filename)
    path=work/filename;path.write_bytes(raw);return path
def capture_version(argv,label):
    r=subprocess.run(argv,capture_output=True,text=True,check=True,timeout=remaining(30))
    (out/(label+".txt")).write_text(r.stdout+r.stderr);return r.stdout.strip()
def command(name,dest):
    if name in ("profile","oracle","unmodified"):
        exe=build/("a114" if name=="unmodified" else "a121")
        args=[str(exe),"d",str(wires["candidate"]),str(dest)]
        stdout="/dev/null"
    else:
        exe={"brotli-q11-lw30":build/"brotli_lw","xz-9e":Path(shutil.which("xz")).resolve(),"zstd-19":Path(shutil.which("zstd")).resolve()}[name]
        args=[str(exe),*[{"{input}":str(wires[name]),"{output}":str(dest),"{original_bytes}":str(size)}.get(x,x) for x in lock["references"][name]["decode"][1:]]]
        stdout=str(dest) if name=="xz-9e" else "/dev/null"
    return ["bash","-c",'exec "$@" > "$0"',stdout,*args]
def rows(stderr,prefix):
    return [{k:int(v) for k,v in (x.split("=",1) for x in line.split()[1:])}
            for line in stderr.splitlines() if line.startswith(prefix+" ")]
def observe(name,rep):
    label=f"{name}-{rep}";dest=work/"decoded.tmp";dest.unlink(missing_ok=True)
    rss=out/(label+".rss")
    env=os.environ.copy()
    for k in ("A121_ORACLE","XZ_OPT","XZ_DEFAULTS","ZSTD_CLEVEL","ZSTD_NBTHREADS"):env.pop(k,None)
    if name=="oracle":env["A121_ORACLE"]="1"
    argv=["taskset","-c",str(cpu),"/usr/bin/time","-f","%M","-o",str(rss),*command(name,dest)]
    t=time.monotonic_ns()
    with (out/(label+".stdout")).open("wb") as so,(out/(label+".stderr")).open("wb") as se:
        proc=subprocess.run(argv,stdout=so,stderr=se,env=env,timeout=remaining(300))
    elapsed=time.monotonic_ns()-t
    require(proc.returncode==0,label+" decoder failure "+str(proc.returncode))
    require(dest.stat().st_size==size and sha(dest)==source,label+" source SHA")
    with dest.open("rb") as f:require(hashlib.file_digest(f,"md5").hexdigest()==md5,label+" canonical MD5")
    dest.unlink()
    stderr=(out/(label+".stderr")).read_text(errors="replace")
    rec={"argv":argv,"returncode":proc.returncode,"elapsed_ns_diagnostic":elapsed,
         "peak_rss_kib_diagnostic":int(rss.read_text().strip()),"output_sha256":source,"output_bytes":size}
    if name in ("profile","oracle"):
        stage=rows(stderr,"A121_STAGE");inv=rows(stderr,"A121_INVERSE")
        expected=1 if global_block else (size+1048575)//1048576
        require(len(stage)==len(inv)==expected and sum(x["n"] for x in stage)==sum(x["n"] for x in inv)==size,"block coverage")
        for t,q in zip(stage,inv):
            require(t["n"]==q["n"] and q["oracle"]==int(name=="oracle") and q["dense_bytes"]==4*(q["n"]+1),"inverse identity")
            require(q["init_ns"]+q["dense_walk_ns"]<=t["inverse_ns"],"nested time coverage")
            if name=="oracle":
                require(q["holes"]==2 and q["compact_bytes"]==q["page_bytes"]+q["payload_bytes"]+8,"compact accounting")
                require(q["page_bytes"]==12*((q["n"]+64)//64),"page directory accounting")
            else:require(q["compact_bytes"]==q["packing_ns"]==q["verify_ns"]==q["packed_walk_ns"]==0,"profile contaminated by oracle")
        rec["stages"]=stage;rec["inverse"]=inv
        rec["stage_totals_ns"]={k:sum(x[k] for x in stage) for k in ("header_ns","setup_ns","expand_ns","finish_ns","inverse_ns","output_ns")}
        rec["inverse_totals_ns"]={k:sum(x[k] for x in inv) for k in ("init_ns","dense_walk_ns","packing_ns","verify_ns","packed_walk_ns")}
        if name=="oracle":
            rec["maximum_dense_table_bytes"]=max(x["dense_bytes"] for x in inv)
            rec["maximum_compact_table_bytes"]=max(x["compact_bytes"] for x in inv)
            rec["maximum_compact_core_allocation_bytes"]=max(x["n"]+x["compact_bytes"]+x["bucket_bytes"]+x["fastbits_bytes"]+4*(1+(x["n"]-1)//x["rate"]) for x in inv)
    s["runs"].setdefault(name,[]).append(rec);save();return rec
save()
try:
    require(lock["schema"]==2 and lock["required_references"]==list(REFS),"reference lock")
    bv=capture_version(["dpkg-query","-W","-f=${Version}","libbrotli-dev"],"brotli-version")
    xv=capture_version(["xz","--version"],"xz-version")
    zv=capture_version(["zstd","--version"],"zstd-version")
    require(bv==lock["references"][REFS[0]]["version"],"Brotli version")
    require(xv.splitlines()[0]=="xz (XZ Utils) "+lock["references"][REFS[1]]["version"],"xz version")
    require(re.search(r"\bv"+re.escape(lock["references"][REFS[2]]["version"])+r"\b",zv),"zstd version")
    s["reference_versions"]={REFS[0]:bv,REFS[1]:xv,REFS[2]:zv};save()
    z,prev,path=archive(ref_key)
    source=prev["source_sha256"];s["source_sha256"]=source
    wires={}
    with z:
        require(set(prev["arms"])=={"candidate",*REFS},"reference arm coverage")
        for name in REFS:
            arm=prev["arms"][name];w=arm["wire"]
            require(arm["roundtrip"]["sha256"]==source and arm["roundtrip"]["bytes"]==size,"prior ref roundtrip")
            wires[name]=import_wire(z,name+".wire",w["bytes"],w["sha256"])
        if not global_block:
            require(prev["region_tokens"]==region,"prior region")
            arm=prev["arms"]["candidate"];w=arm["wire"]
            require(arm["roundtrip"]["sha256"]==source and arm["roundtrip"]["bytes"]==size,"prior candidate roundtrip")
            wires["candidate"]=import_wire(z,"candidate.wire",w["bytes"],w["sha256"])
    path.unlink()
    if global_block:
        z,prev,path=archive(a.key)
        with z:
            require(prev["source_sha256"]==source,"cross-archive source")
            arm=prev["arms"]["global-64k"]
            require(arm["cap_bytes"]==134217728 and arm["region_tokens"]==65536 and arm["roundtrip_sha256"]==source and arm["scoped_truncation_pass"] is True,"global arm scope")
            wires["candidate"]=import_wire(z,"global-64k.wire",arm["wire_bytes"],arm["wire_sha256"])
        path.unlink()
    s["wires"]={k:{"bytes":v.stat().st_size,"sha256":sha(v)} for k,v in wires.items()};save()
    names=["profile",*REFS]+([] if global_block else ["unmodified"])
    for rep in range(3):
        order=names[rep:]+names[:rep]
        for name in order:observe(name,rep)
    # Independent exact packed-table check only AFTER collecting dense
    # diagnostics. Its dense+compact+duplicate-output RSS is not a candidate.
    oracle=observe("oracle",0)
    s["diagnostic_median_elapsed_ns"]={k:statistics.median(x["elapsed_ns_diagnostic"] for x in v) for k,v in s["runs"].items() if k!="oracle"}
    s["diagnostic_median_stage_ns"]={k:statistics.median(x["stage_totals_ns"][k] for x in s["runs"]["profile"]) for k in s["runs"]["profile"][0]["stage_totals_ns"]}
    s["diagnostic_median_inverse_ns"]={k:statistics.median(x["inverse_totals_ns"][k] for x in s["runs"]["profile"]) for k in ("init_ns","dense_walk_ns")}
    s["compact_core_accounting"]={k:oracle[k] for k in ("maximum_dense_table_bytes","maximum_compact_table_bytes","maximum_compact_core_allocation_bytes")}
    s["status"]="COMPLETE";save()
    print(json.dumps({k:v for k,v in s.items() if k!="runs"},sort_keys=True),flush=True)
except BaseException as e:
    s["failure"]=repr(e);save();raise
