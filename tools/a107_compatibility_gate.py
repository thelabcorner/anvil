#!/usr/bin/env python3
"""Hosted A107 compatibility gate, restricted to frozen encoder output.
Synthetic fixtures and scoped outer-header failures, not a hostile-input proof.
"""
import argparse
import hashlib
import json
import random
import subprocess
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("--build",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
build=a.build.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a107-fixtures";work.mkdir(exist_ok=False)
rng=random.Random(41246)
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def checked(argv,label,success=True):
    with (out/(label+".stdout")).open("wb") as so,(out/(label+".stderr")).open("wb") as se:
        r=subprocess.run([str(x) for x in argv],stdout=so,stderr=se,timeout=180)
    require((r.returncode==0)==success,label+" unexpected return code "+str(r.returncode))
    if not success:require(r.returncode==1,label+" abnormal failure")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def repeat(chunk,n):return (chunk*((n+len(chunk)-1)//len(chunk)))[:n]
fixtures=[
    ("constant",262144,repeat(b"A",65553)),
    ("periodic",262144,repeat(b"abc abcdef 12345\n",262144+32769)),
    ("mixed",1048576,repeat(rng.randbytes(8192)+b"structured text\n"*512,1048576+65537)),
    ("large",4194304,repeat(bytes(range(256))+b"Z"*1024,4194304+65537)),
]
records=[]
for name,cap,data in fixtures:
    src=work/(name+".raw");wire=work/(name+".wire")
    src.write_bytes(data)
    checked([build/"a103","c",src,wire,cap],name+"-encode")
    for exe in ("a103","a107-sanitized","a107"):
        dest=work/(name+"-"+exe+".decoded")
        checked([build/exe,"d",wire,dest],name+"-"+exe)
        require(dest.read_bytes()==data,name+" "+exe+" mismatch");dest.unlink()
    raw=wire.read_bytes()
    for suffix,broken in (("empty",b""),("header",raw[:16]),("bad-magic",b"X"+raw[1:]),
                          ("outer-truncated",raw[:-1]),("trailing",raw+b"X")):
        bad=work/(name+"-"+suffix+".wire");bad.write_bytes(broken)
        dst=work/(name+"-"+suffix+".decoded")
        checked([build/"a107-sanitized","d",bad,dst],name+"-"+suffix,False)
        require(not dst.exists() and not list(work.glob(dst.name+".a107-part-*")),"partial output")
        bad.unlink()
    records.append({"fixture":name,"cap":cap,"source_bytes":len(data),"source_sha256":sha(src),"wire_bytes":len(raw),"wire_sha256":sha(wire)})
    (out/"fixture-results.json").write_text(json.dumps(records,indent=2)+"\n")
    src.unlink();wire.unlink()
print("A107_COMPATIBILITY_PASS valid_fixtures=4 decoders=3 scoped_failures=20",flush=True)
