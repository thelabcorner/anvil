#!/usr/bin/env python3
"""A123 independently reconciles all eight A120 maximal-run decoder archives.
No candidate/producer imports; no native executable replay.
"""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
import time
import zipfile

p=argparse.ArgumentParser()
p.add_argument("--key",choices=["mr-direct-1","mr-direct-2","mr-rank-1","mr-rank-2","x-ray-direct-1","x-ray-direct-2","x-ray-rank-1","x-ray-rank-2"],required=True)
p.add_argument("--auditor",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
sys.path.insert(0,str(a.auditor.resolve()/"tools"))
from a104_cross_codec_archive_audit import audit_pair,require,digest,member,obj,near,SOURCE,ROOT,CAPTURE
RUN=46700723678
WORKFLOW="e0df09ec079288179dabd5867fc2958065e1a685"
PINS={
 "mr-direct-1":(15515003923,"e1693fbeab0834c566e402e1456d724fc9fe9e1e8b2b0c8825557524031c2bdc"),
 "mr-direct-2":(15517114241,"5e9dfdd26ffffd079cf8d90d307d957a3914c7b91c52f12942059b2112148e05"),
 "mr-rank-1":(15516377472,"6078a9b101fd40bc646c56a6ff9cb3d8440bbf70c6c2b0d5baa03fc9a7a85fbc"),
 "mr-rank-2":(15517523433,"f90abb656510a1ea06e7756fbfb3a395b1645152ef0694c7076988a38d175493"),
 "x-ray-direct-1":(15517607081,"7001129fc98264ed66b92f2fe14e6e518feb23aa331342725c927af6faa4df42"),
 "x-ray-direct-2":(15517082444,"f6ada57170e08eacf6e58e40cb28a86c4028de4d75593c12169f07d21cdd10c7"),
 "x-ray-rank-1":(15515193623,"17a9f4f8b27343d2eccb6e73274bab2eae97782bbb379b3257eb905829fde919"),
 "x-ray-rank-2":(15517108375,"179e06c4379ab08ba8d370aa14b81e1b34b5a047b2f605ef9ce1113fb11fd05e")
}
FROZEN={
 "mr":{
  "direct":(2666652,"07bf84bb241a71345e19e66890e1d3123b8b338d3e699eed40efdd18f1de2192"),
  "rank":(2612120,"9ec633fa74079d608a8e7d5567519324eed839ec7cbcecf34e2d47b3c764417d"),
  "control-a114":(2618689,"54757834c1f145b8b95e7563e3ffe00983563cc97f9f0759c30e3fcf17a33c6d"),
  "xz-9e":(2751892,"7f493be80e17e02b14d386205cb80b03924973a690a6d04910080a3843160ab8"),
  "brotli-q11-lw30":(2823137,"7eff85e14e66b156585af0df5d17dab091e266e766074be2fecb8b35985819e3"),
  "zstd-19":(3106737,"49012409c777c2aa8a81c331dd6004f653d8a5d255f40c0ac339b06c8c118333")},
 "x-ray":{
  "direct":(4322015,"41818777a428b6bb4ffba612f534afa5174de9a8df112a963d2b964bcf8dc348"),
  "rank":(4196929,"9c1a3151a708ebe9ddf3e58a988b260baa861febd27295230fea90a551f6c611"),
  "control-a114":(4226635,"6901f6792bf55d0aae0af722fa1f60a761f0da7cc10d3a9f569a7d722d19967a"),
  "xz-9e":(4491264,"6e64e693062b6557102bd21384a8a0bf7e014533d91feb69580ba610e81c6811"),
  "brotli-q11-lw30":(4682754,"18b1f8eacb27e59f78ffa35287ae8b26b03529ba21c61f5c187c8bf70a6f79bc"),
  "zstd-19":(5129827,"8788e3bbd6e75f49e7c998a496eaca3ec0183f1c72702a614b5967269f520c09")}
}
REF="xz-9e";REFS=("brotli-q11-lw30",REF,"zstd-19");NAMES=("candidate",*REFS)
file,lane,replicate=a.key.rsplit("-",2)
n,source=SOURCE[file]
variant="a118"
work=ROOT/"a120-work";evidence=ROOT/"evidence"
EXES={"candidate":str(ROOT/"build/a120"),"control-a118":str(ROOT/"build/a118"),
      "control-a114":str(ROOT/"build/a114"),"decoder-only-xz":str(ROOT/"build/xz-decoder-only"),
      "brotli-q11-lw30":str(ROOT/"build/brotli_lw"),REF:"/usr/bin/xz","zstd-19":"/usr/local/bin/zstd"}
lock_bytes=a.lock.read_bytes();lock=json.loads(lock_bytes)
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
report={"status":"INCOMPLETE","key":a.key,"artifact_id":PINS[a.key][0],"scope":"ARCHIVE_RECONCILIATION_NOT_NATIVE_REPLAY_OR_FULL_PARETO"}
def save():
    tmp=out/"audit.tmp";tmp.write_text(json.dumps(report,indent=2)+"\n");tmp.replace(out/"audit.json")
def cmd(name,phase,dest,inp=None):
    src=inp if inp is not None else work/file if phase=="encode" else evidence/(name+".wire")
    if name=="candidate":
        args=[str(ROOT/"build/a118") if phase=="encode" else EXES[name],"c" if phase=="encode" else "d",str(src),str(dest)]
        if phase=="encode":args.append(lane)
    elif name=="control-a114":
        args=[str(ROOT/"build/a113") if phase=="encode" else EXES[name],"c" if phase=="encode" else "d",str(src),str(dest)]
        if phase=="encode":args.extend(["1048576","65536"])
    elif name in ("control-a118","decoder-only-xz"):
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
    require(dispatch=={"run":str(RUN),"attempt":"1","workflow":WORKFLOW,"file":file,"lane":lane,"replicate":replicate,
      "base":"2c5eeb9e570b1e1162cbff98d29e0a978edeca92","support":"407d84502471cf02c524862b6850f85900ffcfad",
      "capture":"0844439b162dd60d7e4d52bd63bdb2b34e1f3603","lock":"b56ea8cb2028a07f4272f6676e12588f215f765c",
      "campaign":"ddb1168646e58b33778332ed43c52d42d169abc4"},"dispatch pin")
    s=obj(z,"state.json")
    require(s["status"]=="COMPLETE" and s["file"]==file and s["variant"]==variant and s["lane"]==lane and s["source_bytes"]==n and s["source_sha256"]==source,"source identity")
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
    require(s["prior_wire_identity_reproduced"] is True,"prior identity declaration")
    for name in NAMES:
        expected=FROZEN[file][lane if name=="candidate" else name]
        require((sizes[name],hashes[name])==expected,"frozen prior wire "+name)
    require(set(s["additional_decoders"])=={"control-a118","control-a114","decoder-only-xz"},"additional decoder coverage")
    for name,arm in s["additional_decoders"].items():
        if name=="control-a114":
            w=evidence/(name+".wire")
            raw=member(z,name+".wire")
            size,sha=len(raw),digest(raw)
            require((size,sha)==FROZEN[file][name],"prior regional control wire")
            observation(z,s,name+"-encode",arm["wire"],cmd(name,"encode",w),sha,size)
        else:
            w=evidence/(("candidate" if name=="control-a118" else REF)+".wire")
        observation(z,s,name+"-decode",arm["roundtrip"],cmd(name,"decode",work/(name+".decoded"),w),source,n)
        closures[name]=elf_closure(z,name,arm,seen)
    # Bind each archived executable to the measured build identity as well.
    binaries={}
    for line in member(z,"binaries.txt").decode().splitlines():
        h,path=line.split(None,1);binaries[path.strip()]=h
    for name,exe in (("candidate","a120"),("control-a118","a118"),("control-a114","a114"),("decoder-only-xz","xz-decoder-only"),("brotli-q11-lw30","brotli_lw")):
        require(closures[name]["objects"][str(ROOT/"build"/exe)]["sha256"]==binaries["build/"+exe],"build executable identity "+name)
    require(s["reference_versions"]["decoder-only-xz"]==lock["references"][REF]["version"],"matched decoder liblzma version")
    require(s["decoder_only_closure_bytes"]=={"candidate":closures["candidate"]["bytes"],"xz":closures["decoder-only-xz"]["bytes"]},"matched decoder closure summary")
    require("A120_COMPATIBILITY_PASS valid_fixtures=5 decoders=3 scoped_failures=25" in member(z,"compatibility.log").decode(),"fixture gate result")
    fixtures=obj(z,"fixture-results.json")
    require(len(fixtures)==5 and {f["fixture"] for f in fixtures}=={"two","constant","periodic","mixed","random"} and all(f["lane"]==lane for f in fixtures),"fixture coverage")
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
        label="a114-decode-"+leg
        peer="candidate" if leg=="ab" else "control-a114"
        cw=evidence/"control-a114.wire"
        pw=evidence/"candidate.wire" if leg=="ab" else cw
        commands={"control":cmd("control-a114","decode",work/"left.out",cw),"candidate":cmd(peer,"decode",work/"right.out",pw)}
        q=audit_pair(z,label,{"control":source,"candidate":source},{"control":n,"candidate":n},commands,RUN,WORKFLOW,s["cpu"],CAPTURE)
        declared=s["internal_a114"][leg]
        require(near(q["ratio"],declared["ratio"]) and all(near(x,y) for x,y in zip(q["ci95"],declared["ci95"])) and q["valid"]==declared["valid"],label+" declaration")
        causal[leg]=q;sessions.add("paired-"+label+".json")
    causal_valid=causal["ab"]["valid"] and all(causal[k]["valid"] and causal[k]["ci95"][0]<=1<=causal[k]["ci95"][1] for k in ("null-pre","null-post"))
    require(causal_valid==s["internal_a114"]["valid_with_nulls"],"causal null ruling")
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
    return {"wire_bytes":sizes,"wire_sha256":hashes,"timing":results,"internal_a114":causal,"regional_control_wire":{"bytes":FROZEN[file]["control-a114"][0],"sha256":FROZEN[file]["control-a114"][1]},"decoder_only_closure_bytes":s["decoder_only_closure_bytes"],"resource_eligible_references":eligible,"rss_samples_bytes":rss,"memory":memory,"closure":closures,"verified_sessions":len(sessions),"verified_rss_samples":len(labels)}

save()
try:
    aid,pin=PINS[a.key]
    archive=out.parent/(a.key+".zip")
    errors=[]
    for attempt in range(3):
        with archive.open("wb") as f:
            proc=subprocess.run(["gh","api",f"repos/thelabcorner/anvil/actions/artifacts/{aid}/zip"],stdout=f,stderr=subprocess.PIPE,timeout=90)
        if proc.returncode==0:break
        err=proc.stderr.decode(errors="replace");errors.append(err)
        report["transport_errors"]=errors;save()
        require(any("HTTP "+code in err for code in ("502","503","504")),"nontransient archive transport: "+err)
        if attempt<2:time.sleep(2*(attempt+1))
    require(proc.returncode==0,"transient archive transport retries exhausted")
    require(digest(archive.read_bytes())==pin,"archive digest")
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),"archive integrity")
        report["audit"]=check(z)
    archive.unlink();report.update(status="COMPLETE",archive_sha256=pin);save()
    print(json.dumps(report,sort_keys=True),flush=True)
except BaseException as e:
    report["failure"]=repr(e);save();raise
