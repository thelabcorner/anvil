// A115: causal implicit byte prediction with no transmitted copy distances.
// Research-only. Fixed direct-mapped last-observed-next-byte predictor.
// Same static stream suite as A112, with a matched identity-transform control.
#define main a102_unused_main
#include "a102_external_slack.cpp"
#undef main
static constexpr uint32_t BLOCK=1u<<20,SLOTS=1u<<18;
static constexpr uint64_t VALID=UINT64_C(1)<<40;
struct Pred {
    std::vector<uint64_t> table;
    uint32_t key=0,seen=0;
    Pred():table(SLOTS,0){}
    uint32_t slot()const{return (key*UINT32_C(0x9e3779b1))>>(32-18);}
    uint8_t prediction()const{
        if(seen>=4){
            uint64_t e=table[slot()];
            if((e&VALID)&&static_cast<uint32_t>(e)==key)return static_cast<uint8_t>(e>>32);
        }
        return static_cast<uint8_t>(key);
    }
    bool hit()const{
        if(seen<4)return false;
        uint64_t e=table[slot()];return (e&VALID)&&static_cast<uint32_t>(e)==key;
    }
    void update(uint8_t b){
        if(seen>=4)table[slot()]=VALID|(static_cast<uint64_t>(b)<<32)|key;
        key=(key<<8)|b;if(seen<4)++seen;
    }
};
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

enum Lane:uint8_t {Identity=0,Xor=1,Split=2};
static Bytes encode115(const Bytes& d,Lane lane){
    need(d.size()>=2&&d.size()<=LIMIT,"input length");
    Bytes out{'A','1','1','5',1};put_uvar(out,d.size());put_uvar(out,lane);
    put_uvar(out,BLOCK);put_uvar(out,(d.size()+BLOCK-1)/BLOCK);
    uint64_t zeros=0,hits=0,hit_correct=0,raw_residual=0,raw_runs=0,wire_residual=0,wire_runs=0;
    for(size_t begin=0;begin<d.size();begin+=BLOCK){
        size_t n=std::min<size_t>(BLOCK,d.size()-begin);
        Pred pred;Bytes residual,runs;residual.reserve(n);
        uint32_t zrun=0;
        for(size_t i=0;i<n;++i){
            uint8_t v=d[begin+i],guess=lane==Identity?0:pred.prediction();
            if(lane!=Identity){
                if(pred.hit()){++hits;if(v==guess)++hit_correct;}
                pred.update(v);
            }
            uint8_t r=v^guess;
            if(r==0)++zeros;
            if(lane==Split){
                if(!r){++zrun;continue;}
                put_uvar(runs,zrun);zrun=0;
            }
            residual.push_back(r);
        }
        if(lane==Split)put_uvar(runs,zrun);
        auto rs=model_stream(residual,true);
        put_uvar(out,n);put_u32le(out,crc32(d.data()+begin,n));append_stream(out,rs);
        raw_residual+=residual.size();wire_residual+=rs.size();
        if(lane==Split){
            auto zs=model_stream(runs,false);append_stream(out,zs);
            raw_runs+=runs.size();wire_runs+=zs.size();
        }
    }
    need(raw_residual==(lane==Split?d.size()-zeros:d.size()),"residual accounting");
    std::cerr<<"A115_ACCOUNT source_bytes="<<d.size()<<" lane="<<unsigned(lane)
        <<" zero_residual_bytes="<<zeros<<" context_hits="<<hits<<" correct_context_hits="<<hit_correct
        <<" raw_residual_bytes="<<raw_residual<<" raw_run_bytes="<<raw_runs
        <<" residual_wire_bytes="<<wire_residual<<" run_wire_bytes="<<wire_runs
        <<" framing_bytes="<<out.size()-wire_residual-wire_runs<<" complete_wire_bytes="<<out.size()<<"\n";
    return out;
}
static Bytes decode115(const Bytes& wire){
    need(wire.size()>=5&&std::memcmp(wire.data(),"A115\x01",5)==0,"magic");
    const uint8_t* p=wire.data()+5;const uint8_t* e=wire.data()+wire.size();
    auto total=get_uvar(p,e),lane=get_uvar(p,e),cap=get_uvar(p,e),count=get_uvar(p,e);
    need(total>=2&&total<=LIMIT&&lane<=Split&&cap==BLOCK&&count==(total+BLOCK-1)/BLOCK,"header");
    Bytes out(static_cast<size_t>(total));size_t pos=0;
    for(uint64_t b=0;b<count;++b){
        size_t n=static_cast<size_t>(get_uvar(p,e));
        need(n==std::min<size_t>(BLOCK,out.size()-pos),"block extent");
        size_t begin=pos,end=pos+n;
        auto crc=get_u32le(p,e);
        auto residual=pull_stream(p,e,n,true);
        Pred pred;
        auto emit=[&](uint8_t r){
            need(pos<end,"output extent");
            uint8_t v=r^(lane==Identity?0:pred.prediction());
            out[pos++]=v;if(lane!=Identity)pred.update(v);
        };
        if(lane==Split){
            auto runs=pull_stream(p,e,n+5,false);
            size_t rp=0;
            // Exactly one zero-run before each nonzero residual and one terminal
            // run. All zero runs are predicted, not copied from arbitrary offsets.
            for(size_t i=0;i<=residual.size();++i){
                auto z=read_varint_bytes(runs,rp);
                need(z<=end-pos,"zero run extent");
                for(uint64_t j=0;j<z;++j)emit(0);
                if(i<residual.size()){need(residual[i]!=0,"nonzero residual");emit(residual[i]);}
            }
            need(rp==runs.size(),"run trailing bytes");
        }else{
            need(residual.size()==n,"residual length");
            for(uint8_t r:residual)emit(r);
        }
        need(pos==end&&crc32(out.data()+begin,n)==crc,"block checksum/coverage");
    }
    need(pos==total&&p==e,"frame coverage");return out;
}
int main(int argc,char** argv){
    try{
        need(argc==4||argc==5,"usage: a115 c INPUT OUTPUT identity|xor|split | a115 d INPUT OUTPUT");
        std::string mode=argv[1];need((mode=="c"&&argc==5)||(mode=="d"&&argc==4),"mode");
        auto d=read_bounded(argv[2],mode=="c"?LIMIT:4*LIMIT);
        if(mode=="c"){
            std::string lane=argv[4];need(lane=="identity"||lane=="xor"||lane=="split","lane");
            write_checked(argv[3],encode115(d,lane=="identity"?Identity:lane=="xor"?Xor:Split));
        }else write_checked(argv[3],decode115(d));
        return 0;
    }catch(const std::exception& e){std::cerr<<"a115: "<<e.what()<<"\n";return 1;}
}
