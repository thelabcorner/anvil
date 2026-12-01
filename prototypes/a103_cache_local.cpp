// A103: cache-local serial independent BWT blocks; research format only.
// Reuse the frozen A102 single-block codec, including its exact static models.
#define main a102_unused_single_block_main
#include "a102_external_slack.cpp"
#undef main

static constexpr uint32_t CAP256=256u*1024u;
static constexpr uint32_t CAP1=1024u*1024u;
static constexpr uint32_t CAP4=4u*1024u*1024u;
static bool allowed(uint32_t cap){return cap==CAP256 || cap==CAP1 || cap==CAP4;}
static void put32(std::ostream& f,uint32_t n) {
    for(unsigned shift=0;shift<32;shift+=8) f.put(static_cast<char>((n>>shift)&255u));
    need(bool(f),"header write");
}
static uint32_t read32(std::istream& f) {
    uint32_t n=0;
    for(unsigned shift=0;shift<32;shift+=8) {
        int c=f.get();need(c!=std::char_traits<char>::eof(),"header truncation");
        n|=static_cast<uint32_t>(static_cast<unsigned char>(c))<<shift;
    }
    return n;
}
static Bytes read_exact(std::istream& f,size_t n) {
    Bytes bytes(n);
    if(n) f.read(reinterpret_cast<char*>(bytes.data()),static_cast<std::streamsize>(n));
    need(bool(f),"block truncation");return bytes;
}
static void emit(std::ostream& f,const Bytes& b) {
    if(!b.empty()) f.write(reinterpret_cast<const char*>(b.data()),static_cast<std::streamsize>(b.size()));
    need(bool(f),"block write");
}
// A102 requires at least two bytes per subblock. If the final remainder is
// one byte, borrow one byte from the preceding block; no block exceeds cap.
static uint32_t next_size(uint32_t remaining,uint32_t cap) {
    need(remaining>=2,"singleton block");
    return remaining==cap+1?cap-1:std::min(remaining,cap);
}
static void encode_file(std::ifstream& in,std::ofstream& out,uint32_t cap) {
    need(allowed(cap),"unsupported block cap");
    in.seekg(0,std::ios::end);auto len=in.tellg();
    need(len>=2 && static_cast<uint64_t>(len)<=LIMIT,"file size bound");
    in.seekg(0);need(bool(in),"input seek");
    const auto total=static_cast<uint32_t>(len);
    const uint32_t count=(total+cap-1)/cap;
    out.write("A103\x01",5);put32(out,total);put32(out,cap);put32(out,count);
    uint32_t remaining=total;
    for(uint32_t index=0;index<count;++index) {
        const uint32_t n=next_size(remaining,cap);
        auto block=read_exact(in,n);
        auto wire=::encode(block);
        need(!wire.empty() && wire.size()<=4ull*n,"encoded block bound");
        put32(out,static_cast<uint32_t>(wire.size()));emit(out,wire);
        std::cerr<<"A103_BLOCK_ENCODE index="<<index<<" input_bytes="<<n<<" wire_bytes="<<wire.size()<<"\n";
        remaining-=n;
    }
    need(remaining==0 && in.peek()==std::char_traits<char>::eof()&&!in.bad(),"input length changed");
}
static void decode_file(std::ifstream& in,std::ofstream& out) {
    auto magic=read_exact(in,5);
    need(std::memcmp(magic.data(),"A103\x01",5)==0,"experimental format magic");
    const uint32_t total=read32(in),cap=read32(in),count=read32(in);
    need(total>=2 && total<=LIMIT && allowed(cap),"invalid file bounds");
    need(count==(total+cap-1)/cap,"invalid block count");
    uint32_t remaining=total;
    for(uint32_t index=0;index<count;++index) {
        const uint32_t expected=next_size(remaining,cap),wire_n=read32(in);
        need(wire_n>=5 && wire_n<=4ull*expected,"invalid block wire size");
        auto wire=read_exact(in,wire_n);
        need(std::memcmp(wire.data(),"A102\x01",5)==0,"invalid inner magic");
        const uint8_t* p=wire.data()+5;
        need(get_uvar(p,wire.data()+wire.size())==expected,"inner size differs from frame");
        auto raw=::decode(std::move(wire));
        need(raw.size()==expected,"decoded block size");
        emit(out,raw);
        std::cerr<<"A103_BLOCK_DECODE index="<<index<<" output_bytes="<<raw.size()<<"\n";
        remaining-=expected;
    }
    need(remaining==0 && in.peek()==std::char_traits<char>::eof()&&!in.bad(),"frame trailing or missing bytes");
}
int main(int argc,char** argv) {
    try {
        need(argc==4 || argc==5,"usage: a103 c INPUT OUTPUT CAP_BYTES | a103 d INPUT OUTPUT");
        std::string mode=argv[1],name=argv[3],tmp=name+".a103-part";
        need((mode=="c" && argc==5)||(mode=="d" && argc==4),"invalid arguments");
        need(!std::filesystem::exists(name)&&!std::filesystem::exists(tmp),"output must be fresh");
        std::ifstream in(argv[2],std::ios::binary);need(bool(in),"input open");
        try {
            std::ofstream out(tmp,std::ios::binary);need(bool(out),"output open");
            if(mode=="c") {
                size_t used=0;auto cap=std::stoull(argv[4],&used);
                need(used==std::strlen(argv[4])&&cap<=UINT32_MAX,"cap argument");
                encode_file(in,out,static_cast<uint32_t>(cap));
            } else decode_file(in,out);
            out.close();need(bool(out),"output close");
            std::filesystem::rename(tmp,name);
        } catch(...) {
            std::error_code ec;std::filesystem::remove(tmp,ec);throw;
        }
        return 0;
    } catch(const std::exception& e) {std::cerr<<"a103: "<<e.what()<<"\n";return 1;}
}
