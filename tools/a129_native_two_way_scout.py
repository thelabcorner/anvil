#!/usr/bin/env python3
"""A129 native C two-way paired experiments. Frozen A128 codec and matched xz."""
import argparse,hashlib,json,os,random,re,shutil,sys,time,signal
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--file",choices=["mr","x-ray"],required=True)
p.add_argument("--linkage",choices=["dynamic","static"],required=True)
p.add_argument("--build",type=Path,required=True)
p.add_argument("--support",type=Path,required=True)
p.add_argument("--capture",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--budget-seconds",type=int,required=True)
a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a129-work";work.mkdir(exist_ok=False)
build=a.build.resolve();support=a.support.resolve();capture=a.capture.resolve();sys.path.insert(0,str(support/"tools"))
from a70_version_scout import run
from gha_fetch_corpus import SILESIA,SILESIA_BASE,download,extract_single,verify
PINS={
 "mr":("68637ed52e3e4860174ed2dc0840ac77d5f1a60abbcb13770d5754e3774d53e6",2666652,"07bf84bb241a71345e19e66890e1d3123b8b338d3e699eed40efdd18f1de2192",2751892,"7f493be80e17e02b14d386205cb80b03924973a690a6d04910080a3843160ab8"),
 "x-ray":("7de9fce1405dc44ae5e6813ed21cd5751e761bd4265655a005d39b9685d1c9ad",4322015,"41818777a428b6bb4ffba612f534afa5174de9a8df112a963d2b964bcf8dc348",4491264,"6e64e693062b6557102bd21384a8a0bf7e014533d91feb69580ba610e81c6811")
}
hybrids=("native-"+a.linkage,)
xz_wrappers=("xz-"+a.linkage,)
deadline=time.monotonic()+a.budget_seconds
size,md5=SILESIA[a.file]
source,wire_bytes,wire_hash,xz_bytes,xz_hash=PINS[a.file]
s={"status":"INCOMPLETE","scope":"NATIVE_C_MATCHED_TWO_WAY_QUANTITATIVE_SCREEN_KNOWN_STRATA_NOT_FULL_CAPABILITY","file":a.file,"linkage":a.linkage,"source_sha256":source,"source_bytes":size,"fixtures":[],"corpus":{},"closures":{}}
def require(x,msg):
    if not x:raise RuntimeError(msg)
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def save():
    t=out/"state.tmp";t.write_text(json.dumps(s,indent=2)+"\n");os.replace(t,out/"state.json")
def remaining(limit):
    n=min(limit,deadline-time.monotonic()-12);require(n>1,"budget exhausted");return n
def execute(argv,label,**kw):
    return run([str(x) for x in argv],timeout=remaining(480),evidence_prefix=out/label,**kw)
def exe(name):
    if name=="xz-stock":return Path(shutil.which("xz")).resolve(strict=True)
    if name=="zstd-19":return Path(shutil.which("zstd")).resolve(strict=True)
    if name=="brotli-q11-lw30":return (build/"brotli_lw").resolve(strict=True)
    return (build/name).resolve(strict=True)
def candidate_cmd(name,phase,src,dst,lane="direct"):
    binary=exe("a118" if phase=="c" else "a120") if name=="separate" else exe(name)
    return [binary,phase,src,dst]+([lane] if phase=="c" else [])
def xz_cmd(name,phase,src,dst):
    if name!="xz-stock":return [exe(name),phase,src,dst]
    args=["-9e","--threads=1","-c"] if phase=="c" else ["-d","-c"]
    return ["bash","-c",'exec "$@" > "$0"',dst,exe(name),*args,src]
def file_id(path):
    return {"bytes":path.stat().st_size,"sha256":sha(path)}
def compare_output(path,expected,msg):
    require(file_id(path)==expected,msg)
def check_decode(name,cmd,wire,dst,expected,label):
    dst.unlink(missing_ok=True)
    execute(cmd(name,"d",wire,dst),label)
    compare_output(dst,expected,label+" output identity");dst.unlink()
def check_truncation(name,cmd,wire,dst,label):
    bad=work/"bad.wire";bad.write_bytes(wire.read_bytes()[:-1]);dst.unlink(missing_ok=True)
    execute(cmd(name,"d",bad,dst),label,expect_failure=True)
    require(not dst.exists() and not list(work.glob(dst.name+".*part*")),label+" partial output")
    bad.unlink()
def closure(name,static_expected):
    path=exe(name)
    ph=execute(["readelf","-lW",path],name+"-program-headers").stdout.decode()
    dy=execute(["readelf","-dW",path],name+"-dynamic").stdout.decode()
    interp=re.findall(r"Requesting program interpreter: ([^\]]+)",ph)
    needed=re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",dy)
    paths={path}
    if static_expected:
        require(not interp and not needed and " DYNAMIC " not in ph,"static ELF has dynamic load segment/dependencies "+name)
    else:
        require(len(interp)==1 and needed,"dynamic ELF missing interpreter/NEEDED "+name)
        paths.add(Path(interp[0]).resolve(strict=True))
        linked=execute(["ldd",path],name+"-ldd").stdout.decode()
        for row in linked.splitlines():
            row=row.strip()
            if not row or row.startswith("linux-vdso.so."):continue
            require("not found" not in row,"missing dependency "+row)
            item=row.split("=>",1)[-1].strip().split()[0]
            require(item.startswith("/"),"unexpected ldd row "+row)
            paths.add(Path(item).resolve(strict=True))
    records=[{"path":str(x),**file_id(x)} for x in sorted(paths)]
    store=out/"elf";store.mkdir(exist_ok=True)
    for rec in records:
        dest=store/rec["sha256"]
        if not dest.exists():shutil.copyfile(rec["path"],dest)
        compare_output(dest,{"bytes":rec["bytes"],"sha256":rec["sha256"]},"archived ELF identity")
    return {"files":records,"total_bytes":sum(x["bytes"] for x in records),"executable_bytes":path.stat().st_size,
            "interpreter":interp,"needed":needed,"static":static_expected,"scope":"actual executable plus observed linked ELF files, not dynamic-load completeness"}
def union(records):
    paths={}
    for record in records:
        for x in record["files"]:
            require(x["path"] not in paths or paths[x["path"]]==x,"inconsistent shared path")
            paths[x["path"]]=x
    return {"files":[paths[k] for k in sorted(paths)],"total_bytes":sum(x["bytes"] for x in paths.values())}
def case(src,expected,label,full=False):
    result={"source":expected,"candidate":{},"xz":{}}
    lanes=("direct",) if full else ("direct","rank")
    dest=work/"restored.tmp"
    for lane in lanes:
        baseline=work/"baseline.wire";baseline.unlink(missing_ok=True)
        execute(candidate_cmd("separate","c",src,baseline,lane),label+"-"+lane+"-separate-encode")
        bid=file_id(baseline)
        if full:require(bid=={"bytes":wire_bytes,"sha256":wire_hash},"prior A118 wire changed")
        check_decode("separate",candidate_cmd,baseline,dest,expected,label+"-"+lane+"-separate-decode")
        result["candidate"][lane]={"wire":bid,"packages":{}}
        for name in hybrids+(() if full else ("native-sanitized",)):
            w=work/(name+".wire");w.unlink(missing_ok=True)
            execute(candidate_cmd(name,"c",src,w,lane),label+"-"+lane+"-"+name+"-encode")
            compare_output(w,bid,"exact original wire "+name)
            # Compare the actual bytes as well as length/SHA.
            require(w.read_bytes()==baseline.read_bytes(),"wire equality "+name)
            check_decode(name,candidate_cmd,w,dest,expected,label+"-"+lane+"-"+name+"-decode")
            if not full:check_truncation(name,candidate_cmd,w,dest,label+"-"+lane+"-"+name+"-truncation")
            result["candidate"][lane]["packages"][name]={"wire":file_id(w),"roundtrip":expected,"truncation_pass":not full}
            w.unlink()
        baseline.unlink()
    stock=work/"stock.wire";stock.unlink(missing_ok=True)
    execute(xz_cmd("xz-stock","c",src,stock),label+"-xz-stock-encode")
    xid=file_id(stock)
    if full:require(xid=={"bytes":xz_bytes,"sha256":xz_hash},"prior locked stock xz wire changed")
    check_decode("xz-stock",xz_cmd,stock,dest,expected,label+"-xz-stock-decode")
    result["xz"]={"wire":xid,"packages":{}}
    for name in xz_wrappers:
        w=work/(name+".wire");w.unlink(missing_ok=True)
        execute(xz_cmd(name,"c",src,w),label+"-"+name+"-encode")
        compare_output(w,xid,"exact locked stock xz wire "+name)
        require(w.read_bytes()==stock.read_bytes(),"xz wire equality "+name)
        check_decode(name,xz_cmd,w,dest,expected,label+"-"+name+"-decode")
        if not full:check_truncation(name,xz_cmd,w,dest,label+"-"+name+"-truncation")
        result["xz"]["packages"][name]={"wire":file_id(w),"roundtrip":expected,"truncation_pass":not full}
        w.unlink()
    stock.unlink();return result
PIN="9a42bf80f6a35bbec61f191a40daf416652e1ee9c35fd7461c5de13755209b08"
cpu=min(os.sched_getaffinity(0))
state=s
s["cpu"]=cpu
REFS=("brotli-q11-lw30","xz-9e","zstd-19")
# Prior independently reconciled A120 reference wire observations.
OTHER_PINS={
 "mr":{"brotli-q11-lw30":(2823137,"7eff85e14e66b156585af0df5d17dab091e266e766074be2fecb8b35985819e3"),
       "zstd-19":(3106737,"49012409c777c2aa8a81c331dd6004f653d8a5d255f40c0ac339b06c8c118333")},
 "x-ray":{"brotli-q11-lw30":(4682754,"18b1f8eacb27e59f78ffa35287ae8b26b03529ba21c61f5c187c8bf70a6f79bc"),
          "zstd-19":(5129827,"8788e3bbd6e75f49e7c998a496eaca3ec0183f1c72702a614b5967269f520c09")}
}
def interrupted(signum,frame):
    raise RuntimeError(f"interrupted by signal {signum}")
signal.signal(signal.SIGTERM,interrupted)
def wrapper(argv,stdout="/dev/null"):
    return ["bash","-c",'exec "$@" > "$0"',str(stdout),*[str(x) for x in argv]]
def command(name,phase,inp,dst):
    mode="c" if phase=="encode" else "d"
    if name in ("candidate","original"):
        binary=hybrids[0] if name=="candidate" else "separate"
        return wrapper(candidate_cmd(binary,mode,inp,dst))
    if name=="xz-matched":return wrapper(xz_cmd(xz_wrappers[0],mode,inp,dst))
    spec=lock["references"][name][phase]
    values={"{input}":str(inp),"{output}":str(dst),"{original_bytes}":str(size)}
    binary=exe("xz-stock" if name=="xz-9e" else name)
    return wrapper([binary,*[values.get(x,x) for x in spec[1:]]],dst if name=="xz-9e" else "/dev/null")
def observe(label,cmd,dst,expected=None):
    dst.unlink(missing_ok=True)
    rss=out/(label+".rss")
    t=time.monotonic()
    run(["taskset","-c",str(cpu),"/usr/bin/time","-f","%M","-o",str(rss),*cmd],
        timeout=remaining(480),evidence_prefix=out/label)
    identity=file_id(dst)
    require(expected is None or identity==expected,label+" output identity")
    return {**identity,"argv":cmd,"peak_rss_kib_one_shot":int(rss.read_text().strip()),
        "seconds_with_time_wrapper_diagnostic":time.monotonic()-t}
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
    lh=state["arms"][ref]["wire"]["sha256"] if phase=="encode" else source
    rh=state["arms"]["candidate"]["wire"]["sha256"] if phase=="encode" else source
    rec={};state["comparisons"][ref][phase]=rec
    for leg in ("null-pre","ab","null-post"):
        peer="candidate" if leg=="ab" else ref
        rec[leg]=session(ref+"-"+phase+"-"+leg,command(ref,phase,rsrc,left),
            command(peer,phase,csrc if leg=="ab" else rsrc,right),left,right,lh,rh if leg=="ab" else lh)
        save()
    valid=rec["ab"]["valid"] and all(rec[k]["valid"] and rec[k]["ci95"][0]<=1<=rec[k]["ci95"][1] for k in ("null-pre","null-post"))
    ci=rec["ab"]["ci95"]
    rec["valid_with_nulls"]=valid
    rec["ruling"]="INCONCLUSIVE_INVALID_CONTROL" if not valid else "OBSERVED_TIME_REGRESSION" if ci[0]>1 else "OBSERVED_TIME_NONREGRESSION" if ci[1]<=1 else "INCONCLUSIVE_TIME_OVERLAP"
    rec["practical_improvement"]=valid and ci[1]<0.98
    save();return rec["ruling"]
save()
try:
    lock=json.loads(a.lock.read_bytes())
    require(lock["schema"]==2 and lock["required_references"]==list(REFS),"frozen reference lock")
    spec=lock["references"]["xz-9e"]
    require(spec["encode"]==["xz","-9e","--threads=1","-c","{input}"] and spec["decode"]==["xz","-d","-c","{input}"],"locked xz argv")
    s["reference_lock_sha256"]=sha(a.lock)
    for k in ("XZ_OPT","XZ_DEFAULTS","ZSTD_CLEVEL","ZSTD_NBTHREADS"):os.environ.pop(k,None)
    ver=execute([exe("xz-stock"),"--version"],"xz-stock-version").stdout.decode().splitlines()[0]
    require(ver=="xz (XZ Utils) "+spec["version"],"stock version")
    lv=execute([exe(xz_wrappers[0]),"--version"],"matched-xz-version").stdout.decode().strip()
    require(lv==spec["version"],"matched liblzma version")
    s["reference_versions"]={"xz-9e":ver,"xz-matched":lv};save()
    refs=("xz-matched",*REFS) if a.linkage=="dynamic" else ("xz-matched",)
    # Static jobs retain stock wire reproduction, not unmatched stock timing.
    names=("candidate","original","xz-matched",*REFS) if a.linkage=="dynamic" else ("candidate","original","xz-matched","xz-9e")
    if a.linkage=="dynamic":
        bv=execute(["dpkg-query","-W","-f=${Version}","libbrotli-dev"],"brotli-version").stdout.decode().strip()
        zv=execute([exe("zstd-19"),"--version"],"zstd-version").stdout.decode().strip()
        require(bv==lock["references"][REFS[0]]["version"],"Brotli version")
        require(re.search(r"\bv"+re.escape(lock["references"][REFS[2]]["version"])+r"\b",zv),"Zstd version")
        s["reference_versions"].update({REFS[0]:bv,REFS[2]:zv});save()
    closure_names=("a118","a120",hybrids[0],xz_wrappers[0],"xz-stock")
    if a.linkage=="dynamic":closure_names+=("brotli-q11-lw30","zstd-19")
    for name in closure_names:
        s["closures"][name]=closure(name,name in ("native-static","xz-static"));save()
    for obj in s["closures"][hybrids[0]]["files"]:
        require(not any(v in Path(obj["path"]).name for v in ("libstdc++","libgcc_s","libm.so")),"unwanted C++/math dependency")
    combined=union([s["closures"]["a118"],s["closures"]["a120"]])
    s["separate_union"]=combined
    # Repeat the exact A128 fixture gate on the selected package + sanitizer.
    rng=random.Random(41246)
    seed=rng.randbytes(8192)+b"A"*4097+b"ABCD"*1024
    fixtures=[("two",b"AB"),("constant",b"X"*65553),("periodic",(b"abc abcdef 12345\n"*20000)[:262145]),
              ("mixed",(seed*((1048577+len(seed)-1)//len(seed)))[:1048577]),("random",rng.randbytes(262147)),
              ("all-bytes",bytes(range(256))*257),("tied-context",b"abacadaeafagahai"*4097)]
    for label,data in fixtures:
        src=work/"fixture.raw";src.write_bytes(data)
        s["fixtures"].append({"fixture":label,**case(src,file_id(src),"fixture-"+label)});save();src.unlink()
    require(len(s["fixtures"])==7,"fixture coverage")
    src=work/"source.raw";archive=work/"source.zip"
    download(SILESIA_BASE.format(name=a.file),archive);extract_single(archive,a.file,src);verify(src,size,md5);archive.unlink()
    expected={"bytes":size,"sha256":source};compare_output(src,expected,"canonical source")
    s["source_md5"]=md5;s["arms"]={};s["comparisons"]={};wires={};save()
    prior={"candidate":(wire_bytes,wire_hash),"original":(wire_bytes,wire_hash),
           "xz-matched":(xz_bytes,xz_hash),"xz-9e":(xz_bytes,xz_hash),**OTHER_PINS[a.file]}
    closure_keys={"candidate":hybrids[0],"xz-matched":xz_wrappers[0],"xz-9e":"xz-stock",
                  "brotli-q11-lw30":"brotli-q11-lw30","zstd-19":"zstd-19"}
    for name in names:
        w=out/(name+".wire");wires[name]=w
        arm={"closure":combined if name=="original" else s["closures"][closure_keys[name]]}
        s["arms"][name]=arm;save()
        n,h=prior[name]
        arm["wire"]=observe(name+"-encode",command(name,"encode",src,w),w,{"bytes":n,"sha256":h});save()
        d=work/(name+".decoded")
        arm["roundtrip"]=observe(name+"-decode",command(name,"decode",w,d),d,expected)
        d.unlink();save()
    require(wires["candidate"].read_bytes()==wires["original"].read_bytes(),"exact prior A118 bytes")
    require(wires["xz-matched"].read_bytes()==wires["xz-9e"].read_bytes(),"exact locked stock xz bytes")
    s["prior_wire_identity_reproduced"]=True;save()
    for name,cmd,binary in (("candidate",candidate_cmd,hybrids[0]),("xz-matched",xz_cmd,xz_wrappers[0])):
        check_truncation(binary,cmd,wires[name],work/"truncated.decoded",name+"-full-truncation")
    s["scoped_full_truncation_pass"]=True;save()
    for ref in (*refs,"original"):
        c=s["arms"]["candidate"];r=s["arms"][ref]
        delta=c["wire"]["bytes"]-r["wire"]["bytes"]
        fd=c["closure"]["total_bytes"]-r["closure"]["total_bytes"]
        s["comparisons"][ref]={"wire_delta_bytes":delta,"closure_delta_bytes":fd,
            "footprint_nonregression":fd<=0,"ruling":"BYTE_REGRESSION" if delta>0 else "BYTE_FEASIBLE_PENDING_TIMING"};save()
    # Matched xz and original both phases unconditionally: encoder cost is a
    # decision-changing diagnostic even when a decode control is invalid.
    # Other stock references retain the original byte-first/time-first gate.
    for ref in (*refs,"original"):
        rec=s["comparisons"][ref]
        if rec["wire_delta_bytes"]>0:continue
        d=compare(ref,"decode")
        rec["ruling"]="DECODE_"+d;save()
        if ref not in ("xz-matched","original") and d!="OBSERVED_TIME_NONREGRESSION":continue
        e=compare(ref,"encode")
        if d=="OBSERVED_TIME_NONREGRESSION" and e=="OBSERVED_TIME_NONREGRESSION":
            rec["ruling"]="BYTE_AND_TIME_SCREEN_PASSED_RESOURCE_AND_INDEPENDENT_AUDIT_REQUIRED"
        else:
            rec["ruling"]="DECODE_"+d if d!="OBSERVED_TIME_NONREGRESSION" else "ENCODE_"+e
        save()
    eligible=[r for r in refs if s["comparisons"][r]["ruling"]=="BYTE_AND_TIME_SCREEN_PASSED_RESOURCE_AND_INDEPENDENT_AUDIT_REQUIRED"]
    # Always measure the matched xz and original implementations, independently
    # of timing validity; preserve actual resource results even when a time
    # gate blocks a complete crossing.
    resource_names=("candidate","xz-matched","original",*[r for r in eligible if r!="xz-matched"])
    s["resource_eligible_references"]=eligible;s["resource_sampled_names"]=list(resource_names)
    rss={phase:{name:[] for name in resource_names} for phase in ("encode","decode")}
    s["rss_samples_bytes"]=rss;s["rss_observations"]={};save()
    for phase in rss:
        for rep in range(5):
            order=resource_names if rep%2==0 else tuple(reversed(resource_names))
            for name in order:
                label=f"rss-{phase}-{rep}-{name}";target=work/(label+".out")
                inp=src if phase=="encode" else wires[name]
                exp=file_id(wires[name]) if phase=="encode" else expected
                obs=observe(label,command(name,phase,inp,target),target,exp)
                s["rss_observations"][label]=obs;rss[phase][name].append(obs["peak_rss_kib_one_shot"]*1024)
                target.unlink();save()
    memory={}
    for ref in resource_names[1:]:
        memory[ref]={}
        for phase in rss:
            c,r=rss[phase]["candidate"],rss[phase][ref]
            memory[ref][phase]="OBSERVED_NONREGRESSION" if max(c)<=min(r) else "OBSERVED_REGRESSION" if min(c)>max(r) else "OVERLAP_INCONCLUSIVE"
    s["memory"]=memory;s["quantitative_crossings"]={}
    for ref in refs:
        rec=s["comparisons"][ref]
        passed=ref in eligible and rec["footprint_nonregression"] and all(v=="OBSERVED_NONREGRESSION" for v in memory[ref].values())
        strict=rec["wire_delta_bytes"]<0 or rec["closure_delta_bytes"]<0 or any(rec.get(p,{}).get("practical_improvement",False) for p in ("encode","decode"))
        s["quantitative_crossings"][ref]=bool(passed and strict)
    s["status"]="COMPLETE";save()
    print(json.dumps({"status":s["status"],"scope":s["scope"],"file":a.file,"linkage":a.linkage,
       "wire_bytes":{k:v["wire"]["bytes"] for k,v in s["arms"].items()},
       "closure_bytes":{k:v["closure"]["total_bytes"] for k,v in s["arms"].items()},
       "comparisons":s["comparisons"],"memory":memory,"rss_samples_bytes":rss,
       "quantitative_crossings":s["quantitative_crossings"],"fixture_count":len(s["fixtures"])},sort_keys=True),flush=True)
except BaseException as ex:
    s["failure"]=repr(ex);save();raise
