#!/usr/bin/env python3
"""A132 independent A129 dynamic native archive audit; never execute archived ELFs."""
import argparse,hashlib,json,os,random,re,subprocess,tempfile,time,zipfile,sys
from pathlib import Path,PurePosixPath
p=argparse.ArgumentParser()
p.add_argument("--key",choices=["mr-dynamic-1","mr-dynamic-2","x-ray-dynamic-1","x-ray-dynamic-2"],required=True)
p.add_argument("--auditor",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(a.auditor.resolve()/"tools"))
from a104_cross_codec_archive_audit import audit_pair,near,CAPTURE
REPAIRED=a.key=="mr-dynamic-2"
RUN=46716509756 if REPAIRED else 46715667363
WORKFLOW="385f40b11dbd2f15b9ecb4f1b5dc47b5f2a6aaa1" if REPAIRED else "eca5eb6d6f6386e3be4a5e646e0f70dc12487c87"
CAMPAIGN="4fba0ef2817211497afddd3dd011b88896b19431" if REPAIRED else "45a1cb3299b1947a4acc08530982437ae3cf93f8"
FAILED_ARCHIVE=(15522074998,"687e7233338345e326b6cd69434699c5cb8b22a32e7343bc8b82db01a767902e")
PRIOR_ZSTD=(15515003923,"e1693fbeab0834c566e402e1456d724fc9fe9e1e8b2b0c8825557524031c2bdc")
ZSTD_ID=(1283088,"9890b3b6eb3174d8223ca8f020aa2f03addf7d077bb120dc2b3472108553db51")
ZSTD_DEPS={
 "/usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2":(236616,"5fc0940888e9d2e1a00e66d6b1a559c36364ee867683652e1074fa576952cc3f"),
 "/usr/lib/x86_64-linux-gnu/libc.so.6":(2129424,"755a371e86cc9f564ab54f66140747700fb0a103f698f659f2060f707897e09a"),
 "/usr/lib/x86_64-linux-gnu/liblz4.so.1.9.4":(137440,"40bffd0a098387368b16b992abd5f7cf43c0fa2f05cabe5a6d483719554adfda"),
 "/usr/lib/x86_64-linux-gnu/libz.so.1.3":(113000,"f61677c7bdb7c2aa2a243ea781bfd16afcb361cede7b4ef76127a9d8eb9a5242")}
ARCHIVES={
 "mr-dynamic-1":(15525932296,"f47f6225410313f8d5677c250e9dd528bf28849ef8f46c4e0439a746e1d9f889"),
 "mr-dynamic-2":(15526866944,"b4815678c328712c481e87fa205bf0b6ff920b7d0b187f49155fb46b3174796b"),
 "x-ray-dynamic-1":(15524434208,"c0dfde5fbeded058b873e7ef4654ebf0a63f9ab81a01e4ac8b47b140ba39157f"),
 "x-ray-dynamic-2":(15526830388,"18d353f5787506782456ba797ddbf6639d0e559ff754892679b171c4595cf65b")}
file,linkage,replicate=a.key.rsplit("-",2)
PINS={
 "mr":(15523858803,"3756ced526368e4886dcd57ec136905d55e3a17e12de39eca2e9b42a5750b65e",9970564,"68637ed52e3e4860174ed2dc0840ac77d5f1a60abbcb13770d5754e3774d53e6",
       2666652,"07bf84bb241a71345e19e66890e1d3123b8b338d3e699eed40efdd18f1de2192",2751892,"7f493be80e17e02b14d386205cb80b03924973a690a6d04910080a3843160ab8"),
 "x-ray":(15524465994,"ed1e4bb6e0a7ec04cd183c785539eac3403b46b996a2490e115d503042a56d00",8474240,"7de9fce1405dc44ae5e6813ed21cd5751e761bd4265655a005d39b9685d1c9ad",
       4322015,"41818777a428b6bb4ffba612f534afa5174de9a8df112a963d2b964bcf8dc348",4491264,"6e64e693062b6557102bd21384a8a0bf7e014533d91feb69580ba610e81c6811")}
