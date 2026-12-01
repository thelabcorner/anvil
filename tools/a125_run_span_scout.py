#!/usr/bin/env python3
"""A125 exact same-wire inverse initialization test; no external Pareto claim."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time
import zipfile

p=argparse.ArgumentParser()
p.add_argument("--file",choices=["mr","x-ray"],required=True)
p.add_argument("--build",type=Path,required=True)
p.add_argument("--support",type=Path,required=True)
p.add_argument("--capture",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--budget-seconds",type=int,required=True)
a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a125-work";work.mkdir(exist_ok=False)
build=a.build.resolve();support=a.support.resolve();capture=a.capture.resolve()
sys.path.insert(0,str(support/"tools"))
from a70_version_scout import run
from gha_fetch_corpus import SILESIA
PIN="9a42bf80f6a35bbec61f191a40daf416652e1ee9c35fd7461c5de13755209b08"
PINS={
 "mr":(15515003923,"e1693fbeab0834c566e402e1456d724fc9fe9e1e8b2b0c8825557524031c2bdc",
       2666652,"07bf84bb241a71345e19e66890e1d3123b8b338d3e699eed40efdd18f1de2192",
       "68637ed52e3e4860174ed2dc0840ac77d5f1a60abbcb13770d5754e3774d53e6"),
 "x-ray":(15517607081,"7001129fc98264ed66b92f2fe14e6e518feb23aa331342725c927af6faa4df42",
          4322015,"41818777a428b6bb4ffba612f534afa5174de9a8df112a963d2b964bcf8dc348",
          "7de9fce1405dc44ae5e6813ed21cd5751e761bd4265655a005d39b9685d1c9ad")
}
size,md5=SILESIA[a.file]
aid,archive_sha,wire_size,wire_sha,source=PINS[a.file]
cpu=min(os.sched_getaffinity(0));deadline=time.monotonic()+a.budget_seconds
state={"status":"INCOMPLETE","scope":"SAME_WIRE_RUN_SPAN_INVERSE_MECHANISM_NOT_EXTERNAL_DOMINANCE",
       "file":a.file,"source_bytes":size,"source_sha256":source,"cpu":cpu,"fixtures":[],"comparisons":{}}
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def digest(data):return hashlib.sha256(data).hexdigest()
def save():
    tmp=out/"state.tmp";tmp.write_text(json.dumps(state,indent=2)+"\n");os.replace(tmp,out/"state.json")
def remaining(limit):
    n=min(limit,deadline-time.monotonic()-12)
    require(n>1,"experiment budget exhausted");return n
def cmd(exe,wire,dest):
    return ["bash","-c",'exec "$@" > "$0"','/dev/null',str(build/exe),"d",str(wire),str(dest)]
def verified_rows(stderr,expected):
    rows=[{k:int(v) for k,v in (x.split("=",1) for x in line.split()[1:])}
          for line in stderr.decode(errors="replace").splitlines() if line.startswith("A125_SPAN ")]
    require(len(rows)==(expected+1048575)//1048576 and sum(x["n"] for x in rows)==expected,"checked block coverage")
    for x in rows:
        require(1<=x["primary"]<=x["n"] and x["skipped"]==1 and x["span_rows"]%8==0 and x["span_rows"]+x["scalar_rows"]+x["skipped"]==x["n"],"span accounting")
    return rows
def observe(label,exe,wire,dest,h,n,check=False):
    dest.unlink(missing_ok=True)
    rss=out/(label+".rss")
    argv=cmd(exe,wire,dest)
    result=run(["taskset","-c",str(cpu),"/usr/bin/time","-f","%M","-o",str(rss),*argv],timeout=remaining(300),evidence_prefix=out/label)
    require(dest.stat().st_size==n and sha(dest)==h,label+" output identity")
    rec={"argv":argv,"bytes":n,"sha256":h,"peak_rss_bytes":int(rss.read_text().strip())*1024}
    if check:rec["rows"]=verified_rows(result.stderr,n)
    dest.unlink();return rec
def session(label,control,peer,wire):
    left,right=work/"left.out",work/"right.out"
    raw=out/("paired-"+label+".csv");summary=out/("paired-"+label+".json")
    journal=out/("paired-"+label+".events.jsonl");status=out/("paired-"+label+".state.json")
    argv=[sys.executable,"-u",str(capture/"tools/a100_cross_codec_capture.py"),
          "--runner",str(support/"tools/paired_bench.py"),"--runner-sha256",PIN,
          "--journal",str(journal),"--state",str(status),
          "--control-expected-sha256",source,"--candidate-expected-sha256",source,"--",
          "--control-json",json.dumps(cmd(control,wire,left)),"--candidate-json",json.dumps(cmd(peer,wire,right)),
          "--control-observe",str(left),"--candidate-observe",str(right),
          "--expected-sha256",source,"--out",str(raw),"--summary",str(summary),
          "--reps","9","--warmups","2","--seed","41246","--bootstrap","20000",
          "--epsilon","0.02","--max-cv","0.15","--timeout-s","1800",
          "--ambient-reps","5","--ambient-iterations","250000","--ambient-max-cv","0.10","--cpu",str(cpu)]
    run(argv,timeout=remaining(600),evidence_prefix=out/("capture-"+label))
    j=json.loads(status.read_text());s=json.loads(summary.read_text())
    require(j["schema"]==2 and j["complete"] is True and j["status"]=="COMPLETE" and j["verified_arms"]==18 and j["expected_output_sha256_by_arm"]=={"control":source,"candidate":source},"capture incomplete")
    require(all(s["observed_outputs"][k]["sha256"]==source for k in ("control","candidate")),"capture output")
    return {"ratio":s["paired_ratio_candidate_over_control"],"ci95":s["paired_ratio_ci95"],"valid":s["timing_valid"],"summary":summary.name,"journal":journal.name}
def closure(name):
    exe=(build/name).resolve(strict=True)
    data=run(["ldd",str(exe)],timeout=remaining(30),evidence_prefix=out/(name+"-ldd")).stdout.decode()
    paths={exe}
    for row in data.splitlines():
        row=row.strip()
        if not row or row.startswith("linux-vdso.so."):continue
        require("not found" not in row,"missing linked library")
        item=row.split("=>",1)[-1].strip().split()[0]
        require(item.startswith("/"),"unrecognized ldd row "+row)
        paths.add(Path(item).resolve(strict=True))
    records=[{"path":str(x),"bytes":x.stat().st_size,"sha256":sha(x)} for x in sorted(paths)]
    store=out/"elf";store.mkdir(exist_ok=True)
    for rec in records:
        dest=store/rec["sha256"]
        if not dest.exists():shutil.copyfile(rec["path"],dest)
        require(dest.stat().st_size==rec["bytes"] and sha(dest)==rec["sha256"],"ELF identity")
    return {"files":records,"total_bytes":sum(x["bytes"] for x in records),"scope":"observed decoder ELF closure"}
def member(z,name):
    matches=[x for x in z.namelist() if x==name or x.endswith("/"+name)]
    require(len(matches)==1,"archive member "+name);return z.read(matches[0])
save()
try:
    # Actual encoder fixtures exercise odd tails, sentinel positions, runs
    # below/at/above eight and a cap-plus-one multi-block input.
    rng=random.Random(41246)
    seed=rng.randbytes(8192)+b"A"*4097+b"ABCD"*1024
    fixtures=[("two",b"AB"),("constant",b"X"*65553),
              ("periodic",(b"abc abcdef 12345\n"*20000)[:262145]),
              ("mixed",(seed*((1048577+len(seed)-1)//len(seed)))[:1048577]),
              ("random",rng.randbytes(262147))]
    fixtures.extend(("tail-"+str(n),(b"A"*8+b"B"*8+b"C")[:n]) for n in (7,8,9,15,16,17))
    for name,data in fixtures:
        src=work/"fixture.raw";src.write_bytes(data)
        for lane in ("direct","rank"):
            label=name+"-"+lane
            wire=work/"fixture.wire";wire.unlink(missing_ok=True)
            run([str(build/"a118"),"c",str(src),str(wire),lane],timeout=remaining(120),evidence_prefix=out/(label+"-encode"))
            h=digest(data);n=len(data)
            rec={"fixture":name,"lane":lane,"source_bytes":n,"source_sha256":h,"wire_sha256":sha(wire),"wire_bytes":wire.stat().st_size,"decoders":{}}
            for exe in ("a120","a125-scalar","a125-span","a125-checked"):
                rec["decoders"][exe]=observe(label+"-"+exe,exe,wire,work/"fixture.decoded",h,n,exe=="a125-checked")
            # A scoped outer truncation refusal: neither final output nor temp.
            bad=work/"fixture.bad";bad.write_bytes(wire.read_bytes()[:-1]);dest=work/"fixture.bad.decoded"
            run(cmd("a125-checked",bad,dest),timeout=remaining(30),expect_failure=True,evidence_prefix=out/(label+"-truncation"))
            require(not dest.exists() and not list(work.glob(dest.name+".a125-part-*")),"truncated fixture retained")
            rec["scoped_truncation_pass"]=True;state["fixtures"].append(rec);save()
        src.unlink()
    require(len(state["fixtures"])==22,"fixture count")
    path=work/"prior.zip";errors=[]
    for attempt in range(3):
        with path.open("wb") as f:
            proc=subprocess.run(["gh","api",f"repos/thelabcorner/anvil/actions/artifacts/{aid}/zip"],stdout=f,stderr=subprocess.PIPE,timeout=remaining(180))
        if proc.returncode==0:break
        err=proc.stderr.decode(errors="replace");errors.append(err);state["transport_errors"]=errors;save()
        require(any("HTTP "+code in err for code in ("502","503","504")),"nontransient artifact transport "+err)
        if attempt<2:time.sleep(2*(attempt+1))
    require(proc.returncode==0 and sha(path)==archive_sha,"prior archive identity")
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()),"archive integrity")
        dispatch=dict(x.split("=",1) for x in member(z,"dispatch.txt").decode().splitlines())
        require(dispatch["run"]=="46700723678" and dispatch["attempt"]=="1" and dispatch["workflow"]=="e0df09ec079288179dabd5867fc2958065e1a685" and dispatch["campaign"]=="ddb1168646e58b33778332ed43c52d42d169abc4" and dispatch["file"]==a.file and dispatch["lane"]=="direct" and dispatch["replicate"]=="1","archive dispatch")
        require(member(z,"reference-lock.json")==a.lock.read_bytes(),"prior reference lock")
        prior=json.loads(member(z,"state.json"))
        require(prior["status"]=="COMPLETE" and prior["source_sha256"]==source and prior["source_bytes"]==size and prior["file"]==a.file and prior["lane"]=="direct","prior source")
        actual=member(z,"candidate.wire");arm=prior["arms"]["candidate"]
        require(len(actual)==wire_size==arm["wire"]["bytes"] and digest(actual)==wire_sha==arm["wire"]["sha256"],"wire identity")
        require(arm["roundtrip"]["bytes"]==size and arm["roundtrip"]["sha256"]==source,"prior reconstruction declaration")
        wire=out/"candidate.wire";wire.write_bytes(actual)
        (out/"prior-state.json").write_bytes(member(z,"state.json"));(out/"prior-dispatch.txt").write_bytes(member(z,"dispatch.txt"))
    path.unlink()
    state["archive"]={"id":aid,"sha256":archive_sha,"run":46700723678,"wire_sha256":wire_sha,"wire_bytes":wire_size};save()
    # Checked build compares every actual dense row, both holes, all bucket
    # endpoints and fastbits before inverse traversal on the full corpus.
    state["full_roundtrip"]={}
    exes=("a120","a125-scalar","a125-span","a125-checked")
    for exe in exes:
        state["full_roundtrip"][exe]=observe("full-"+exe,exe,wire,work/"full.decoded",source,size,exe=="a125-checked")
        save()
    rows=state["full_roundtrip"]["a125-checked"]["rows"]
    state["span_rows"]=sum(x["span_rows"] for x in rows)
    state["mapped_rows"]=sum(x["span_rows"]+x["scalar_rows"] for x in rows)
    state["span_fraction"]=state["span_rows"]/state["mapped_rows"]
    state["closures"]={exe:closure(exe) for exe in exes[:3]};save()
    for control in ("a125-scalar","a120"):
        q={};state["comparisons"][control]=q
        for leg in ("null-pre","ab","null-post"):
            q[leg]=session(control+"-"+leg,control,"a125-span" if leg=="ab" else control,wire);save()
        q["valid_with_nulls"]=q["ab"]["valid"] and all(q[k]["valid"] and q[k]["ci95"][0]<=1<=q[k]["ci95"][1] for k in ("null-pre","null-post"))
        q["practical_improvement"]=q["valid_with_nulls"] and q["ab"]["ci95"][1]<0.98
        save()
    state["rss_observations"]={}
    samples={exe:[] for exe in exes[:3]}
    for rep in range(5):
        order=exes[:3] if rep%2==0 else tuple(reversed(exes[:3]))
        for exe in order:
            label=f"rss-{rep}-{exe}"
            rec=observe(label,exe,wire,work/"rss.decoded",source,size)
            state["rss_observations"][label]=rec;samples[exe].append(rec["peak_rss_bytes"]);save()
    state["rss_samples_bytes"]=samples
    state["memory"]={k:"OBSERVED_NONREGRESSION" if max(samples["a125-span"])<=min(samples[k]) else "OBSERVED_REGRESSION" if min(samples["a125-span"])>max(samples[k]) else "OVERLAP_INCONCLUSIVE" for k in ("a125-scalar","a120")}
    state["status"]="COMPLETE";save()
    print(json.dumps({"status":state["status"],"scope":state["scope"],"file":a.file,"archive":state["archive"],"span_rows":state["span_rows"],"mapped_rows":state["mapped_rows"],"span_fraction":state["span_fraction"],"comparisons":state["comparisons"],"rss_samples_bytes":samples,"memory":state["memory"],"closure_bytes":{k:v["total_bytes"] for k,v in state["closures"].items()},"fixtures":len(state["fixtures"])},sort_keys=True),flush=True)
except BaseException as e:
    state["failure"]=repr(e);save();raise
