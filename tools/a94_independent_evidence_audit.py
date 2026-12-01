#!/usr/bin/env python3
"""Independent post-result archive audit. Never imports the producing evaluator."""
import argparse
import csv
import hashlib
import io
import json
import math
import random
import re
import statistics
import subprocess
import zipfile
from pathlib import Path

REPO="thelabcorner/anvil"
PIN="9a42bf80f6a35bbec61f191a40daf416652e1ee9c35fd7461c5de13755209b08"
A70=(15459551581,"16c7da862b57a76d7a50c956f8e3ed239b2e4ba53992eece6e6cf9dc07ba4c27")
A92={
 "route-mr":(15460420342,"f21c1f207944e86fb4e8961570d3c8e0e1803cbce8e4a9f45711649d0d6b4d71"),
 "representation-mozilla":(15459860707,"389d758d198033d272a4d86be23128a4bc548379ed879f6e3dc9cd35c08ce440"),
 "route-dickens":(15459656503,"d9737e2548a559f22c4198e2c335019fa7fa1a1e390a2424a921eecbe1a6555b"),
 "profile-dickens":(15459636393,"67ca0d7b83f3ee1d331c1b72402b8b94e5a71ceae959c5808238b6a12669dc03"),
 "representation-nci":(15459138422,"197baa47e5876a474f1c04d546dae87164b5187db350b224da7f7420e4226c1a"),
 "arithmetic-scalar":(15459118359,"3d9157d20ba62fd233da46f0708a88707e7fbd601ac22b6097bf56980d22de29"),
 "profile-mr":(15458853483,"af41d290b2d302eb4124b2428e2cb075f4e1826beddab5dd57f6bd5b79a3b832")
}
CANONICAL={
 "dickens":("b24c37886142e11d0ee687db6ab06f936207aa7f2ea1fd1d9a36763c7a507e6a","e2f188e5dc5879d622bc71278cdbb40e68baae73515379353a0fe498c0cb670d",10192446,2636635),
 "mr":("68637ed52e3e4860174ed2dc0840ac77d5f1a60abbcb13770d5754e3774d53e6","9cf875f7a51c910ba5772d31f7983400e8b89ee3d217f74bd1bc67101b5eed7c",9970564,2413023),
 "mozilla":("657fc3764b0c75ac9de9623125705831ebbfbe08fed248df73bc2dc66e2a963b","175c68610e213bb7af3275b7ef5cd51f008add01e2865e9a44020dc1a452443c",51220480,13806173)
}
def require(condition,message):
    if not condition: raise RuntimeError(message)
def digest(data): return hashlib.sha256(data).hexdigest()
def member(z,name):
    matches=[n for n in z.namelist() if n==name or n.endswith("/"+name)]
    require(len(matches)==1,f"missing/ambiguous archive member {name}: {matches}")
    return z.read(matches[0])
def obj(z,name): return json.loads(member(z,name))
def near(x,y,rel=1e-10):
    return math.isclose(x,y,rel_tol=rel,abs_tol=1e-12)
def cv(values):
    m=statistics.median(values)
    return 1.4826*statistics.median(abs(x-m) for x in values)/m
