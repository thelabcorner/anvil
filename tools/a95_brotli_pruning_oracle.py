#!/usr/bin/env python3
"""Hosted-only A95 discovery oracle. No encoder changes, no early cancellation."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import zlib

p=argparse.ArgumentParser()
p.add_argument("--file",required=True)
p.add_argument("--anvil",type=Path,required=True)
p.add_argument("--oracle",type=Path,required=True)
p.add_argument("--support",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
out=a.out.resolve(); out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a95-work"; work.mkdir(exist_ok=False)
sys.path.insert(0,str(a.support.resolve()/"tools"))
from gha_fetch_corpus import SILESIA,SILESIA_BASE,download,extract_single,verify
from a70_version_scout import inspect_ratio_wire
cpu=min(os.sched_getaffinity(0))
s={"file":a.file,"status":"INCOMPLETE","scope":"SUCCESS_PATH_PROGRESS_ORACLE_ONLY","cpu":cpu,"observations":{}}
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def save():
    tmp=out/"state.tmp"; tmp.write_text(json.dumps(s,indent=2)+"\n"); os.replace(tmp,out/"state.json")
def sha(data): return hashlib.sha256(data).hexdigest()
def call(label,argv,limit=300):
    argv=[str(x) for x in argv]
    start=time.monotonic()
    with (out/(label+".stdout")).open("wb") as so,(out/(label+".stderr")).open("wb") as se:
        r=subprocess.run(["taskset","-c",str(cpu),"/usr/bin/time","-f","%M","-o",str(out/(label+".rss")),*argv],stdout=so,stderr=se,timeout=limit)
    s["observations"][label]={"argv":argv,"returncode":r.returncode,"wall_s_diagnostic":time.monotonic()-start}
    save()
    require(r.returncode==0,label+" process failed")
def inner_brotli(wire,source):
    f=io.BytesIO(wire)
    def uvar():
        v=0
        for i in range(10):
            b=f.read(1); require(len(b)==1,"truncated varint")
            b=b[0]; require(i<9 or b<=1,"overflow")
            v|=(b&127)<<(7*i)
            if b<128:
                require(i==0 or b!=0,"noncanonical varint")
                return v
        raise RuntimeError("overflow")
    require(f.read(5)==b"ANV0\x02","frame revision")
    cap=uvar(); total=uvar(); block=uvar()
    require(0<block<=cap and total==block==len(source),"single full block required")
    require(f.read(1)==b"\x11","ratio mode")
    plen=uvar()
    require(int.from_bytes(f.read(4),"little")==zlib.crc32(source),"frame CRC")
    start=f.tell()
    require(f.read(2)==b"\x00\x01" and uvar()==len(source),"direct Brotli route")
    require(start+plen==len(wire),"complete payload length")
    return f.read()
save()
try:
    size,md5=SILESIA[a.file]
    src=work/a.file; archive=work/"source.zip"
    download(SILESIA_BASE.format(name=a.file),archive); extract_single(archive,a.file,src); verify(src,size,md5)
    archive.unlink()
    source=src.read_bytes(); s.update(source_bytes=size,source_md5=md5,source_sha256=sha(source))
    exe=a.anvil.resolve()
    for backend in ("bwt","brotli"):
        packed=out/(backend+".anv")
        call(backend+"-encode",[exe,"c",src,packed,"--parse=ratio","--ratio-backend="+backend,"--ratio-context=off","--ratio-lines=off","--bwt-aux=on","--bwt-subblock=8388608","--quiet"])
        frame=inspect_ratio_wire(packed,size)
        require(frame["block_count"]==1 and frame["blocks"][0]["backend"]==backend and frame["blocks"][0]["transform"]==0,"unexpected forced route")
        dst=work/(backend+".decoded")
        call(backend+"-decode",[exe,"d",packed,dst,"--quiet"])
        require(sha(dst.read_bytes())==s["source_sha256"],"roundtrip")
        dst.unlink()
        s["observations"][backend+"-encode"].update(bytes=packed.stat().st_size,sha256=sha(packed.read_bytes()),frame=frame)
        save()
    bwt=(out/"bwt.anv").stat().st_size
    br=(out/"brotli.anv").read_bytes()
    call("oracle",[a.oracle.resolve(),src,str(bwt),out],limit=480)
    q=json.loads((out/"oracle.json").read_text())
    one=(out/"one-shot.br").read_bytes(); stream=(out/"stream.br").read_bytes()
    require(one==inner_brotli(br,source),"one-shot not identical to actual ANVIL Brotli payload")
    require(q["stream_equals_one_shot"]==(stream==one),"stream equality summary")
    s.update(oracle=q,actual_anvil_brotli_payload_matches=True,one_shot_sha256=sha(one),stream_sha256=sha(stream),
             bwt_complete_wire_bytes=bwt,brotli_complete_wire_bytes=len(br))
    if stream!=one:
        s["ruling"]="PARK_STREAM_WIRE_MISMATCH"
    elif bwt>=len(br):
        s["ruling"]="NEGATIVE_CONTROL_BROTLI_NOT_WORSE_THAN_BWT"
    elif not q["conservative_success_path_bound_crossed"]:
        s["ruling"]="PARK_NO_OBSERVABLE_CONSERVATIVE_BOUND"
    else:
        fraction=q["crossing_cpu_s"]/q["stream_cpu_s"] if q["stream_cpu_s"]>0 else 1
        s["cpu_fraction_at_bound"]=fraction
        s["ruling"]="INVESTIGATE_FALLBACK_CERTIFICATE" if fraction<=0.90 else "PARK_LATE_BOUND"
    s["status"]="COMPLETE"; save()
    print(json.dumps(s,sort_keys=True),flush=True)
except BaseException as e:
    s["failure"]=repr(e);save();raise
