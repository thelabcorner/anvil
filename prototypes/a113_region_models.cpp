// A113 research-only regional static entropy models, with fixed BWT geometry.
// Every region is independently framed, fully charged and decoded. MTF state
// remains continuous over the whole sorted block; no change to suffix sorting.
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
struct Counts {
    uint64_t token_raw=0,run_raw=0,token_wire=0,run_wire=0,regions=0;
};
static void encode_block(const Bytes& src,uint32_t region,Bytes& out,Counts& stats){
    auto n=src.size();need(n>=2&&n<=LIMIT,"block size");
    Bytes bwt(n);
    int32_t rate=bwt_aux_rate_for_size(static_cast<int32_t>(n),1024);
    std::vector<int32_t> indexes(1+(n-1)/rate);
    {
        std::vector<int32_t> tmp(n);
        need(libsais_bwt_aux(src.data(),bwt.data(),tmp.data(),static_cast<int32_t>(n),0,nullptr,rate,indexes.data())==0,"BWT");
    }
    auto mr=bwt_mtf_rle(bwt);Bytes().swap(bwt);
    need(!mr.tokens.empty(),"empty rank stream");
    put_uvar(out,n);put_u32le(out,crc32(src.data(),n));put_uvar(out,rate);put_uvar(out,indexes.size());
    for(auto i:indexes){need(i>=1&&static_cast<size_t>(i)<=n,"aux index");put_u32le(out,i);}
    const size_t chunk=region?region:mr.tokens.size();
    put_uvar(out,mr.tokens.size());put_uvar(out,(mr.tokens.size()+chunk-1)/chunk);
    size_t rp=0;uint64_t covered=0;
    for(size_t start=0;start<mr.tokens.size();start+=chunk){
        size_t end=std::min(mr.tokens.size(),start+chunk),rstart=rp;
        for(size_t i=start;i<end;++i){
            if(mr.tokens[i]==0){auto run=read_varint_bytes(mr.runs,rp);need(run<n-covered,"run bound");covered+=run+1;}
            else {need(covered<n,"rank bound");++covered;}
        }
        Bytes tokens(mr.tokens.begin()+start,mr.tokens.begin()+end);
        Bytes runs(mr.runs.begin()+rstart,mr.runs.begin()+rp);
        auto ts=region_stream(tokens),rs=region_stream(runs);
        put_stream(out,ts);put_stream(out,rs);
        stats.token_raw+=tokens.size();stats.run_raw+=runs.size();stats.token_wire+=ts.size();stats.run_wire+=rs.size();++stats.regions;
    }
    need(covered==n&&rp==mr.runs.size(),"encoder coverage");
}
static Bytes encode_frame(const Bytes& src,uint32_t cap,uint32_t region){
    need(src.size()>=2&&src.size()<=LIMIT&&cap_allowed(cap)&&region_allowed(region),"parameters");
    Bytes out{'A','1','1','3',1};put_uvar(out,src.size());put_uvar(out,cap);put_uvar(out,region);
    put_uvar(out,(src.size()+cap-1)/cap);
    Counts stats;
    for(size_t pos=0;pos<src.size();){
        auto n=block_length(src.size()-pos,cap);
        encode_block(Bytes(src.begin()+pos,src.begin()+pos+n),region,out,stats);pos+=n;
    }
    std::cerr<<"A113_ACCOUNT source_bytes="<<src.size()<<" cap_bytes="<<cap<<" region_tokens="<<region
        <<" regions="<<stats.regions<<" token_raw_bytes="<<stats.token_raw<<" run_raw_bytes="<<stats.run_raw
        <<" token_wire_bytes="<<stats.token_wire<<" run_wire_bytes="<<stats.run_wire
        <<" framing_bytes="<<out.size()-stats.token_wire-stats.run_wire<<" complete_wire_bytes="<<out.size()<<"\n";
    return out;
}
static Bytes decode_frame(const Bytes& wire){
    need(wire.size()>=5&&std::memcmp(wire.data(),"A113\x01",5)==0,"magic");
    const uint8_t* p=wire.data()+5;const uint8_t* e=wire.data()+wire.size();
    auto total=get_uvar(p,e),cap=get_uvar(p,e),region=get_uvar(p,e),blocks=get_uvar(p,e);
    need(total>=2&&total<=LIMIT&&cap_allowed(cap)&&region_allowed(region)&&blocks==(total+cap-1)/cap,"frame bounds");
    Bytes output;output.reserve(static_cast<size_t>(total));
    for(uint64_t b=0;b<blocks;++b){
        auto n64=get_uvar(p,e);need(n64==block_length(static_cast<size_t>(total)-output.size(),static_cast<size_t>(cap)),"block extent");
        size_t n=static_cast<size_t>(n64);
        auto checksum=get_u32le(p,e);auto rate=get_uvar(p,e),count=get_uvar(p,e);
        need(rate>=2&&rate<=n&&!(rate&(rate-1)),"aux rate");
        need(count==1+(n-1)/rate&&count<=kBwtAuxMaxIndexes&&count<=static_cast<uint64_t>(e-p)/4,"aux count");
        std::vector<int32_t> indexes(static_cast<size_t>(count));
        for(auto& i:indexes){auto j=get_u32le(p,e);need(j>=1&&j<=n,"aux index");i=static_cast<int32_t>(j);}
        auto nt=get_uvar(p,e),nr=get_uvar(p,e);
        need(nt>0&&nt<=n,"token count");
        size_t chunk=region?static_cast<size_t>(region):static_cast<size_t>(nt);
        need(nr==(nt+chunk-1)/chunk,"region count");
        Bytes tokens,runs;tokens.reserve(static_cast<size_t>(nt));
        uint64_t covered=0;
        for(uint64_t r=0;r<nr;++r){
            size_t expected=std::min(chunk,static_cast<size_t>(nt)-tokens.size());
            auto t=pull_region(p,e,expected),u=pull_region(p,e,n);
            need(t.size()==expected,"region token count");
            size_t rp=0;
            for(uint8_t x:t){
                need(covered<n,"rank overflow");
                if(x==0){auto len=read_varint_bytes(u,rp);need(len<n-covered,"run overflow");covered+=len+1;}
                else ++covered;
            }
            need(rp==u.size()&&u.size()<=n-runs.size(),"region run coverage");
            tokens.insert(tokens.end(),t.begin(),t.end());runs.insert(runs.end(),u.begin(),u.end());
        }
        need(tokens.size()==nt&&covered==n,"block token/run coverage");
        auto bwt=bwt_mtf_expand(tokens,runs,n);
        Bytes().swap(tokens);Bytes().swap(runs);
        std::vector<int32_t> tmp(n+1);
        need(libsais_unbwt_aux(bwt.data(),bwt.data(),tmp.data(),static_cast<int32_t>(n),nullptr,static_cast<int32_t>(rate),indexes.data())==0,"inverse BWT");
        need(crc32(bwt.data(),n)==checksum,"checksum");
        output.insert(output.end(),bwt.begin(),bwt.end());
    }
    need(output.size()==total&&p==e,"frame coverage");return output;
}
static uint32_t number(const char* v){
    size_t used=0;auto n=std::stoull(v,&used);need(used==std::strlen(v)&&n<=UINT32_MAX,"number");return static_cast<uint32_t>(n);
}
int main(int argc,char** argv){
    try{
        need(argc==4||argc==6,"usage: a113 c INPUT OUTPUT CAP REGION | a113 d INPUT OUTPUT");
        std::string mode=argv[1];need((mode=="c"&&argc==6)||(mode=="d"&&argc==4),"mode");
        auto data=read_bounded(argv[2],mode=="c"?LIMIT:4*LIMIT);
        auto result=mode=="c"?encode_frame(data,number(argv[4]),number(argv[5])):decode_frame(data);
        write_checked(argv[3],result);return 0;
    }catch(const std::exception& e){std::cerr<<"a113: "<<e.what()<<"\n";return 1;}
}