def audit_pair(z,label,expected,run_id):
    base="paired-"+label
    summary=obj(z,base+".json")
    committed=obj(z,base+".state.json")
    events=[json.loads(x) for x in member(z,base+".events.jsonl").splitlines() if x.strip()]
    rows=list(csv.DictReader(io.StringIO(member(z,base+".csv").decode())))
    require(committed["complete"] is True and committed["status"]=="COMPLETE",label+" incomplete")
    require([x["seq"] for x in events]==list(range(1,len(events)+1)),label+" sequence")
    init,terminal=events[0],events[-1]
    require(init["event"]=="INIT" and terminal["event"]=="COMPLETE" and str(init["github_run_id"])==str(run_id),label+" run identity")
    require(init["runner_sha256"]==committed["runner_sha256"]==PIN,label+" frozen evaluator")
    require(init["expected_output_sha256"]==expected,label+" wrong expected output")
    require(init["requested_reps"]==summary["reps"]==9 and summary["seed"]==41246 and summary["warmups"]==2 and summary["bootstrap_samples"]==20000,label+" configuration")
    require(committed["last_event_seq"]==terminal["seq"] and terminal["verified_arms"]==18 and terminal["complete_pairs"]==list(range(9)),label+" terminal")
    rng=random.Random(41246)
    schedule=[]
    for w in range(2):
        order=("control","candidate") if w%2==0 else ("candidate","control")
        for pos,arm in enumerate(order): schedule.append(("warmup",None,w,pos,arm,"->".join(order)))
    for pair in range(9):
        order=("control","candidate") if rng.randrange(2)==0 else ("candidate","control")
        for pos,arm in enumerate(order): schedule.append(("timed",pair,None,pos,arm,"->".join(order)))
    middle=events[1:-1]
    idx=0
    observed=[]
    for call_index,planned in enumerate(schedule):
        count=3 if planned[0]=="timed" else 2
        segment=middle[idx:idx+count]; idx+=count
        require([x["event"] for x in segment]==(["START","RETURN","VERIFIED"] if count==3 else ["START","RETURN"]),label+" event grammar")
        for event in segment:
            actual=tuple(event[k] for k in ("phase","pair","warmup","position","arm","order"))
            require(actual==planned and event["call_index"]==call_index,label+" schedule")
            require(event["argv"]==summary[planned[4]]["argv"],label+" actual command")
        elapsed=segment[1]["seconds"]
        require(math.isfinite(elapsed) and elapsed>0,label+" nonpositive measurement")
        if count==3:
            v=segment[2]
            require(v["seconds"]==elapsed and v["observation"]["sha256"]==expected,label+" observed output")
            observed.append(v)
    require(idx==len(middle) and len(rows)==len(observed)==18,label+" coverage")
    times={}
    for row,event in zip(rows,observed):
        key=(event["pair"],event["arm"])
        require(key not in times,label+" duplicate")
        require(int(row["pair"])==key[0] and row["arm"]==key[1] and int(row["position"])==event["position"] and row["order"]==event["order"],label+" raw CSV order")
        require(row["observed_sha256"]==expected and int(row["observed_bytes"])==event["observation"]["bytes"],label+" raw CSV output identity")
        require(abs(float(row["seconds"])-event["seconds"])<=5.01e-10,label+" CSV clock mismatch")
        times[key]=event["seconds"]
    controls=[times[(i,"control")] for i in range(9)]
    candidates=[times[(i,"candidate")] for i in range(9)]
    for i,p in enumerate(summary["pairs"]):
        require(p["pair"]==i and p["control_s"]==controls[i] and p["candidate_s"]==candidates[i],label+" summary pair")
    lr=[math.log(b/a) for a,b in zip(controls,candidates)]
    rng=random.Random(41246 ^ 0xA5A5A5A5)
    boots=sorted(math.exp(statistics.median([lr[rng.randrange(9)] for _ in range(9)])) for _ in range(20000))
    ratio=math.exp(statistics.median(lr)); ci=[boots[500],boots[19500]]
    valid=cv(controls)<=.15 and cv(candidates)<=.15 and cv(summary["ambient"]["seconds"])<=.10
    require(near(summary["paired_ratio_candidate_over_control"],ratio) and all(near(a,b) for a,b in zip(ci,summary["paired_ratio_ci95"])),label+" estimator differs")
    require(valid==summary["timing_valid"]==committed["timing_valid"],label+" validity differs")
    return {"ratio":ratio,"ci95":ci,"valid":valid,"verified_arms":18,"expected_output_sha256":expected}
def triplet(z,labels,expected,run):
    result={k:audit_pair(z,v,expected,run) for k,v in labels.items()}
    result["valid_with_nulls"]=all(result[k]["valid"] and result[k]["ci95"][0]<=1<=result[k]["ci95"][1] for k in ("pre","post")) and result["ab"]["valid"]
    return result
def audit_a70(z):
    s=obj(z,"scout.json")
    require(s["status"]=="COMPLETE" and s["requested_files"]==["dickens","mr","mozilla"],"A70 completeness")
    binaries={}
    for arm,folder in (("old","old-build"),("new","new-build")):
        data=member(z,folder+"/anvil")
        require(digest(data)==s[arm+"_binary_sha256"] and len(data)==s[arm+"_binary_bytes"],"binary identity "+arm)
        binaries[arm]=len(data)
    results={}
    for name in CANONICAL:
        source,wire,n,packed_n=CANONICAL[name]
        rows=[r for r in s["files"] if r["file"]==name];require(len(rows)==1,name+" record")
        r=rows[0]
        packed=member(z,"work/"+name+"/old.anv")
        require(digest(packed)==wire==r["packed_sha256"] and len(packed)==packed_n==r["packed_bytes"],name+" actual archive wire")
        require(r["input_sha256"]==source and r["input_bytes"]==n,name+" corpus identity")
        q=triplet(z,{"pre":name+"-old-null-pre","ab":name+"-old-vs-new","post":name+"-old-null-post"},source,46590599674)
        require(near(q["ab"]["ratio"],r["paired_candidate_over_control"]) and q["valid_with_nulls"]==r["timing_valid"],name+" scout summary mismatch")
        q.update(wire_bytes=packed_n,wire_sha256=wire,old_rss_one_shot=r["old_decode_peak_rss_kib_one_shot"],new_rss_one_shot=r["new_decode_peak_rss_kib_one_shot"])
        results[name]=q
    return {"files":results,"full_cli_bytes":binaries,"scope":"archive hash and measurement reconciliation; no independent native replay"}
