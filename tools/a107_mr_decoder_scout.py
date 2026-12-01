#!/usr/bin/env python3
"""A107 fixed MR separated decoder distribution and fused reconstruction scout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time

p=argparse.ArgumentParser()
p.add_argument("--file",choices=["mr"],required=True)
p.add_argument("--lane",choices=["split","packed"],required=True)
p.add_argument("--build",type=Path,required=True)
p.add_argument("--support",type=Path,required=True)
p.add_argument("--capture",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--budget-seconds",type=int,required=True)
a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a107-work";work.mkdir(exist_ok=False)
build=a.build.resolve();support=a.support.resolve();capture=a.capture.resolve()
sys.path.insert(0,str(support/"tools"))
from gha_fetch_corpus import SILESIA,SILESIA_BASE,download,extract_single,verify
from a70_version_scout import run,inspect_ratio_wire
PIN="9a42bf80f6a35bbec61f191a40daf416652e1ee9c35fd7461c5de13755209b08"
cpu=min(os.sched_getaffinity(0));deadline=time.monotonic()+a.budget_seconds
refs=("xz-9e",)
variant="a103"
names=("candidate",*refs)
state={"file":a.file,"status":"INCOMPLETE","scope":"A107_SPLIT_DISTRIBUTION_MR_XZ_PAIR_NOT_ALL_AXIS","variant":variant,"lane":a.lane,"cpu":cpu,"arms":{},"comparisons":{}}
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def save():
    tmp=out/"state.tmp";tmp.write_text(json.dumps(state,indent=2)+"\n");os.replace(tmp,out/"state.json")
def remaining(limit):
    n=min(limit,deadline-time.monotonic()-12)
    require(n>1,"experiment budget exhausted");return n
def interrupted(signum,frame):
    raise RuntimeError(f"interrupted by signal {signum}")
signal.signal(signal.SIGTERM,interrupted)
# Preserve the frozen CLI operating points rather than inherited tuning options.
for name in ("XZ_OPT","XZ_DEFAULTS","ZSTD_CLEVEL","ZSTD_NBTHREADS"):
    os.environ.pop(name,None)
def check_output(argv):
    return run(argv,timeout=remaining(60),evidence_prefix=out/("version-"+Path(argv[0]).name)).stdout.decode().strip()
def wrapper(argv,stdout):
    # Identical exec-shell boundary for all arms, with xz's stdout routed to
    # the named observation file inside the measured command.
    return ["bash","-c",'exec "$@" > "$0"',str(stdout),*[str(x) for x in argv]]
def binary(name):
    if name=="candidate":return build/"a107"
    if name=="control-a103":return build/"a103"
    if name=="decoder-only-xz":return build/"xz-decoder-only"
    if name=="brotli-q11-lw30":return build/"brotli_lw"
    return Path(shutil.which("xz" if name=="xz-9e" else "zstd") or "").resolve(strict=True)
def command(name,phase,src,dst):
    exe=binary(name)
    if name=="candidate":
        args=[build/"a103" if phase=="encode" else exe,"c" if phase=="encode" else "d",src,dst]
        if variant=="a103" and phase=="encode":args.append("1048576")
        return wrapper(args,"/dev/null")
    if name in ("control-a103","decoder-only-xz"):
        require(phase=="decode","decoder diagnostic only")
        return wrapper([exe,"d",src,dst],"/dev/null")
    spec=lock["references"][name][phase]
    values={"{input}":str(src),"{output}":str(dst),"{original_bytes}":str(size)}
    return wrapper([exe,*[values.get(x,x) for x in spec[1:]]],dst if name=="xz-9e" else "/dev/null")
def observe(label,cmd,dst,expected=None):
    dst.unlink(missing_ok=True)
    rss=out/(label+".rss")
    t=time.monotonic()
    run(["taskset","-c",str(cpu),"/usr/bin/time","-f","%M","-o",str(rss),*cmd],timeout=remaining(480),evidence_prefix=out/label)
    h=sha(dst)
    require(expected is None or h==expected,label+" byte identity")
    return {"argv":cmd,"sha256":h,"bytes":dst.stat().st_size,"peak_rss_kib_one_shot":int(rss.read_text().strip()),"seconds_with_time_wrapper_diagnostic":time.monotonic()-t}
def closure(name):
    exe=binary(name).resolve(strict=True)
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
    # Preserve the actual bytes of every observed file, content-addressed;
    # this allows independent archive reconciliation, not a decoder-only claim.
    store=out/"elf";store.mkdir(exist_ok=True)
    for rec in records:
        dest=store/rec["sha256"]
        if not dest.exists():shutil.copyfile(rec["path"],dest)
        require(dest.stat().st_size==rec["bytes"] and sha(dest)==rec["sha256"],"archived ELF identity")
    return {"files":records,"total_bytes":sum(x["bytes"] for x in records),"scope":"full executable and observed linked ELF closure; not decoder-only package"}
def session(label,control,candidate,left,right,lh,rh):
    raw=out/("paired-"+label+".csv");summary=out/("paired-"+label+".json")
    journal=out/("paired-"+label+".events.jsonl");status=out/("paired-"+label+".state.json")
    argv=[sys.executable,"-u",str(capture/"tools/a100_cross_codec_capture.py"),
        "--runner",str(support/"tools/paired_bench.py"),"--runner-sha256",PIN,
        "--journal",str(journal),"--state",str(status),
        "--control-expected-sha256",lh,"--candidate-expected-sha256",rh,"--",
        "--control-json",json.dumps(control),"--candidate-json",json.dumps(candidate),
        "--control-observe",str(left),"--candidate-observe",str(right),
        "--expected-sha256",lh,"--out",str(raw),"--summary",str(summary),
        "--reps","9","--warmups","2","--seed","41246","--bootstrap","20000",
        "--epsilon","0.02","--max-cv","0.15","--timeout-s","1800",
        "--ambient-reps","5","--ambient-iterations","250000","--ambient-max-cv","0.10","--cpu",str(cpu)]
    run(argv,timeout=remaining(1500),evidence_prefix=out/("capture-"+label))
    j=json.loads(status.read_text());s=json.loads(summary.read_text())
    require(j["schema"]==2 and j["complete"] is True and j["status"]=="COMPLETE" and j["verified_arms"]==18 and j["expected_output_sha256_by_arm"]=={"control":lh,"candidate":rh},label+" capture not complete")
    require(s["observed_outputs"]["control"]["sha256"]==lh and s["observed_outputs"]["candidate"]["sha256"]==rh,label+" summary identity")
    return {"ratio":s["paired_ratio_candidate_over_control"],"ci95":s["paired_ratio_ci95"],"valid":s["timing_valid"],"summary":summary.name,"journal":journal.name}
def compare(ref,phase):
    left,right=work/"left.out",work/"right.out"
    csrc=src if phase=="encode" else wires["candidate"]
    rsrc=src if phase=="encode" else wires[ref]
    lh=state["arms"][ref]["wire"]["sha256"] if phase=="encode" else source_hash
    rh=state["arms"]["candidate"]["wire"]["sha256"] if phase=="encode" else source_hash
    record={};state["comparisons"][ref][phase]=record
    for leg in ("null-pre","ab","null-post"):
        peer="candidate" if leg=="ab" else ref
        record[leg]=session(ref+"-"+phase+"-"+leg,command(ref,phase,rsrc,left),
            command(peer,phase,csrc if leg=="ab" else rsrc,right),left,right,lh,rh if leg=="ab" else lh)
        save()
    valid=record["ab"]["valid"] and all(record[k]["valid"] and record[k]["ci95"][0]<=1<=record[k]["ci95"][1] for k in ("null-pre","null-post"))
    ci=record["ab"]["ci95"]
    record["ruling"]="INCONCLUSIVE_INVALID_CONTROL" if not valid else "OBSERVED_TIME_REGRESSION" if ci[0]>1 else "OBSERVED_TIME_NONREGRESSION" if ci[1]<=1 else "INCONCLUSIVE_TIME_OVERLAP"
    save();return record["ruling"]
save()
try:
    lock=json.loads(a.lock.read_bytes())
    require(lock["schema"]==2 and lock["required_references"]==["brotli-q11-lw30","xz-9e","zstd-19"],"reference lock")
    state["reference_lock_sha256"]=sha(a.lock)
    xv=check_output([str(binary("xz-9e")),"--version"])
    require(xv.splitlines()[0]=="xz (XZ Utils) "+lock["references"]["xz-9e"]["version"],"pinned xz version unavailable")
    lv=check_output([str(binary("decoder-only-xz")),"--version"])
    require(lv==lock["references"]["xz-9e"]["version"],"liblzma version differs")
    state["reference_versions"]={"xz-9e":xv,"decoder-only-xz":lv};save()
    size,md5=SILESIA[a.file];src=work/a.file;archive=work/"source.zip"
    download(SILESIA_BASE.format(name=a.file),archive);extract_single(archive,a.file,src);verify(src,size,md5);archive.unlink()
    source_hash=sha(src);state.update(source_sha256=source_hash,source_bytes=size,source_md5=md5);save()
    wires={}
    for name in names:
        w=out/(name+".wire");wires[name]=w
        arm={"closure":closure(name)}
        state["arms"][name]=arm;save()
        arm["wire"]=observe(name+"-encode",command(name,"encode",src,w),w)
        if name=="candidate":arm["route"]=variant
        save()
        d=work/(name+".decoded")
        arm["roundtrip"]=observe(name+"-decode",command(name,"decode",w,d),d,source_hash);d.unlink();save()
    # Distinct matched decoder-only comparator and original A103 decode path.
    state["additional_decoders"]={}
    for name,w in (("control-a103",wires["candidate"]),("decoder-only-xz",wires["xz-9e"])):
        rec={"closure":closure(name)}
        state["additional_decoders"][name]=rec;save()
        d=work/(name+".decoded")
        rec["roundtrip"]=observe(name+"-decode",command(name,"decode",w,d),d,source_hash)
        d.unlink();save()
    state["decoder_only_closure_bytes"]={"candidate":state["arms"]["candidate"]["closure"]["total_bytes"],"xz":state["additional_decoders"]["decoder-only-xz"]["closure"]["total_bytes"]}
    save()
    # Scoped truncation check before timings; no production robustness claim.
    bad=work/("truncated."+variant); bad.write_bytes(wires["candidate"].read_bytes()[:-1])
    dest=work/"truncated.decoded"
    run(command("candidate","decode",bad,dest),timeout=remaining(60),expect_failure=True,evidence_prefix=out/"truncation")
    require(not dest.exists() and not list(work.glob(dest.name+".a107-part-*")),"truncated output retained")
    state["scoped_truncation_pass"]=True;save()
    expected_sizes={"x-ray":{"candidate":4460035,"xz-9e":4491264},"mr":{"candidate":2747015,"xz-9e":2751892}}[a.file]
    expected_source={"x-ray":"7de9fce1405dc44ae5e6813ed21cd5751e761bd4265655a005d39b9685d1c9ad","mr":"68637ed52e3e4860174ed2dc0840ac77d5f1a60abbcb13770d5754e3774d53e6"}[a.file]
    require(source_hash==expected_source,"canonical source differs")
    require(all(state["arms"][n]["wire"]["bytes"]==expected_sizes[n] for n in names),"prior actual wire length did not reproduce")
    state["prior_wire_lengths_reproduced"]=True;save()
    for ref in refs:
        delta=state["arms"]["candidate"]["wire"]["bytes"]-state["arms"][ref]["wire"]["bytes"]
        state["comparisons"][ref]={"wire_delta_bytes":delta,"ruling":"BYTE_REGRESSION" if delta>0 else "BYTE_FEASIBLE_PENDING_DECODE"};save()
    for ref in refs:
        rec=state["comparisons"][ref]
        if rec["wire_delta_bytes"]>0:continue
        d=compare(ref,"decode")
        rec["ruling"]="DECODE_"+d;save()
        if d!="OBSERVED_TIME_NONREGRESSION":continue
        e=compare(ref,"encode")
        rec["ruling"]="ENCODE_"+e;save()
        if e=="OBSERVED_TIME_NONREGRESSION":
            rec["ruling"]="BYTE_AND_TIME_SCREEN_PASSED_RESOURCE_AND_INDEPENDENT_AUDIT_REQUIRED";save()
    # Causal decode-only comparison on the exact same A103 wire.
    state["causal_a103"]={}
    left,right=work/"left.out",work/"right.out"
    for leg in ("null-pre","ab","null-post"):
        peer="candidate" if leg=="ab" else "control-a103"
        state["causal_a103"][leg]=session("a103-decode-"+leg,command("control-a103","decode",wires["candidate"],left),command(peer,"decode",wires["candidate"],right),left,right,source_hash,source_hash)
        save()
    q=state["causal_a103"]
    q["valid_with_nulls"]=q["ab"]["valid"] and all(q[k]["valid"] and q[k]["ci95"][0]<=1<=q[k]["ci95"][1] for k in ("null-pre","null-post"))
    save()
    # Measure both memory phases even if timing fails: the remaining tradeoff
    # is decision-useful, and no incomplete timing is promoted.
    rss={"encode":{"candidate":[],"xz-9e":[]},"decode":{"candidate":[],"xz-9e":[]}}
    state["rss_samples_bytes"]=rss;state["rss_observations"]={};save()
    for phase in ("encode","decode"):
        for rep in range(5):
            order=("xz-9e","candidate") if rep%2==0 else ("candidate","xz-9e")
            for name in order:
                target=work/f"rss-{phase}-{name}.out"
                label=f"rss-{phase}-{rep}-{name}"
                inp=src if phase=="encode" else wires[name]
                expected=state["arms"][name]["wire"]["sha256"] if phase=="encode" else source_hash
                obs=observe(label,command(name,phase,inp,target),target,expected)
                state["rss_observations"][label]=obs
                rss[phase][name].append(obs["peak_rss_kib_one_shot"]*1024)
                target.unlink();save()
    def rss_status(phase):
        c,r=rss[phase]["candidate"],rss[phase]["xz-9e"]
        if max(c)<=min(r):return "OBSERVED_NONREGRESSION"
        if min(c)>max(r):return "OBSERVED_REGRESSION"
        return "OVERLAP_INCONCLUSIVE"
    state["memory"]={phase:rss_status(phase) for phase in rss}
    state["closure_bytes"]={n:state["arms"][n]["closure"]["total_bytes"] for n in names}
    state["status"]="COMPLETE";save()
    print(json.dumps({"status":state["status"],"file":a.file,"scope":state["scope"],"wire_bytes":{n:state["arms"][n]["wire"]["bytes"] for n in names},"comparisons":state["comparisons"],"memory":state["memory"],"rss_samples_bytes":rss,"closure_bytes":state["closure_bytes"],"decoder_only_closure_bytes":state["decoder_only_closure_bytes"],"causal_a103":state["causal_a103"],"lane":a.lane},sort_keys=True),flush=True)
except BaseException as e:
    state["failure"]=repr(e);save();raise
