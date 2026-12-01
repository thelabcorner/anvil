#!/usr/bin/env python3
"""A118 maximal run factorization byte scout. Hosted only."""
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
p.add_argument("--file",choices=["mr","xml","reymont","samba","sao","ooffice","x-ray"],required=True)
p.add_argument("--build",type=Path,required=True)
p.add_argument("--support",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--budget-seconds",type=int,required=True)
a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a118-work";work.mkdir(exist_ok=False)
build=a.build.resolve()
sys.path.insert(0,str(a.support.resolve()/"tools"))
from gha_fetch_corpus import SILESIA,SILESIA_BASE,download,extract_single,verify
from a70_version_scout import run
STEP=262144;MIN=65536;CAP=1048576
PINS={
 "x-ray":(15466891218,"2d75cf96670bf90a9641960ff495129b26059f2780df596c7436a954bbc1263e",46605683147),
 "mr":(15464082591,"ecd443ca44bf0f5086f84baecfb7afa2d4008964236481d7fccf75efa6a21c69",46600588067),
 "sao":(15464936371,"8bcdd48e63a699cb397e2c165180673bc7c6e51099831561f9c55d2852b775c7",46602982366),
 "xml":(15464886514,"d820d623aa217fdd278c7b11e092283967838ebd61d6f5ffe267e411a56d7bee",46602982366),
 "ooffice":(15464781572,"ea2dab973ef33ab2b7b3c21f6c8e9d108d2e1c808d512c90f2c6a9c65e6b2145",46602982366),
 "samba":(15464452603,"e3cf35fbd917fd1bd5fa746432836685917aef1339f3b61fc2087b02fdde652c",46602982366),
 "reymont":(15464194344,"5b186fbbfad0b4ada528fca88bafe2349900abbfe841fc0e7a21abe80f4020ba",46602982366)
}
deadline=time.monotonic()+a.budget_seconds
s={"status":"INCOMPLETE","scope":"MAXIMAL_RUN_REPRESENTATION_BYTE_SCOUT_NOT_PERFORMANCE_OR_PROMOTION","file":a.file}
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
    s["reference_floor_bytes"]=floor
    s["arms"]={};save()
    # Actual original regional wire, same frozen raw block size and same source.
    w=out/"control.wire"
    result=run([str(build/"a113"),"c",str(src),str(w),"1048576","65536"],timeout=remaining(480),evidence_prefix=out/"control-encode")
    lines=[x for x in result.stderr.decode().splitlines() if x.startswith("A113_ACCOUNT ")]
    require(len(lines)==1,"control accounting")
    account={k:int(v) for k,v in (x.split("=",1) for x in lines[0].split()[1:])}
    require(account["source_bytes"]==n and account["cap_bytes"]==1048576 and account["region_tokens"]==65536,"control configuration")
    require(account["complete_wire_bytes"]==w.stat().st_size==sum(account[k] for k in ("token_wire_bytes","run_wire_bytes","framing_bytes")),"control wire accounting")
    s["arms"]["control"]={"wire_bytes":w.stat().st_size,"wire_sha256":sha(w),"accounting":account}
    if a.file=="x-ray":
        require(w.stat().st_size==baselines["candidate"]["bytes"] and sha(w)==baselines["candidate"]["sha256"],"A114 X-ray wire mismatch")
    decode(build/"a113",w,work/"decoded.tmp",source,n,"control-decode")
    s["arms"]["control"]["roundtrip_sha256"]=source
    s["arms"]["control"]["byte_feasible"]=w.stat().st_size<=floor;save()
    for index,lane in enumerate(("direct","rank")):
        w=out/(lane+".wire")
        result=run([str(build/"a118"),"c",str(src),str(w),lane],timeout=remaining(480),evidence_prefix=out/(lane+"-encode"))
        lines=[x for x in result.stderr.decode().splitlines() if x.startswith("A118_ACCOUNT ")]
        require(len(lines)==1,"unique run accounting")
        account={k:int(v) for k,v in (x.split("=",1) for x in lines[0].split()[1:])}
        require(account["source_bytes"]==n and account["mode"]==index,"arm identity")
        require(0<account["maximal_runs"]==account["raw_head_bytes"]<=n and 0<=account["singleton_runs"]<=account["maximal_runs"] and account["maximal_runs"]<=account["raw_length_bytes"]<=n,"run accounting")
        require(account["complete_wire_bytes"]==w.stat().st_size==sum(account[k] for k in ("head_wire_bytes","length_wire_bytes","framing_bytes")),"wire accounting")
        rec={"wire_bytes":w.stat().st_size,"wire_sha256":sha(w),"accounting":account,"reference_deltas":{k:w.stat().st_size-v["bytes"] for k,v in baselines.items() if k!="candidate"}}
        s["arms"][lane]=rec;save()
        decode(build/"a118",w,work/"decoded.tmp",source,n,lane+"-decode")
        rec["roundtrip_sha256"]=source;save()
        bad=work/(lane+"-truncated.wire");bad.write_bytes(w.read_bytes()[:-1])
        dest=work/(lane+"-bad.decoded")
        run([str(build/"a118"),"d",str(bad),str(dest)],timeout=remaining(120),expect_failure=True,evidence_prefix=out/(lane+"-truncation"))
        require(not dest.exists() and not Path(str(dest)+".a102-part").exists(),"partial output")
        bad.unlink()
        rec["scoped_truncation_pass"]=True
        rec["byte_feasible"]=rec["wire_bytes"]<=floor
        rec["delta_to_control"]=rec["wire_bytes"]-s["arms"]["control"]["wire_bytes"];save()
    arms=s["arms"]
    for k in ("maximal_runs","singleton_runs","regions","raw_head_bytes","raw_length_bytes","length_wire_bytes"):
        require(arms["direct"]["accounting"][k]==arms["rank"]["accounting"][k],"changed run geometry "+k)
    s["direct_minus_rank_bytes"]=arms["direct"]["wire_bytes"]-arms["rank"]["wire_bytes"]
    s["ruling"]="RUN_REPRESENTATION_BYTE_FEASIBLE_WITNESS_ONLY" if any(arms[k]["byte_feasible"] for k in ("direct","rank")) else "CONTROL_ONLY_BYTE_FEASIBLE" if arms["control"]["byte_feasible"] else "ALL_RUN_ARMS_AND_CONTROL_FAIL_BYTE_FLOOR"
    s["status"]="COMPLETE";save()
    print(json.dumps(s,sort_keys=True),flush=True)
except BaseException as e:
    s["failure"]=repr(e);save();raise
