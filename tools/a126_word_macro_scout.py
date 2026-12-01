#!/usr/bin/env python3
"""A126 complete-wire lexical macro scout, hosted only; no timing claims."""
import argparse,hashlib,json,os,random,re,shutil,subprocess,sys,time,urllib.request,urllib.parse
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--file",choices=["mr","xml","reymont","samba","npm-lock","llvm-x86","unicode-data","noto-jp"],required=True)
p.add_argument("--build",type=Path,required=True)
p.add_argument("--support",type=Path,required=True)
p.add_argument("--lock",type=Path,required=True)
p.add_argument("--source-lock",type=Path,required=True)
p.add_argument("--out",type=Path,required=True)
p.add_argument("--budget-seconds",type=int,required=True)
a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
work=out.parent/"a126-work";work.mkdir(exist_ok=False)
build=a.build.resolve()
sys.path.insert(0,str(a.support.resolve()/"tools"))
from a70_version_scout import run
from gha_fetch_corpus import SILESIA,SILESIA_BASE,download,extract_single,verify
refs=("brotli-q11-lw30","xz-9e","zstd-19")
# Known prior complete wire lengths, not per-file selection criteria.
PINS={
 "mr":("68637ed52e3e4860174ed2dc0840ac77d5f1a60abbcb13770d5754e3774d53e6",(2823137,2751892,3106737),2618689),
 "xml":("0e82e54e695c1938e4193448022543845b33020c8be6bf3bf3ead2224903e08c",(430568,434892,453209),494128),
 "reymont":("0eac0114a3dfe6e2ee1f345a0f79d653cb26c3bc9f0ed79238af4933422b7578",(1332159,1315592,1348462),1374381),
 "samba":("93ba07bc44d8267789c1d911992f40b089ffa2140b4a160fac11ccae9a40e7b2",(3761899,3739524,3894675),4965718),
 "npm-lock":(None,(51759,52204,52983),60067),
 "llvm-x86":(None,(397113,398360,406854),444055),
 "unicode-data":(None,(200040,182476,215578),293451),
 "noto-jp":(None,(4732589,4611416,4932258),5483289)
}
state={"status":"INCOMPLETE","scope":"WORD_MACRO_FULL_WIRE_SCOUT_NOT_PERFORMANCE_OR_PROMOTION","file":a.file,"arms":{}}
deadline=time.monotonic()+a.budget_seconds
def require(x,msg):
    if not x:raise RuntimeError(msg)
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def save():
    t=out/"state.tmp";t.write_text(json.dumps(state,indent=2)+"\n");os.replace(t,out/"state.json")
def remaining(limit):
    n=min(limit,deadline-time.monotonic()-12);require(n>1,"budget exhausted");return n
def exec126(argv,label,**kw):
    return run([str(x) for x in argv],timeout=remaining(600),evidence_prefix=out/label,**kw)
def decode(exe,wire,dest,h,n,label):
    dest.unlink(missing_ok=True)
    exec126([exe,"d",wire,dest],label)
    require(dest.stat().st_size==n and sha(dest)==h,label+" reconstruction")
    dest.unlink()
