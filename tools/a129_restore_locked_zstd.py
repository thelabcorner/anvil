#!/usr/bin/env python3
"""Restore only the exact earlier audited Zstd reference on a hosted runner.

Fail closed on any archive, executable, dependency or version mismatch.
No source rebuild, package replacement, reference operating-point change,
or substitution of a different executable with the same version string.
"""
import argparse, hashlib, json, os, re, subprocess, tempfile, time, zipfile
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--dest",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
aid=15515003923
pin="e1693fbeab0834c566e402e1456d724fc9fe9e1e8b2b0c8825557524031c2bdc"
exe_path="/usr/local/bin/zstd"
exe_sha="9890b3b6eb3174d8223ca8f020aa2f03addf7d077bb120dc2b3472108553db51"
exe_size=1283088
deps={
 "/usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2":(236616,"5fc0940888e9d2e1a00e66d6b1a559c36364ee867683652e1074fa576952cc3f"),
 "/usr/lib/x86_64-linux-gnu/libc.so.6":(2129424,"755a371e86cc9f564ab54f66140747700fb0a103f698f659f2060f707897e09a"),
 "/usr/lib/x86_64-linux-gnu/liblz4.so.1.9.4":(137440,"40bffd0a098387368b16b992abd5f7cf43c0fa2f05cabe5a6d483719554adfda"),
 "/usr/lib/x86_64-linux-gnu/libz.so.1.3":(113000,"f61677c7bdb7c2aa2a243ea781bfd16afcb361cede7b4ef76127a9d8eb9a5242")}
expected={**deps,exe_path:(exe_size,exe_sha)}
s={"status":"INCOMPLETE","artifact_id":aid,"artifact_sha256":pin,
   "source_run":46700723678,"audit_run":46708471553,
   "expected_executable_sha256":exe_sha,"expected_dependencies":deps,
   "transport_errors":[]}
def require(x,msg):
    if not x:raise RuntimeError(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def file_id(path):
    with path.open("rb") as f:h=hashlib.file_digest(f,"sha256").hexdigest()
    return path.stat().st_size,h
def save():
    tmp=a.out/"zstd-restore.tmp"
    tmp.write_text(json.dumps(s,indent=2)+"\n");os.replace(tmp,a.out/"zstd-restore.json")
def member(z,name):
    matches=[x for x in z.namelist() if x==name or x.endswith("/"+name)]
    require(len(matches)==1,"unique archive member "+name)
    return z.read(matches[0])
save()
try:
    lock=json.loads(a.lock.read_bytes())
    require(lock["references"]["zstd-19"]["version"]=="1.5.7","locked version")
    # Report the host's original version without making it a reference.
    original=subprocess.run(["zstd","--version"],capture_output=True,text=True,check=True,timeout=30)
    s["runner_original_version"]=original.stdout.strip();save()
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/"prior.zip"
        for attempt in range(3):
            with path.open("wb") as f:
                r=subprocess.run(["gh","api",f"repos/thelabcorner/anvil/actions/artifacts/{aid}/zip"],
                    stdout=f,stderr=subprocess.PIPE,timeout=120)
            if r.returncode==0:break
            err=r.stderr.decode(errors="replace")
            s["transport_errors"].append(err);save()
            require(any("HTTP "+code in err for code in ("502","503","504")),"nontransient archive retrieval "+err)
            if attempt<2:time.sleep(2*(attempt+1))
        require(r.returncode==0 and file_id(path)[1]==pin,"archive identity")
        with zipfile.ZipFile(path) as z:
            require(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()),"archive integrity")
            dispatch=dict(x.split("=",1) for x in member(z,"dispatch.txt").decode().splitlines())
            require(dispatch["run"]=="46700723678" and dispatch["attempt"]=="1" and dispatch["workflow"]=="e0df09ec079288179dabd5867fc2958065e1a685" and dispatch["campaign"]=="ddb1168646e58b33778332ed43c52d42d169abc4" and dispatch["file"]=="mr" and dispatch["lane"]=="direct" and dispatch["replicate"]=="1","prior dispatch")
            require(member(z,"reference-lock.json")==a.lock.read_bytes(),"prior reference lock")
            old=json.loads(member(z,"state.json"))
            require(old["status"]=="COMPLETE" and old["file"]=="mr" and old["lane"]=="direct","prior state")
            arm=old["arms"]["zstd-19"]
            require(arm["wire"]["bytes"]==3106737 and arm["wire"]["sha256"]=="49012409c777c2aa8a81c331dd6004f653d8a5d255f40c0ac339b06c8c118333","prior reference wire")
            require({x["path"]:(x["bytes"],x["sha256"]) for x in arm["closure"]["files"]}==expected,"prior complete ELF closure")
            require(arm["closure"]["total_bytes"]==3899568,"prior closure byte count")
            for path_key,(n,h) in expected.items():
                raw=member(z,"elf/"+h)
                require(len(raw)==n and digest(raw)==h,"archived ELF "+path_key)
            binary=member(z,"elf/"+exe_sha)
            s["prior_dispatch"]=dispatch
            (a.out/"zstd-restore-prior-dispatch.txt").write_bytes(member(z,"dispatch.txt"))
    # Do not import old loader or libraries. Require this runner to have
    # byte-identical dependencies at the exact resolved paths.
    for name,identity in deps.items():
        path=Path(name)
        require(path.resolve(strict=True)==path and file_id(path)==identity,"runner dependency mismatch "+name)
    a.dest.mkdir(parents=True,exist_ok=False)
    target=a.dest/"zstd"
    target.write_bytes(binary);target.chmod(0o755)
    require(file_id(target)==(exe_size,exe_sha),"restored binary identity")
    # The exact binary was produced by the earlier user-owned workflow
    # and reconciled in A123. Check its actual dynamic resolution before use.
    for k in ("LD_PRELOAD","LD_LIBRARY_PATH","LD_AUDIT","ZSTD_CLEVEL","ZSTD_NBTHREADS"):
        require(not os.environ.get(k),"unexpected runtime override "+k)
    ldd=subprocess.run(["ldd",str(target)],capture_output=True,text=True,check=True,timeout=30).stdout
    (a.out/"zstd-restore-ldd.txt").write_text(ldd)
    actual={}
    for row in ldd.splitlines():
        row=row.strip()
        if not row or row.startswith("linux-vdso.so."):continue
        require("not found" not in row,"missing linked library")
        name=row.split("=>",1)[-1].strip().split()[0]
        require(name.startswith("/"),"unexpected ldd record "+row)
        path=Path(name).resolve(strict=True)
        actual[str(path)]=file_id(path)
    require(actual==deps,"actual dependency identities differ")
    version=subprocess.run([str(target),"--version"],capture_output=True,text=True,check=True,timeout=30).stdout.strip()
    require(re.search(r"\bv1\.5\.7\b",version),"restored version mismatch")
    s.update(status="COMPLETE",restored_version=version,restored_path=str(target.resolve()),
             restored_executable_bytes=exe_size,restored_executable_sha256=exe_sha,
             actual_dependencies=actual,total_observed_closure_bytes=3899568)
    save()
    print(json.dumps(s,sort_keys=True),flush=True)
except BaseException as ex:
    s["failure"]=repr(ex);save();raise
