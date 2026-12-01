#!/usr/bin/env python3
"""A117 independently reconciles all seven A114 regional-decoder archives.
No candidate/producer imports; no native executable replay.
"""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
import zipfile

p=argparse.ArgumentParser()
p.add_argument("--key",choices=["mr-16384-1","mr-16384-2","mr-65536-1","mr-65536-2","dickens-65536-1","osdb-65536-1","x-ray-65536-1"],required=True)
p.add_argument("--auditor",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
sys.path.insert(0,str(a.auditor.resolve()/"tools"))
from a104_cross_codec_archive_audit import audit_pair,require,digest,member,obj,near,SOURCE,ROOT,CAPTURE
RUN=46605683147
WORKFLOW="afdbfbc3af01834d8dba9098e2fb8e99a1c1ae2a"
PINS={
 "mr-16384-1":(15466816088,"ad3b8576ec683d39c6b6578d153da371be35c59aca9f0c33f992744ff8f158cc"),
 "mr-16384-2":(15467025585,"76a732ca77da47d5a154c5eb8e30e94bc640c9544349c879f54175b1754360cf"),
 "mr-65536-1":(15466271492,"8cedb1f85b37a88ac99072d8cf627b8fb27d887495825ed218892f451b894332"),
 "mr-65536-2":(15466161818,"36668416582de65b93bd131b12863467854cb4ceb582e7f46704981e32bc099c"),
 "dickens-65536-1":(15465373691,"64486ac1aa4441a9e738965fffb7b809cb4f01571e14462cbf677cb2e3cc5601"),
 "osdb-65536-1":(15465916417,"4f80a7dcec89584f251388b7200e2342babcd781fde93523dc05b2dac0e998c0"),
 "x-ray-65536-1":(15466891218,"2d75cf96670bf90a9641960ff495129b26059f2780df596c7436a954bbc1263e")
}
REF="xz-9e";REFS=("brotli-q11-lw30",REF,"zstd-19");NAMES=("candidate",*REFS)
file,region_text,replicate=a.key.rsplit("-",2)
region=int(region_text)
n,source=SOURCE[file]
variant="a113"
work=ROOT/"a114-work";evidence=ROOT/"evidence"
EXES={"candidate":str(ROOT/"build/a114"),"control-a113":str(ROOT/"build/a113"),
      "decoder-only-xz":str(ROOT/"build/xz-decoder-only"),"brotli-q11-lw30":str(ROOT/"build/brotli_lw"),
      REF:"/usr/bin/xz","zstd-19":"/usr/local/bin/zstd"}
lock_bytes=a.lock.read_bytes();lock=json.loads(lock_bytes)
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
report={"status":"INCOMPLETE","key":a.key,"artifact_id":PINS[a.key][0],"scope":"ARCHIVE_RECONCILIATION_NOT_NATIVE_REPLAY_OR_FULL_PARETO"}
def save():
    tmp=out/"audit.tmp";tmp.write_text(json.dumps(report,indent=2)+"\n");tmp.replace(out/"audit.json")
def cmd(name,phase,dest,inp=None):
    src=inp if inp is not None else work/file if phase=="encode" else evidence/(name+".wire")
    if name=="candidate":
        args=[str(ROOT/"build/a113") if phase=="encode" else EXES[name],"c" if phase=="encode" else "d",str(src),str(dest)]
        if phase=="encode":args.extend(["1048576",str(region)])
    elif name in ("control-a113","decoder-only-xz"):
        require(phase=="decode","diagnostic decoder phase")
        args=[EXES[name],"d",str(src),str(dest)]
    else:
        spec=lock["references"][name][phase]
        vals={"{input}":str(src),"{output}":str(dest),"{original_bytes}":str(n)}
        args=[EXES[name],*[vals.get(x,x) for x in spec[1:]]]
    return ["bash","-c",'exec "$@" > "$0"',str(dest) if name==REF else "/dev/null",*args]
def process(z,label,argv,code=0):
    rec=obj(z,label+".process.json")
    require(rec["argv"]==argv and rec["returncode"]==rec["expected_returncode"]==code,label+" process")
    for stream in ("stdout","stderr"):
        require(len(member(z,label+"."+stream))==rec[stream+"_bytes"],label+" "+stream+" bytes")
def observation(z,s,label,rec,command,expected,size):
    require(rec["argv"]==command and rec["sha256"]==expected and rec["bytes"]==size,label+" observation identity")
    peak=int(member(z,label+".rss").decode().strip())
    require(peak>0 and type(rec["peak_rss_kib_one_shot"]) is int and peak==rec["peak_rss_kib_one_shot"],label+" RSS")
    process(z,label,["taskset","-c",str(s["cpu"]),"/usr/bin/time","-f","%M","-o",str(evidence/(label+".rss")),*command])
    return 1024*peak

def elf_closure(z,name,arm,seen):
    files=arm["closure"]["files"]
    executable=EXES[name]
    require(files and len({x["path"] for x in files})==len(files),"unique closure paths")
    require(sum(x["path"]==executable for x in files)==1,"closure executable")
    objects={};providers={};total=0
    with tempfile.TemporaryDirectory() as td:
        for f in files:
            h=f["sha256"]
            require(re.fullmatch("[0-9a-f]{64}",h) and type(f["bytes"]) is int and f["bytes"]>0,"ELF record")
            data=member(z,"elf/"+h)
            require(len(data)==f["bytes"] and digest(data)==h and data[:4]==b"\x7fELF","archived ELF bytes "+f["path"])
            seen.add(h);total+=len(data)
            dest=Path(td)/h;dest.write_bytes(data)
            dyn=subprocess.run(["readelf","-d",str(dest)],capture_output=True,text=True,check=True,timeout=20).stdout
            ph=subprocess.run(["readelf","-l",str(dest)],capture_output=True,text=True,check=True,timeout=20).stdout
            needed=re.findall(r"\(NEEDED\).*?\[(.*?)\]",dyn)
            soname=re.findall(r"\(SONAME\).*?\[(.*?)\]",dyn)
            interp=re.findall(r"Requesting program interpreter: (.*?)\]",ph)
            objects[f["path"]]={"sha256":h,"bytes":len(data),"needed":needed,"soname":soname,"interpreter":interp}
            for alias in {PurePosixPath(f["path"]).name,*soname}:
                providers.setdefault(alias,set()).add(f["path"])
    for path,objinfo in objects.items():
        for needed in objinfo["needed"]+[PurePosixPath(x).name for x in objinfo["interpreter"]]:
            require(len(providers.get(needed,set()))==1,"unresolved or ambiguous ELF dependency "+path+" "+needed)
    raw=member(z,name+"-ldd.stdout").decode()
    process(z,name+"-ldd",["ldd",executable])
    observed=[]
    for line in raw.splitlines():
        line=line.strip()
        if not line or line.startswith("linux-vdso.so."):continue
        require("not found" not in line,"ldd missing dependency")
        # Use SONAME or basename, not the audit runner's symlink resolution.
        left=line.split("=>",1)[0].strip().split()[0]
        alias=PurePosixPath(left).name
        choices=providers.get(alias,set())
        require(len(choices)==1,"ldd unresolved archived object "+alias)
        observed.append(next(iter(choices)))
    require(set(observed)==set(objects)-{executable},"ldd closure coverage")
    require(total==arm["closure"]["total_bytes"],"closure total")
    return {"bytes":total,"objects":objects,"scope":"actual archived ELF files, static NEEDED/interpreter and recorded ldd closure; not dynamic loading proof"}

def check(z):
    require(member(z,"reference-lock.json")==lock_bytes,"external lock")
    dispatch=dict(line.split("=",1) for line in member(z,"dispatch.txt").decode().splitlines())
    require(dispatch=={"run":str(RUN),"attempt":"1","workflow":WORKFLOW,"file":file,"region":region_text,"replicate":replicate,
      "base":"2c5eeb9e570b1e1162cbff98d29e0a978edeca92","support":"407d84502471cf02c524862b6850f85900ffcfad",
      "capture":"0844439b162dd60d7e4d52bd63bdb2b34e1f3603","lock":"b56ea8cb2028a07f4272f6676e12588f215f765c",
      "campaign":"e9c4765f4848db093ffb51419d206fa137ced301"},"dispatch pin")
    s=obj(z,"state.json")
    require(s["status"]=="COMPLETE" and s["file"]==file and s["variant"]==variant and s["region_tokens"]==region and s["source_bytes"]==n and s["source_sha256"]==source,"source identity")
    require(s["reference_lock_sha256"]==digest(lock_bytes),"lock gate")
    require(s["reference_versions"][REF].splitlines()[0]=="xz (XZ Utils) "+lock["references"][REF]["version"],"reference version")
    require(s["reference_versions"][REFS[0]]==lock["references"][REFS[0]]["version"] and re.search(r"\bv"+re.escape(lock["references"][REFS[2]]["version"])+r"\b",s["reference_versions"][REFS[2]]),"other locked reference versions")
    require(set(s["arms"])==set(NAMES) and set(s["comparisons"])==set(REFS),"arm coverage")
    sizes={};hashes={};closures={};seen=set()
    for name,arm in s["arms"].items():
        wire=member(z,name+".wire");sizes[name]=len(wire);hashes[name]=digest(wire)
        observation(z,s,name+"-encode",arm["wire"],cmd(name,"encode",evidence/(name+".wire")),hashes[name],sizes[name])
        observation(z,s,name+"-decode",arm["roundtrip"],cmd(name,"decode",work/(name+".decoded")),source,n)
        closures[name]=elf_closure(z,name,arm,seen)
    if file=="mr":
        expected={16384:(2593925,"49998f14509a9043b393bd5417231e2e50c8be2e31718ebe325aaccb13ae9287"),65536:(2618689,"54757834c1f145b8b95e7563e3ffe00983563cc97f9f0759c30e3fcf17a33c6d")}[region]
        require((sizes["candidate"],hashes["candidate"])==expected and sizes[REF]==2751892 and hashes[REF]=="7f493be80e17e02b14d386205cb80b03924973a690a6d04910080a3843160ab8" and s["prior_wire_identity_reproduced"] is True,"prior MR regional wire identity")
    require(set(s["additional_decoders"])=={"control-a113","decoder-only-xz"},"additional decoder coverage")
    for name,arm in s["additional_decoders"].items():
        w=evidence/(("candidate" if name=="control-a113" else REF)+".wire")
        observation(z,s,name+"-decode",arm["roundtrip"],cmd(name,"decode",work/(name+".decoded"),w),source,n)
        closures[name]=elf_closure(z,name,arm,seen)
    # Bind each archived executable to the measured build identity as well.
    binaries={}
    for line in member(z,"binaries.txt").decode().splitlines():
        h,path=line.split(None,1);binaries[path.strip()]=h
    for name,exe in (("candidate","a114"),("control-a113","a113"),("decoder-only-xz","xz-decoder-only"),("brotli-q11-lw30","brotli_lw")):
        require(closures[name]["objects"][str(ROOT/"build"/exe)]["sha256"]==binaries["build/"+exe],"build executable identity "+name)
    require(s["reference_versions"]["decoder-only-xz"]==lock["references"][REF]["version"],"matched decoder liblzma version")
    require(s["decoder_only_closure_bytes"]=={"candidate":closures["candidate"]["bytes"],"xz":closures["decoder-only-xz"]["bytes"]},"matched decoder closure summary")
    require("A114_COMPATIBILITY_PASS valid_fixtures=5 decoders=3 scoped_failures=25" in member(z,"compatibility.log").decode(),"fixture gate result")
    fixtures=obj(z,"fixture-results.json")
    require(len(fixtures)==5 and {f["fixture"] for f in fixtures}=={"two","constant","periodic","mixed","random"} and all(f["region"]==region for f in fixtures),"fixture coverage")
    actual_elf={PurePosixPath(x).name for x in z.namelist() if re.search(r"(?:^|/)elf/[0-9a-f]{64}$",x)}
    require(seen==actual_elf,"extra/missing content-addressed ELF files")
    require(all(v>0 for v in sizes.values()),"nonempty complete wires")
    require(s["scoped_truncation_pass"] is True,"scoped truncation")
    process(z,"truncation",cmd("candidate","decode",work/"truncated.decoded",work/("truncated."+variant)),1)
    results={};sessions=set()
    for ref in REFS:
        d=s["comparisons"][ref]
        require(d["wire_delta_bytes"]==sizes["candidate"]-sizes[ref],"wire delta")
        if d["wire_delta_bytes"]>0:
            require(d["ruling"]=="BYTE_REGRESSION" and "decode" not in d and "encode" not in d,"byte-first rejection")
            results[ref]={"ruling":"BYTE_REGRESSION","wire_delta_bytes":d["wire_delta_bytes"]};continue
        phases={};ruling=None
        for phase in ("decode","encode"):
            if phase=="encode" and ruling!="OBSERVED_TIME_NONREGRESSION":
                require("encode" not in d,"invalid encode advance");break
            q={}
            for leg in ("null-pre","ab","null-post"):
                peer="candidate" if leg=="ab" else ref
                label=ref+"-"+phase+"-"+leg
                hs={"control":hashes[ref] if phase=="encode" else source,"candidate":hashes[peer] if phase=="encode" else source}
                ns={"control":sizes[ref] if phase=="encode" else n,"candidate":sizes[peer] if phase=="encode" else n}
                commands={"control":cmd(ref,phase,work/"left.out"),"candidate":cmd(peer,phase,work/"right.out")}
                q[leg]=audit_pair(z,label,hs,ns,commands,RUN,WORKFLOW,s["cpu"],CAPTURE);sessions.add("paired-"+label+".json")
                declared=d[phase][leg]
                require(near(q[leg]["ratio"],declared["ratio"]) and all(near(x,y) for x,y in zip(q[leg]["ci95"],declared["ci95"])) and q[leg]["valid"]==declared["valid"],label+" declaration")
            valid=q["ab"]["valid"] and all(q[k]["valid"] and q[k]["ci95"][0]<=1<=q[k]["ci95"][1] for k in ("null-pre","null-post"))
            lo,hi=q["ab"]["ci95"]
            ruling="INCONCLUSIVE_INVALID_CONTROL" if not valid else "OBSERVED_TIME_REGRESSION" if lo>1 else "OBSERVED_TIME_NONREGRESSION" if hi<=1 else "INCONCLUSIVE_TIME_OVERLAP"
            require(d[phase]["ruling"]==ruling,"phase ruling")
            phases[phase]={"ab":q["ab"],"nulls_valid":valid,"ruling":ruling}
            final=phase.upper()+"_"+ruling
        if "encode" in phases and ruling=="OBSERVED_TIME_NONREGRESSION":final="BYTE_AND_TIME_SCREEN_PASSED_RESOURCE_AND_INDEPENDENT_AUDIT_REQUIRED"
        require(d["ruling"]==final,"final ruling")
        results[ref]={"ruling":final,"wire_delta_bytes":d["wire_delta_bytes"],"timing":phases}
    causal={}
    for leg in ("null-pre","ab","null-post"):
        label="a113-decode-"+leg
        peer="candidate" if leg=="ab" else "control-a113"
        w=evidence/"candidate.wire"
        commands={"control":cmd("control-a113","decode",work/"left.out",w),"candidate":cmd(peer,"decode",work/"right.out",w)}
        q=audit_pair(z,label,{"control":source,"candidate":source},{"control":n,"candidate":n},commands,RUN,WORKFLOW,s["cpu"],CAPTURE)
        declared=s["causal_a113"][leg]
        require(near(q["ratio"],declared["ratio"]) and all(near(x,y) for x,y in zip(q["ci95"],declared["ci95"])) and q["valid"]==declared["valid"],label+" declaration")
        causal[leg]=q;sessions.add("paired-"+label+".json")
    causal_valid=causal["ab"]["valid"] and all(causal[k]["valid"] and causal[k]["ci95"][0]<=1<=causal[k]["ci95"][1] for k in ("null-pre","null-post"))
    require(causal_valid==s["causal_a113"]["valid_with_nulls"],"causal null ruling")
    causal["valid_with_nulls"]=causal_valid
    actual={PurePosixPath(x).name for x in z.namelist() if PurePosixPath(x).name.startswith("paired-") and x.endswith(".json") and not x.endswith(".state.json")}
    require(actual==sessions,"paired coverage")
    eligible=[r for r in REFS if results[r]["ruling"]=="BYTE_AND_TIME_SCREEN_PASSED_RESOURCE_AND_INDEPENDENT_AUDIT_REQUIRED"]
    require(eligible==s["resource_eligible_references"],"resource gate")
    rss={phase:{name:[] for name in ("candidate",*eligible)} for phase in ("encode","decode")}
    labels=set()
    if eligible:
        for phase in rss:
            for rep in range(5):
                for name in ("candidate",*eligible):
                    label=f"rss-{phase}-{rep}-{name}";labels.add(label)
                    rec=s["rss_observations"][label]
                    rss[phase][name].append(observation(z,s,label,rec,cmd(name,phase,work/f"rss-{phase}-{name}.out"),hashes[name] if phase=="encode" else source,sizes[name] if phase=="encode" else n))
    require(set(s["rss_observations"])==labels and s["rss_samples_bytes"]==rss,"RSS complete observations")
    raw_rss={PurePosixPath(x).name[:-4] for x in z.namelist() if PurePosixPath(x).name.startswith("rss-") and x.endswith(".rss")}
    require(raw_rss==labels,"extra/missing RSS raw evidence")
    memory={}
    for ref in eligible:
        memory[ref]={}
        for phase,arms in rss.items():
            c,r=arms["candidate"],arms[ref]
            memory[ref][phase]="OBSERVED_NONREGRESSION" if max(c)<=min(r) else "OBSERVED_REGRESSION" if min(c)>max(r) else "OVERLAP_INCONCLUSIVE"
    require(memory==s["memory"],"RSS ruling")
    require(s["closure_bytes"]=={name:closures[name]["bytes"] for name in NAMES},"closure summary")
    return {"wire_bytes":sizes,"wire_sha256":hashes,"timing":results,"causal":causal,"decoder_only_closure_bytes":s["decoder_only_closure_bytes"],"resource_eligible_references":eligible,"rss_samples_bytes":rss,"memory":memory,"closure":closures,"verified_sessions":len(sessions),"verified_rss_samples":len(labels)}

save()
try:
    aid,pin=PINS[a.key]
    archive=out.parent/(a.key+".zip")
    with archive.open("wb") as f:
        subprocess.run(["gh","api",f"repos/thelabcorner/anvil/actions/artifacts/{aid}/zip"],stdout=f,check=True,timeout=180)
    require(digest(archive.read_bytes())==pin,"archive digest")
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),"archive integrity")
        report["audit"]=check(z)
    archive.unlink();report.update(status="COMPLETE",archive_sha256=pin);save()
    print(json.dumps(report,sort_keys=True),flush=True)
except BaseException as e:
    report["failure"]=repr(e);save();raise
