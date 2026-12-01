// A102 research-only standalone BWT/static split-stream codec.
// Distinct magic: never emit a production ANVIL wire or claim format compatibility.
// Same frozen primitive/model functions as the A96 C5 prototype, but encode
// directly from the source and decode ONLY the complete experimental file.
#define ANVIL_NO_MAIN 1
#include "anvil.cpp"
#include <cstdio>
#include <filesystem>
using namespace anvil;
using Bytes=std::vector<uint8_t>;
using Clock=std::chrono::steady_clock;
static constexpr size_t LIMIT=128u*1024u*1024u;
static void need(bool yes,const char* msg){if(!yes)throw std::runtime_error(msg);}
static double seconds(Clock::time_point t){return std::chrono::duration<double>(Clock::now()-t).count();}
static Bytes read_bounded(const std::string& name,size_t cap){
    std::ifstream f(name,std::ios::binary|std::ios::ate);
    need(bool(f),"input open");auto n=f.tellg();
    need(n>=0 && static_cast<uint64_t>(n)<=cap,"input size bound");
    Bytes d(static_cast<size_t>(n));f.seekg(0);
    if(!d.empty())f.read(reinterpret_cast<char*>(d.data()),static_cast<std::streamsize>(d.size()));
    need(bool(f),"input read");return d;
}
static void write_checked(const std::string& name,const Bytes& data){
    const std::string tmp=name+".a102-part";
    need(!std::filesystem::exists(name)&&!std::filesystem::exists(tmp),"output must be fresh");
    try{
        std::ofstream f(tmp,std::ios::binary);
        need(bool(f),"output open");
        if(!data.empty())f.write(reinterpret_cast<const char*>(data.data()),static_cast<std::streamsize>(data.size()));
        f.close();need(bool(f),"output write");
        std::filesystem::rename(tmp,name);
    }catch(...){std::error_code ec;std::filesystem::remove(tmp,ec);throw;}
}
static Bytes encode(const Bytes& input){
    const auto n=input.size();need(n>=2 && n<=LIMIT,"single block size");
    const uint32_t checksum=crc32(input.data(),n);
    auto start=Clock::now();
    Bytes bwt(n);
    const int32_t rate=bwt_aux_rate_for_size(static_cast<int32_t>(n),1024);
    std::vector<int32_t> indexes(1+(n-1)/rate);
    {
        std::vector<int32_t> tmp(n);
        need(libsais_bwt_aux(input.data(),bwt.data(),tmp.data(),static_cast<int32_t>(n),0,nullptr,rate,indexes.data())==0,"BWT failure");
    }
    const double sort_s=seconds(start);start=Clock::now();
    auto mr=bwt_mtf_rle(bwt);Bytes().swap(bwt);
    const double mtf_s=seconds(start);start=Clock::now();
    auto tokens=ctx_stream_bytes(mr.tokens,kRans4096);
    auto runs=rans_stream_bytes(mr.runs,kRans4096,1);
    const double entropy_s=seconds(start);
    // Complete self-contained frame, all model bytes, lengths and auxiliary
    // indexes charged. No dependence on an arithmetic-coded baseline.
    Bytes out{'A','1','0','2',1};
    put_uvar(out,n);put_u32le(out,checksum);put_uvar(out,rate);put_uvar(out,indexes.size());
    for(int32_t i:indexes){need(i>=1 && static_cast<size_t>(i)<=n,"aux index");put_u32le(out,i);}
    put_uvar(out,tokens.size());out.insert(out.end(),tokens.begin(),tokens.end());
    put_uvar(out,runs.size());out.insert(out.end(),runs.begin(),runs.end());
    std::cerr<<"A102_ENCODE_STAGES sort_s="<<sort_s<<" mtf_s="<<mtf_s<<" entropy_s="<<entropy_s<<" token_stream_bytes="<<tokens.size()<<" run_stream_bytes="<<runs.size()<<"\n";
    return out;
}
static Bytes decode(Bytes wire){
    need(wire.size()>=5 && std::memcmp(wire.data(),"A102\x01",5)==0,"experimental frame magic");
    const uint8_t* p=wire.data()+5;const uint8_t* e=wire.data()+wire.size();
    const uint64_t n64=get_uvar(p,e);need(n64>=2 && n64<=LIMIT,"decoded size bound");
    const auto n=static_cast<size_t>(n64);const auto expected=get_u32le(p,e);
    const uint64_t rate=get_uvar(p,e),count=get_uvar(p,e);
    need(rate>=2 && rate<=n && !(rate&(rate-1)),"aux rate");
    need(count==1+(n-1)/rate && count<=kBwtAuxMaxIndexes && count<=static_cast<uint64_t>(e-p)/4,"aux count");
    std::vector<int32_t> indexes(static_cast<size_t>(count));
    for(auto& i:indexes){auto j=get_u32le(p,e);need(j>=1 && j<=n,"aux index");i=static_cast<int32_t>(j);}
    auto start=Clock::now();
    auto read_stream=[&](){
        const auto len=get_uvar(p,e);need(len>0 && len<=static_cast<uint64_t>(e-p),"stream length");
        const uint8_t* end=p+len;auto v=decode_stream(p,end,n);
        need(p==end,"stream trailing bytes");return v;
    };
    auto tokens=read_stream();auto runs=read_stream();need(p==e,"frame trailing bytes");
    const double entropy_s=seconds(start);start=Clock::now();
    auto bwt=bwt_mtf_expand(tokens,runs,n);
    Bytes().swap(tokens);Bytes().swap(runs);Bytes().swap(wire);
    const double mtf_s=seconds(start);start=Clock::now();
    // Separate-buffer inverse avoids relying on in-place restrict aliasing.
    Bytes result(n);
    {
        std::vector<int32_t> tmp(n+1);
        need(libsais_unbwt_aux(bwt.data(),result.data(),tmp.data(),static_cast<int32_t>(n),nullptr,static_cast<int32_t>(rate),indexes.data())==0,"inverse BWT failure");
    }
    const double inverse_s=seconds(start);
    need(crc32(result.data(),n)==expected,"checksum");
    std::cerr<<"A102_DECODE_STAGES entropy_s="<<entropy_s<<" mtf_s="<<mtf_s<<" inverse_s="<<inverse_s<<"\n";
    return result;
}
int main(int argc,char** argv){
    try{
        need(argc==4,"usage: a102 c|d INPUT OUTPUT");
        std::string mode=argv[1];need(mode=="c"||mode=="d","mode");
        auto data=read_bounded(argv[2],mode=="c"?LIMIT:4*LIMIT);
        auto result=mode=="c"?encode(data):decode(std::move(data));
        write_checked(argv[3],result);return 0;
    }catch(const std::exception& e){std::cerr<<"a102: "<<e.what()<<"\n";return 1;}
}
