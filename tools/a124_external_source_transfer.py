#!/usr/bin/env python3
"""A124 frozen external-source transfer, charged encoder/decoder closure, no data redistribution."""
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
import urllib.request
import urllib.parse

p=argparse.ArgumentParser()
p.add_argument("--file",choices=["npm-lock","llvm-x86","unicode-data","noto-jp"],required=True)
p.add_argument("--lane",choices=["regional64","direct"],required=True)
p.add_argument("--source-lock",type=Path,required=True)
p.add_argument("--build",type=Path,required=True)
p.add_argument("--support",type=Path,required=True)
p.add_argument("--capture",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--budget-seconds",type=int,required=True)
a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a124-work";work.mkdir(exist_ok=False)
build=a.build.resolve();support=a.support.resolve();capture=a.capture.resolve()
sys.path.insert(0,str(support/"tools"))
from a70_version_scout import run,inspect_ratio_wire
PIN="9a42bf80f6a35bbec61f191a40daf416652e1ee9c35fd7461c5de13755209b08"
cpu=min(os.sched_getaffinity(0));deadline=time.monotonic()+a.budget_seconds
refs=("brotli-q11-lw30","xz-9e","zstd-19")
variant="a118" if a.lane=="direct" else "a113"
names=("candidate",*refs)
state={"file":a.file,"status":"INCOMPLETE","scope":"A124_EXTERNAL_SOURCE_TRANSFER_NOT_BLIND_HOLDOUT_OR_FULL_PARETO","variant":variant,"lane":a.lane,"cpu":cpu,"arms":{},"comparisons":{}}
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
    if name=="candidate":return build/("a120" if a.lane=="direct" else "a114")
    if name=="original-encoder":return build/variant
    if name=="decoder-only-xz":return build/"xz-decoder-only"
    if name=="brotli-q11-lw30":return build/"brotli_lw"
    return Path(shutil.which("xz" if name=="xz-9e" else "zstd") or "").resolve(strict=True)
def command(name,phase,src,dst):
    exe=binary(name)
    if name=="candidate":
        args=[binary("original-encoder") if phase=="encode" else exe,"c" if phase=="encode" else "d",src,dst]
        if phase=="encode":
            args.extend(["direct"] if a.lane=="direct" else ["1048576","65536"])
        return wrapper(args,"/dev/null")
    if name in ("original-encoder","decoder-only-xz"):
        require(phase=="decode","diagnostic decoder phase")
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
    bv=check_output(["dpkg-query","-W","-f=${Version}","libbrotli-dev"])
    xv=check_output([str(binary("xz-9e")),"--version"])
    zv=check_output([str(binary("zstd-19")),"--version"])
    lv=check_output([str(binary("decoder-only-xz")),"--version"])
    require(bv==lock["references"][refs[0]]["version"],"pinned Brotli version unavailable")
    require(xv.splitlines()[0]=="xz (XZ Utils) "+lock["references"][refs[1]]["version"],"pinned xz version unavailable")
    require(re.search(r"\bv"+re.escape(lock["references"][refs[2]]["version"])+r"\b",zv) is not None,"pinned zstd version unavailable")
    require(lv==lock["references"]["xz-9e"]["version"],"liblzma version differs")
    state["reference_versions"]={refs[0]:bv,refs[1]:xv,refs[2]:zv,"decoder-only-xz":lv};save()
    source_lock=json.loads(a.source_lock.read_bytes())
    require(source_lock["schema"]==1 and set(source_lock["inputs"])=={"npm-lock","llvm-x86","unicode-data","noto-jp"},"source lock")
    entry=source_lock["inputs"][a.file];size=entry["bytes"]
    require(2<=size<=128*1024*1024,"admitted size")
    def fetch_pinned(path,blob,max_bytes,exact_size=None):
        require(re.fullmatch("[0-9a-f]{40}",entry["commit"]) and re.fullmatch("[0-9a-f]{40}",blob),"immutable source identifier")
        url="https://raw.githubusercontent.com/"+entry["repository"]+"/"+entry["commit"]+"/"+urllib.parse.quote(path,safe="/")
        failures=[]
        for attempt in range(3):
            try:
                with urllib.request.urlopen(url,timeout=remaining(120)) as response:
                    data=response.read(max_bytes+1)
                break
            except (OSError,TimeoutError) as exc:
                failures.append(repr(exc))
                (out/"acquisition-failures.json").write_text(json.dumps(failures,indent=2)+"\n")
                if attempt==2:raise
                time.sleep(attempt+1)
        require(len(data)<=max_bytes and (exact_size is None or len(data)==exact_size),"pinned byte length "+path)
        actual=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
        require(actual==blob,"pinned Git blob "+path)
        return data,url
    license_data,license_url=fetch_pinned(entry["license_path"],entry["license_blob"],1024*1024)
    (out/"upstream-license.txt").write_bytes(license_data)
    data,url=fetch_pinned(entry["path"],entry["blob"],size,size)
    src=work/a.file;src.write_bytes(data);del data
    source_hash=sha(src)
    state.update(source_sha256=source_hash,source_bytes=size,source_lock_sha256=sha(a.source_lock),
                 source_provenance={**entry,"source_url":url,"license_url":license_url,
                 "license_sha256":hashlib.sha256(license_data).hexdigest(),
                 "source_and_wire_retention":"ephemeral hosted files only; no raw/encoded upstream inputs in evidence artifact"})
    save()
    wires={}
    for name in names:
        w=work/(name+".wire");wires[name]=w
        arm={"closure":closure(name)}
        state["arms"][name]=arm;save()
        arm["wire"]=observe(name+"-encode",command(name,"encode",src,w),w)
        if name=="candidate":arm["route"]=variant
        save()
        d=work/(name+".decoded")
        arm["roundtrip"]=observe(name+"-decode",command(name,"decode",w,d),d,source_hash);d.unlink();save()
    # Distinct matched decoder-only comparator and original A103 decode path.
    state["additional_decoders"]={}
    for name,w in (("original-encoder",wires["candidate"]),("decoder-only-xz",wires["xz-9e"])):
        rec={"closure":closure(name)}
        state["additional_decoders"][name]=rec;save()
        d=work/(name+".decoded")
        rec["roundtrip"]=observe(name+"-decode",command(name,"decode",w,d),d,source_hash)
        d.unlink();save()
    state["decoder_only_closure_bytes"]={"candidate":state["arms"]["candidate"]["closure"]["total_bytes"],"xz":state["additional_decoders"]["decoder-only-xz"]["closure"]["total_bytes"]}
    union={}
    for rec in (state["arms"]["candidate"],state["additional_decoders"]["original-encoder"]):
        for obj in rec["closure"]["files"]:
            path=obj["path"]
            require(path not in union or union[path]==obj,"inconsistent shared ELF identity")
            union[path]=obj
    state["candidate_combined_observed_elf_closure"]={
        "bytes":sum(x["bytes"] for x in union.values()),
        "files":[union[k] for k in sorted(union)],
        "scope":"union of actual encoder and decoder observed ELF paths; not complete packaging or equivalent capabilities"}
    state["combined_vs_stock_reference_bytes"]={ref:state["candidate_combined_observed_elf_closure"]["bytes"]-state["arms"][ref]["closure"]["total_bytes"] for ref in refs}
    save()
    # Scoped truncation check before timings; no production robustness claim.
    bad=work/("truncated."+variant); bad.write_bytes(wires["candidate"].read_bytes()[:-1])
    dest=work/"truncated.decoded"
    run(command("candidate","decode",bad,dest),timeout=remaining(60),expect_failure=True,evidence_prefix=out/"truncation")
    require(not dest.exists() and not list(work.glob(dest.name+".a120-part-*")) and not list(work.glob(dest.name+".a114-part-*")),"truncated output retained")
    state["scoped_truncation_pass"]=True;save()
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
    # Repeated RSS is only decision-changing after passing bytes and both
    # time gates. Candidate samples are shared within this job, not across
    # hosts. No resource conclusions from skipped one-shot measurements.
    eligible=[r for r in refs if state["comparisons"][r]["ruling"]=="BYTE_AND_TIME_SCREEN_PASSED_RESOURCE_AND_INDEPENDENT_AUDIT_REQUIRED"]
    state["resource_eligible_references"]=eligible;save()
    rss={phase:{name:[] for name in ("candidate",*eligible)} for phase in ("encode","decode")}
    state["rss_samples_bytes"]=rss;state["rss_observations"]={};save()
    if eligible:
        for phase in ("encode","decode"):
            for rep in range(5):
                order=("candidate",*eligible) if rep%2==0 else (*reversed(eligible),"candidate")
                for name in order:
                    target=work/f"rss-{phase}-{name}.out"
                    label=f"rss-{phase}-{rep}-{name}"
                    inp=src if phase=="encode" else wires[name]
                    expected=state["arms"][name]["wire"]["sha256"] if phase=="encode" else source_hash
                    obs=observe(label,command(name,phase,inp,target),target,expected)
                    state["rss_observations"][label]=obs
                    rss[phase][name].append(obs["peak_rss_kib_one_shot"]*1024)
                    target.unlink();save()
    memory={}
    for ref in eligible:
        memory[ref]={}
        for phase in rss:
            c,r=rss[phase]["candidate"],rss[phase][ref]
            memory[ref][phase]="OBSERVED_NONREGRESSION" if max(c)<=min(r) else "OBSERVED_REGRESSION" if min(c)>max(r) else "OVERLAP_INCONCLUSIVE"
    state["memory"]=memory
    state["closure_bytes"]={n:state["arms"][n]["closure"]["total_bytes"] for n in names}
    for path in [src,*wires.values(),bad]:path.unlink(missing_ok=True)
    state["status"]="COMPLETE";save()
    print(json.dumps({"status":state["status"],"file":a.file,"scope":state["scope"],"wire_bytes":{n:state["arms"][n]["wire"]["bytes"] for n in names},"comparisons":state["comparisons"],"memory":state["memory"],"rss_samples_bytes":rss,"closure_bytes":state["closure_bytes"],"decoder_only_closure_bytes":state["decoder_only_closure_bytes"],"resource_eligible_references":eligible,"lane":a.lane,"source_provenance":state["source_provenance"],"candidate_combined_observed_elf_closure_bytes":state["candidate_combined_observed_elf_closure"]["bytes"],"combined_vs_stock_reference_bytes":state["combined_vs_stock_reference_bytes"]},sort_keys=True),flush=True)
except BaseException as e:
    state["failure"]=repr(e);save();raise