def audit_a92(z,key):
    if key=="arithmetic-scalar":
        proof=member(z,"a90-proof.txt").decode()
        tests=member(z,"a90-tests.log").decode()
        require("quotients=65824 cdf_pairs=5000 failures=0" in proof and "Ran 9 tests" in tests and re.search(r"(?m)^OK\s*$",tests),"scalar proof log")
        return {"proof_log":proof.strip(),"scope":"reported scalar execution, not independent compiler proof"}
    s=obj(z,"state.json")
    require(s["status"]=="COMPLETE" and s["file"]==key.split("-",1)[1],"A92 state")
    prefix=member(z,"prefix.bin")
    require(len(prefix)==1048576 and digest(prefix)==s["prefix_sha256"],"A92 actual prefix")
    if key.startswith("route-"):
        auto=member(z,"auto.anv"); bwt=member(z,"bwt.anv")
        require(auto==bwt and digest(auto)==s["observations"]["auto-encode"]["sha256"],"actual wire equality")
        q=triplet(z,{"pre":"exact-winner-null-pre","ab":"exact-winner-ab","post":"exact-winner-null-post"},digest(auto),46591071860)
        require(q["valid_with_nulls"]==s["route_oracle"]["timing_valid_with_nulls"] and near(q["ab"]["ratio"],s["route_oracle"]["ab_ratio"]),"route summary")
        return {"wire_bytes":len(auto),"prefix_sha256":digest(prefix),"timing":q,"scope":"oracle only"}
    if key.startswith("representation-"):
        obs={}
        for name in ("direct","context","lines"):
            actual=member(z,name+".anv")
            rec=s["observations"][name+"-encode"]
            require(len(actual)==rec["bytes"] and digest(actual)==rec["sha256"],name+" wire")
            obs[name]=len(actual)
        refs={}
        for name,ext in (("brotli","br"),("zstd","zst"),("xz","xz")):
            actual=member(z,"ref."+ext)
            rec=s["references"][name]
            require(len(actual)==rec["bytes"] and digest(actual)==rec["sha256"],name+" reference wire")
            refs[name]=len(actual)
        return {"bytes":obs,"reference_bytes":refs,"scope":"prefix byte screen only"}
    if key.startswith("profile-"):
        records={}
        for phase in ("encode","decode"):
            annotation=member(z,phase+"-annotate.stdout").decode()
            raw=member(z,phase+".callgrind")
            totals=re.search(r"(?m)^\s*([0-9,]+) \(100\.0%\)\s+PROGRAM TOTALS",annotation)
            require(totals is not None and len(raw)>0,"profile artifact incomplete")
            records[phase]={"annotation_instruction_total":int(totals.group(1).replace(",","")),"raw_profile_sha256":digest(raw)}
            if phase=="decode":
                m=re.search(r"(?m)^\s*[0-9,]+ \(([0-9.]+)%\)\s+\*\s+.*:anvil::AdaptiveDecModel::decode",annotation)
                require(m is not None,"adaptive model attribution missing")
                records[phase]["adaptive_decode_inclusive_instruction_pct"]=float(m.group(1))
        return {"profiles":records,"scope":"archived annotation readback; not independent raw profile attribution or wall-time share"}
    raise RuntimeError("unknown A92 lane")
def main():
    p=argparse.ArgumentParser();p.add_argument("--group",choices=["a70","a92"],required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    result={"status":"INCOMPLETE","group":a.group,"artifacts":{}}
    def save(): (a.out/"audit.json").write_text(json.dumps(result,indent=2)+"\n")
    save()
    specs={"a70":A70} if a.group=="a70" else A92
    try:
        for key,(artifact_id,sha) in specs.items():
            dest=a.out/(key+".zip")
            with dest.open("wb") as f:
                subprocess.run(["gh","api",f"repos/{REPO}/actions/artifacts/{artifact_id}/zip"],stdout=f,check=True,timeout=180)
            actual=digest(dest.read_bytes())
            require(actual==sha,key+" archive digest mismatch: "+actual)
            with zipfile.ZipFile(dest) as z:
                require(z.testzip() is None,key+" zip integrity")
                report=audit_a70(z) if key=="a70" else audit_a92(z,key)
            result["artifacts"][key]={"id":artifact_id,"archive_sha256":actual,"audit":report}
            save()
            dest.unlink()
        result["status"]="COMPLETE"
        save()
        print(json.dumps(result,sort_keys=True),flush=True)
    except BaseException as e:
        result["failure"]=repr(e); save(); raise
if __name__=="__main__": main()
