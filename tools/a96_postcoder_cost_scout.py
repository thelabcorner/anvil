#!/usr/bin/env python3
"""A96: bounded single-block C5 postcoder substitution feasibility screen."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

p=argparse.ArgumentParser()
p.add_argument("--file",required=True)
p.add_argument("--anvil",type=Path,required=True)
p.add_argument("--proto",type=Path,required=True)
p.add_argument("--support",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a96-work";work.mkdir(exist_ok=False)
sys.path.insert(0,str(a.support.resolve()/"tools"))
from gha_fetch_corpus import SILESIA,SILESIA_BASE,download,extract_single,verify
from a70_version_scout import paired,inspect_ratio_wire
cpu=min(os.sched_getaffinity(0))
s={"file":a.file,"status":"INCOMPLETE","scope":"PROTOTYPE_SINGLE_BWT_SUBBLOCK_CAP_128_MIB_NOT_PRODUCTION_WIRE","cpu":cpu,"observations":{}}
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(path):
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def save():
    tmp=out/"state.tmp";tmp.write_text(json.dumps(s,indent=2)+"\n");os.replace(tmp,out/"state.json")
def run(label,argv,seconds=240,stdout=None):
    argv=[str(x) for x in argv]
    with (stdout or out/(label+".stdout")).open("wb") as so,(out/(label+".stderr")).open("wb") as se:
        p=subprocess.run(["taskset","-c",str(cpu),"/usr/bin/time","-f","%M","-o",str(out/(label+".rss")),*argv],stdout=so,stderr=se,timeout=seconds)
    s["observations"][label]={"argv":argv,"returncode":p.returncode}
    save()
    require(p.returncode==0,label+" failed")
def uv(n):
    require(type(n) is int and n>=0,"invalid length")
    return max(1,(n.bit_length()+6)//7)
save()
try:
    size,md5=SILESIA[a.file]
    src=work/a.file;archive=work/"source.zip"
    download(SILESIA_BASE.format(name=a.file),archive);extract_single(archive,a.file,src);verify(src,size,md5);archive.unlink()
    source_hash=sha(src);s.update(source_bytes=size,source_md5=md5,source_sha256=source_hash)
    anvil=a.anvil.resolve();proto=a.proto.resolve();wire=out/"baseline.anv"
    run("encode",[anvil,"c",src,wire,"--parse=ratio","--ratio-backend=bwt","--ratio-context=off","--ratio-lines=off","--bwt-aux=on","--bwt-subblock=134217728","--quiet"])
    frame=inspect_ratio_wire(wire,size)
    require(frame["block_count"]==1 and frame["blocks"][0]["backend"]=="bwt" and frame["blocks"][0]["transform"]==0,"not direct single block")
    s.update(baseline_bytes=wire.stat().st_size,baseline_sha256=sha(wire),route=frame);save()
    decoded=work/"native.decoded"
    run("native-decode",[anvil,"d",wire,decoded,"--quiet"])
    require(sha(decoded)==source_hash,"native roundtrip");decoded.unlink()
    def dcmd(path,post,body=None):
        cmd=[proto,"decode","--anvil="+str(wire),"--out="+str(path),"--post="+post]
        if body is not None: cmd.append("--postfile="+str(body))
        return cmd
    decoded=work/"shipped.decoded"
    run("proto-shipped",dcmd(decoded,"shipped"))
    require(sha(decoded)==source_hash,"prototype shipped path does not match canonical source");decoded.unlink()
    run("byte-sweep",[proto,"sweep","--anvil="+str(wire),"--out="+str(out/"sweep.jsonl")],seconds=600)
    records=[json.loads(line) for line in (out/"sweep.jsonl").read_text().splitlines()]
    headers=[r for r in records if r.get("field")=="header"]
    require(len(headers)==1,"header coverage")
    h=headers[0]
    require(h["file_bytes"]==wire.stat().st_size and h["payload_len"]==frame["blocks"][0]["payload_bytes"],"baseline length identity")
    require(h["transformed_size"]==size and h["postcoder"] in (1,2),"arithmetic route")
    rows=[r for r in records if "candidate" in r]
    expected={"arith"}
    modes=("raw","rans4096","rans512","rans256","huffman","defexc","ctx-rans")
    expected.update("single:"+m for m in modes)
    expected.update("split:"+m+"+"+n for m,n in (
        ("rans4096","rans256"),("rans256","rans256"),("rans512","rans256"),
        ("ctx-rans","rans256"),("ctx-rans","rans4096"),("huffman","rans256"),
        ("defexc","rans256"),("raw","rans256"),("rans4096","raw")))
    names=[r["candidate"] for r in rows]
    require(len(names)==len(set(names)) and set(names)==expected,"fixed candidate grid incomplete or changed: "+str(names))
    valid=[];failures=[]
    for r in rows:
        if r["ok"] is not True:
            failures.append({"candidate":r["candidate"],"note":r.get("note")});continue
        require(r["old_post_body_bytes"]==h["post_body_bytes"],"old body length")
        new_plen=h["payload_len"]-h["post_body_bytes"]+r["new_post_body_bytes"]
        charged=h["file_bytes"]-h["payload_len"]+new_plen+uv(new_plen)-uv(h["payload_len"])
        require(charged==r["new_file_bytes"] and charged-h["file_bytes"]==r["delta_bytes"],"charged wire accounting mismatch")
        if r["candidate"]!="arith":
            valid.append({"candidate":r["candidate"],"body_bytes":r["new_post_body_bytes"],"estimated_complete_wire_bytes":charged,"delta_bytes":r["delta_bytes"]})
    s.update(header=h,successful_alternatives=valid,failed_alternatives=failures)
    save()
    feasible=sorted((r for r in valid if r["delta_bytes"]<=0),key=lambda r:(r["estimated_complete_wire_bytes"],r["candidate"]))
    if not feasible:
        s["ruling"]="NO_BYTE_FEASIBLE_OBSERVED_POSTCODER_SUBSTITUTION"
    else:
        chosen=feasible[0];s["selected"]=chosen;save()
        body=out/"candidate.post"
        run("build-selected",[proto,"build","--anvil="+str(wire),"--candidate="+chosen["candidate"],"--out="+str(body)])
        require(body.stat().st_size==chosen["body_bytes"],"actual selected body size")
        chosen["actual_body_sha256"]=sha(body);save()
        decoded=work/"candidate.decoded"
        run("verify-selected",dcmd(decoded,"candidate",body))
        require(sha(decoded)==source_hash,"selected candidate not byte exact");decoded.unlink()
        left,right=work/"left.decoded",work/"right.decoded"
        sessions={}
        for phase in ("null-pre","ab","null-post"):
            control=dcmd(left,"shipped")
            candidate=dcmd(right,"candidate",body) if phase=="ab" else dcmd(right,"shipped")
            sessions[phase]=paired(a.support.resolve()/"tools",[str(x) for x in control],[str(x) for x in candidate],left,right,source_hash,"postcoder-"+phase,out,9)
            s["sessions"]=sessions;save()
        ab=sessions["ab"]
        valid_t=ab["timing_valid"] and all(sessions[k]["timing_valid"] and sessions[k]["paired_ratio_ci95"][0]<=1<=sessions[k]["paired_ratio_ci95"][1] for k in ("null-pre","null-post"))
        s["timing"]={"valid_with_nulls":valid_t,"ratio":ab["paired_ratio_candidate_over_control"],"ci95":ab["paired_ratio_ci95"]}
        s["ruling"]="PROTOTYPE_SIGNAL_ONLY_REQUIRES_INTEGRATION_PREREG" if valid_t and ab["paired_ratio_ci95"][1]<0.98 else "NO_VALID_PRACTICAL_PROTOTYPE_SPEED_GAIN"
    s["status"]="COMPLETE";save()
    print(json.dumps({k:v for k,v in s.items() if k not in ("observations","sessions")},sort_keys=True),flush=True)
except BaseException as e:
    s["failure"]=repr(e);save();raise