aid,pin=ARCHIVES[a.key]
_,_,n,h,cn,ch,xn,xh=PINS[file]
ROOT=PurePosixPath("/home/runner/work/anvil/anvil")
WORK=ROOT/"a129-work"
EVIDENCE=ROOT/"evidence"
BUILD=ROOT/"build"
NAMES=("a118","a120","native-dynamic","xz-stock","xz-dynamic","brotli-q11-lw30","zstd-19")
REFS=("xz-matched","brotli-q11-lw30","xz-9e","zstd-19")
OTHER={
 "mr":{"brotli-q11-lw30":(2823137,"7eff85e14e66b156585af0df5d17dab091e266e766074be2fecb8b35985819e3"),
       "zstd-19":(3106737,"49012409c777c2aa8a81c331dd6004f653d8a5d255f40c0ac339b06c8c118333")},
 "x-ray":{"brotli-q11-lw30":(4682754,"18b1f8eacb27e59f78ffa35287ae8b26b03529ba21c61f5c187c8bf70a6f79bc"),
          "zstd-19":(5129827,"8788e3bbd6e75f49e7c998a496eaca3ec0183f1c72702a614b5967269f520c09")}}
ZSTD_EXE=None
lock_spec=None
s={"status":"INCOMPLETE","scope":"INDEPENDENT_DYNAMIC_TWO_WAY_ARCHIVE_RECONCILIATION_NOT_NATIVE_REPLAY_OR_CAPABILITY","file":file,"key":a.key,"artifact_id":aid,"artifact_sha256":pin,"transport_errors":[]}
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
def retrieve(path,artifact,pin):
    for attempt in range(3):
        with path.open("wb") as f:
            r=subprocess.run(["gh","api",f"repos/thelabcorner/anvil/actions/artifacts/{artifact}/zip"],stdout=f,stderr=subprocess.PIPE,timeout=120)
        if r.returncode==0:break
        e=r.stderr.decode(errors="replace");s["transport_errors"].append(e);save()
        require(any("HTTP "+x in e for x in ("502","503","504")),"nontransient retrieval")
        if attempt<2:time.sleep(attempt+1)
    require(r.returncode==0 and digest(path.read_bytes())==pin,"immutable ZIP identity")
