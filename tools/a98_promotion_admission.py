#!/usr/bin/env python3
"""A98: conservative declaration admission for a future all-axis evidence audit.

This validates a one-input, one-job manifest against a separately committed
reference lock. It never authenticates raw artifacts or certifies Pareto.
A positive status only permits independent artifact reconciliation.
"""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

REFS=("brotli-q11-lw30","xz-9e","zstd-19")
PHASES=("encode","decode")
GATES=("roundtrip","malformed_input","wire_compatibility","streaming")
SHA=re.compile(r"[0-9a-f]{64}")
GIT=re.compile(r"[0-9a-f]{40}")
POSITIVE="DECLARED_SCOPE_ELIGIBLE_FOR_INDEPENDENT_AUDIT"
REJECTED="DECLARED_REGRESSION_OR_HARD_FAIL"
INCOMPLETE="INCOMPLETE_OR_INCONCLUSIVE"
INVALID="INVALID_EVIDENCE_CONTRACT"

def require(ok,msg):
    if not ok: raise ValueError(msg)

def mapping(v,label):
    require(isinstance(v,dict),label+" must be an object")
    return v

def integer(v,label):
    require(type(v) is int and v>0,label+" must be a positive integer")
    return v

def hashval(v,label):
    require(isinstance(v,str) and SHA.fullmatch(v) is not None,label+" must be a lowercase SHA-256")
    return v

def token(v,label):
    require(isinstance(v,str) and bool(v.strip()),label+" must be nonempty text")
    return v

def ci(v,label):
    require(isinstance(v,list) and len(v)==2 and all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in v),label+" invalid time ratio CI")
    require(v[0]<=v[1],label+" reversed CI")
    return v

def strict_lock(lock):
    mapping(lock,"lock")
    require(type(lock.get("schema")) is int and lock["schema"]==2,"lock schema")
    require(lock.get("required_references")==list(REFS),"reference lock must include all three frozen modes in order")
    refs=mapping(lock.get("references"),"lock references")
    require(set(refs)==set(REFS),"lock reference coverage")
    for name,r in refs.items():
        mapping(r,name)
        token(r.get("version"),name+" version")
        for phase in PHASES:
            cmd=r.get(phase)
            require(isinstance(cmd,list) and cmd and all(isinstance(x,str) and x for x in cmd),name+" "+phase+" command")
            require("{input}" in cmd,name+" input placeholder")
    require(refs["brotli-q11-lw30"].get("helper_commit")=="2c5eeb9e570b1e1162cbff98d29e0a978edeca92","Brotli helper source")
    require(refs["brotli-q11-lw30"].get("helper_blob")=="c9a55893b827f6f45e6855a79514a91e0787346d","Brotli helper blob")
    return refs

