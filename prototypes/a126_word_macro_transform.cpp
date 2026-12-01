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

// A126: fixed, block-local lexical macro transform before unchanged A113.
// No filename or source-type routing. A macro replaces a complete maximal
// ASCII word; unused high bytes are escaped bijectively. The complete
// dictionary, outer framing and inner A113 bytes are all charged.
#include <unordered_map>
#include <string_view>
static constexpr unsigned MAX_WORDS126=127,MIN_WORD126=4,MAX_WORD126=64;
enum Lane126:uint8_t{Identity126=0,Words126=1,Auto126=2};
using Word126=std::string_view;
static bool wordbyte126(uint8_t c){
    return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_';
}
static Word126 view126(const Bytes& d,size_t p,size_t n){
    return {reinterpret_cast<const char*>(d.data()+p),n};
}
static size_t word_end126(const Bytes& d,size_t p){
    size_t end=p;while(end<d.size()&&wordbyte126(d[end]))++end;return end;
}
static std::vector<Word126> choose126(const Bytes& d){
    std::unordered_map<Word126,uint32_t> hist;
    for(size_t p=0;p<d.size();){
        if(!wordbyte126(d[p])){++p;continue;}
        size_t e=word_end126(d,p),n=e-p;
        if(n>=MIN_WORD126&&n<=MAX_WORD126)++hist[view126(d,p,n)];
        p=e;
    }
    struct Candidate{Word126 word;uint64_t score;};
    std::vector<Candidate> candidates;
    for(auto& [w,count]:hist){
        uint64_t gross=uint64_t(count)*(w.size()-1);
        // Every dictionary entry costs one length byte and its literal bytes.
        // This score is a selection heuristic, not estimated final wire savings.
        if(count>=2&&gross>w.size()+1)candidates.push_back({w,gross-w.size()-1});
    }
    std::sort(candidates.begin(),candidates.end(),[](const Candidate& a,const Candidate& b){
        return a.score!=b.score?a.score>b.score:a.word<b.word;
    });
    std::vector<Word126> selected;
    for(size_t i=0;i<std::min<size_t>(MAX_WORDS126,candidates.size());++i)selected.push_back(candidates[i].word);
    std::sort(selected.begin(),selected.end());return selected;
}
struct WordBlock126{
    Bytes transformed,dict;
    uint64_t substitutions=0,escaped=0,words=0;
};
static WordBlock126 transform126(const Bytes& d){
    WordBlock126 res;
    auto words=choose126(d);res.words=words.size();
    put_uvar(res.dict,words.size());
    std::unordered_map<Word126,uint8_t> ids;
    for(size_t i=0;i<words.size();++i){
        put_uvar(res.dict,words[i].size());
        res.dict.insert(res.dict.end(),words[i].begin(),words[i].end());
        ids.emplace(words[i],static_cast<uint8_t>(128+i));
    }
    res.transformed.reserve(d.size());
    for(size_t p=0;p<d.size();){
        uint8_t c=d[p];
        if(wordbyte126(c)){
            size_t e=word_end126(d,p);auto it=ids.find(view126(d,p,e-p));
            if(it!=ids.end()){res.transformed.push_back(it->second);++res.substitutions;}
            else res.transformed.insert(res.transformed.end(),d.begin()+p,d.begin()+e);
            p=e;
        }else{
            if(c>=128){res.transformed.push_back(255);++res.escaped;}
            res.transformed.push_back(c);++p;
        }
    }
    need(!res.transformed.empty()&&res.transformed.size()<=2*d.size(),"transform extent");
    return res;
}
static Bytes restore126(const Bytes& coded,const Bytes& dict,size_t n){
    need(!dict.empty(),"empty dictionary stream");
    const uint8_t* p=dict.data();const uint8_t* e=p+dict.size();
    auto count=get_uvar(p,e);need(count<=MAX_WORDS126,"dictionary count");
    std::vector<Bytes> words;
    for(uint64_t i=0;i<count;++i){
        auto len=get_uvar(p,e);need(len>=MIN_WORD126&&len<=MAX_WORD126&&len<=static_cast<uint64_t>(e-p),"dictionary word length");
        Bytes w(p,p+len);p+=len;
        need(std::all_of(w.begin(),w.end(),wordbyte126),"word alphabet");
        need(words.empty()||words.back()<w,"dictionary order");
        words.push_back(std::move(w));
    }
    need(p==e,"dictionary trailing bytes");
    Bytes out;out.reserve(n);
    for(size_t i=0;i<coded.size();++i){
        auto c=coded[i];need(out.size()<n,"output extent");
        if(c<128)out.push_back(c);
        else if(c==255){
            need(i+1<coded.size()&&coded[i+1]>=128,"escape");
            out.push_back(coded[++i]);
        }else{
            unsigned idx=c-128;need(idx<words.size()&&words[idx].size()<=n-out.size(),"macro extent");
            out.insert(out.end(),words[idx].begin(),words[idx].end());
        }
    }
    need(out.size()==n,"restored extent");return out;
}
struct Account126{
    uint64_t blocks=0,word_blocks=0,macro_entries=0,substitutions=0,escaped=0,transformed=0,dict_wire=0,inner_wire=0;
};
struct Encoded126{
    Bytes bytes;
    Account126 ac;
};
static Encoded126 block126(const Bytes& d,bool word){
    Encoded126 res;
    auto& ac=res.ac;auto& out=res.bytes;ac.blocks=1;ac.word_blocks=word;
    Bytes coded=d;
    put_uvar(out,d.size());put_u32le(out,crc32(d.data(),d.size()));out.push_back(word?1:0);
    if(word){
        auto t=transform126(d);
        ac.macro_entries=t.words;ac.substitutions=t.substitutions;ac.escaped=t.escaped;
        auto dict=region_stream(t.dict);ac.dict_wire=dict.size();put_stream(out,dict);
        coded=std::move(t.transformed);
    }
    ac.transformed=coded.size();
    // A one-byte transformed string can arise from a single macro only if
    // selected; retain an explicit raw singleton submode rather than invoke BWT.
    Bytes inner;
    if(coded.size()==1){inner={0,coded[0]};}
    else{
        auto payload=encode_frame(coded,CAP,R64);
        inner.reserve(payload.size()+1);inner.push_back(1);inner.insert(inner.end(),payload.begin(),payload.end());
    }
    ac.inner_wire=inner.size();put_stream(out,inner);return res;
}
static void add126(Account126& a,const Account126& b){
    a.blocks+=b.blocks;a.word_blocks+=b.word_blocks;a.macro_entries+=b.macro_entries;
    a.substitutions+=b.substitutions;a.escaped+=b.escaped;a.transformed+=b.transformed;
    a.dict_wire+=b.dict_wire;a.inner_wire+=b.inner_wire;
}
static Bytes encode126(const Bytes& src,Lane126 lane){
    need(src.size()>=2&&src.size()<=LIMIT,"source size");
    Bytes out{'A','1','2','6',1};put_uvar(out,src.size());put_uvar(out,CAP);put_uvar(out,lane);
    put_uvar(out,(src.size()+CAP-1)/CAP);
    Account126 ac;
    for(size_t p=0;p<src.size();){
        auto n=block_length(src.size()-p,CAP);
        Bytes raw(src.begin()+p,src.begin()+p+n);
        Encoded126 chosen;
        if(lane==Identity126)chosen=block126(raw,false);
        else if(lane==Words126)chosen=block126(raw,true);
        else{
            auto identity=block126(raw,false),word=block126(raw,true);
            chosen=word.bytes.size()<identity.bytes.size()?std::move(word):std::move(identity);
        }
        out.insert(out.end(),chosen.bytes.begin(),chosen.bytes.end());add126(ac,chosen.ac);p+=n;
    }
    std::cerr<<"A126_ACCOUNT source_bytes="<<src.size()<<" lane="<<unsigned(lane)
      <<" blocks="<<ac.blocks<<" word_blocks="<<ac.word_blocks<<" macro_entries="<<ac.macro_entries
      <<" substitutions="<<ac.substitutions<<" escaped_bytes="<<ac.escaped<<" transformed_bytes="<<ac.transformed
      <<" dictionary_wire_bytes="<<ac.dict_wire<<" inner_wire_bytes="<<ac.inner_wire
      <<" framing_bytes="<<out.size()-ac.dict_wire-ac.inner_wire<<" complete_wire_bytes="<<out.size()<<"\n";
    return out;
}
static Bytes decode126(const Bytes& wire){
    need(wire.size()>=5&&std::memcmp(wire.data(),"A126\x01",5)==0,"magic");
    const uint8_t* p=wire.data()+5;const uint8_t* e=wire.data()+wire.size();
    auto total=get_uvar(p,e),cap=get_uvar(p,e),lane=get_uvar(p,e),blocks=get_uvar(p,e);
    need(total>=2&&total<=LIMIT&&cap==CAP&&lane<=Auto126&&blocks==(total+CAP-1)/CAP,"header");
    Bytes out;out.reserve(static_cast<size_t>(total));
    for(uint64_t b=0;b<blocks;++b){
        auto raw=get_uvar(p,e);need(raw==block_length(static_cast<size_t>(total)-out.size(),CAP),"block extent");
        auto checksum=get_u32le(p,e);
        need(p<e&&*p<=1,"transform mode");uint8_t word=*p++;
        need(lane==Auto126||word==lane,"lane mismatch");
        Bytes dict;
        if(word)dict=pull_region(p,e,1+MAX_WORDS126*(MAX_WORD126+1));
        auto len=get_uvar(p,e);need(len>=2&&len<=static_cast<uint64_t>(e-p),"inner extent");
        Bytes coded;
        if(*p==0){need(len==2,"singleton extent");coded.push_back(p[1]);}
        else{
            need(*p==1&&len>=7,"inner mode");
            const uint8_t* q=p+6;const uint8_t* end=p+len;
            // Check declared transformed output length before allocating it.
            need(std::memcmp(p+1,"A113\x01",5)==0,"inner magic");
            auto n=get_uvar(q,end);need(n>=2&&n<=2*raw,"inner decoded extent");
            coded=decode_frame(Bytes(p+1,end));
        }
        p+=len;
        Bytes decoded=word?restore126(coded,dict,static_cast<size_t>(raw)):std::move(coded);
        need(decoded.size()==raw&&crc32(decoded.data(),decoded.size())==checksum,"block identity");
        out.insert(out.end(),decoded.begin(),decoded.end());
    }
    need(out.size()==total&&p==e,"frame coverage");return out;
}
int main(int argc,char** argv){
    try{
        need(argc==4||argc==5,"usage: a126 c INPUT OUTPUT identity|word|auto | a126 d INPUT OUTPUT");
        std::string mode=argv[1];need((mode=="c"&&argc==5)||(mode=="d"&&argc==4),"mode");
        auto d=read_bounded(argv[2],mode=="c"?LIMIT:4*LIMIT);
        if(mode=="c"){
            std::string l=argv[4];need(l=="identity"||l=="word"||l=="auto","lane");
            write_checked(argv[3],encode126(d,l=="identity"?Identity126:l=="word"?Words126:Auto126));
        }else write_checked(argv[3],decode126(d));
        return 0;
    }catch(const std::exception& ex){std::cerr<<"a126: "<<ex.what()<<"\n";return 1;}
}
