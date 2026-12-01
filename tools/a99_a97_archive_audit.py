#!/usr/bin/env python3
"""A99 independent A97 artifact reconciliation using the frozen A94 auditor."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import zipfile
p=argparse.ArgumentParser()
p.add_argument("--audit-source",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
a=p.parse_args()
sys.path.insert(0,str(a.audit_source.resolve()/"tools"))
from a94_independent_evidence_audit import require,digest,member,obj,triplet,near,CANONICAL
A97={
 "renorm-dickens":(15461252786,"619a4e8b7b94fc58bb20c6380d33e1a037981d68c46c2d454144f88f71aa593f"),
 "cdf-mr":(15461122324,"f0847274e0908d2343d843193d44bbc8060af7fa5d97ad3d1adc46e8db33219b"),
 "renorm-mr":(15460953983,"2eab476069b25072bedb1a3daf24a70e7141f8169213a0fa5b1de4fe171722e8"),
 "cdf-dickens":(15460119684,"366f043576108c818a68583745c08a665489bce8428747846680539ffd2c92fa")
}
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
report={"status":"INCOMPLETE","artifacts":{}}
def save():
    (out/"audit.json").write_text(json.dumps(report,indent=2)+"\n")
save()
try:
    for key,(aid,pin) in A97.items():
        path=out.parent/(key+".zip")
        with path.open("wb") as f:
            subprocess.run(["gh","api",f"repos/thelabcorner/anvil/actions/artifacts/{aid}/zip"],stdout=f,check=True,timeout=120)
        require(digest(path.read_bytes())==pin,"archive identity "+key)
        with zipfile.ZipFile(path) as z:
            require(z.testzip() is None,"archive integrity "+key)
            s=obj(z,"state.json")
            lane,file=key.split("-",1)
            src,_,n,_=CANONICAL[file]
            require(s["status"]=="COMPLETE" and s["file"]==file and s["source_bytes"]==n and s["source_sha256"]==src,"state identity")
            require(s["byte_exact_four_way"] is True,"missing compatibility evidence")
            old,new=member(z,"old.anv"),member(z,"new.anv")
            require(old==new,"wire differs")
            wire=digest(old)
            obs=s["observations"]
            require(all(obs[k]["sha256"]==wire and obs[k]["bytes"]==len(old) for k in ("old-encode","new-encode")),"wire metadata")
            require(all(obs[k]["output_sha256"]==src for k in ("old-old-decode","new-old-decode","old-new-decode","new-new-decode")),"roundtrip identities")
            diff=member(z,"differential.log").decode()
            required="cdf_targets=2337776 bitreader_windows=0" if lane=="cdf" else "cdf_targets=0 bitreader_windows=23001"
            require("A97_DIFFERENTIAL_PASS intervals=320000 adaptive_symbols=600000 "+required in diff,"differential evidence")
            phases={}
            for phase,expected in (("encode",wire),("decode",src)):
                p=triplet(z,{"pre":phase+"-null-pre","ab":phase+"-ab","post":phase+"-null-post"},expected,46595282689)
                declared=s[phase+"_effect"]
                require(near(p["ab"]["ratio"],declared["ratio"]) and all(near(a,b) for a,b in zip(p["ab"]["ci95"],declared["ci95"])) and p["valid_with_nulls"]==declared["valid"],"effect mismatch")
                phases[phase]=p
            report["artifacts"][key]={"archive_sha256":pin,"wire_sha256":wire,"wire_bytes":len(old),"effects":phases,"footprint_diagnostic":member(z,"footprint.txt").decode(),"scope":"archive reconciliation, not native replication"}
        path.unlink();save()
    report["status"]="COMPLETE";save()
    print(json.dumps(report,sort_keys=True),flush=True)
except BaseException as e:
    report["failure"]=repr(e);save();raise
