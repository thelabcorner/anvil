// A112 research-only literal-residue factorization. Distinct experimental format.
// Frozen A102 primitives; no production format or throughput claim.
#define main a102_unused_main
#include "a102_external_slack.cpp"
#undef main

static constexpr uint32_t BLOCK=1u<<20,HISTORY=4u<<20,MAX_MATCH=65536;
static constexpr uint32_t HASH_BITS=18,BUCKETS=1u<<HASH_BITS,NIL=UINT32_MAX;
static uint32_t slot4(const uint8_t* p) {
    uint32_t x=uint32_t(p[0])|(uint32_t(p[1])<<8)|(uint32_t(p[2])<<16)|(uint32_t(p[3])<<24);
    return (x*0x9e3779b1u)>>(32-HASH_BITS);
}
struct Finder {
    const Bytes& d;
    std::vector<std::array<uint32_t,4>> table;
    explicit Finder(const Bytes& src):d(src),table(BUCKETS) {for(auto& b:table)b.fill(NIL);}
    void add(uint32_t pos) {
        if(pos+4>d.size())return;
        auto& b=table[slot4(d.data()+pos)];
        b[3]=b[2];b[2]=b[1];b[1]=b[0];b[0]=pos;
    }
    Match find(uint32_t pos,uint32_t begin,uint32_t end,bool history) const {
        Match best{0,0};
        if(end-pos<8)return best;
        uint32_t maxlen=std::min(MAX_MATCH,end-pos);
        for(uint32_t q:table[slot4(d.data()+pos)]) {
            if(q==NIL||q>=pos||pos-q>HISTORY||(!history&&q<begin))continue;
            if(std::memcmp(d.data()+q,d.data()+pos,4))continue;
            uint32_t len=match_length(d.data()+q,d.data()+pos,maxlen);
            if(len>=8&&(len>best.len||(len==best.len&&pos-q<best.dist)))best={len,pos-q};
            if(best.len==maxlen)break;
        }
        return best;
    }
};
static void remember(std::array<uint32_t,4>& r,uint32_t d){
    size_t i=0;while(i<4&&r[i]!=d)++i;
    i=std::min<size_t>(i,3);
    for(;i>0;--i)r[i]=r[i-1];
    r[0]=d;
}
static void distance_emit(Bytes& dst,std::array<uint32_t,4>& r,uint32_t d){
    auto i=std::find(r.begin(),r.end(),d)-r.begin();
    put_uvar(dst,i<4?uint64_t(i):uint64_t(d)+3);
    remember(r,d);
}
static Bytes model_stream(const Bytes& src,bool literal){
    Bytes best{0};put_uvar(best,src.size());best.insert(best.end(),src.begin(),src.end());
    auto add=[&](Bytes x){if(x.size()<best.size())best=std::move(x);};
    if(src.size()>=16) {
        add(rans_stream_bytes(src,kRans4096,1));
        add(rans_stream_bytes(src,kRans512,2));
        add(rans_stream_bytes(src,kRans256,3));
        if(src.size()>=4096)add(ctx_stream_bytes(src,kRans4096));
    }
    // BWT only on literal residue, never on the duplicated match metadata.
    // Charge the literal codec tag as well as every inner model and index.
    if(literal&&src.size()>=65536) {
        auto x=::encode(src);
        x.insert(x.begin(),255);add(std::move(x));
    }
    return best;
}
static void append_stream(Bytes& dst,const Bytes& src){
    put_uvar(dst,src.size());dst.insert(dst.end(),src.begin(),src.end());
}
static Bytes pull_stream(const uint8_t*& p,const uint8_t* e,size_t limit,bool literal){
    const auto n=get_uvar(p,e);need(n>0&&n<=uint64_t(e-p),"stream extent");
    const uint8_t* end=p+n;Bytes raw;
    if(*p==255){
        need(literal&&n>1,"literal BWT mode");
        const uint8_t* h=p+1;
        need(end-h>=5&&std::memcmp(h,"A102\x01",5)==0,"inner BWT header");
        h+=5;need(get_uvar(h,end)<=limit,"literal BWT raw bound");
        raw=::decode(Bytes(p+1,end));p=end;
    }else{
        need(*p<=3||*p==6,"unexpected entropy mode");
        raw=decode_stream(p,end,limit);
    }
    need(p==end&&raw.size()<=limit,"stream exact consumption");return raw;
}
static Bytes factor(const Bytes& d,bool history){
    need(d.size()>=2&&d.size()<=LIMIT,"source size");
    uint32_t total=static_cast<uint32_t>(d.size());
    Bytes wire{'A','1','1','2',1};put_uvar(wire,total);put_uvar(wire,history?1:0);
    put_uvar(wire,BLOCK);put_uvar(wire,(total+BLOCK-1)/BLOCK);
    Finder mf(d);
    uint64_t nmatch=0,ncopied=0,ncross=0,crossbytes=0,literalbytes=0,commandbytes=0,distancebytes=0;
    uint64_t literalwire=0,commandwire=0,distancewire=0;
    for(uint32_t begin=0;begin<total;begin+=BLOCK){
        uint32_t end=std::min(total,begin+BLOCK),pos=begin,run=0;
        Bytes literals,commands,distances;
        std::array<uint32_t,4> rep{};
        while(pos<end){
            auto m=mf.find(pos,begin,end,history);
            if(!m.len){literals.push_back(d[pos]);mf.add(pos++);++run;continue;}
            put_uvar(commands,run);put_uvar(commands,m.len-3);run=0;
            distance_emit(distances,rep,m.dist);
            ++nmatch;ncopied+=m.len;
            if(pos-m.dist<begin){++ncross;crossbytes+=m.len;}
            for(uint32_t k=0;k<m.len;++k)mf.add(pos+k);
            pos+=m.len;
        }
        put_uvar(commands,run);put_uvar(commands,0);
        auto l=model_stream(literals,true),c=model_stream(commands,false),r=model_stream(distances,false);
        literalbytes+=literals.size();commandbytes+=commands.size();distancebytes+=distances.size();
        literalwire+=l.size();commandwire+=c.size();distancewire+=r.size();
        put_uvar(wire,end-begin);put_u32le(wire,crc32(d.data()+begin,end-begin));
        append_stream(wire,l);append_stream(wire,c);append_stream(wire,r);
    }
    need(ncopied+literalbytes==total,"source partition");
    std::cerr<<"A112_ACCOUNT source_bytes="<<total<<" literal_bytes="<<literalbytes<<" copied_bytes="<<ncopied
        <<" matches="<<nmatch<<" cross_matches="<<ncross<<" cross_copied_bytes="<<crossbytes
        <<" raw_command_bytes="<<commandbytes<<" raw_distance_bytes="<<distancebytes
        <<" literal_wire_bytes="<<literalwire<<" command_wire_bytes="<<commandwire<<" distance_wire_bytes="<<distancewire
        <<" framing_bytes="<<wire.size()-literalwire-commandwire-distancewire<<" complete_wire_bytes="<<wire.size()<<"\n";
    return wire;
}
static Bytes unfactor(const Bytes& wire){
    need(wire.size()>=5&&std::memcmp(wire.data(),"A112\x01",5)==0,"experimental frame magic");
    const uint8_t* p=wire.data()+5;const uint8_t* e=wire.data()+wire.size();
    const auto total=get_uvar(p,e),mode=get_uvar(p,e),cap=get_uvar(p,e),count=get_uvar(p,e);
    need(total>=2&&total<=LIMIT&&mode<=1&&cap==BLOCK&&count==(total+BLOCK-1)/BLOCK,"outer bounds");
    Bytes out(static_cast<size_t>(total));size_t pos=0;
    for(uint64_t i=0;i<count;++i){
        size_t begin=pos;auto raw=get_uvar(p,e);auto crc=get_u32le(p,e);
        need(raw==std::min<uint64_t>(BLOCK,total-pos),"block extent");
        size_t end=pos+static_cast<size_t>(raw);
        auto l=pull_stream(p,e,raw,true);
        auto c=pull_stream(p,e,2*raw+10,false);
        auto r=pull_stream(p,e,raw,false);
        const uint8_t* cp=c.data();const uint8_t* ce=cp+c.size();
        size_t lp=0,rp=0;std::array<uint32_t,4> rep{};
        for(;;){
            auto n=get_uvar(cp,ce),m=get_uvar(cp,ce);
            need(n<=end-pos&&n<=l.size()-lp,"literal extent");
            if(n)std::memcpy(out.data()+pos,l.data()+lp,static_cast<size_t>(n));
            pos+=static_cast<size_t>(n);lp+=static_cast<size_t>(n);
            if(!m){need(pos==end&&cp==ce&&lp==l.size()&&rp==r.size(),"terminal coverage");break;}
            need(m>=5&&m<=MAX_MATCH-3&&m+3<=end-pos,"match extent");
            need(rp<r.size(),"distance exhausted");
            const uint8_t* dp=r.data()+rp;auto code=get_uvar(dp,r.data()+r.size());
            rp=static_cast<size_t>(dp-r.data());
            uint64_t d=code<4?rep[code]:code-3;
            need(d>0&&d<=HISTORY&&d<=pos&&(mode||d<=pos-begin),"distance bound");
            remember(rep,static_cast<uint32_t>(d));
            // Overlap-safe LZ copy; no performance claim for this prototype.
            for(size_t k=0;k<m+3;++k){out[pos]=out[pos-static_cast<size_t>(d)];++pos;}
        }
        need(crc32(out.data()+begin,static_cast<size_t>(raw))==crc,"block checksum");
    }
    need(pos==total&&p==e,"complete frame coverage");return out;
}
int main(int argc,char** argv){
    try{
        need(argc==4||argc==5,"usage: a112 c INPUT OUTPUT local|history; a112 d INPUT OUTPUT");
        std::string mode=argv[1];
        need((mode=="c"&&argc==5)||(mode=="d"&&argc==4),"mode");
        auto data=read_bounded(argv[2],mode=="c"?LIMIT:4*LIMIT);
        if(mode=="c"){
            std::string h=argv[4];need(h=="local"||h=="history","history mode");
            write_checked(argv[3],factor(data,h=="history"));
        }else write_checked(argv[3],unfactor(data));
        return 0;
    }catch(const std::exception& e){std::cerr<<"a112: "<<e.what()<<"\n";return 1;}
}
