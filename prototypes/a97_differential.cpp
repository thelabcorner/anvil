// A97 standalone differential gate. Compile against the actual pinned source
// on hosted runners only. No duplicate candidate implementation.
#define ANVIL_NO_MAIN 1
#include "anvil.cpp"
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>
using namespace anvil;
static void require(bool x,const char* m) { if(!x) throw std::runtime_error(m); }
static uint64_t rng=41246;
static uint32_t next() { rng^=rng<<13; rng^=rng>>7; rng^=rng<<17; return static_cast<uint32_t>(rng); }

// The frozen scalar interval recurrence is the independent state oracle.
struct ScalarDecoder {
    BitReader br;
    uint32_t low=0,high=0xffffffffu,code=0;
    explicit ScalarDecoder(const std::vector<uint8_t>& bytes):br{bytes.data(),bytes.size()} {
        for(int i=0;i<32;++i) code=(code<<1)|br.bit();
    }
    uint32_t scaled(uint32_t total) const {
        const uint64_t range=uint64_t(high)-low+1;
        return static_cast<uint32_t>(((uint64_t(code-low)+1)*total-1)/range);
    }
    void consume(uint32_t lo,uint32_t hi,uint32_t total) {
        const uint64_t range=uint64_t(high)-low+1;
        high=low+static_cast<uint32_t>((range*hi)/total-1);
        low=low+static_cast<uint32_t>((range*lo)/total);
        for(;;) {
            if(high<kHalf) {}
            else if(low>=kHalf) { code-=kHalf;low-=kHalf;high-=kHalf; }
            else if(low>=kFirstQtr && high<kThirdQtr) { code-=kFirstQtr;low-=kFirstQtr;high-=kFirstQtr; }
            else break;
            low<<=1;high=(high<<1)|1u;code=(code<<1)|br.bit();
        }
    }
};
struct Interval {uint32_t lo,hi,total;};
int main() {
    try {
        uint64_t intervals=0,models=0,cdf=0,reader=0;
        // Valid streams, long tails, high-skew intervals and rescale-scale totals.
        for(unsigned trial=0;trial<32;++trial) {
            std::vector<Interval> history; history.reserve(10000);
            ArithmeticEncoder ac;
            for(unsigned i=0;i<10000;++i) {
                uint32_t t=2+next()%32767;
                uint32_t lo=next()%t;
                uint32_t hi=(i%3==0)?lo+1:lo+1+next()%(t-lo);
                history.push_back({lo,hi,t});
                ac.encode(lo,hi,t);
            }
            auto bytes=ac.finish();
            ArithmeticDecoder candidate(bytes.data(),bytes.size());
            ScalarDecoder scalar(bytes);
            for(auto x:history) {
                const auto got=candidate.scaled(x.total);
                require(got==scalar.scaled(x.total) && got>=x.lo && got<x.hi,"scaled interval mismatch");
                require(candidate.consumed_bytes()==scalar.br.consumed_bytes(),"before interval byte consumption");
                candidate.consume(x.lo,x.hi,x.total);scalar.consume(x.lo,x.hi,x.total);
                require(candidate.consumed_bytes()==scalar.br.consumed_bytes(),"after interval byte consumption");
                ++intervals;
            }
        }
        // Adaptive rescaling, varied alphabets, non-full final block, skew and
        // uniform symbols. The encoder is the unchanged Fenwick model.
        for(uint32_t alphabet:{2u,16u,17u,31u,256u,257u}) {
            ArithmeticEncoder ac; AdaptiveModel enc(alphabet);
            std::vector<uint32_t> symbols; symbols.reserve(100000);
            for(unsigned i=0;i<100000;++i) {
                uint32_t sym=i%3?next()%alphabet:0;
                symbols.push_back(sym);enc.encode(ac,sym);
            }
            auto bytes=ac.finish();
            ArithmeticDecoder ad(bytes.data(),bytes.size());
            AdaptiveDecModel dec(alphabet);
            for(uint32_t sym:symbols) { require(dec.decode(ad)==sym,"adaptive symbol/rescale mismatch"); ++models; }
        }
#ifdef A97_TEST_CDF
        for(unsigned trial=0;trial<96;++trial) {
            std::array<uint16_t,16> f{};
            uint32_t total=16;
            f.fill(1);
            // Include total==32768 (unsigned prefix boundary), sparse/skewed
            // and arbitrary positive distributions. All targets exhaustive.
            const uint32_t desired=trial%2?32768:16+next()%32753;
            while(total<desired) {
                const uint32_t index=next()%16;
                const uint32_t add=std::min(1u+next()%1024,desired-total);
                f[index]=static_cast<uint16_t>(f[index]+add); total+=add;
            }
            for(uint32_t target=0;target<total;++target) {
                uint32_t i=0,sum=0;
                while(sum+f[i]<=target) { sum+=f[i];++i; }
                auto got=a97_cdf16(f.data(),target);
                require(got.first==i && got.second==sum,"CDF interval mismatch");++cdf;
            }
        }
#endif
#ifdef A97_TEST_RENORM
        for(unsigned n=0;n<=40;++n) {
            std::vector<uint8_t> b(n);
            for(auto& x:b)x=static_cast<uint8_t>(next());
            for(unsigned start=0;start<=16;++start) {
                for(unsigned k=0;k<=32;++k) {
                    BitReader a{b.data(),b.size()},c{b.data(),b.size()};
                    for(unsigned i=0;i<start;++i) require(a.bit()==c.bit(),"reader setup");
                    uint32_t v=0;
                    for(unsigned i=0;i<k;++i)v=(v<<1)|a.bit();
                    require(c.take(k)==v && c.consumed_bytes()==a.consumed_bytes(),"bulk reader mismatch");
                    for(unsigned i=0;i<40;++i)require(a.bit()==c.bit(),"reader continuation mismatch");
                    require(a.consumed_bytes()==c.consumed_bytes(),"reader continuation consumption");++reader;
                }
            }
        }
#endif
        std::cout<<"A97_DIFFERENTIAL_PASS intervals="<<intervals<<" adaptive_symbols="<<models<<" cdf_targets="<<cdf<<" bitreader_windows="<<reader<<"\n";
        return 0;
    } catch(const std::exception& e) {std::cerr<<"A97_DIFFERENTIAL_FAIL "<<e.what()<<"\n";return 1;}
}