def inspect(wire,lane,n):
    # Separate parser of the outer frame; compare actual block byte slices.
    d=wire.read_bytes();p=5
    require(d[:5]==b"A126\x01","outer magic")
    def var():
        nonlocal p
        v=0
        for i in range(5):
            require(p<len(d),"truncated varint")
            x=d[p];p+=1;v|=(x&127)<<(7*i)
            if x<128:
                require((i==0 or x!=0) and v<=0xffffffff,"canonical bounded varint")
                return v
        raise RuntimeError("varint overflow")
    total,cap,mode,count=var(),var(),var(),var()
    require(total==n and cap==1048576 and mode==lane and count==(n+cap-1)//cap,"outer geometry")
    blocks=[];raw_left=n;dict_bytes=inner_bytes=word_blocks=0
    for _ in range(count):
        start=p;raw=var()
        expected=cap-1 if raw_left==cap+1 else min(raw_left,cap)
        require(raw==expected and raw>=2 and p+5<=len(d),"block geometry")
        p+=4;word=d[p];p+=1
        require(word in (0,1) and (lane==2 or lane==word),"block lane")
        word_blocks+=word
        if word:
            length=var();require(0<length<=len(d)-p,"dictionary wire extent")
            dict_bytes+=length;p+=length
        length=var();require(2<=length<=len(d)-p,"inner wire extent")
        inner_bytes+=length;p+=length
        blocks.append((word,d[start:p]));raw_left-=raw
    require(p==len(d) and raw_left==0,"complete outer coverage")
    return blocks,{"word_blocks":word_blocks,"blocks":count,"dictionary_wire_bytes":dict_bytes,"inner_wire_bytes":inner_bytes,
                   "framing_bytes":len(d)-dict_bytes-inner_bytes,"complete_wire_bytes":len(d)}
def codec_arms(src,h,n,label):
    records={};parsed={}
    for index,lane in enumerate(("identity","word","auto")):
        w=work/(label+"-"+lane+".wire")
        r=exec126([build/"a126","c",src,w,lane],label+"-"+lane+"-encode")
        rows=[x for x in r.stderr.decode().splitlines() if x.startswith("A126_ACCOUNT ")]
        require(len(rows)==1,"unique accounting")
        ac={k:int(v) for k,v in (x.split("=",1) for x in rows[0].split()[1:])}
        blocks,account=inspect(w,index,n);parsed[lane]=blocks
        require(ac["source_bytes"]==n and ac["lane"]==index and all(ac[k]==v for k,v in account.items()),"independent framing accounting")
        require(ac["macro_entries"]<=127*ac["word_blocks"] and ac["substitutions"]<=n and ac["escaped_bytes"]<=n and ac["transformed_bytes"]<=2*n,"transform accounting")
        rec={"wire_bytes":w.stat().st_size,"wire_sha256":sha(w),"accounting":ac}
        records[lane]=rec
        if label=="corpus":state["arms"][lane]=rec;save()
        decode(build/"a126",w,work/"decoded.tmp",h,n,label+"-"+lane+"-decode")
        rec["roundtrip_sha256"]=h
        bad=work/"truncated.wire";bad.write_bytes(w.read_bytes()[:-1]);dest=work/"truncated.decoded"
        exec126([build/"a126","d",bad,dest],label+"-"+lane+"-truncation",expect_failure=True)
        require(not dest.exists() and not Path(str(dest)+".a102-part").exists(),"truncation publication")
        bad.unlink();w.unlink();rec["scoped_truncation_pass"]=True
        if label=="corpus":save()
    require(len(parsed["identity"])==len(parsed["word"])==len(parsed["auto"]),"matched block coverage")
    for left,right,chosen in zip(parsed["identity"],parsed["word"],parsed["auto"]):
        expected=right if len(right[1])<len(left[1]) else left
        require(chosen==expected,"actual auto block not exact minimum")
    require(records["auto"]["wire_bytes"]<=min(records["identity"]["wire_bytes"],records["word"]["wire_bytes"]),"auto full wire minimum")
    return records
save()
try:
    lock=json.loads(a.lock.read_bytes())
    require(lock["schema"]==2 and lock["required_references"]==list(refs),"frozen lock")
    state["reference_lock_sha256"]=sha(a.lock)
    for k in ("XZ_OPT","XZ_DEFAULTS","ZSTD_CLEVEL","ZSTD_NBTHREADS"):os.environ.pop(k,None)
    exes={refs[0]:build/"brotli_lw",refs[1]:Path(shutil.which("xz")).resolve(),refs[2]:Path(shutil.which("zstd")).resolve()}
    bv=exec126(["dpkg-query","-W","-f=${Version}","libbrotli-dev"],"brotli-version").stdout.decode().strip()
    xv=exec126([exes[refs[1]],"--version"],"xz-version").stdout.decode().strip()
    zv=exec126([exes[refs[2]],"--version"],"zstd-version").stdout.decode().strip()
    require(bv==lock["references"][refs[0]]["version"] and xv.splitlines()[0]=="xz (XZ Utils) "+lock["references"][refs[1]]["version"] and re.search(r"\bv"+re.escape(lock["references"][refs[2]]["version"])+r"\b",zv),"reference versions")
    state["reference_versions"]={refs[0]:bv,refs[1]:xv,refs[2]:zv};save()
    rng=random.Random(41246)
    seed=b"repeated_macro repeated_macro LATIN CAPITAL LETTER;"+bytes(range(128,256))
    fixtures=[("two",b"AB"),("high-bytes",bytes(range(256))*19),("words",b"word123 word123 a_b4 a_b4 "+b"Z"*65+b"\x80\xff"),
              ("random",rng.randbytes(65537)),("tail",(seed*((1048577+len(seed)-1)//len(seed)))[:1048577])]
    state["fixtures"]=[]
    for name,data in fixtures:
        src=work/"fixture.raw";src.write_bytes(data)
        h=sha(src);recs=codec_arms(src,h,len(data),"fixture-"+name)
        state["fixtures"].append({"fixture":name,"source_bytes":len(data),"source_sha256":h,"arms":recs});save()
        src.unlink()
    src=work/"source.raw"
    external=a.file not in SILESIA
    if external:
        manifest=json.loads(a.source_lock.read_bytes());require(manifest["schema"]==1,"source manifest")
        entry=manifest["inputs"][a.file];size=entry["bytes"]
        def fetch(path,blob,limit,exact=None):
            require(re.fullmatch("[0-9a-f]{40}",entry["commit"]) and re.fullmatch("[0-9a-f]{40}",blob),"immutable blob")
            url="https://raw.githubusercontent.com/"+entry["repository"]+"/"+entry["commit"]+"/"+urllib.parse.quote(path,safe="/")
            errors=[]
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(url,timeout=remaining(120)) as response:data=response.read(limit+1)
                    break
                except (OSError,TimeoutError) as exc:
                    errors.append(repr(exc));state["acquisition_errors"]=errors;save()
                    if attempt==2:raise
                    time.sleep(attempt+1)
            require(len(data)<=limit and (exact is None or len(data)==exact),"source size "+path)
            require(hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()==blob,"Git blob identity "+path)
            return data
        license_data=fetch(entry["license_path"],entry["license_blob"],1048576)
        (out/"upstream-license.txt").write_bytes(license_data)
        src.write_bytes(fetch(entry["path"],entry["blob"],size,size))
        state["source_provenance"]=entry;state["source_lock_sha256"]=sha(a.source_lock)
    else:
        size,md5=SILESIA[a.file];archive=work/"source.zip"
        download(SILESIA_BASE.format(name=a.file),archive);extract_single(archive,a.file,src);verify(src,size,md5);archive.unlink()
        require(sha(src)==PINS[a.file][0],"canonical source SHA")
        state["source_md5"]=md5
    h=sha(src);require(src.stat().st_size==size,"source extent")
    state.update(source_sha256=h,source_bytes=size,source_and_wire_retention="ephemeral hosted files only");save()
    state["references"]={}
    def ref_command(name,phase,inp,dst):
        spec=lock["references"][name][phase];values={"{input}":str(inp),"{output}":str(dst),"{original_bytes}":str(size)}
        return ["bash","-c",'exec "$@" > "$0"',str(dst) if name=="xz-9e" else "/dev/null",str(exes[name]),*[values.get(x,x) for x in spec[1:]]]
    for ref,expected in zip(refs,PINS[a.file][1]):
        w=work/(ref+".wire");d=work/"reference.decoded"
        exec126(ref_command(ref,"encode",src,w),ref+"-encode")
        require(w.stat().st_size==expected,"prior reference wire length "+ref)
        state["references"][ref]={"wire_bytes":w.stat().st_size,"wire_sha256":sha(w)};save()
        exec126(ref_command(ref,"decode",w,d),ref+"-decode")
        require(d.stat().st_size==size and sha(d)==h,"reference reconstruction "+ref)
        state["references"][ref]["roundtrip_sha256"]=h;save()
        d.unlink();w.unlink()
    floor=min(v["wire_bytes"] for v in state["references"].values());state["reference_floor_bytes"]=floor
    w=work/"control.wire"
    exec126([build/"a113","c",src,w,"1048576","65536"],"control-encode")
    require(w.stat().st_size==PINS[a.file][2],"prior A113 control wire length")
    state["control"]={"wire_bytes":w.stat().st_size,"wire_sha256":sha(w)};save()
    decode(build/"a113",w,work/"decoded.tmp",h,size,"control-decode")
    state["control"]["roundtrip_sha256"]=h;w.unlink();save()
    recs=codec_arms(src,h,size,"corpus")
    for lane,v in recs.items():
        v["delta_to_control"]=v["wire_bytes"]-state["control"]["wire_bytes"]
        v["delta_to_identity"]=v["wire_bytes"]-recs["identity"]["wire_bytes"]
        v["reference_deltas"]={k:v["wire_bytes"]-x["wire_bytes"] for k,x in state["references"].items()}
        v["byte_feasible"]=v["wire_bytes"]<=floor
    state["arms"]=recs
    state["ruling"]="WORD_TRANSFORM_BYTE_WITNESS_ONLY" if recs["auto"]["byte_feasible"] and recs["auto"]["delta_to_control"]<0 and recs["auto"]["accounting"]["word_blocks"] else "NO_NEW_BYTE_FEASIBLE_WITNESS"
    src.unlink();state["status"]="COMPLETE";save()
    print(json.dumps({k:v for k,v in state.items() if k!="fixtures"},sort_keys=True),flush=True)
except BaseException as ex:
    state["failure"]=repr(ex);save();raise
