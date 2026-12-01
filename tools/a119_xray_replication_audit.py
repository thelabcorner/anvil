#!/usr/bin/env python3
"""A119 independently reconciles both A116 exact-wire X-ray replicas.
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
p.add_argument("--key",choices=["x-ray-65536-1","x-ray-65536-2"],required=True)
p.add_argument("--auditor",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
sys.path.insert(0,str(a.auditor.resolve()/"tools"))
from a104_cross_codec_archive_audit import audit_pair,require,digest,member,obj,near,SOURCE,ROOT,CAPTURE
RUN=46697324391
WORKFLOW="abb0f63dc7b153e4b88dc584128feca2caaccbb5"
PINS={
 "x-ray-65536-1":(15513584454,"5771fe8d5361e95f04dc52c601c3da5b8314269535aec174e48ce1a70b7ba252"),
 "x-ray-65536-2":(15514054062,"3fc70bc21cbe7d8ac9e5155769e59889d0472fd83b65f675891a9f68322e8666")
}
PRIOR_ID=15466891218
PRIOR_SHA="2d75cf96670bf90a9641960ff495129b26059f2780df596c7436a954bbc1263e"
REF="xz-9e";REFS=(REF,);NAMES=("candidate",REF)
file,region_text,replicate=a.key.rsplit("-",2)
region=int(region_text)
n,source=SOURCE[file]
variant="a113"
work=ROOT/"a116-work";evidence=ROOT/"evidence"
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
      "campaign":"05be8d920ba59ea1f1c0a46491a420ba34f31a86"},"dispatch pin")
    s=obj(z,"state.json")
    require(s["status"]=="COMPLETE" and s["file"]==file and s["variant"]==variant and s["region_tokens"]==region and s["source_bytes"]==n and s["source_sha256"]==source,"source identity")
    require(s["reference_lock_sha256"]==digest(lock_bytes),"lock gate")
    require(s["reference_versions"][REF].splitlines()[0]=="xz (XZ Utils) "+lock["references"][REF]["version"],"reference version")
    require(set(s["arms"])==set(NAMES) and set(s["comparisons"])==set(REFS),"arm coverage")
    sizes={};hashes={};closures={};seen=set()
    for name,arm in s["arms"].items():
        wire=member(z,name+".wire");sizes[name]=len(wire);hashes[name]=digest(wire)
        observation(z,s,name+"-encode",arm["wire"],cmd(name,"encode",evidence/(name+".wire")),hashes[name],sizes[name])
        observation(z,s,name+"-decode",arm["roundtrip"],cmd(name,"decode",work/(name+".decoded")),source,n)
        closures[name]=elf_closure(z,name,arm,seen)
    require(s["prior_wire_identity_reproduced"] is True and s["prior_archive"]=={"id":PRIOR_ID,"sha256":PRIOR_SHA,"run":46605683147},"prior identity declaration")
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/"discovery.zip"
        with path.open("wb") as f:
            subprocess.run(["gh","api",f"repos/thelabcorner/anvil/actions/artifacts/{PRIOR_ID}/zip"],stdout=f,check=True,timeout=180)
        require(digest(path.read_bytes())==PRIOR_SHA,"discovery archive digest")
        with zipfile.ZipFile(path) as pz:
            require(pz.testzip() is None and len(pz.namelist())==len(set(pz.namelist())),"discovery archive integrity")
            require(member(pz,"reference-lock.json")==lock_bytes,"discovery reference lock")
            pd=dict(line.split("=",1) for line in member(pz,"dispatch.txt").decode().splitlines())
            require(pd["run"]=="46605683147" and pd["attempt"]=="1" and pd["workflow"]=="afdbfbc3af01834d8dba9098e2fb8e99a1c1ae2a" and pd["campaign"]=="e9c4765f4848db093ffb51419d206fa137ced301","discovery provenance")
            require(member(z,"prior-dispatch.txt")==member(pz,"dispatch.txt") and member(z,"prior-state.json")==member(pz,"state.json"),"retained discovery receipts")
            prior=obj(pz,"state.json")
            require(prior["status"]=="COMPLETE" and prior["file"]==file and prior["region_tokens"]==region and prior["source_sha256"]==source and prior["source_bytes"]==n,"discovery source")
            for name in NAMES:
                raw=member(pz,name+".wire")
                require(len(raw)==sizes[name]==prior["arms"][name]["wire"]["bytes"] and digest(raw)==hashes[name]==prior["arms"][name]["wire"]["sha256"] and raw==member(z,name+".wire"),"exact discovery wire "+name)
    require(sizes=={"candidate":4226635,REF:4491264},"expected discovery wire lengths")
    require(set(s["additional_decoders"])=={"control-a113","decoder-only-xz"},"additional decoder coverage")
    for name,arm in s["additional_decoders"].items():
        w=evidence/(("candidate" if name=="control-a113" else REF)+".wire")
        observation(z,s,name+"-decode",arm["roundtrip"],cmd(name,"decode",work/(name+".decoded"),w),source,n)
        closures[name]=elf_closure(z,name,arm,seen)
    # Bind each archived executable to the measured build identity as well.
    binaries={}
    for line in member(z,"binaries.txt").decode().splitlines():
        h,path=line.split(None,1);binaries[path.strip()]=h
    for name,exe in (("candidate","a114"),("control-a113","a113"),("decoder-only-xz","xz-decoder-only")):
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
    return {"wire_bytes":sizes,"wire_sha256":hashes,"timing":results,"decoder_only_closure_bytes":s["decoder_only_closure_bytes"],"resource_eligible_references":eligible,"rss_samples_bytes":rss,"memory":memory,"closure":closures,"verified_sessions":len(sessions),"verified_rss_samples":len(labels)}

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
