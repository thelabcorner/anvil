// A122: joint direct byte + singleton/extended-run symbol (512 symbols).
// Exact experimental frame, same BWT geometry as A118. No production claim.
#define main a102_unused_main
#include "a102_external_slack.cpp"
#undef main
static constexpr uint32_t CAP=1048576;
static constexpr uint32_t R16=16384,R64=65536;
static bool region_allowed(uint64_t n){return n==0||n==R16||n==R64;}
static bool cap_allowed(uint64_t n){return n==CAP||n==LIMIT;}
static size_t block_length(size_t rem,size_t cap){
    need(rem>=2,"singleton block");return rem==cap+1?cap-1:std::min(rem,cap);
}
static Bytes region_stream(const Bytes& src){
    Bytes best{0};put_uvar(best,src.size());best.insert(best.end(),src.begin(),src.end());
    auto add=[&](Bytes x){if(x.size()<best.size())best=std::move(x);};
    if(src.size()>=16){
        add(rans_stream_bytes(src,kRans4096,1));
        add(rans_stream_bytes(src,kRans512,2));
        add(rans_stream_bytes(src,kRans256,3));
        if(src.size()>=4096)add(ctx_stream_bytes(src,kRans4096));
    }
    return best;
}
static void put_stream(Bytes& out,const Bytes& stream){
    put_uvar(out,stream.size());out.insert(out.end(),stream.begin(),stream.end());
}
static Bytes pull_region(const uint8_t*& p,const uint8_t* e,size_t max_n){
    auto len=get_uvar(p,e);need(len>0&&len<=static_cast<uint64_t>(e-p),"region extent");
    auto end=p+len;need(*p<=3||*p==6,"region mode");
    auto raw=decode_stream(p,end,max_n);need(p==end,"region trailing bytes");return raw;
}