def audit(manifest,lock,lock_sha):
    """All results are declarative only. Missing or malformed data fail closed."""
    try:
        specs=strict_lock(lock)
        hashval(lock_sha,"external lock")
        m=mapping(manifest,"manifest")
        require(type(m.get("schema")) is int and m["schema"]==2,"manifest schema")
        require(m.get("reference_lock_sha256")==lock_sha,"external lock commitment mismatch")
        s=mapping(m.get("scope"),"scope")
        for key in ("run_id","run_attempt","job_id","input_bytes"):
            integer(s.get(key),"scope "+key)
        src=hashval(s.get("input_sha256"),"source identity")
        token(s.get("file"),"scope file")
        require(isinstance(s.get("candidate_commit"),str) and GIT.fullmatch(s["candidate_commit"]) is not None,"candidate source commit")
        hashval(s.get("runner_provenance_sha256"),"runner provenance")
        hashval(s.get("benchmark_protocol_sha256"),"benchmark protocol")
        identity={k:s[k] for k in ("run_id","run_attempt","job_id","input_sha256")}
        arms=mapping(m.get("arms"),"arms")
        require(set(arms)=={"candidate",*REFS},"missing/extra arm")
        pairs=mapping(m.get("paired"),"paired")
        require(set(pairs)==set(REFS),"missing/extra paired reference")
        for name,arm in arms.items():
            mapping(arm,name)
            require(arm.get("identity")==identity,name+" not same exact job/source")
            require(arm.get("codec")==("anvil" if name=="candidate" else name),name+" codec identity mismatch")
            if name=="candidate":
                require(arm.get("source_commit")==s["candidate_commit"],"candidate source mismatch")
                token(arm.get("operating_point"),"candidate operating point")
            else:
                require(arm.get("reference_spec")==specs[name],name+" frozen version/command mismatch")
        findings=[]
        for name in REFS:
            c,r=arms["candidate"],arms[name]
            missing=[];regressed=[];improved=[]
            def evidence(fn):
                try: return fn()
                except (ValueError,TypeError,KeyError,OverflowError) as e:
                    missing.append(str(e));return None
            for label,arm in (("candidate",c),(name,r)):
                for field in ("wire_sha256","encoder_binary_sha256","decoder_binary_sha256","build_provenance_sha256","decoder_distribution_manifest_sha256","command_evidence_sha256"):
                    evidence(lambda a=arm,f=field,l=label:hashval(a.get(f),l+" "+f))
                if arm.get("decoded_sha256")!=src:
                    if arm.get("decoded_sha256") is None: missing.append(label+" missing decoded identity")
                    else: regressed.append(label+" decoded bytes mismatch")
                if arm.get("decoder_footprint_includes_dependencies") is not True:
                    missing.append(label+" uncharged decoder dependencies/assets")
                gates=evidence(lambda:mapping(arm.get("hard_gates"),label+" hard gates"))
                if gates is not None:
                    for gate in GATES:
                        rec=evidence(lambda g=gate:mapping(gates.get(g),label+" "+g))
                        if rec is None:continue
                        if rec.get("status")=="fail":regressed.append(label+" "+gate+" failed")
                        elif rec.get("status")!="pass":missing.append(label+" "+gate+" unverified")
                        evidence(lambda:hashval(rec.get("evidence_sha256"),label+" "+gate+" evidence"))
                cap=evidence(lambda:mapping(arm.get("capabilities"),label+" capabilities"))
                if cap is not None:
                    evidence(lambda:hashval(cap.get("evidence_sha256"),label+" capability evidence"))
                    for f in ("streaming","random_access"):
                        if type(cap.get(f)) is not bool:missing.append(label+" "+f+" unknown")
            for field in ("complete_wire_bytes","decoder_distribution_bytes"):
                cv=evidence(lambda:integer(c.get(field),"candidate "+field))
                rv=evidence(lambda:integer(r.get(field),name+" "+field))
                if cv is not None and rv is not None:
                    if cv>rv:regressed.append(field)
                    elif cv<rv:improved.append(field)
            for f in ("streaming","random_access"):
                cc,rc=c.get("capabilities"),r.get("capabilities")
                if isinstance(cc,dict) and isinstance(rc,dict):
                    if cc.get(f) is False and rc.get(f) is True:regressed.append(f+" capability lost")
                    elif cc.get(f) is True and rc.get(f) is False:improved.append(f)
            def rss(arm,phase,label):
                rec=mapping(mapping(arm.get("rss"),label+" rss").get(phase),label+" "+phase+" rss")
                require(rec.get("identity")==identity,label+" "+phase+" RSS job/source mismatch")
                hashval(rec.get("raw_evidence_sha256"),label+" "+phase+" RSS evidence")
                samples=rec.get("peak_samples_bytes")
                require(isinstance(samples,list) and len(samples)>=3,label+" "+phase+" needs >=3 independent process peaks")
                for v in samples:integer(v,label+" "+phase+" peak")
                return samples
            for phase in PHASES:
                cs=evidence(lambda:rss(c,phase,"candidate"));rs=evidence(lambda:rss(r,phase,name))
                if cs is not None and rs is not None:
                    if min(cs)>max(rs):regressed.append(phase+" peak RSS")
                    elif max(cs)<=min(rs):
                        if max(cs)<min(rs):improved.append(phase+" peak RSS")
                    else:missing.append(phase+" peak RSS overlap")
            pair=mapping(pairs[name],name+" paired")
            require(set(pair)==set(PHASES),name+" paired phase coverage")
            def timing(phase):
                t=mapping(pair[phase],name+" "+phase)
                require(t.get("identity")==identity,name+" "+phase+" timing job/source mismatch")
                expect_c=c.get("wire_sha256") if phase=="encode" else src
                expect_r=r.get("wire_sha256") if phase=="encode" else src
                require(t.get("candidate_output_sha256")==hashval(expect_c,"candidate expected output") and t.get("reference_output_sha256")==hashval(expect_r,"reference expected output"),name+" "+phase+" output identity")
                if phase=="decode":
                    require(t.get("candidate_input_sha256")==c.get("wire_sha256") and t.get("reference_input_sha256")==r.get("wire_sha256"),name+" decode wire identity")
                else:
                    require(t.get("candidate_input_sha256")==src and t.get("reference_input_sha256")==src,name+" encode input identity")
                require(t.get("timing_valid") is True,name+" "+phase+" timing invalid")
                require(type(t.get("raw_pairs")) is int and t["raw_pairs"] in (9,13),name+" "+phase+" requires 9 or 13 pairs")
                h=[hashval(t.get("raw_evidence_sha256"),name+" "+phase+" evidence")]
                for side in ("null_pre","null_post"):
                    n=mapping(t.get(side),name+" "+phase+" "+side)
                    require(n.get("identity")==identity and n.get("timing_valid") is True,name+" "+phase+" invalid null identity/timing")
                    require(type(n.get("raw_pairs")) is int and n["raw_pairs"]==t["raw_pairs"],name+" "+phase+" incomplete null")
                    h.append(hashval(n.get("raw_evidence_sha256"),name+" "+phase+" "+side+" evidence"))
                    lo,hi=ci(n.get("ci95"),side)
                    require(lo<=1<=hi,name+" "+phase+" "+side+" does not span 1")
                require(len(set(h))==3,name+" "+phase+" reused comparison/null artifact")
                return ci(t.get("ci95"),name+" "+phase)
            for phase in PHASES:
                bounds=evidence(lambda:timing(phase))
                if bounds is not None:
                    if bounds[0]>1:regressed.append(phase+" elapsed time")
                    elif bounds[1]<=1:
                        if bounds[1]<1:improved.append(phase+" elapsed time")
                    else:missing.append(phase+" time CI crosses 1")
            status=REJECTED if regressed else INCOMPLETE if missing else POSITIVE if improved else "NO_DECLARED_STRICT_GAIN"
            findings.append({"reference":name,"status":status,"regressions":regressed,"missing":missing,"improvements":improved})
        status=POSITIVE if all(x["status"]==POSITIVE for x in findings) else REJECTED if any(x["status"]==REJECTED for x in findings) else INCOMPLETE
        return {"status":status,"per_reference":findings,"scope":s,"reference_lock_sha256":lock_sha,
                "claim_limit":"DECLARATIONS ONLY: no artifact authentication, no all-axis Pareto certification, no holdout or broader reference-front claim"}
    except (ValueError,TypeError,KeyError,OverflowError) as e:
        return {"status":INVALID,"error":str(e),"claim_limit":"No positive claim"}

def main():
    p=argparse.ArgumentParser();p.add_argument("manifest",type=Path);p.add_argument("--reference-lock",type=Path,required=True);p.add_argument("--reference-lock-sha256",required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    try:
        data=a.reference_lock.read_bytes()
        require(hashlib.sha256(data).hexdigest()==a.reference_lock_sha256,"external lock SHA-256 differs")
        result=audit(json.loads(a.manifest.read_bytes()),json.loads(data),a.reference_lock_sha256)
    except (OSError,ValueError,TypeError,UnicodeError) as e:result={"status":INVALID,"error":str(e)}
    a.out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,sort_keys=True))
    return 0 if result["status"]==POSITIVE else 2 if result["status"]==INVALID else 1
if __name__=="__main__":raise SystemExit(main())