def reconcile_repair(z,old,closures,lock,td):
    require(REPAIRED and ZSTD_EXE==str(ROOT/"locked-reference/zstd"),"repair location")
    c=closures["zstd-19"]
    expected={**ZSTD_DEPS,ZSTD_EXE:ZSTD_ID}
    require({p:(v["bytes"],v["sha256"]) for p,v in c["objects"].items()}==expected and c["bytes"]==3899568,"actual repaired executable/dependency identity")
    receipt=obj(z,"zstd-restore.json")
    require(receipt["status"]=="COMPLETE" and (receipt["artifact_id"],receipt["artifact_sha256"])==PRIOR_ZSTD and receipt["source_run"]==46700723678 and receipt["audit_run"]==46708471553,"restore provenance")
    require(receipt["restored_path"]==ZSTD_EXE and (receipt["restored_executable_bytes"],receipt["restored_executable_sha256"])==ZSTD_ID and receipt["total_observed_closure_bytes"]==c["bytes"],"restore identity")
    require({k:tuple(v) for k,v in receipt["actual_dependencies"].items()}==ZSTD_DEPS and {k:tuple(v) for k,v in receipt["expected_dependencies"].items()}==ZSTD_DEPS,"restore dependency receipts")
    require(receipt["restored_version"]==old["reference_versions"]["zstd-19"],"restore version receipt")
    # Reconcile against the independently audited previous reference archive
    # and the failed original run; never execute any archived binary.
    path=Path(td)/"prior-zstd.zip";retrieve(path,*PRIOR_ZSTD)
    with zipfile.ZipFile(path) as prior:
        require(prior.testzip() is None and len(set(prior.namelist()))==len(prior.namelist()),"prior reference archive integrity")
        d=dict(x.split("=",1) for x in member(prior,"dispatch.txt").decode().splitlines())
        require(d["run"]=="46700723678" and d["attempt"]=="1" and d["workflow"]=="e0df09ec079288179dabd5867fc2958065e1a685" and d["campaign"]=="ddb1168646e58b33778332ed43c52d42d169abc4" and d["file"]=="mr" and d["lane"]=="direct" and d["replicate"]=="1","prior reference dispatch")
        require(d==receipt["prior_dispatch"] and member(prior,"dispatch.txt")==member(z,"zstd-restore-prior-dispatch.txt"),"prior dispatch receipt")
        require(member(prior,"reference-lock.json")==lock,"prior reference lock")
        state=obj(prior,"state.json")
        require(state["status"]=="COMPLETE" and state["file"]=="mr" and state["lane"]=="direct","prior state")
        arm=state["arms"]["zstd-19"]
        require({k:arm["wire"][k] for k in ("bytes","sha256")}==fid(*OTHER["mr"]["zstd-19"]),"prior Zstd wire receipt")
        original={**ZSTD_DEPS,"/usr/local/bin/zstd":ZSTD_ID}
        require({v["path"]:(v["bytes"],v["sha256"]) for v in arm["closure"]["files"]}==original and arm["closure"]["total_bytes"]==c["bytes"],"prior closure identity")
        for p,(size,sha) in original.items():
            data=member(prior,"elf/"+sha)
            require(fid(len(data),digest(data))==fid(size,sha) and data==member(z,"elf/"+sha),"byte-identical prior and repaired ELF "+p)
    path=Path(td)/"failed-original.zip";retrieve(path,*FAILED_ARCHIVE)
    with zipfile.ZipFile(path) as failed:
        require(failed.testzip() is None and len(set(failed.namelist()))==len(failed.namelist()),"failed archive integrity")
        d=dict(x.split("=",1) for x in member(failed,"dispatch.txt").decode().splitlines())
        require(d=={"run":"46715667363","attempt":"1","workflow":"eca5eb6d6f6386e3be4a5e646e0f70dc12487c87","file":"mr","linkage":"dynamic","replicate":"2",
          "base":"2c5eeb9e570b1e1162cbff98d29e0a978edeca92","support":"407d84502471cf02c524862b6850f85900ffcfad","capture":"0844439b162dd60d7e4d52bd63bdb2b34e1f3603",
          "lock":"b56ea8cb2028a07f4272f6676e12588f215f765c","campaign":"45a1cb3299b1947a4acc08530982437ae3cf93f8"},"failed dispatch identity")
        require(member(failed,"reference-lock.json")==lock,"failed reference lock")
        fs=obj(failed,"state.json")
        require(fs["status"]=="INCOMPLETE" and fs["file"]=="mr" and fs["linkage"]=="dynamic" and fs["failure"]=="RuntimeError('Zstd version')" and not fs["closures"] and not fs["fixtures"] and not fs.get("arms"),"failed pre-experiment state")
        require(not any(PurePosixPath(k).name.startswith(("paired-","rss-")) for k in failed.namelist()),"failed run must not contain benchmark sessions")
        p=obj(failed,"zstd-version.process.json")
        version=member(failed,"zstd-version.stdout").decode().strip()
        require(p["outcome"]=="PROCESS_EXITED" and p["returncode"]==0 and re.search(r"\bv1\.6\.0\b",version),"rejected reference version")
    s["reference_repair"]={"status":"RECONCILED","prior_archive_id":PRIOR_ZSTD[0],"failed_archive_id":FAILED_ARCHIVE[0],"original_rejected_version":version,"restored_version":receipt["restored_version"],"byte_identical_elf_objects":len(expected)}
def binary(name):
    if name=="xz-stock":return "/usr/bin/xz"
    if name=="zstd-19":return ZSTD_EXE
    if name=="brotli-q11-lw30":return str(BUILD/"brotli_lw")
    return str(BUILD/name)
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
    if name not in ("xz-stock","zstd-19"):require(q["sha256"]==build_hashes["build/"+PurePosixPath(exe).name],"build hash "+name)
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
    require(total==c["total_bytes"],"closure total "+name)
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
        packages=("native-dynamic",) if full else ("native-dynamic","native-sanitized")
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
    require(set(x["packages"])=={"xz-dynamic"},"xz package coverage")
    for name,v in x["packages"].items():
        w=WORK/(name+".wire");exe=BUILD/name
        require(v=={"wire":wire,"roundtrip":source,"truncation_pass":not full},"xz receipt "+name)
        proc(z,label+"-"+name+"-encode",[exe,"c",src,w]);proc(z,label+"-"+name+"-decode",[exe,"d",w,dst])
        if not full:proc(z,label+"-"+name+"-truncation",[exe,"d",bad,dst],1)

