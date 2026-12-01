#include "libsais.h"
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>
extern "C" int32_t a106_unbwt_aux(const uint8_t*,uint8_t*,int32_t*,int32_t,const int32_t*,int32_t,const int32_t*);
static uint64_t state=41246;
static uint32_t next(){state^=state<<13;state^=state>>7;state^=state<<17;return static_cast<uint32_t>(state);}
static void require(bool c,const char* m){if(!c)throw std::runtime_error(m);}
int main(){
    uint64_t checks=0,bytes=0;
    try {
        // Small boundaries, odd remainders, 8/16 group edges, different
        // alphabets and pair-frequency ties; valid encoder-produced streams.
        for(int n:{2,3,4,7,8,9,15,16,17,31,32,33,63,64,65,127,128,129,255,256,257,511,512,513,1023,1024,1025,4095,4096,4097,65535,65536,65537,262143,262144,262145,1048577}){
            for(int pattern=0;pattern<5;++pattern){
                std::vector<uint8_t> src(n),bwt(n),ref(n),got(n);
                for(int i=0;i<n;++i){
                    const auto v=next();
                    src[i]=static_cast<uint8_t>(pattern==0?0:pattern==1?(i%3):pattern==2?(v%7):pattern==3?i:v);
                }
                std::vector<int32_t> tmp(n+1),other(n+1);
                for(int r:{2,8,32,128,1024,8192}){
                    if(r>n)continue;
                    std::vector<int32_t> indexes(1+(n-1)/r);
                    require(libsais_bwt_aux(src.data(),bwt.data(),tmp.data(),n,0,nullptr,r,indexes.data())==0,"forward");
                    require(libsais_unbwt_aux(bwt.data(),ref.data(),tmp.data(),n,nullptr,r,indexes.data())==0 && ref==src,"baseline inverse");
                    require(a106_unbwt_aux(bwt.data(),got.data(),other.data(),n,nullptr,r,indexes.data())==0 && got==ref,"candidate inverse");
                    ++checks;bytes+=n;
                }
            }
        }
        std::cout<<"A106_DIFFERENTIAL_PASS cases="<<checks<<" decoded_bytes="<<bytes<<"\n";
        return 0;
    }catch(const std::exception& e){std::cerr<<"A106_DIFFERENTIAL_FAIL "<<e.what()<<"\n";return 1;}
}
