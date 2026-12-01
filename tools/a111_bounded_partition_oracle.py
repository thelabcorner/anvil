#!/usr/bin/env python3
"""A111 exact restricted partition oracle. No production encoder/speed claim."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys
import time
import zipfile

p=argparse.ArgumentParser()
p.add_argument("--file",choices=["mr","xml","reymont","samba","sao","ooffice"],required=True)
p.add_argument("--build",type=Path,required=True)
p.add_argument("--support",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--budget-seconds",type=int,required=True)
a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a111-work";work.mkdir(exist_ok=False)
build=a.build.resolve()
sys.path.insert(0,str(a.support.resolve()/"tools"))
from gha_fetch_corpus import SILESIA,SILESIA_BASE,download,extract_single,verify
from a70_version_scout import run
STEP=262144;MIN=65536;CAP=1048576
PINS={
 "mr":(15464082591,"ecd443ca44bf0f5086f84baecfb7afa2d4008964236481d7fccf75efa6a21c69",46600588067),
 "sao":(15464936371,"8bcdd48e63a699cb397e2c165180673bc7c6e51099831561f9c55d2852b775c7",46602982366),
 "xml":(15464886514,"d820d623aa217fdd278c7b11e092283967838ebd61d6f5ffe267e411a56d7bee",46602982366),
 "ooffice":(15464781572,"ea2dab973ef33ab2b7b3c21f6c8e9d108d2e1c808d512c90f2c6a9c65e6b2145",46602982366),
 "samba":(15464452603,"e3cf35fbd917fd1bd5fa746432836685917aef1339f3b61fc2087b02fdde652c",46602982366),
 "reymont":(15464194344,"5b186fbbfad0b4ada528fca88bafe2349900abbfe841fc0e7a21abe80f4020ba",46602982366)
}
deadline=time.monotonic()+a.budget_seconds
s={"status":"INCOMPLETE","scope":"RESTRICTED_BYTE_COST_ORACLE_NOT_A_PRACTICAL_ENCODER_OR_PARETO_CLAIM","file":a.file,"step":STEP,"min_block":MIN,"max_block":CAP}
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def digest(data):return hashlib.sha256(data).hexdigest()
def save():
    tmp=out/"state.tmp";tmp.write_text(json.dumps(s,indent=2)+"\n");os.replace(tmp,out/"state.json")
def remaining(limit):
    n=min(limit,deadline-time.monotonic()-12)
    require(n>1,"oracle budget exhausted");return n
def interrupted(signum,frame):raise RuntimeError("interrupted "+str(signum))
signal.signal(signal.SIGTERM,interrupted)
def member(z,name):
    m=[x for x in z.namelist() if x==name or x.endswith("/"+name)]
    require(len(m)==1,"missing/ambiguous archive member "+name);return z.read(m[0])
def decode(exe,wire,dest,expected,length,label=None):
    dest.unlink(missing_ok=True)
    run([str(exe),"d",str(wire),str(dest)],timeout=remaining(180),evidence_prefix=(out/label if label else None))
    require(dest.stat().st_size==length and sha(dest)==expected,"decoded identity")
    dest.unlink()
def encode(raw,wire,expected,length,tag=None):
    start=time.monotonic()
    res=run([str(build/"a102"),"c",str(raw),str(wire)],timeout=remaining(180),evidence_prefix=(out/tag if tag else None))
    h=sha(wire);size=wire.stat().st_size
    decode(build/"a102",wire,work/"decoded.tmp",expected,length,tag+"-decode" if tag else None)
    return {"wire_bytes":size,"wire_sha256":h,"source_sha256":expected,"source_bytes":length,"encode_and_verify_diagnostic_s":time.monotonic()-start}
save()
try:
    n,md5=SILESIA[a.file];src=work/a.file;archive=work/"source.zip"
    download(SILESIA_BASE.format(name=a.file),archive);extract_single(archive,a.file,src);verify(src,n,md5);archive.unlink()
    source=sha(src);data=src.read_bytes()
    s.update(source_bytes=n,source_md5=md5,source_sha256=source);save()
    # Reuse exact previous compressed bytes only. No cross-host timings.
    aid,pin,rid=PINS[a.file];az=work/"prior.zip"
    with az.open("wb") as f:
        subprocess.run(["gh","api",f"repos/thelabcorner/anvil/actions/artifacts/{aid}/zip"],stdout=f,check=True,timeout=remaining(180))
    require(sha(az)==pin,"archive SHA")
    with zipfile.ZipFile(az) as z:
        require(z.testzip() is None,"archive integrity")
        require(member(z,"reference-lock.json")==a.lock.read_bytes(),"locked references")
        previous=json.loads(member(z,"state.json"))
        dispatch=dict(x.split("=",1) for x in member(z,"dispatch.txt").decode().splitlines())
        require(dispatch["run"]==str(rid) and dispatch["attempt"]=="1","prior dispatch")
        require(previous["status"]=="COMPLETE" and previous["file"]==a.file and previous["source_bytes"]==n and previous["source_sha256"]==source,"prior source")
        names=("candidate","xz-9e") if a.file=="mr" else ("candidate","brotli-q11-lw30","xz-9e","zstd-19")
        require(set(previous["arms"])==set(names),"prior arm coverage")
        baselines={}
        for name in names:
            wire=member(z,name+".wire");arm=previous["arms"][name]
            require(len(wire)==arm["wire"]["bytes"] and digest(wire)==arm["wire"]["sha256"] and arm["roundtrip"]["sha256"]==source and arm["roundtrip"]["bytes"]==n,"prior wire/roundtrip identity "+name)
            baselines[name]={"bytes":len(wire),"sha256":digest(wire)}
        (out/"prior-state.json").write_text(json.dumps(previous,indent=2)+"\n")
        (out/"prior-dispatch.txt").write_bytes(member(z,"dispatch.txt"))
        s["prior"]={"artifact_id":aid,"archive_sha256":pin,"run_id":rid,"wires":baselines}
    az.unlink();save()
    floor=min(v["bytes"] for k,v in baselines.items() if k!="candidate")
    # Global control charges the actual one-block A102 framing/model bytes.
    # It does NOT satisfy the 1 MiB maximum block constraint.
    global_wire=out/"global-control.wire"
    s["global_control"]=encode(src,global_wire,source,n,"global-control");save()
    points=list(range(0,n,STEP))+[n]
    require(points==sorted(set(points)),"lattice positions")
    s["lattice_points"]=points
    s["edge_count_expected"]=sum(1 for j,end in enumerate(points) for start in points[max(0,j-5):j] if MIN<=end-start<=CAP)
    s["edge_count_completed"]=0;save()
    edges={};best={0:(0,0,None)}
    spool=work/"edges";spool.mkdir()
    raw=work/"edge.raw"
    # Every legal edge is actually encoded and decoded with the frozen
    # A102 implementation. No proxy entropy estimates or sampled output.
    with (out/"edges.jsonl").open("w",encoding="utf-8") as ledger:
        for j,end in enumerate(points):
            if not j:continue
            candidates=[]
            for start in points[max(0,j-5):j]:
                length=end-start
                if not MIN<=length<=CAP:continue
                chunk=data[start:end];h=digest(chunk);raw.write_bytes(chunk)
                path=spool/f"{start}-{end}.wire"
                e=encode(raw,path,h,length)
                require(5<=e["wire_bytes"]<=4*length,"edge wire bound")
                rec={"start":start,"end":end,**e,"charged_bytes":8+e["wire_bytes"]}
                ledger.write(json.dumps(rec,sort_keys=True)+"\n");ledger.flush()
                edges[(start,end)]=rec
                s["edge_count_completed"]+=1
                if start in best:
                    old=best[start]
                    candidates.append((old[0]+rec["charged_bytes"],old[1]+1,start))
            if candidates:best[end]=min(candidates)
            save()
    require(s["edge_count_completed"]==s["edge_count_expected"]==len(edges),"complete lattice")
    require(n in best,"no admissible complete path")
    path=[];end=n
    while end:
        start=best[end][2];require(start is not None and start<end,"path predecessor")
        path.append(edges[(start,end)]);end=start
    path.reverse()
    frame=out/"oracle.wire"
    with frame.open("wb") as f:
        f.write(b"A111\x01"+struct.pack("<III",n,CAP,len(path)))
        for rec in path:
            block=spool/f"{rec['start']}-{rec['end']}.wire"
            require(sha(block)==rec["wire_sha256"],"selected edge changed")
            f.write(struct.pack("<II",rec["source_bytes"],rec["wire_bytes"]))
            f.write(block.read_bytes())
    require(frame.stat().st_size==17+best[n][0],"charged path cost")
    decode(build/"a111",frame,work/"oracle.decoded",source,n,"oracle-decode")
    # Check actual candidate frame rather than only individual edge outputs.
    bad=work/"truncated.wire";bad.write_bytes(frame.read_bytes()[:-1])
    dest=work/"bad.decoded"
    run([str(build/"a111"),"d",str(bad),str(dest)],timeout=remaining(120),expect_failure=True,evidence_prefix=out/"truncation")
    require(not dest.exists() and not list(work.glob(dest.name+".a111-part-*")),"truncated output retained")
    size=frame.stat().st_size
    s["oracle"]={"wire_bytes":size,"wire_sha256":sha(frame),"block_count":len(path),"header_bytes":17+8*len(path),"path":path,"roundtrip_sha256":source,"scoped_truncation_pass":True}
    s["reference_floor_bytes"]=floor
    s["fixed_wire_delta_to_floor"]=baselines["candidate"]["bytes"]-floor
    s["oracle_delta_to_floor"]=size-floor
    s["global_delta_to_floor"]=s["global_control"]["wire_bytes"]-floor
    s["ruling"]="RESTRICTED_ORACLE_BYTE_FEASIBLE_NO_SELECTOR_OR_RESOURCE_CLAIM" if size<=floor else "RESTRICTED_LATTICE_FAILS_GLOBAL_CONTROL_FEASIBLE" if s["global_control"]["wire_bytes"]<=floor else "RESTRICTED_LATTICE_AND_GLOBAL_STATIC_CONTROL_FAIL"
    s["status"]="COMPLETE";save()
    print(json.dumps({k:v for k,v in s.items() if k not in ("lattice_points","oracle")}|{"oracle_summary":{k:v for k,v in s["oracle"].items() if k!="path"}},sort_keys=True),flush=True)
except BaseException as e:
    s["failure"]=repr(e);save();raise