def command(name,phase,dest):
    inp=WORK/"source.raw" if phase=="encode" else EVIDENCE/(name+".wire")
    mode="c" if phase=="encode" else "d"
    if name in ("candidate","original","xz-matched"):
        name_exe={"candidate":"native-dynamic","original":"a118" if phase=="encode" else "a120","xz-matched":"xz-dynamic"}[name]
        args=[str(BUILD/name_exe),mode,str(inp),str(dest)]
        if phase=="encode" and name in ("candidate","original"):args.append("direct")
        return ["bash","-c",'exec "$@" > "$0"',"/dev/null",*args]
    spec=lock_spec["references"][name][phase]
    values={"{input}":str(inp),"{output}":str(dest),"{original_bytes}":str(n)}
    exe=binary("xz-stock" if name=="xz-9e" else name)
    return ["bash","-c",'exec "$@" > "$0"',str(dest) if name=="xz-9e" else "/dev/null",exe,*[values.get(x,x) for x in spec[1:]]]
def observe(z,old,label,record,name,phase,dest,identity):
    argv=command(name,phase,dest)
    require(record["argv"]==argv and {k:record[k] for k in ("bytes","sha256")}==identity,label+" identity")
    peak=int(member(z,label+".rss").decode().strip())
    require(peak>0 and type(record["peak_rss_kib_one_shot"]) is int and peak==record["peak_rss_kib_one_shot"],label+" RSS")
    proc(z,label,["taskset","-c",str(old["cpu"]),"/usr/bin/time","-f","%M","-o",str(EVIDENCE/(label+".rss")),*argv])
    return peak*1024
