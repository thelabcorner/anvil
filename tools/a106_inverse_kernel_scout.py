#!/usr/bin/env python3
"""A106 exact-wire inverse reconstruction causal scout, hosted only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import time
p=argparse.ArgumentParser()
p.add_argument("--file",required=True)
p.add_argument("--lane",choices=["tagged8","wide16"],required=True)
p.add_argument("--build",type=Path,required=True)
p.add_argument("--support",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--budget-seconds",type=int,required=True)
a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a106-work";work.mkdir(exist_ok=False)
support=a.support.resolve();build=a.build.resolve()
sys.path.insert(0,str(support/"tools"))
from gha_fetch_corpus import SILESIA,SILESIA_BASE,download,extract_single,verify
from a70_version_scout import run,paired
cpu=min(os.sched_getaffinity(0));deadline=time.monotonic()+a.budget_seconds
s={"status":"INCOMPLETE","file":a.file,"lane":a.lane,"scope":"EXACT_A102_WIRE_CAUSAL_INVERSE_SCOUT","cpu":cpu,"observations":{}}
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def save():
    tmp=out/"state.tmp";tmp.write_text(json.dumps(s,indent=2)+"\n");os.replace(tmp,out/"state.json")
def remaining(limit):
    n=min(limit,deadline-time.monotonic()-12)
    require(n>1,"budget exhausted");return n
def interrupt(signum,frame):raise RuntimeError("interrupted "+str(signum))
signal.signal(signal.SIGTERM,interrupt)
def cmd(exe,mode,inp,dest):return [str(exe),mode,str(inp),str(dest)]
def observe(label,argv,dst,expected=None):
    dst.unlink(missing_ok=True)
    rss=out/(label+".rss")
    start=time.monotonic()
    run(["taskset","-c",str(cpu),"/usr/bin/time","-f","%M","-o",str(rss),*argv],timeout=remaining(480),evidence_prefix=out/label)
    digest=sha(dst)
    require(expected is None or digest==expected,label+" output")
    rec={"argv":argv,"sha256":digest,"bytes":dst.stat().st_size,"rss_bytes":int(rss.read_text().strip())*1024,"elapsed_diagnostic_s":time.monotonic()-start}
    s["observations"][label]=rec;save();return rec
save()
try:
    size,md5=SILESIA[a.file];src=work/a.file;archive=work/"source.zip"
    download(SILESIA_BASE.format(name=a.file),archive);extract_single(archive,a.file,src);verify(src,size,md5);archive.unlink()
    source_hash=sha(src);s.update(source_bytes=size,source_md5=md5,source_sha256=source_hash)
    old,new=build/"a102",build/"a106"
    wire=out/"control.wire";new_wire=out/"candidate.wire"
    base=observe("control-encode",cmd(old,"c",src,wire),wire)
    cand=observe("candidate-encode",cmd(new,"c",src,new_wire),new_wire,base["sha256"])
    require(base["bytes"]==cand["bytes"],"wire size")
    s["wire_bytes"]=base["bytes"];s["wire_sha256"]=base["sha256"];save()
    for name,exe,w in (("control-control",old,wire),("candidate-control",new,wire),("control-candidate",old,new_wire),("candidate-candidate",new,new_wire)):
        dst=work/(name+".decoded")
        observe(name+"-decode",cmd(exe,"d",w,dst),dst,source_hash);dst.unlink()
    s["byte_exact_four_way"]=True;save()
    bad=work/"truncated.wire";bad.write_bytes(wire.read_bytes()[:-1]);dst=work/"bad.decoded"
    run(cmd(new,"d",bad,dst),timeout=remaining(60),expect_failure=True,evidence_prefix=out/"truncation")
    require(not dst.exists() and not Path(str(dst)+".a102-part").exists(),"truncation output")
    s["scoped_truncation_pass"]=True;save()
    left,right=work/"left.decoded",work/"right.decoded"
    results={}
    for leg in ("null-pre","ab","null-post"):
        require(remaining(300)>1,"insufficient budget")
        peer=new if leg=="ab" else old
        results[leg]=paired(support/"tools",cmd(old,"d",wire,left),cmd(peer,"d",wire,right),left,right,source_hash,"decode-"+leg,out,9)
        s["sessions"]=results;save()
    ab=results["ab"]
    valid=ab["timing_valid"] and all(results[k]["timing_valid"] and results[k]["paired_ratio_ci95"][0]<=1<=results[k]["paired_ratio_ci95"][1] for k in ("null-pre","null-post"))
    ci=ab["paired_ratio_ci95"]
    s["decode_effect"]={"ratio":ab["paired_ratio_candidate_over_control"],"ci95":ci,"valid":valid}
    rss={"control":[],"candidate":[]};s["decode_rss_bytes"]=rss
    for rep in range(5):
        order=(("control",old),("candidate",new)) if rep%2==0 else (("candidate",new),("control",old))
        for name,exe in order:
            target=work/(name+".rss.decoded")
            obs=observe(f"rss-{rep}-{name}",cmd(exe,"d",wire,target),target,source_hash)
            rss[name].append(obs["rss_bytes"]);target.unlink();save()
    c,r=rss["candidate"],rss["control"]
    s["rss_ruling"]="OBSERVED_NONREGRESSION" if max(c)<=min(r) else "OBSERVED_REGRESSION" if min(c)>max(r) else "OVERLAP_INCONCLUSIVE"
    s["binary_bytes"]={"control":old.stat().st_size,"candidate":new.stat().st_size}
    s["ruling"]="INCONCLUSIVE_INVALID_CONTROL" if not valid else "PRACTICAL_DECODE_SIGNAL_REQUIRES_RESOURCE_AND_EXTERNAL_GATES" if ci[1]<0.98 else "OBSERVED_REGRESSION" if ci[0]>1 else "NO_PRACTICAL_SIGNAL"
    s["status"]="COMPLETE";save()
    print(json.dumps({k:v for k,v in s.items() if k not in ("observations","sessions")},sort_keys=True),flush=True)
except BaseException as e:
    s["failure"]=repr(e);save();raise
