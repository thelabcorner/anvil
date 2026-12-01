#!/usr/bin/env python3
"""A130 independent A128 footprint/receipt reconciliation; never execute archived ELFs."""
import argparse,hashlib,json,os,random,re,subprocess,tempfile,time,zipfile
from pathlib import Path,PurePosixPath
p=argparse.ArgumentParser()
p.add_argument("--file",choices=["mr","x-ray"],required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
PINS={
 "mr":(15523858803,"3756ced526368e4886dcd57ec136905d55e3a17e12de39eca2e9b42a5750b65e",9970564,"68637ed52e3e4860174ed2dc0840ac77d5f1a60abbcb13770d5754e3774d53e6",
       2666652,"07bf84bb241a71345e19e66890e1d3123b8b338d3e699eed40efdd18f1de2192",2751892,"7f493be80e17e02b14d386205cb80b03924973a690a6d04910080a3843160ab8"),
 "x-ray":(15524465994,"ed1e4bb6e0a7ec04cd183c785539eac3403b46b996a2490e115d503042a56d00",8474240,"7de9fce1405dc44ae5e6813ed21cd5751e761bd4265655a005d39b9685d1c9ad",
       4322015,"41818777a428b6bb4ffba612f534afa5174de9a8df112a963d2b964bcf8dc348",4491264,"6e64e693062b6557102bd21384a8a0bf7e014533d91feb69580ba610e81c6811")}
aid,pin,n,h,cn,ch,xn,xh=PINS[a.file]
ROOT=PurePosixPath("/home/runner/work/anvil/anvil")
WORK=ROOT/"a128-work"
BUILD=ROOT/"build"
NAMES=("a118","a120","native-dynamic","native-static","xz-stock","xz-dynamic","xz-static")
EXPECTED={"a118":6312336,"a120":2401176,"native-dynamic":2454456,"native-static":813720,"xz-stock":2657952,"xz-dynamic":2583624,"xz-static":854688}
s={"status":"INCOMPLETE","scope":"INDEPENDENT_ACTUAL_ELF_AND_RECORDED_RECEIPTS_NOT_NATIVE_REPLAY","file":a.file,"artifact_id":aid,"artifact_sha256":pin,"transport_errors":[]}
def require(x,msg):
    if not x:raise RuntimeError(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def save():
    tmp=a.out/"audit.tmp";tmp.write_text(json.dumps(s,indent=2)+"\n");os.replace(tmp,a.out/"audit.json")
def member(z,name):
    matches=[x for x in z.namelist() if x==name or x.endswith("/"+name)]
    require(len(matches)==1,"archive member "+name);return z.read(matches[0])
def obj(z,name):return json.loads(member(z,name))
def fid(n,h):return {"bytes":n,"sha256":h}
def proc(z,label,argv,code=0):
    r=obj(z,label+".process.json")
    require(r["schema"]==1 and r["argv"]==[str(x) for x in argv] and r["outcome"]=="PROCESS_EXITED" and r["returncode"]==r["expected_returncode"]==code and r["expected_returncode_match"] is True,label+" process")
    for v in ("stdout","stderr"):
        require(len(member(z,label+"."+v))==r[v+"_bytes"],label+" "+v+" length")
    processes.add(label+".process.json")
def binary(name):return "/usr/bin/xz" if name=="xz-stock" else str(BUILD/name)
def elf(z,name,c,seen,build_hashes):
    exe=binary(name)
    fs=c["files"]
    require(len({x["path"] for x in fs})==len(fs) and sum(x["path"]==exe for x in fs)==1,"closure paths "+name)
    objects={};providers={}
    with tempfile.TemporaryDirectory() as td:
        for rec in fs:
            sha=rec["sha256"]
            require(re.fullmatch("[0-9a-f]{64}",sha) is not None,"ELF sha")
            raw=member(z,"elf/"+sha)
            require(raw[:4]==b"\x7fELF" and len(raw)==rec["bytes"] and digest(raw)==sha,"actual ELF "+name)
            seen.add(sha);path=Path(td)/sha;path.write_bytes(raw)
            ph=subprocess.run(["readelf","-lW",str(path)],capture_output=True,text=True,check=True,timeout=30).stdout
            dy=subprocess.run(["readelf","-dW",str(path)],capture_output=True,text=True,check=True,timeout=30).stdout
            q={"bytes":len(raw),"sha256":sha,"needed":re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",dy),
               "soname":re.findall(r"\(SONAME\).*?\[([^\]]+)\]",dy),
               "interpreter":re.findall(r"Requesting program interpreter: ([^\]]+)",ph),"dynamic_segment":" DYNAMIC " in ph}
            objects[rec["path"]]=q
            for alias in {PurePosixPath(rec["path"]).name,*q["soname"]}:providers.setdefault(alias,set()).add(rec["path"])
    q=objects[exe];static=name in ("native-static","xz-static")
    require(c["static"]==static and c["executable_bytes"]==q["bytes"] and c["interpreter"]==q["interpreter"] and c["needed"]==q["needed"],"recorded ELF headers "+name)
    if name!="xz-stock":require(q["sha256"]==build_hashes["build/"+name],"build hash "+name)
    proc(z,name+"-program-headers",["readelf","-lW",exe]);proc(z,name+"-dynamic",["readelf","-dW",exe])
    if static:
        require(len(objects)==1 and not q["interpreter"] and not q["needed"] and not q["dynamic_segment"],"static closure "+name)
    else:
        require(len(q["interpreter"])==1 and q["needed"] and q["dynamic_segment"],"dynamic closure "+name)
        for path,o in objects.items():
            for dep in o["needed"]+[PurePosixPath(x).name for x in o["interpreter"]]:
                require(len(providers.get(dep,set()))==1,"dependency provider "+path+" "+dep)
        proc(z,name+"-ldd",["ldd",exe])
        resolved=[]
        for row in member(z,name+"-ldd.stdout").decode().splitlines():
            row=row.strip()
            if not row or row.startswith("linux-vdso.so."):continue
            require("not found" not in row,"ldd unresolved")
            alias=PurePosixPath(row.split("=>",1)[0].strip().split()[0]).name
            require(len(providers.get(alias,set()))==1,"ldd provider "+alias)
            resolved.append(next(iter(providers[alias])))
        require(set(resolved)==set(objects)-{exe} and len(resolved)==len(set(resolved)),"ldd coverage "+name)
    total=sum(x["bytes"] for x in objects.values())
    require(total==c["total_bytes"]==EXPECTED[name],"closure total "+name)
    if name.startswith("native-"):
        require(not any(v in PurePosixPath(k).name for k in objects for v in ("libstdc++","libgcc_s","libm.so")),"unwanted runtime dependency")
    return {"bytes":total,"objects":objects,"static":static}
def case(z,rec,label,source,full=False):
    require(rec["source"]==source,label+" source")
    src=WORK/("source.raw" if full else "fixture.raw");dst=WORK/"restored.tmp";bad=WORK/"bad.wire"
    lanes=("direct",) if full else ("direct","rank")
    require(set(rec["candidate"])==set(lanes),"lane coverage")
    for lane in lanes:
        r=rec["candidate"][lane];wire=r["wire"];base=WORK/"baseline.wire";prefix=label+"-"+lane+"-"
        require(type(wire["bytes"]) is int and wire["bytes"]>0 and re.fullmatch("[0-9a-f]{64}",wire["sha256"]) is not None,"candidate wire receipt")
        if full:require(wire==fid(cn,ch),"prior complete candidate wire identity receipt")
        proc(z,prefix+"separate-encode",[BUILD/"a118","c",src,base,lane])
        proc(z,prefix+"separate-decode",[BUILD/"a120","d",base,dst])
        packages=("native-dynamic","native-static") if full else ("native-dynamic","native-static","native-sanitized")
        require(set(r["packages"])==set(packages),"native package coverage")
        for name in packages:
            v=r["packages"][name];w=WORK/(name+".wire");exe=BUILD/name
            require(v=={"wire":wire,"roundtrip":source,"truncation_pass":not full},"native identity receipt "+name)
            proc(z,prefix+name+"-encode",[exe,"c",src,w,lane])
            proc(z,prefix+name+"-decode",[exe,"d",w,dst])
            if not full:proc(z,prefix+name+"-truncation",[exe,"d",bad,dst],1)
    x=rec["xz"];wire=x["wire"];stock=WORK/"stock.wire"
    require(type(wire["bytes"]) is int and wire["bytes"]>0 and re.fullmatch("[0-9a-f]{64}",wire["sha256"]) is not None,"xz wire receipt")
    if full:require(wire==fid(xn,xh),"prior complete xz wire identity receipt")
    proc(z,label+"-xz-stock-encode",["bash","-c",'exec "$@" > "$0"',stock,"/usr/bin/xz","-9e","--threads=1","-c",src])
    proc(z,label+"-xz-stock-decode",["bash","-c",'exec "$@" > "$0"',dst,"/usr/bin/xz","-d","-c",stock])
    require(set(x["packages"])=={"xz-dynamic","xz-static"},"xz package coverage")
    for name,v in x["packages"].items():
        w=WORK/(name+".wire");exe=BUILD/name
        require(v=={"wire":wire,"roundtrip":source,"truncation_pass":not full},"xz receipt "+name)
        proc(z,label+"-"+name+"-encode",[exe,"c",src,w]);proc(z,label+"-"+name+"-decode",[exe,"d",w,dst])
        if not full:proc(z,label+"-"+name+"-truncation",[exe,"d",bad,dst],1)
save()
try:
    with tempfile.TemporaryDirectory() as td:
        archive=Path(td)/"source.zip"
        for attempt in range(3):
            with archive.open("wb") as f:
                r=subprocess.run(["gh","api",f"repos/thelabcorner/anvil/actions/artifacts/{aid}/zip"],stdout=f,stderr=subprocess.PIPE,timeout=120)
            if r.returncode==0:break
            e=r.stderr.decode(errors="replace");s["transport_errors"].append(e);save()
            require(any("HTTP "+x in e for x in ("502","503","504")),"nontransient retrieval")
            if attempt<2:time.sleep(attempt+1)
        require(r.returncode==0 and digest(archive.read_bytes())==pin,"immutable ZIP identity")
        with zipfile.ZipFile(archive) as z:
            require(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()),"archive integrity")
            dispatch=dict(x.split("=",1) for x in member(z,"dispatch.txt").decode().splitlines())
            require(dispatch=={"run":"46714694973","attempt":"1","workflow":"9790d4221d3162f0074cf32f18f8aca1cd1df1a3","file":a.file,
              "base":"2c5eeb9e570b1e1162cbff98d29e0a978edeca92","support":"407d84502471cf02c524862b6850f85900ffcfad",
              "lock":"b56ea8cb2028a07f4272f6676e12588f215f765c","campaign":"5994cc28a093998869e800d506c60356b370f21b"},"exact dispatch")
            lock=a.lock.read_bytes();require(member(z,"reference-lock.json")==lock,"reference lock")
            old=obj(z,"state.json")
            require(old["status"]=="COMPLETE" and old["file"]==a.file and old["source_bytes"]==n and old["source_sha256"]==h and old["reference_lock_sha256"]==digest(lock),"source identity receipt")
            require(old["reference_version"]==json.loads(lock)["references"]["xz-9e"]["version"]=="5.4.5","reference version")
            processes=set()
            proc(z,"xz-stock-version",["/usr/bin/xz","--version"])
            require(member(z,"xz-stock-version.stdout").decode().splitlines()[0]=="xz (XZ Utils) 5.4.5","stock version stdout")
            for name in ("xz-dynamic","xz-static"):
                proc(z,name+"-version",[BUILD/name,"--version"])
                require(member(z,name+"-version.stdout").decode().strip()=="5.4.5","liblzma version stdout")
            bh={}
            for row in member(z,"binaries.txt").decode().splitlines():
                sha,path=row.split(None,1);require(path not in bh,"duplicate build hash");bh[path]=sha
            require("build/native-sanitized" in bh and re.fullmatch("[0-9a-f]{64}",bh["build/native-sanitized"]),"sanitized build receipt")
            seen=set();closures={}
            require(set(old["closures"])==set(NAMES),"closure coverage")
            for name in NAMES:closures[name]=elf(z,name,old["closures"][name],seen,bh)
            actual={PurePosixPath(x).name for x in z.namelist() if re.search(r"(?:^|/)elf/[0-9a-f]{64}$",x)}
            require(actual==seen,"extra or missing archived ELF files")
            union={}
            for name in ("a118","a120"):
                for x in old["closures"][name]["files"]:
                    require(x["path"] not in union or union[x["path"]]==x,"union identity")
                    union[x["path"]]=x
            total=sum(x["bytes"] for x in union.values())
            require(old["separate_union"]=={"files":[union[k] for k in sorted(union)],"total_bytes":total} and total==6347472,"separate union accounting")
            comparisons={}
            for name in ("native-dynamic","native-static"):
                ref="xz-static" if name.endswith("-static") else "xz-dynamic"
                cb,rb=closures[name]["bytes"],closures[ref]["bytes"]
                exp={"candidate_bytes":cb,"matched_xz":ref,"matched_xz_bytes":rb,"delta_to_matched_xz":cb-rb,
                     "stock_xz_bytes":closures["xz-stock"]["bytes"],"delta_to_stock_xz":cb-closures["xz-stock"]["bytes"],
                     "delta_to_separate":cb-total,"policy_note":"matched dynamic or full-static policy","matched_observed_footprint_nonregression":cb<=rb}
                require(old["footprint_comparisons"][name]==exp,"footprint comparison "+name)
                comparisons[name]=exp
            # Reconstruct only deterministic fixture inputs, not archived executable output.
            rng=random.Random(41246);seed=rng.randbytes(8192)+b"A"*4097+b"ABCD"*1024
            fixtures={"two":b"AB","constant":b"X"*65553,"periodic":(b"abc abcdef 12345\n"*20000)[:262145],
                      "mixed":(seed*((1048577+len(seed)-1)//len(seed)))[:1048577],"random":rng.randbytes(262147),
                      "all-bytes":bytes(range(256))*257,"tied-context":b"abacadaeafagahai"*4097}
            require(len(old["fixtures"])==7 and {v["fixture"] for v in old["fixtures"]}==set(fixtures),"fixture identities")
            for v in old["fixtures"]:
                f=v["fixture"];data=fixtures[f];case(z,v,"fixture-"+f,fid(len(data),digest(data)))
            case(z,old["corpus"],"corpus",fid(n,h),True)
            actual_processes={PurePosixPath(x).name for x in z.namelist() if x.endswith(".process.json")}
            require(actual_processes==processes,"process receipt coverage")
            s.update(status="COMPLETE",closures=closures,footprint_comparisons=comparisons,separate_union_bytes=total,
               verified_process_receipts=len(processes),verified_fixture_sources=7,verified_fixture_mode_receipts=14,
               corpus_wire_identity_receipts={"candidate":fid(cn,ch),"xz":fid(xn,xh)},
               limitations=["No archived compressed files or deleted decoded outputs: checked identity declarations and process receipts, not independent native replay.",
                            "Sanitized executable has recorded build identity only; release ELF files verified independently.",
                            "Observed ELF closure, not complete deployment or dynamic loading capability."])
            save()
            print(json.dumps({k:v for k,v in s.items() if k!="closures"},sort_keys=True),flush=True)
except BaseException as e:
    s["failure"]=repr(e);save();raise