save()
try:
    with tempfile.TemporaryDirectory() as td:
        archive=Path(td)/"source.zip"
        retrieve(archive,aid,pin)
        with zipfile.ZipFile(archive) as z:
            require(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()),"archive integrity")
            dispatch=dict(x.split("=",1) for x in member(z,"dispatch.txt").decode().splitlines())
            require(dispatch=={"run":str(RUN),"attempt":"1","workflow":WORKFLOW,"file":file,"linkage":"dynamic","replicate":replicate,
              "base":"2c5eeb9e570b1e1162cbff98d29e0a978edeca92","support":"407d84502471cf02c524862b6850f85900ffcfad",
              "capture":"0844439b162dd60d7e4d52bd63bdb2b34e1f3603","lock":"b56ea8cb2028a07f4272f6676e12588f215f765c","campaign":CAMPAIGN},"exact dispatch")
            lock=a.lock.read_bytes();require(member(z,"reference-lock.json")==lock,"reference lock")
            old=obj(z,"state.json")
            require(old["status"]=="COMPLETE" and old["file"]==file and old["linkage"]=="dynamic" and old["source_bytes"]==n and old["source_sha256"]==h and old["reference_lock_sha256"]==digest(lock),"source identity receipt")
            lock_spec=json.loads(lock)
            require(lock_spec["schema"]==2 and lock_spec["required_references"]==list(REFS[1:]),"frozen reference set")
            ref_versions=lock_spec["references"]
            require(ref_versions["xz-9e"]["version"]=="5.4.5" and ref_versions["zstd-19"]["version"]=="1.5.7","reference lock versions")
            processes=set()
            proc(z,"xz-stock-version",["/usr/bin/xz","--version"])
            xv=member(z,"xz-stock-version.stdout").decode().splitlines()[0]
            require(xv=="xz (XZ Utils) "+ref_versions["xz-9e"]["version"],"stock version stdout")
            proc(z,"matched-xz-version",[BUILD/"xz-dynamic","--version"])
            lv=member(z,"matched-xz-version.stdout").decode().strip()
            require(lv==ref_versions["xz-9e"]["version"],"liblzma version stdout")
            proc(z,"brotli-version",["dpkg-query","-W","-f=${Version}","libbrotli-dev"])
            bv=member(z,"brotli-version.stdout").decode().strip()
            require(bv==ref_versions["brotli-q11-lw30"]["version"],"Brotli version")
            zv_argv=obj(z,"zstd-version.process.json")["argv"]
            require(zv_argv==[str(ROOT/"locked-reference/zstd"),"--version"] if REPAIRED else zv_argv in (["/usr/bin/zstd","--version"],["/usr/local/bin/zstd","--version"]),"known Zstd path for dispatch")
            ZSTD_EXE=zv_argv[0]
            proc(z,"zstd-version",[ZSTD_EXE,"--version"])
            zv=member(z,"zstd-version.stdout").decode().strip()
            require(re.search(r"\bv"+re.escape(ref_versions["zstd-19"]["version"])+r"\b",zv),"Zstd version")
            require(old["reference_versions"]=={"xz-9e":xv,"xz-matched":lv,"brotli-q11-lw30":bv,"zstd-19":zv},"recorded reference versions")
            bh={}
            for row in member(z,"binaries.txt").decode().splitlines():
                sha,path=row.split(None,1);require(path not in bh,"duplicate build hash");bh[path]=sha
            require("build/native-sanitized" in bh and re.fullmatch("[0-9a-f]{64}",bh["build/native-sanitized"]),"sanitized build receipt")
            seen=set();closures={}
            require(set(old["closures"])==set(NAMES),"closure coverage")
            for name in NAMES:closures[name]=elf(z,name,old["closures"][name],seen,bh)
            actual={PurePosixPath(x).name for x in z.namelist() if re.search(r"(?:^|/)elf/[0-9a-f]{64}$",x)}
            require(actual==seen,"extra or missing archived ELF files")
            if REPAIRED:reconcile_repair(z,old,closures,lock,td)
            union={}
            for name in ("a118","a120"):
                for x in old["closures"][name]["files"]:
                    require(x["path"] not in union or union[x["path"]]==x,"union identity")
                    union[x["path"]]=x
            total=sum(x["bytes"] for x in union.values())
            require(old["separate_union"]=={"files":[union[k] for k in sorted(union)],"total_bytes":total},"separate union accounting")
            rng=random.Random(41246);seed=rng.randbytes(8192)+b"A"*4097+b"ABCD"*1024
            fixtures={"two":b"AB","constant":b"X"*65553,"periodic":(b"abc abcdef 12345\n"*20000)[:262145],
                      "mixed":(seed*((1048577+len(seed)-1)//len(seed)))[:1048577],"random":rng.randbytes(262147),
                      "all-bytes":bytes(range(256))*257,"tied-context":b"abacadaeafagahai"*4097}
            require(len(old["fixtures"])==7 and {v["fixture"] for v in old["fixtures"]}==set(fixtures),"fixture identities")
            for v in old["fixtures"]:
                f=v["fixture"];data=fixtures[f];case(z,v,"fixture-"+f,fid(len(data),digest(data)))
            ids={"candidate":fid(cn,ch),"original":fid(cn,ch),"xz-matched":fid(xn,xh),"xz-9e":fid(xn,xh),**{k:fid(*v) for k,v in OTHER[file].items()}}
            require(set(old["arms"])==set(ids),"arm coverage")
            require(old["prior_wire_identity_reproduced"] is True and old["scoped_full_truncation_pass"] is True,"full corpus guards")
            actual_wires={}
            for name,identity in ids.items():
                w=member(z,name+".wire");actual_wires[name]=w
                require(fid(len(w),digest(w))==identity,"complete archived wire "+name)
                arm=old["arms"][name]
                ck={"candidate":"native-dynamic","xz-matched":"xz-dynamic","xz-9e":"xz-stock","brotli-q11-lw30":"brotli-q11-lw30","zstd-19":"zstd-19"}.get(name)
                require(arm["closure"]==(old["separate_union"] if name=="original" else old["closures"][ck]),"arm closure identity")
                observe(z,old,name+"-encode",arm["wire"],name,"encode",EVIDENCE/(name+".wire"),identity)
                observe(z,old,name+"-decode",arm["roundtrip"],name,"decode",WORK/(name+".decoded"),fid(n,h))
            require(actual_wires["candidate"]==actual_wires["original"] and actual_wires["xz-matched"]==actual_wires["xz-9e"],"exact wire equality")
            for name,b in (("candidate","native-dynamic"),("xz-matched","xz-dynamic")):
                proc(z,name+"-full-truncation",[BUILD/b,"d",WORK/"bad.wire",WORK/"truncated.decoded"],1)
            sums={"candidate":closures["native-dynamic"]["bytes"],"original":total,"xz-matched":closures["xz-dynamic"]["bytes"],"xz-9e":closures["xz-stock"]["bytes"],**{k:closures[k]["bytes"] for k in OTHER[file]}}
            require(set(old["comparisons"])==set(REFS)|{"original"},"comparison coverage")
            comparisons={};sessions=set()
            for ref in (*REFS,"original"):
                rec=old["comparisons"][ref]
                wd=ids["candidate"]["bytes"]-ids[ref]["bytes"];fd=sums["candidate"]-sums[ref]
                require(rec["wire_delta_bytes"]==wd and rec["closure_delta_bytes"]==fd and rec["footprint_nonregression"]==(fd<=0),"delta "+ref)
                phases={}
                if wd>0:
                    require(rec["ruling"]=="BYTE_REGRESSION" and not ({"decode","encode"}&set(rec)),"byte gate "+ref)
                    comparisons[ref]={"wire_delta_bytes":wd,"closure_delta_bytes":fd,"ruling":"BYTE_REGRESSION","timing":{}}
                    continue
                for phase in ("decode","encode"):
                    if phase=="encode" and ref not in ("xz-matched","original") and phases["decode"]["ruling"]!="OBSERVED_TIME_NONREGRESSION":
                        require("encode" not in rec,"unexpected skipped encode "+ref)
                        break
                    q={}
                    for leg in ("null-pre","ab","null-post"):
                        peer="candidate" if leg=="ab" else ref
                        label=ref+"-"+phase+"-"+leg
                        lhs=ids[ref] if phase=="encode" else fid(n,h)
                        rhs=ids[peer] if phase=="encode" else fid(n,h)
                        cmds={"control":command(ref,phase,WORK/"left.out"),"candidate":command(peer,phase,WORK/"right.out")}
                        q[leg]=audit_pair(z,label,{"control":lhs["sha256"],"candidate":rhs["sha256"]},{"control":lhs["bytes"],"candidate":rhs["bytes"]},cmds,RUN,WORKFLOW,old["cpu"],CAPTURE)
                        sessions.add("paired-"+label+".json")
                        declared=rec[phase][leg]
                        require(near(q[leg]["ratio"],declared["ratio"]) and all(near(x,y) for x,y in zip(q[leg]["ci95"],declared["ci95"])) and q[leg]["valid"]==declared["valid"],label+" declaration")
                    valid=q["ab"]["valid"] and all(q[k]["valid"] and q[k]["ci95"][0]<=1<=q[k]["ci95"][1] for k in ("null-pre","null-post"))
                    lo,hi=q["ab"]["ci95"]
                    ruling="INCONCLUSIVE_INVALID_CONTROL" if not valid else "OBSERVED_TIME_REGRESSION" if lo>1 else "OBSERVED_TIME_NONREGRESSION" if hi<=1 else "INCONCLUSIVE_TIME_OVERLAP"
                    practical=valid and hi<.98
                    require(rec[phase]["valid_with_nulls"]==valid and rec[phase]["ruling"]==ruling and rec[phase]["practical_improvement"]==practical,ref+" "+phase+" ruling")
                    phases[phase]={"ab":q["ab"],"valid_with_nulls":valid,"ruling":ruling,"practical_improvement":practical}
                d=phases["decode"]["ruling"];e=phases.get("encode",{}).get("ruling")
                final="BYTE_AND_TIME_SCREEN_PASSED_RESOURCE_AND_INDEPENDENT_AUDIT_REQUIRED" if d==e=="OBSERVED_TIME_NONREGRESSION" else "DECODE_"+d if d!="OBSERVED_TIME_NONREGRESSION" else "ENCODE_"+e
                require(rec["ruling"]==final,"final ruling "+ref)
                comparisons[ref]={"wire_delta_bytes":wd,"closure_delta_bytes":fd,"ruling":final,"timing":phases}
            actual_sessions={PurePosixPath(x).name for x in z.namelist() if PurePosixPath(x).name.startswith("paired-") and x.endswith(".json") and not x.endswith(".state.json")}
            require(actual_sessions==sessions and len(sessions)==sum(3*len(v["timing"]) for v in comparisons.values()),"paired coverage")
            eligible=[ref for ref in REFS if comparisons[ref]["ruling"]=="BYTE_AND_TIME_SCREEN_PASSED_RESOURCE_AND_INDEPENDENT_AUDIT_REQUIRED"]
            resource_names=["candidate","xz-matched","original",*[ref for ref in eligible if ref!="xz-matched"]]
            require(old["resource_eligible_references"]==eligible and old["resource_sampled_names"]==resource_names,"resource gates")
            rss={phase:{name:[] for name in resource_names} for phase in ("encode","decode")}
            labels=set()
            for phase in rss:
                for rep in range(5):
                    for name in rss[phase]:
                        label=f"rss-{phase}-{rep}-{name}";labels.add(label)
                        ident=ids[name] if phase=="encode" else fid(n,h)
                        rss[phase][name].append(observe(z,old,label,old["rss_observations"][label],name,phase,WORK/(label+".out"),ident))
            require(set(old["rss_observations"])==labels and old["rss_samples_bytes"]==rss,"complete RSS observations")
            memory={}
            for name in resource_names[1:]:
                memory[name]={}
                for phase in rss:
                    c,r=rss[phase]["candidate"],rss[phase][name]
                    memory[name][phase]="OBSERVED_NONREGRESSION" if max(c)<=min(r) else "OBSERVED_REGRESSION" if min(c)>max(r) else "OVERLAP_INCONCLUSIVE"
            require(old["memory"]==memory,"memory ruling")
            crossings={}
            for ref in REFS:
                cmp=comparisons[ref]
                passed=ref in eligible and cmp["closure_delta_bytes"]<=0 and all(v=="OBSERVED_NONREGRESSION" for v in memory[ref].values())
                strict=cmp["wire_delta_bytes"]<0 or cmp["closure_delta_bytes"]<0 or any(v["practical_improvement"] for v in cmp["timing"].values())
                crossings[ref]=bool(passed and strict)
            require(old["quantitative_crossings"]==crossings,"quantitative crossings")
            # The paired harness has its own captured process receipts; bind
            # their expected output journals and require controlled completion.
            for label in sessions:
                base=label[:-5];name="capture-"+base[len("paired-"):]
                r=obj(z,name+".process.json")
                require(r["returncode"]==r["expected_returncode"]==0 and r["outcome"]=="PROCESS_EXITED","capture process "+name)
                proc(z,name,r["argv"])
            actual_processes={PurePosixPath(x).name for x in z.namelist() if x.endswith(".process.json")}
            require(actual_processes==processes,"process receipt coverage")
            s.update(status="COMPLETE",closure_bytes=sums,wire_bytes={k:v["bytes"] for k,v in ids.items()},
              comparisons=comparisons,rss_samples_bytes=rss,memory=memory,quantitative_crossings=crossings,
              verified_sessions=len(sessions),verified_timed_arms=18*len(sessions),verified_rss_samples=len(labels),
              verified_process_receipts=len(processes),verified_fixture_sources=7,verified_fixture_mode_receipts=14,
              limitations=["Actual archived wires and ELF bytes independently hashed; output identities reconciled from receipts, no native replay.",
                            "Sanitizer binary identity recorded in build log, not retained ELF.",
                            "Observed ELF closure and fixed strata, not full capability or general-purpose Pareto dominance."])
            save()
            print(json.dumps(s,sort_keys=True),flush=True)
except BaseException as e:
    s["failure"]=repr(e);save();raise
