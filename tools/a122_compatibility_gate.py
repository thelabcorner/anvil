#!/usr/bin/env python3
"""A122 actual A122 encoder-output compatibility gate (hosted)."""
import argparse
import hashlib
import json
import random
import subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--build",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--lane",choices=["1","4"],required=True)
a=p.parse_args()
build=a.build.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a122-fixtures";work.mkdir(exist_ok=False)
rng=random.Random(41246)
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def checked(argv,label,success=True):
    with (out/(label+".stdout")).open("wb") as so,(out/(label+".stderr")).open("wb") as se:
        r=subprocess.run([str(x) for x in argv],stdout=so,stderr=se,timeout=180)
    require(r.returncode==(0 if success else 1),label+" unexpected exit "+str(r.returncode))
def digest(d):return hashlib.sha256(d).hexdigest()
def repeat(chunk,n):return (chunk*((n+len(chunk)-1)//len(chunk)))[:n]
fixtures=[
 ("two",b"AB"),
 ("constant",b"A"*65553),
 ("periodic",repeat(b"abc abcdef 12345\n",262144+32769)),
 ("mixed",repeat(rng.randbytes(8192)+b"structured text\n"*512,1048576+1)),
 ("random",rng.randbytes(262147)),
]
records=[]
for name,data in fixtures:
    src=work/(name+".raw");wire=work/(name+".wire");src.write_bytes(data)
    checked([build/"a122","c",src,wire,a.lane],name+"-encode")
    for exe in ("a122","a122-sanitized","a122-decoder"):
        dest=work/(name+"-"+exe+".decoded")
        checked([build/exe,"d",wire,dest],name+"-"+exe)
        require(dest.read_bytes()==data,name+" "+exe+" mismatch");dest.unlink()
    lines=[x for x in (out/(name+"-encode.stderr")).read_text().splitlines() if x.startswith("A122_ACCOUNT ")]
    require(len(lines)==1,"fixture accounting")
    account={k:int(v) for k,v in (x.split("=",1) for x in lines[0].split()[1:])}
    require(account["lanes"]==int(a.lane) and account["source_bytes"]==len(data),"fixture identity")
    raw=wire.read_bytes()
    for suffix,broken in (("empty",b""),("header",raw[:5]),("bad-magic",b"X"+raw[1:]),
                          ("outer-truncated",raw[:-1]),("trailing",raw+b"X")):
        bad=work/(name+"-"+suffix+".wire");bad.write_bytes(broken)
        dst=work/(name+"-"+suffix+".decoded")
        checked([build/"a122-sanitized","d",bad,dst],name+"-"+suffix,False)
        require(not dst.exists() and not list(work.glob(dst.name+".a122-part-*")),"partial output")
        bad.unlink()
    records.append({"fixture":name,"lane":a.lane,"source_bytes":len(data),"source_sha256":digest(data),"wire_bytes":len(raw),"wire_sha256":digest(raw),"selected_modes":{k:account[k] for k in ("raw_regions","static_regions","context_regions")}})
    (out/"fixture-results.json").write_text(json.dumps(records,indent=2)+"\n")
    src.unlink();wire.unlink()
print("A122_COMPATIBILITY_PASS valid_fixtures=5 decoders=3 scoped_failures=25",flush=True)
