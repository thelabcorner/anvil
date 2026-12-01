#!/usr/bin/env python3
"""Independent schema-2 archive reconciliation. No producer imports, no native replay."""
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
from pathlib import Path, PurePosixPath

PIN="9a42bf80f6a35bbec61f191a40daf416652e1ee9c35fd7461c5de13755209b08"
CAPTURE="00c81f75c271b8bfdb8a33daf588d2fa7a2f0c1a182af44f4aab71751851a49b"
REFS=("brotli-q11-lw30","xz-9e","zstd-19")
ROOT=PurePosixPath("/home/runner/work/anvil/anvil")
CAMPAIGNS={
 "a101":(46597133656,"f311cb02d95bea594e09727a2d746543af35f3b9","59676a7feb210428ecc861cdd741476e82247a1d","3135739b7d92653f6c64ac83c0200c8e83248a47"),
 "a102":(46597873196,"15961861f60107c304a88e38888e948ecfd52e3a","27dd77017ae196739513c5d852a18f07311b6aaa","2c5eeb9e570b1e1162cbff98d29e0a978edeca92"),
 "a103":(46598518500,"8751718d244a1c8456d463a3e9bd9a5c6ff0c085","16866247078a8c21f8d005be1ed3292191c52cbd","2c5eeb9e570b1e1162cbff98d29e0a978edeca92")
}
ARTIFACTS={
 "a101":[
  ("dickens",None,15461399422,"9946c279c82efdb82ccf4dc458bda995c0522416dae265e1ee9235eec8e0835c"),
  ("mr",None,15462536545,"1687100f730513669b2a611f7cae9b00e97e267f3bfae37402f1f312efa203a9"),
  ("osdb",None,15462805329,"53aafc19b7030de204c792333c2823d41b222653964a1f7ea6780156d718ae2a"),
  ("x-ray",None,15461917151,"ce6484266220a8bb53dda509c5b881e29da38e3d90f640c1db9e7d87f8862e66"),
  ("xml",None,15462955442,"7fe3486182a6438bf67ac60dd06523bd91d169d7110fa21e264ecdf5eb4eddc3")],
 "a102":[
  ("dickens",None,15462367631,"b03548e9b7aed48c51a76c3c242d92da1175649b4c7dc58a678c7f7589afcef9"),
  ("mr",None,15463005734,"c933e6ba0c77f1089538283003c426d974ab84d5bc4b97158055347b75912041"),
  ("osdb",None,15461684048,"a65214b4f02e9c59c4a9ff0d23b1fd245828811db60b487b9bd2d31e0f3551ce"),
  ("x-ray",None,15462102979,"76c0fe07dfb10f8611e76c999309d3906d7f75f389ff5b92de1d4e6bd4e1b216")],
 "a103":[
  ("dickens",1048576,15461928265,"db76be10d76e6f5536b22db02a06b928e9c08139ce3dca6d3b182000a5ead4c9"),
  ("dickens",4194304,15462292757,"0eb78e0d4c82c6a6efb59dd76a3bac9637bd45efbad3109d2dc79a529c57f2c7"),
  ("mr",262144,15462867052,"51d5b39916a474178763a4cad9c300b75e29556b4f2198d7fe35ae1b6905fc88"),
  ("mr",1048576,15462233707,"f86a99bee3777f6466e658cd0cd99c5573de16507e6cfaef011987ff649b20b7"),
  ("mr",4194304,15461769955,"09b665504fc2b618d7290ba700514200715900e699c08808e830f064f321391c"),
  ("osdb",1048576,15463215468,"69c2131a4cbe879064ebc6e1b6a0c1f1861f29b62069d5206e331abfe8434e0b"),
  ("osdb",4194304,15462297670,"e884416295cbaf00d590e8969dd5aa7a051d1947c0504dda559028a3b9cff275"),
  ("x-ray",1048576,15463345092,"ba909617e77906164f2541d53225cb34e9f1d05d95aeaabec54e8380dcc6e902"),
  ("x-ray",4194304,15461989300,"10b9ab495968f5ac87fd2fda0b20c148a476f17e793591064184e948bfde52c1")]
}
SOURCE={
 "dickens":(10192446,"b24c37886142e11d0ee687db6ab06f936207aa7f2ea1fd1d9a36763c7a507e6a"),
 "mr":(9970564,"68637ed52e3e4860174ed2dc0840ac77d5f1a60abbcb13770d5754e3774d53e6"),
 "osdb":(10085684,"60f027179302ca3ad87c58ac90b6be72ec23588aaa7a3b7fe8ecc0f11def3fa3"),
 "x-ray":(8474240,"7de9fce1405dc44ae5e6813ed21cd5751e761bd4265655a005d39b9685d1c9ad"),
 "xml":(5345280,"0e82e54e695c1938e4193448022543845b33020c8be6bf3bf3ead2224903e08c")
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
def audit_pair(z,label,expected,lengths,commands,run_id,workflow,cpu,capture_hash):
    base="paired-"+label
    summary=obj(z,base+".json")
    committed=obj(z,base+".state.json")
    events=[json.loads(x) for x in member(z,base+".events.jsonl").splitlines() if x.strip()]
    rows=list(csv.DictReader(io.StringIO(member(z,base+".csv").decode())))
    require(committed["complete"] is True and committed["status"]=="COMPLETE",label+" incomplete")
    require(committed["schema"]==2 and all(x["schema"]==2 for x in events),label+" schema")
    require(committed["calls_started"]==committed["calls_returned"]==committed["expected_calls"]==22,label+" calls")
    require(committed["verified_arms"]==18 and committed["complete_pairs"]==list(range(9)),label+" committed coverage")
    require(summary["affinity"]==[cpu],label+" pinned CPU")
    for arm in ("control","candidate"):
        require(summary[arm]["argv"]==commands[arm],label+" expected "+arm+" command")
        out=summary["observed_outputs"][arm]
        require(out["sha256"]==expected[arm] and out["bytes"]==lengths[arm] and out["deterministic"] is True,label+" output summary")
    require([x["seq"] for x in events]==list(range(1,len(events)+1)),label+" sequence")
    init,terminal=events[0],events[-1]
    require(init["event"]=="INIT" and terminal["event"]=="COMPLETE" and str(init["github_run_id"])==str(run_id),label+" run identity")
    require(init["runner_sha256"]==committed["runner_sha256"]==PIN,label+" frozen evaluator")
    require(init["expected_output_sha256_by_arm"]==committed["expected_output_sha256_by_arm"]==expected,label+" wrong expected outputs")
    for rec in (init,committed):
        require(str(rec["github_run_id"])==str(run_id) and rec["github_run_attempt"]=="1" and rec["github_job"]=="scout" and rec["workflow_sha"]==workflow,label+" dispatch")
        require(rec["capture_sha256"]==capture_hash,label+" capture source")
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
        require(segment[0]["expected_output_sha256"]==expected[planned[4]],label+" START output binding")
        elapsed=segment[1]["seconds"]
        require(math.isfinite(elapsed) and elapsed>0,label+" nonpositive measurement")
        if count==3:
            v=segment[2]
            require(v["seconds"]==elapsed and v["observation"]["sha256"]==expected[planned[4]] and v["expected_output_sha256"]==expected[planned[4]] and v["observation"]["bytes"]==lengths[planned[4]],label+" observed output")
            observed.append(v)
    require(idx==len(middle) and len(rows)==len(observed)==18,label+" coverage")
    times={}
    for row,event in zip(rows,observed):
        key=(event["pair"],event["arm"])
        require(key not in times,label+" duplicate")
        require(int(row["pair"])==key[0] and row["arm"]==key[1] and int(row["position"])==event["position"] and row["order"]==event["order"],label+" raw CSV order")
        require(row["observed_sha256"]==expected[key[1]] and int(row["observed_bytes"])==event["observation"]["bytes"],label+" raw CSV output identity")
        require(abs(float(row["seconds"])-event["seconds"])<=5.01e-10,label+" CSV clock mismatch")
        times[key]=event["seconds"]
    controls=[times[(i,"control")] for i in range(9)]
    candidates=[times[(i,"candidate")] for i in range(9)]
    require(len(summary["pairs"])==9,label+" summary pair count")
    for i,p in enumerate(summary["pairs"]):
        require(p["pair"]==i and p["control_s"]==controls[i] and p["candidate_s"]==candidates[i],label+" summary pair")
    lr=[math.log(b/a) for a,b in zip(controls,candidates)]
    rng=random.Random(41246 ^ 0xA5A5A5A5)
    boots=sorted(math.exp(statistics.median([lr[rng.randrange(9)] for _ in range(9)])) for _ in range(20000))
    ratio=math.exp(statistics.median(lr)); ci=[boots[500],boots[19500]]
    valid=cv(controls)<=.15 and cv(candidates)<=.15 and cv(summary["ambient"]["seconds"])<=.10
    require(near(summary["paired_ratio_candidate_over_control"],ratio) and all(near(a,b) for a,b in zip(ci,summary["paired_ratio_ci95"])),label+" estimator differs")
    require(valid==summary["timing_valid"]==committed["timing_valid"]==terminal["timing_valid"],label+" validity differs")
    return {"ratio":ratio,"ci95":ci,"valid":valid,"verified_arms":18,"expected_output_sha256_by_arm":expected}

def expected_command(group,file,cap,name,phase,output,lock):
    work=ROOT/(group+"-work")
    src=work/file if phase=="encode" else ROOT/"evidence"/(name+".wire")
    if name=="candidate":
        binary="anvil" if group=="a101" else group
        cmd=[str(ROOT/"build"/binary),"c" if phase=="encode" else "d",str(src),str(output)]
        if group=="a101":
            cmd+=["--parse=ratio","--ratio-backend=auto","--ratio-context=off","--ratio-lines=off","--bwt-aux=on","--bwt-subblock=8388608","--quiet"] if phase=="encode" else ["--quiet"]
        if group=="a103" and phase=="encode":cmd.append(str(cap))
    else:
        spec=lock["references"][name][phase]
        exe=(ROOT/"build/brotli_lw" if name==REFS[0] else PurePosixPath("/usr/local/bin/zstd") if name=="zstd-19" else PurePosixPath("/usr/bin/xz"))
        vals={"{input}":str(src),"{output}":str(output),"{original_bytes}":str(SOURCE[file][0])}
        cmd=[str(exe),*[vals.get(x,x) for x in spec[1:]]]
    return ["bash","-c",'exec "$@" > "$0"',str(output) if name=="xz-9e" else "/dev/null",*cmd]

def check_archive(z,group,file,cap,lock_bytes):
    run,workflow,campaign,candidate=CAMPAIGNS[group]
    lock=json.loads(lock_bytes)
    require(member(z,"reference-lock.json")==lock_bytes,"separately pinned reference lock")
    d=dict(line.split("=",1) for line in member(z,"dispatch.txt").decode().splitlines())
    require(d=={"run":str(run),"attempt":"1","workflow":workflow,"file":file,"candidate":candidate,"support":"407d84502471cf02c524862b6850f85900ffcfad","capture":"0844439b162dd60d7e4d52bd63bdb2b34e1f3603","lock":"b56ea8cb2028a07f4272f6676e12588f215f765c","campaign":campaign,**({"cap":str(cap)} if cap else {})},"dispatch identity")
    s=obj(z,"state.json")
    n,source=SOURCE[file]
    require(s["status"]=="COMPLETE" and s["file"]==file and s["source_bytes"]==n and s["source_sha256"]==source,"source identity")
    require(s["reference_lock_sha256"]==digest(lock_bytes),"lock digest")
    versions=s["reference_versions"]
    require(versions[REFS[0]]==lock["references"][REFS[0]]["version"] and versions[REFS[1]].splitlines()[0]=="xz (XZ Utils) "+lock["references"][REFS[1]]["version"] and re.search(r"\bv"+re.escape(lock["references"][REFS[2]]["version"])+r"\b",versions[REFS[2]]),"locked versions")
    require(set(s["arms"])=={"candidate",*REFS} and set(s["comparisons"])==set(REFS),"arm coverage")
    sizes={};hashes={}
    for name,a in s["arms"].items():
        wire=member(z,name+".wire")
        sizes[name]=len(wire);hashes[name]=digest(wire)
        require(a["wire"]["bytes"]==sizes[name] and a["wire"]["sha256"]==hashes[name],"actual wire "+name)
        require(a["roundtrip"]["bytes"]==n and a["roundtrip"]["sha256"]==source,"roundtrip evidence "+name)
        for phase,key,dest in (("encode","wire",ROOT/"evidence"/(name+".wire")),("decode","roundtrip",ROOT/(group+"-work")/(name+".decoded"))):
            require(a[key]["argv"]==expected_command(group,file,cap,name,phase,dest,lock),"one-shot command "+name+" "+phase)
        files=a["closure"]["files"]
        require(files and len({x["path"] for x in files})==len(files) and all(type(x["bytes"]) is int and x["bytes"]>0 and re.fullmatch("[0-9a-f]{64}",x["sha256"]) for x in files),"closure declaration "+name)
        require(sum(x["bytes"] for x in files)==a["closure"]["total_bytes"],"closure sum "+name)
    if group!="a101":require(s["scoped_truncation_pass"] is True,"truncation declaration")
    if group=="a103":
        require(s["cap_bytes"]==cap and s["frame"]["cap_bytes"]==cap,"cap identity")
        w=member(z,"single-block-control.wire")
        require(len(w)==s["single_block_control"]["wire"]["bytes"] and digest(w)==s["single_block_control"]["wire"]["sha256"] and s["single_block_control"]["roundtrip"]["sha256"]==source,"actual control wire/roundtrip declaration")
    output={};used_sessions=set()
    for ref in REFS:
        d=s["comparisons"][ref]
        delta=sizes["candidate"]-sizes[ref]
        require(delta==d["wire_delta_bytes"],"byte delta "+ref)
        if delta>0:
            require(d["ruling"]=="BYTE_REGRESSION" and "decode" not in d and "encode" not in d,"byte gate order")
            output[ref]={"wire_delta_bytes":delta,"ruling":d["ruling"]};continue
        rec={"wire_delta_bytes":delta}
        ruling=None
        for phase in ("decode","encode"):
            if phase=="encode" and ruling!="OBSERVED_TIME_NONREGRESSION":
                require("encode" not in d,"invalid advance to encode");break
            result={}
            for leg in ("null-pre","ab","null-post"):
                label=ref+"-"+phase+"-"+leg
                used_sessions.add("paired-"+label+".json")
                peer="candidate" if leg=="ab" else ref
                hs={"control":hashes[ref] if phase=="encode" else source,"candidate":hashes[peer] if phase=="encode" else source}
                ns={"control":sizes[ref] if phase=="encode" else n,"candidate":sizes[peer] if phase=="encode" else n}
                commands={"control":expected_command(group,file,cap,ref,phase,ROOT/(group+"-work")/"left.out",lock),"candidate":expected_command(group,file,cap,peer,phase,ROOT/(group+"-work")/"right.out",lock)}
                q=audit_pair(z,label,hs,ns,commands,run,workflow,s["cpu"],CAPTURE)
                declared=d[phase][leg]
                require(near(q["ratio"],declared["ratio"]) and all(near(a,b) for a,b in zip(q["ci95"],declared["ci95"])) and q["valid"]==declared["valid"],"declared timing "+label)
                result[leg]=q
            valid=result["ab"]["valid"] and all(result[k]["valid"] and result[k]["ci95"][0]<=1<=result[k]["ci95"][1] for k in ("null-pre","null-post"))
            lo,hi=result["ab"]["ci95"]
            ruling="INCONCLUSIVE_INVALID_CONTROL" if not valid else "OBSERVED_TIME_REGRESSION" if lo>1 else "OBSERVED_TIME_NONREGRESSION" if hi<=1 else "INCONCLUSIVE_TIME_OVERLAP"
            require(d[phase]["ruling"]==ruling,"gate ruling "+ref+" "+phase)
            rec[phase]=result["ab"];rec[phase]["valid_with_nulls"]=valid
            final=phase.upper()+"_"+ruling
        if "encode" in rec and ruling=="OBSERVED_TIME_NONREGRESSION":final="BYTE_AND_TIME_SCREEN_PASSED_RESOURCE_AND_INDEPENDENT_AUDIT_REQUIRED"
        require(d["ruling"]==final,"final gate "+ref)
        rec["ruling"]=final;output[ref]=rec
    # Detect silently discarded or unaccounted completed summaries.
    actual_sessions={PurePosixPath(p).name for p in z.namelist() if PurePosixPath(p).name.startswith("paired-") and p.endswith(".json") and not p.endswith(".state.json")}
    require(actual_sessions==used_sessions,"unaccounted paired summaries")
    return {"wire_bytes":sizes,"wire_sha256":hashes,"source_sha256":source,"comparisons":output,"verified_sessions":len(used_sessions),"scope":"authenticated archive reconciliation; not executable replay, resource certification or external generalization"}

def main():
    p=argparse.ArgumentParser();p.add_argument("--group",choices=ARTIFACTS,required=True);p.add_argument("--shard",type=int,default=0);p.add_argument("--shards",type=int,default=1);p.add_argument("--lock",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();require(0<=a.shard<a.shards,"shard")
    a.out.mkdir(parents=True,exist_ok=True)
    result={"status":"INCOMPLETE","group":a.group,"shard":a.shard,"shards":a.shards,"artifacts":{}}
    def save(): (a.out/"audit.json").write_text(json.dumps(result,indent=2)+"\n")
    save()
    try:
        for file,cap,aid,sha in ARTIFACTS[a.group][a.shard::a.shards]:
            key=file+("-"+str(cap) if cap else "")
            path=a.out.parent/(key+".zip")
            with path.open("wb") as f:
                subprocess.run(["gh","api",f"repos/thelabcorner/anvil/actions/artifacts/{aid}/zip"],stdout=f,check=True,timeout=180)
            require(digest(path.read_bytes())==sha,"archive SHA "+key)
            with zipfile.ZipFile(path) as z:
                require(z.testzip() is None,"archive integrity "+key)
                audit=check_archive(z,a.group,file,cap,a.lock.read_bytes())
            result["artifacts"][key]={"id":aid,"archive_sha256":sha,"audit":audit};path.unlink();save()
        require(result["artifacts"],"empty shard")
        result["status"]="COMPLETE";save()
        print(json.dumps(result,sort_keys=True),flush=True)
    except BaseException as e:
        result["failure"]=repr(e);save();raise
if __name__=="__main__":main()