static constexpr uint32_t ALPH122=512,TOT122=4096,L122=1u<<23;
using Tokens122=std::vector<uint16_t>;
struct Model122 {
    std::array<uint16_t,ALPH122> freq{},start{};
};
struct Models122 {
    std::array<uint8_t,256> map{};
    std::array<Model122,12> models{};
    uint8_t groups=1;
};
static Model122 normalize122(const std::array<uint32_t,ALPH122>& counts){
    uint64_t n=0;for(auto x:counts)n+=x;
    need(n>0,"empty model");
    Model122 m;uint32_t sum=0;
    for(unsigned s=0;s<ALPH122;++s)if(counts[s]){
        uint32_t f=std::max<uint32_t>(1,static_cast<uint32_t>(uint64_t(counts[s])*TOT122/n));
        m.freq[s]=static_cast<uint16_t>(f);sum+=f;
    }
    while(sum!=TOT122){
        bool add=sum<TOT122;int chosen=-1;int64_t best=INT64_MIN;
        for(unsigned s=0;s<ALPH122;++s)if(add?counts[s]>0:m.freq[s]>1){
            int64_t error=int64_t(counts[s])*TOT122-int64_t(m.freq[s])*static_cast<int64_t>(n);
            int64_t score=add?error:-error;
            if(score>best){best=score;chosen=static_cast<int>(s);}
        }
        need(chosen>=0,"normalization");
        if(add){++m.freq[chosen];++sum;}else{--m.freq[chosen];--sum;}
    }
    uint32_t st=0;for(unsigned s=0;s<ALPH122;++s){m.start[s]=static_cast<uint16_t>(st);st+=m.freq[s];}
    need(st==TOT122,"model total");return m;
}
static Models122 make_models122(const Tokens122& src,const Bytes& heads,bool contextual){
    Models122 m;
    if(contextual){
        auto old=build_ctx_model(heads,TOT122);
        m.groups=old.K;m.map=old.map;
        need(m.groups>=1&&m.groups<=12,"context count");
    }
    std::array<std::array<uint32_t,ALPH122>,12> counts{};
    uint8_t prev=0;
    for(uint16_t s:src){++counts[m.map[prev]][s];prev=static_cast<uint8_t>(s);}
    for(unsigned g=0;g<m.groups;++g)m.models[g]=normalize122(counts[g]);
    return m;
}
static Bytes rans122(const Tokens122& src,const Models122& m,unsigned lanes){
    std::array<uint32_t,4> x{L122,L122,L122,L122};Bytes renorm;
    for(size_t i=src.size();i-->0;){
        auto s=src[i];uint8_t prev=i?static_cast<uint8_t>(src[i-1]):0;
        const auto& t=m.models[m.map[prev]];
        uint32_t f=t.freq[s],st=t.start[s];need(f>0,"missing frequency");
        uint32_t& v=x[i&(lanes-1)];
        uint32_t xmax=((L122>>12)<<8)*f;
        while(v>=xmax){renorm.push_back(static_cast<uint8_t>(v));v>>=8;}
        v=((v/f)<<12)+(v%f)+st;
    }
    Bytes out;for(unsigned k=0;k<lanes;++k)put_u32le(out,x[k]);
    out.insert(out.end(),renorm.rbegin(),renorm.rend());return out;
}
static Bytes raw122(const Tokens122& src){
    Bytes out{0};uint32_t bits=0;unsigned have=0;
    for(uint16_t s:src){
        bits|=uint32_t(s)<<have;have+=9;
        while(have>=8){out.push_back(static_cast<uint8_t>(bits));bits>>=8;have-=8;}
    }
    if(have)out.push_back(static_cast<uint8_t>(bits));
    return out;
}
static Bytes entropy122(const Tokens122& src,const Bytes& heads,unsigned lanes,bool context){
    auto m=make_models122(src,heads,context);
    Bytes out{static_cast<uint8_t>(context?2:1)};
    if(context){out.push_back(m.groups);out.insert(out.end(),m.map.begin(),m.map.end());}
    for(unsigned g=0;g<m.groups;++g){
        const auto& t=m.models[g];uint32_t nz=0;
        for(auto f:t.freq)nz+=f!=0;
        put_uvar(out,nz);
        for(unsigned s=0;s<ALPH122;++s)if(t.freq[s]){put_uvar(out,s);put_uvar(out,t.freq[s]);}
    }
    auto payload=rans122(src,m,lanes);out.insert(out.end(),payload.begin(),payload.end());
    return out;
}
static Bytes select122(const Tokens122& src,const Bytes& heads,unsigned lanes){
    auto best=raw122(src);
    auto add=[&](Bytes x){if(x.size()<best.size())best=std::move(x);};
    if(src.size()>=16)add(entropy122(src,heads,lanes,false));
    if(src.size()>=4096)add(entropy122(src,heads,lanes,true));
    return best;
}
static Tokens122 decode_joint122(const Bytes& wire,size_t n,unsigned lanes){
    need(!wire.empty()&&n>0&&n<=R64,"joint stream bounds");
    const uint8_t* p=wire.data()+1;const uint8_t* e=wire.data()+wire.size();
    unsigned mode=wire[0];Tokens122 out;out.reserve(n);
    if(mode==0){
        need(static_cast<size_t>(e-p)==(9*n+7)/8,"raw extent");
        uint32_t bits=0;unsigned have=0;
        for(size_t i=0;i<n;++i){
            while(have<9){need(p<e,"raw bits");bits|=uint32_t(*p++)<<have;have+=8;}
            out.push_back(static_cast<uint16_t>(bits&511));bits>>=9;have-=9;
        }
        need(p==e&&bits==0,"raw padding");return out;
    }
    need(mode==1||mode==2,"joint mode");
    Models122 m;
    if(mode==2){
        need(e-p>=257,"context map");m.groups=*p++;
        need(m.groups>=1&&m.groups<=12,"context groups");
        for(auto& v:m.map){v=*p++;need(v<m.groups,"context map");}
    }
    std::array<std::vector<uint16_t>,12> slots;
    for(unsigned g=0;g<m.groups;++g){
        auto nz=get_uvar(p,e);need(nz>0&&nz<=ALPH122,"model symbols");
        auto& t=m.models[g];uint32_t sum=0;
        for(uint64_t j=0;j<nz;++j){
            auto s=get_uvar(p,e),f=get_uvar(p,e);
            need(s<ALPH122&&f>0&&f<=TOT122-sum&&!t.freq[s],"model entry");
            t.freq[s]=static_cast<uint16_t>(f);sum+=static_cast<uint32_t>(f);
        }
        need(sum==TOT122,"frequency total");
        slots[g].resize(TOT122);
        uint32_t st=0;
        for(unsigned s=0;s<ALPH122;++s){
            t.start[s]=static_cast<uint16_t>(st);
            std::fill_n(slots[g].begin()+st,t.freq[s],static_cast<uint16_t>(s));st+=t.freq[s];
        }
    }
    std::array<uint32_t,4> x{};
    for(unsigned k=0;k<lanes;++k){x[k]=get_u32le(p,e);need(x[k]>=L122&&x[k]<L122*256u,"initial state");}
    uint8_t prev=0;
    for(size_t i=0;i<n;++i){
        auto g=m.map[prev];const auto& t=m.models[g];auto& v=x[i&(lanes-1)];
        uint32_t slot=v&(TOT122-1);uint16_t s=slots[g][slot];
        v=uint32_t(t.freq[s])*(v>>12)+slot-t.start[s];
        while(v<L122){need(p<e,"renorm");v=(v<<8)|*p++;}
        out.push_back(s);prev=static_cast<uint8_t>(s);
    }
    need(p==e,"joint trailing bytes");
    for(unsigned k=0;k<lanes;++k)need(x[k]==L122,"terminal state");
    return out;
}
struct Counts122 {
    uint64_t runs=0,long_runs=0,regions=0,joint_bytes=0,length_bytes=0,length_raw=0;
    std::array<uint64_t,3> modes{};
};
static void block122(const Bytes& src,unsigned lanes,Bytes& out,Counts122& stats){
    size_t n=src.size();need(n>=2&&n<=CAP,"block size");
    Bytes bwt(n);int32_t rate=bwt_aux_rate_for_size(static_cast<int32_t>(n),1024);
    std::vector<int32_t> indexes(1+(n-1)/rate);
    {std::vector<int32_t> tmp(n);need(libsais_bwt_aux(src.data(),bwt.data(),tmp.data(),static_cast<int32_t>(n),0,nullptr,rate,indexes.data())==0,"BWT");}
    uint32_t nruns=1;for(size_t i=1;i<n;++i)nruns+=bwt[i]!=bwt[i-1];
    put_uvar(out,n);put_u32le(out,crc32(src.data(),n));put_uvar(out,rate);put_uvar(out,indexes.size());
    for(auto i:indexes){need(i>=1&&static_cast<size_t>(i)<=n,"aux index");put_u32le(out,i);}
    put_uvar(out,nruns);put_uvar(out,(nruns+R64-1)/R64);
    size_t pos=0,emitted=0;
    while(pos<n){
        Tokens122 tokens;Bytes heads,lengths;tokens.reserve(R64);heads.reserve(R64);
        while(pos<n&&tokens.size()<R64){
            uint8_t h=bwt[pos];size_t end=pos+1;while(end<n&&bwt[end]==h)++end;
            size_t len=end-pos;heads.push_back(h);tokens.push_back(static_cast<uint16_t>(h|(len>1?256:0)));
            if(len>1){put_uvar(lengths,len-2);++stats.long_runs;}
            pos=end;
        }
        auto joint=select122(tokens,heads,lanes),ls=region_stream(lengths);
        put_stream(out,joint);put_stream(out,ls);
        ++stats.modes[joint[0]];++stats.regions;stats.joint_bytes+=joint.size();stats.length_bytes+=ls.size();
        stats.length_raw+=lengths.size();stats.runs+=tokens.size();emitted+=tokens.size();
    }
    need(emitted==nruns&&pos==n,"run coverage");
}
static Bytes encode122(const Bytes& src,unsigned lanes){
    need(src.size()>=2&&src.size()<=LIMIT&&(lanes==1||lanes==4),"frame inputs");
    Bytes out{'A','1','2','2',1};put_uvar(out,src.size());put_uvar(out,CAP);put_uvar(out,R64);put_uvar(out,lanes);
    put_uvar(out,(src.size()+CAP-1)/CAP);Counts122 stats;
    for(size_t pos=0;pos<src.size();){
        auto n=block_length(src.size()-pos,CAP);
        block122(Bytes(src.begin()+pos,src.begin()+pos+n),lanes,out,stats);pos+=n;
    }
    std::cerr<<"A122_ACCOUNT source_bytes="<<src.size()<<" lanes="<<lanes<<" maximal_runs="<<stats.runs
        <<" long_runs="<<stats.long_runs<<" regions="<<stats.regions<<" raw_regions="<<stats.modes[0]
        <<" static_regions="<<stats.modes[1]<<" context_regions="<<stats.modes[2]<<" raw_exception_bytes="<<stats.length_raw
        <<" joint_wire_bytes="<<stats.joint_bytes<<" exception_wire_bytes="<<stats.length_bytes
        <<" framing_bytes="<<out.size()-stats.joint_bytes-stats.length_bytes<<" complete_wire_bytes="<<out.size()<<"\n";
    return out;
}
static Bytes decode122(const Bytes& wire){
    need(wire.size()>=5&&std::memcmp(wire.data(),"A122\x01",5)==0,"magic");
    const uint8_t* p=wire.data()+5;const uint8_t* e=wire.data()+wire.size();
    auto total=get_uvar(p,e),cap=get_uvar(p,e),region=get_uvar(p,e),lanes=get_uvar(p,e),blocks=get_uvar(p,e);
    need(total>=2&&total<=LIMIT&&cap==CAP&&region==R64&&(lanes==1||lanes==4)&&blocks==(total+CAP-1)/CAP,"header");
    Bytes out;out.reserve(static_cast<size_t>(total));
    for(uint64_t b=0;b<blocks;++b){
        auto raw=get_uvar(p,e);need(raw==block_length(static_cast<size_t>(total)-out.size(),CAP),"block extent");size_t n=static_cast<size_t>(raw);
        auto crc=get_u32le(p,e);auto rate=get_uvar(p,e),count=get_uvar(p,e);
        need(rate>=2&&rate<=n&&!(rate&(rate-1))&&count==1+(n-1)/rate&&count<=static_cast<uint64_t>(e-p)/4,"aux");
        std::vector<int32_t> indexes(static_cast<size_t>(count));
        for(auto& i:indexes){auto v=get_u32le(p,e);need(v>=1&&v<=n,"aux index");i=static_cast<int32_t>(v);}
        auto nruns=get_uvar(p,e),nr=get_uvar(p,e);need(nruns>0&&nruns<=n&&nr==(nruns+R64-1)/R64,"run counts");
        Bytes bwt(n);size_t pos=0,done=0;uint8_t prev=0;
        for(uint64_t j=0;j<nr;++j){
            size_t expected=static_cast<size_t>(std::min<uint64_t>(R64,nruns-done));
            auto len=get_uvar(p,e);need(len>0&&len<=static_cast<uint64_t>(e-p)&&len<=1+(9*expected+7)/8,"joint extent");
            auto t=decode_joint122(Bytes(p,p+len),expected,static_cast<unsigned>(lanes));p+=len;
            auto lengths=pull_region(p,e,n);size_t lp=0;
            for(uint16_t token:t){
                uint8_t h=static_cast<uint8_t>(token);need(!done||h!=prev,"nonmaximal run");
                size_t run=1;
                need(pos<n,"run position");
                if(token&256){auto x=read_varint_bytes(lengths,lp);need(n-pos>=2&&x<=n-pos-2,"extended run");run=static_cast<size_t>(x)+2;}
                std::memset(bwt.data()+pos,h,run);pos+=run;++done;prev=h;
            }
            need(lp==lengths.size(),"exception coverage");
        }
        need(pos==n&&done==nruns,"block coverage");
        std::vector<int32_t> tmp(n+1);
        need(libsais_unbwt_aux(bwt.data(),bwt.data(),tmp.data(),static_cast<int32_t>(n),nullptr,static_cast<int32_t>(rate),indexes.data())==0,"inverse BWT");
        need(crc32(bwt.data(),n)==crc,"checksum");out.insert(out.end(),bwt.begin(),bwt.end());
    }
    need(out.size()==total&&p==e,"frame coverage");return out;
}
int main(int argc,char** argv){
    try{
        need(argc==4||argc==5,"usage: a122 c INPUT OUTPUT 1|4 | a122 d INPUT OUTPUT");
        std::string mode=argv[1];need((mode=="c"&&argc==5)||(mode=="d"&&argc==4),"mode");
        auto data=read_bounded(argv[2],mode=="c"?LIMIT:4*LIMIT);
        if(mode=="c"){
            std::string l=argv[4];need(l=="1"||l=="4","lanes");
            write_checked(argv[3],encode122(data,l=="1"?1:4));
        }else write_checked(argv[3],decode122(data));
        return 0;
    }catch(const std::exception& e){std::cerr<<"a122: "<<e.what()<<"\n";return 1;}
}
