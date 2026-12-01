// A118: exactly one head and one length per maximal BWT run.
// Experimental valid-input byte scout. No production or throughput claims.
// Both lanes preserve the frozen A113 block geometry and entropy primitives.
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

enum HeadMode:uint8_t {Direct=0,Rank=1};
struct Mtf {
    std::array<uint8_t,256> list{},pos{};
    Mtf(){for(unsigned i=0;i<256;++i)list[i]=pos[i]=static_cast<uint8_t>(i);}
    uint8_t take(uint8_t rank){
        uint8_t v=list[rank];
        for(unsigned j=rank;j>0;--j){list[j]=list[j-1];pos[list[j]]=static_cast<uint8_t>(j);}
        list[0]=v;pos[v]=0;return v;
    }
    uint8_t emit(uint8_t v){uint8_t rank=pos[v];take(rank);return rank;}
};
struct Counts118 {
    uint64_t heads=0,lengths=0,head_wire=0,length_wire=0,regions=0,singletons=0;
};
static void encode_run_block(const Bytes& src,HeadMode mode,Bytes& out,Counts118& stats){
    size_t n=src.size();need(n>=2&&n<=CAP,"block extent");
    Bytes bwt(n);
    int32_t rate=bwt_aux_rate_for_size(static_cast<int32_t>(n),1024);
    std::vector<int32_t> indexes(1+(n-1)/rate);
    {
        std::vector<int32_t> tmp(n);
        need(libsais_bwt_aux(src.data(),bwt.data(),tmp.data(),static_cast<int32_t>(n),0,nullptr,rate,indexes.data())==0,"BWT");
    }
    size_t nruns=1;
    for(size_t i=1;i<n;++i)nruns+=(bwt[i]!=bwt[i-1]);
    put_uvar(out,n);put_u32le(out,crc32(src.data(),n));put_uvar(out,rate);put_uvar(out,indexes.size());
    for(auto i:indexes){need(i>=1&&static_cast<size_t>(i)<=n,"aux index");put_u32le(out,i);}
    put_uvar(out,nruns);put_uvar(out,(nruns+R64-1)/R64);
    Mtf mtf;size_t pos=0,emitted=0;
    while(pos<n){
        Bytes heads,lengths;heads.reserve(R64);lengths.reserve(R64);
        while(pos<n&&heads.size()<R64){
            uint8_t head=bwt[pos];size_t end=pos+1;
            while(end<n&&bwt[end]==head)++end;
            size_t len=end-pos;
            heads.push_back(mode==Direct?head:mtf.emit(head));
            put_uvar(lengths,len-1);
            stats.singletons+=(len==1);pos=end;
        }
        auto hs=region_stream(heads),ls=region_stream(lengths);
        put_stream(out,hs);put_stream(out,ls);
        emitted+=heads.size();stats.heads+=heads.size();stats.lengths+=lengths.size();
        stats.head_wire+=hs.size();stats.length_wire+=ls.size();++stats.regions;
    }
    need(emitted==nruns&&pos==n,"maximal run coverage");
}
static Bytes encode118(const Bytes& src,HeadMode mode){
    need(src.size()>=2&&src.size()<=LIMIT,"source size");
    Bytes out{'A','1','1','8',1};put_uvar(out,src.size());put_uvar(out,CAP);
    put_uvar(out,R64);put_uvar(out,mode);put_uvar(out,(src.size()+CAP-1)/CAP);
    Counts118 stats;
    for(size_t pos=0;pos<src.size();){
        size_t n=block_length(src.size()-pos,CAP);
        encode_run_block(Bytes(src.begin()+pos,src.begin()+pos+n),mode,out,stats);pos+=n;
    }
    std::cerr<<"A118_ACCOUNT source_bytes="<<src.size()<<" mode="<<unsigned(mode)
      <<" maximal_runs="<<stats.heads<<" singleton_runs="<<stats.singletons<<" regions="<<stats.regions
      <<" raw_head_bytes="<<stats.heads<<" raw_length_bytes="<<stats.lengths
      <<" head_wire_bytes="<<stats.head_wire<<" length_wire_bytes="<<stats.length_wire
      <<" framing_bytes="<<out.size()-stats.head_wire-stats.length_wire<<" complete_wire_bytes="<<out.size()<<"\n";
    return out;
}
static Bytes decode118(const Bytes& wire){
    need(wire.size()>=5&&std::memcmp(wire.data(),"A118\x01",5)==0,"magic");
    const uint8_t* p=wire.data()+5;const uint8_t* e=wire.data()+wire.size();
    auto total=get_uvar(p,e),cap=get_uvar(p,e),region=get_uvar(p,e),mode=get_uvar(p,e),blocks=get_uvar(p,e);
    need(total>=2&&total<=LIMIT&&cap==CAP&&region==R64&&mode<=Rank&&blocks==(total+CAP-1)/CAP,"header");
    Bytes output;output.reserve(static_cast<size_t>(total));
    for(uint64_t b=0;b<blocks;++b){
        auto raw=get_uvar(p,e);
        need(raw==block_length(static_cast<size_t>(total)-output.size(),CAP),"block extent");
        size_t n=static_cast<size_t>(raw);
        auto checksum=get_u32le(p,e);auto rate=get_uvar(p,e),count=get_uvar(p,e);
        need(rate>=2&&rate<=n&&!(rate&(rate-1))&&count==1+(n-1)/rate&&count<=static_cast<uint64_t>(e-p)/4,"aux bounds");
        std::vector<int32_t> indexes(static_cast<size_t>(count));
        for(auto& i:indexes){auto v=get_u32le(p,e);need(v>=1&&v<=n,"aux index");i=static_cast<int32_t>(v);}
        auto nruns=get_uvar(p,e),regions=get_uvar(p,e);
        need(nruns>=1&&nruns<=n&&regions==(nruns+R64-1)/R64,"run counts");
        Bytes bwt(n);size_t pos=0;uint64_t done=0;
        Mtf mtf;uint8_t previous=0;
        for(uint64_t r=0;r<regions;++r){
            auto expect=static_cast<size_t>(std::min<uint64_t>(R64,nruns-done));
            auto h=pull_region(p,e,expect),l=pull_region(p,e,n);
            need(h.size()==expect,"head count");
            size_t lp=0;
            for(uint8_t x:h){
                uint8_t v=mode==Direct?x:mtf.take(x);
                need(!done||v!=previous,"nonmaximal run");
                auto len=read_varint_bytes(l,lp);need(pos<n&&len<n-pos,"run length");
                ++len;std::memset(bwt.data()+pos,v,static_cast<size_t>(len));pos+=static_cast<size_t>(len);
                ++done;previous=v;
            }
            need(lp==l.size(),"length stream trailing bytes");
        }
        need(done==nruns&&pos==n,"block coverage");
        std::vector<int32_t> tmp(n+1);
        need(libsais_unbwt_aux(bwt.data(),bwt.data(),tmp.data(),static_cast<int32_t>(n),nullptr,static_cast<int32_t>(rate),indexes.data())==0,"inverse BWT");
        need(crc32(bwt.data(),n)==checksum,"checksum");
        output.insert(output.end(),bwt.begin(),bwt.end());
    }
    need(output.size()==total&&p==e,"frame coverage");return output;
}
int main(int argc,char** argv){
    try{
        need(argc==4||argc==5,"usage: a118 c INPUT OUTPUT direct|rank | a118 d INPUT OUTPUT");
        std::string mode=argv[1];need((mode=="c"&&argc==5)||(mode=="d"&&argc==4),"mode");
        auto d=read_bounded(argv[2],mode=="c"?LIMIT:4*LIMIT);
        if(mode=="c"){
            std::string lane=argv[4];need(lane=="direct"||lane=="rank","lane");
            write_checked(argv[3],encode118(d,lane=="direct"?Direct:Rank));
        }else write_checked(argv[3],decode118(d));
        return 0;
    }catch(const std::exception& e){std::cerr<<"a118: "<<e.what()<<"\n";return 1;}
}
