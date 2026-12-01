#!/usr/bin/env python3
"""A108 independently reconciles four A105 resource and cross-codec archives.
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
p.add_argument("--key",choices=["mr-1","mr-2","x-ray-1","x-ray-2"],required=True)
p.add_argument("--auditor",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
sys.path.insert(0,str(a.auditor.resolve()/"tools"))
from a104_cross_codec_archive_audit import audit_pair,require,digest,member,obj,near,SOURCE,ROOT,CAPTURE
RUN=46599163476
WORKFLOW="1d756f60da33b58d2adbca5a9473f34b11b7d889"
PINS={
 "mr-1":(15463083134,"13ed70cc7c6a0c25adbe8e7926e7bd908d89b121f855ab688153928dbfaec52e"),
 "mr-2":(15462473838,"752f22f305a56e98517b664bb414a9e8859989f2a22258f8c5803c0cea51ba2a"),
 "x-ray-1":(15462049331,"37f89ce264787d3b6f97abba5841eeb7681901674cdab1bc0dc9776db6b3f80b"),
 "x-ray-2":(15462799272,"0e91e7aae462ebe6522cf2c14874c3b2bd7c4cc4a0bf151c592824018ff792a4")
}
REF="xz-9e";NAMES=("candidate",REF)
file,replicate=a.key.rsplit("-",1)
n,source=SOURCE[file]
variant="a103" if file=="mr" else "a102"
work=ROOT/"a105-work";evidence=ROOT/"evidence"
lock_bytes=a.lock.read_bytes();lock=json.loads(lock_bytes)
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
report={"status":"INCOMPLETE","key":a.key,"artifact_id":PINS[a.key][0],"scope":"ARCHIVE_RECONCILIATION_NOT_NATIVE_REPLAY_OR_FULL_PARETO"}
def save():
    tmp=out/"audit.tmp";tmp.write_text(json.dumps(report,indent=2)+"\n");tmp.replace(out/"audit.json")
def cmd(name,phase,dest,inp=None):
    src=inp if inp is not None else work/file if phase=="encode" else evidence/(name+".wire")
    if name=="candidate":
        args=[str(ROOT/"build"/variant),"c" if phase=="encode" else "d",str(src),str(dest)]
        if file=="mr" and phase=="encode":args.append("1048576")
    else:
        spec=lock["references"][REF][phase]
        vals={"{input}":str(src),"{output}":str(dest),"{original_bytes}":str(n)}
        args=["/usr/bin/xz",*[vals.get(x,x) for x in spec[1:]]]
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
    executable=str(ROOT/"build"/variant) if name=="candidate" else "/usr/bin/xz"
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
    require(dispatch=={"run":str(RUN),"attempt":"1","workflow":WORKFLOW,"file":file,"replicate":replicate,
      "candidate":"2c5eeb9e570b1e1162cbff98d29e0a978edeca92","support":"407d84502471cf02c524862b6850f85900ffcfad",
      "capture":"0844439b162dd60d7e4d52bd63bdb2b34e1f3603","lock":"b56ea8cb2028a07f4272f6676e12588f215f765c",
      "campaign":"bd37c2e262ef62ce9d1890abaf42c9c0da5fc5ea"},"dispatch pin")
    s=obj(z,"state.json")
    require(s["status"]=="COMPLETE" and s["file"]==file and s["variant"]==variant and s["source_bytes"]==n and s["source_sha256"]==source,"source identity")
    require(s["reference_lock_sha256"]==digest(lock_bytes) and s["prior_wire_lengths_reproduced"] is True,"lock/length gate")
    require(s["reference_versions"][REF].splitlines()[0]=="xz (XZ Utils) "+lock["references"][REF]["version"],"reference version")
    require(set(s["arms"])==set(NAMES) and set(s["comparisons"])=={REF},"arm coverage")
    sizes={};hashes={};closures={};seen=set()
    for name,arm in s["arms"].items():
        wire=member(z,name+".wire");sizes[name]=len(wire);hashes[name]=digest(wire)
        observation(z,s,name+"-encode",arm["wire"],cmd(name,"encode",evidence/(name+".wire")),hashes[name],sizes[name])
        observation(z,s,name+"-decode",arm["roundtrip"],cmd(name,"decode",work/(name+".decoded")),source,n)
        closures[name]=elf_closure(z,name,arm,seen)
    actual_elf={PurePosixPath(x).name for x in z.namelist() if re.search(r"(?:^|/)elf/[0-9a-f]{64}$",x)}
    require(seen==actual_elf,"extra/missing content-addressed ELF files")
    require(sizes==({"candidate":2747015,REF:2751892} if file=="mr" else {"candidate":4460035,REF:4491264}),"prior wire size")
    require(s["scoped_truncation_pass"] is True,"scoped truncation")
    process(z,"truncation",cmd("candidate","decode",work/"truncated.decoded",work/("truncated."+variant)),1)
    d=s["comparisons"][REF]
    require(d["wire_delta_bytes"]==sizes["candidate"]-sizes[REF]<0,"wire delta")
    results={};sessions=set();ruling=None
    for phase in ("decode","encode"):
        if phase=="encode" and ruling!="OBSERVED_TIME_NONREGRESSION":
            require("encode" not in d,"invalid encode advance");break
        q={}
        for leg in ("null-pre","ab","null-post"):
            peer="candidate" if leg=="ab" else REF
            label=REF+"-"+phase+"-"+leg
            hs={"control":hashes[REF] if phase=="encode" else source,"candidate":hashes[peer] if phase=="encode" else source}
            ns={"control":sizes[REF] if phase=="encode" else n,"candidate":sizes[peer] if phase=="encode" else n}
            commands={"control":cmd(REF,phase,work/"left.out"),"candidate":cmd(peer,phase,work/"right.out")}
            q[leg]=audit_pair(z,label,hs,ns,commands,RUN,WORKFLOW,s["cpu"],CAPTURE);sessions.add("paired-"+label+".json")
            declared=d[phase][leg]
            require(near(q[leg]["ratio"],declared["ratio"]) and all(near(x,y) for x,y in zip(q[leg]["ci95"],declared["ci95"])) and q[leg]["valid"]==declared["valid"],label+" declaration")
        valid=q["ab"]["valid"] and all(q[k]["valid"] and q[k]["ci95"][0]<=1<=q[k]["ci95"][1] for k in ("null-pre","null-post"))
        lo,hi=q["ab"]["ci95"]
        ruling="INCONCLUSIVE_INVALID_CONTROL" if not valid else "OBSERVED_TIME_REGRESSION" if lo>1 else "OBSERVED_TIME_NONREGRESSION" if hi<=1 else "INCONCLUSIVE_TIME_OVERLAP"
        require(d[phase]["ruling"]==ruling,"phase ruling")
        results[phase]={"ab":q["ab"],"nulls_valid":valid,"ruling":ruling}
        final=phase.upper()+"_"+ruling
    if "encode" in results and ruling=="OBSERVED_TIME_NONREGRESSION":final="BYTE_AND_TIME_SCREEN_PASSED_RESOURCE_AND_INDEPENDENT_AUDIT_REQUIRED"
    require(d["ruling"]==final,"final ruling")
    actual={PurePosixPath(x).name for x in z.namelist() if PurePosixPath(x).name.startswith("paired-") and x.endswith(".json") and not x.endswith(".state.json")}
    require(actual==sessions,"paired coverage")
    rss={phase:{name:[] for name in NAMES} for phase in ("encode","decode")}
    labels=set()
    for phase in rss:
        for rep in range(5):
            for name in NAMES:
                label=f"rss-{phase}-{rep}-{name}";labels.add(label)
                rec=s["rss_observations"][label]
                rss[phase][name].append(observation(z,s,label,rec,cmd(name,phase,work/f"rss-{phase}-{name}.out"),hashes[name] if phase=="encode" else source,sizes[name] if phase=="encode" else n))
    require(set(s["rss_observations"])==labels and s["rss_samples_bytes"]==rss,"RSS complete observations")
    raw_rss={PurePosixPath(x).name[:-4] for x in z.namelist() if PurePosixPath(x).name.startswith("rss-") and x.endswith(".rss")}
    require(raw_rss==labels,"extra/missing RSS raw evidence")
    memory={}
    for phase,arms in rss.items():
        c,r=arms["candidate"],arms[REF]
        memory[phase]="OBSERVED_NONREGRESSION" if max(c)<=min(r) else "OBSERVED_REGRESSION" if min(c)>max(r) else "OVERLAP_INCONCLUSIVE"
    require(memory==s["memory"],"RSS ruling")
    require(s["closure_bytes"]=={name:x["bytes"] for name,x in closures.items()},"closure summary")
    return {"wire_bytes":sizes,"wire_sha256":hashes,"timing":results,"ruling":final,"rss_samples_bytes":rss,"memory":memory,"closure":closures,"verified_sessions":len(sessions),"verified_rss_samples":len(labels)}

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
