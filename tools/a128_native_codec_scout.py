#!/usr/bin/env python3
"""A128 native C two-way ELF footprint and exact A118 encoder wire scout.
No paired timing or equivalent stock CLI capability claim.
"""
import argparse,hashlib,json,os,random,re,shutil,sys,time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--file",choices=["mr","x-ray"],required=True)
p.add_argument("--build",type=Path,required=True)
p.add_argument("--support",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--budget-seconds",type=int,required=True)
a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a128-work";work.mkdir(exist_ok=False)
build=a.build.resolve();sys.path.insert(0,str(a.support.resolve()/"tools"))
from a70_version_scout import run
from gha_fetch_corpus import SILESIA,SILESIA_BASE,download,extract_single,verify
PINS={
 "mr":("68637ed52e3e4860174ed2dc0840ac77d5f1a60abbcb13770d5754e3774d53e6",2666652,"07bf84bb241a71345e19e66890e1d3123b8b338d3e699eed40efdd18f1de2192",2751892,"7f493be80e17e02b14d386205cb80b03924973a690a6d04910080a3843160ab8"),
 "x-ray":("7de9fce1405dc44ae5e6813ed21cd5751e761bd4265655a005d39b9685d1c9ad",4322015,"41818777a428b6bb4ffba612f534afa5174de9a8df112a963d2b964bcf8dc348",4491264,"6e64e693062b6557102bd21384a8a0bf7e014533d91feb69580ba610e81c6811")
}
hybrids=("native-dynamic","native-static")
xz_wrappers=("xz-dynamic","xz-static")
deadline=time.monotonic()+a.budget_seconds
size,md5=SILESIA[a.file]
source,wire_bytes,wire_hash,xz_bytes,xz_hash=PINS[a.file]
s={"status":"INCOMPLETE","scope":"NATIVE_C_TWO_WAY_ELF_AND_EXACT_WIRE_SCOUT_NOT_FULL_CAPABILITY_OR_SPEED","file":a.file,"source_sha256":source,"source_bytes":size,"fixtures":[],"corpus":{},"closures":{}}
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
save()
try:
    lock=json.loads(a.lock.read_bytes())
    require(lock["schema"]==2 and "xz-9e" in lock["required_references"],"reference lock")
    spec=lock["references"]["xz-9e"]
    require(spec["encode"]==["xz","-9e","--threads=1","-c","{input}"] and spec["decode"]==["xz","-d","-c","{input}"],"locked CLI arguments")
    s["reference_lock_sha256"]=sha(a.lock)
    for k in ("XZ_OPT","XZ_DEFAULTS"):os.environ.pop(k,None)
    ver=execute([exe("xz-stock"),"--version"],"xz-stock-version").stdout.decode().splitlines()[0]
    require(ver=="xz (XZ Utils) "+spec["version"],"stock version")
    for name in xz_wrappers:
        require(execute([exe(name),"--version"],name+"-version").stdout.decode().strip()==spec["version"],"matched liblzma version")
    s["reference_version"]=spec["version"];save()
    for name in ("a118","a120",*hybrids,"xz-stock",*xz_wrappers):
        s["closures"][name]=closure(name,name in ("native-static","xz-static"));save()
    for name in hybrids:
        for f in s["closures"][name]["files"]:
            require(not any(x in Path(f["path"]).name for x in ("libstdc++","libgcc_s","libm.so")),"unwanted runtime dependency "+name)
    s["separate_union"]=union([s["closures"]["a118"],s["closures"]["a120"]])
    c=s["closures"]
    s["footprint_comparisons"]={}
    for name in hybrids:
        peer="xz-static" if name=="native-static" else "xz-dynamic"
        cb=c[name]["total_bytes"];rb=c[peer]["total_bytes"]
        s["footprint_comparisons"][name]={"candidate_bytes":cb,"matched_xz":peer,"matched_xz_bytes":rb,"delta_to_matched_xz":cb-rb,
             "stock_xz_bytes":c["xz-stock"]["total_bytes"],"delta_to_stock_xz":cb-c["xz-stock"]["total_bytes"],
             "delta_to_separate":cb-s["separate_union"]["total_bytes"],
             "policy_note":"matched dynamic or full-static policy",
             "matched_observed_footprint_nonregression":cb<=rb}
    save()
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
    s["corpus"]=case(src,expected,"corpus",True);src.unlink()
    s["status"]="COMPLETE";save()
    print(json.dumps({"status":s["status"],"scope":s["scope"],"file":a.file,"source_sha256":source,"corpus":s["corpus"],
       "separate_union_bytes":s["separate_union"]["total_bytes"],"footprint_comparisons":s["footprint_comparisons"],
       "fixture_count":len(s["fixtures"]),"elf_closure_bytes":{k:v["total_bytes"] for k,v in c.items()}},sort_keys=True),flush=True)
except BaseException as ex:
    s["failure"]=repr(ex);save();raise
