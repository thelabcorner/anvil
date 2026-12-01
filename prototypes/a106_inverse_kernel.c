/* A106: research-only exact inverse-BWT kernels.
 * Include the pinned vendored translation unit to reuse its histogram,
 * initialization and fallback implementations without changing its source.
 * No wire changes or checkpoint-density changes. Single-threaded.
 */
#include "libsais.c"
#include <stdio.h>
#ifndef A106_LANES
#define A106_LANES 8
#endif
#if A106_LANES != 8 && A106_LANES != 16
#error unsupported lane width
#endif
#define A106_MASK UINT32_C(0x00ffffff)

#ifdef A106_TAGGED
typedef struct { uint32_t count; uint16_t pair; } A106Pair;
static int a106_better(A106Pair a,A106Pair b) {
    return a.count>b.count || (a.count==b.count && a.pair<b.pair);
}
/* Keep the worst of the best 255 at the heap root. Exact deterministic
 * selection, bounded scratch; no per-input choices of operating point. */
static uint64_t a106_tags(const sa_uint_t *hist,uint8_t *map,uint16_t *pairs) {
    A106Pair heap[255]; unsigned used=0;
    memset(map,0,65536);pairs[0]=0;
    for(uint32_t w=0;w<65536;++w) {
        if(!hist[w])continue;
        A106Pair x={hist[w],(uint16_t)w};
        if(used<255) {
            unsigned i=used++;
            while(i>0) {
                unsigned parent=(i-1)/2;
                if(!a106_better(heap[parent],x))break;
                heap[i]=heap[parent];i=parent;
            }
            heap[i]=x;
        } else if(a106_better(x,heap[0])) {
            unsigned i=0;
            while(2*i+1<used) {
                unsigned child=2*i+1;
                if(child+1<used && a106_better(heap[child],heap[child+1]))++child;
                if(!a106_better(x,heap[child]))break;
                heap[i]=heap[child];i=child;
            }
            heap[i]=x;
        }
    }
    uint64_t covered=0;
    for(unsigned j=0;j<used;++j) {
        map[heap[j].pair]=(uint8_t)(j+1);pairs[j+1]=heap[j].pair;
        covered+=heap[j].count;
    }
    return covered;
}
/* Same two source intervals and bucket evolution as the frozen serial
 * biPSI constructor. Only the assigned uint32_t value changes:
 * high 8 bits = optional byte-pair tag, low 24 bits = exact successor.
 * This specialization is called only when n <= 0xffffff. */
static void a106_tagged_init(const uint8_t *T,sa_uint_t *P,sa_sint_t n,
    const sa_sint_t *freq,const sa_uint_t *I,sa_uint_t *bucket2,
    uint16_t *fastbits,uint16_t *pairs,uint64_t *covered) {
    sa_uint_t bucket1[ALPHABET_SIZE];
    uint8_t map[65536];
    fast_uint_t index=I[0],lastc=T[0],shift=0;
    while((n>>shift)>((sa_sint_t)1<<UNBWT_FASTBITS))++shift;
    if(freq)memcpy(bucket1,freq,sizeof(bucket1));
    else {memset(bucket1,0,sizeof(bucket1));libsais_unbwt_compute_histogram(T,n,bucket1);}
    memset(bucket2,0,65536*sizeof(sa_uint_t));
    libsais_unbwt_compute_bigram_histogram_single(T,bucket1,bucket2,index);
    *covered=a106_tags(bucket2,map,pairs);
    libsais_unbwt_calculate_fastbits(bucket2,fastbits,lastc,shift);
    for(fast_sint_t i=0;i<(fast_sint_t)index;++i) {
        fast_uint_t c=T[i],p=bucket1[c]++;
        fast_sint_t t=(fast_sint_t)(index-p);
        if(t!=0) {
            fast_uint_t w=(((fast_uint_t)T[p+(fast_uint_t)(t>>((sizeof(fast_sint_t)*8)-1))])<<8)+c;
            P[bucket2[w]++]=(uint32_t)i|((uint32_t)map[w]<<24);
        }
    }
    for(fast_sint_t i=(fast_sint_t)index+1;i<=n;++i) {
        fast_uint_t c=T[i-1],p=bucket1[c]++;
        fast_sint_t t=(fast_sint_t)(index-p);
        if(t!=0) {
            fast_uint_t w=(((fast_uint_t)T[p+(fast_uint_t)(t>>((sizeof(fast_sint_t)*8)-1))])<<8)+c;
            P[bucket2[w]++]=(uint32_t)i|((uint32_t)map[w]<<24);
        }
    }
}
#endif

static inline uint16_t a106_lookup(fast_uint_t p,const sa_uint_t *bucket2,
    const uint16_t *fastbits,fast_uint_t shift) {
    uint16_t c=fastbits[p>>shift];
    if(bucket2[c]<=p) { do {++c;} while(bucket2[c]<=p); }
    return c;
}
static inline void a106_step(uint8_t *out,fast_uint_t *row,const sa_uint_t *P,
    const sa_uint_t *bucket2,const uint16_t *fastbits,fast_uint_t shift,
    const uint16_t *pairs) {
    fast_uint_t p=*row;
#ifdef A106_TAGGED
    uint32_t packed=P[p];
    unsigned tag=packed>>24;
    uint16_t c=tag?pairs[tag]:a106_lookup(p,bucket2,fastbits,shift);
    *row=packed&A106_MASK;
#else
    (void)pairs;
    uint16_t c=a106_lookup(p,bucket2,fastbits,shift);
    *row=P[p];
#endif
    out[0]=(uint8_t)(c>>8);out[1]=(uint8_t)c;
}
static void a106_full_group(uint8_t *U,const sa_uint_t *P,const sa_uint_t *bucket2,
    const uint16_t *fastbits,fast_uint_t shift,fast_uint_t r,
    const sa_uint_t *I,const uint16_t *pairs) {
    fast_uint_t p0=I[0];uint8_t *u0=U+0*r;
    fast_uint_t p1=I[1];uint8_t *u1=U+1*r;
    fast_uint_t p2=I[2];uint8_t *u2=U+2*r;
    fast_uint_t p3=I[3];uint8_t *u3=U+3*r;
    fast_uint_t p4=I[4];uint8_t *u4=U+4*r;
    fast_uint_t p5=I[5];uint8_t *u5=U+5*r;
    fast_uint_t p6=I[6];uint8_t *u6=U+6*r;
    fast_uint_t p7=I[7];uint8_t *u7=U+7*r;
#if A106_LANES == 16
    fast_uint_t p8=I[8];uint8_t *u8=U+8*r;
    fast_uint_t p9=I[9];uint8_t *u9=U+9*r;
    fast_uint_t p10=I[10];uint8_t *u10=U+10*r;
    fast_uint_t p11=I[11];uint8_t *u11=U+11*r;
    fast_uint_t p12=I[12];uint8_t *u12=U+12*r;
    fast_uint_t p13=I[13];uint8_t *u13=U+13*r;
    fast_uint_t p14=I[14];uint8_t *u14=U+14*r;
    fast_uint_t p15=I[15];uint8_t *u15=U+15*r;
#endif
    for(fast_uint_t k=0;k<(r>>1);++k) {
        a106_step(u0+2*k,&p0,P,bucket2,fastbits,shift,pairs);
        a106_step(u1+2*k,&p1,P,bucket2,fastbits,shift,pairs);
        a106_step(u2+2*k,&p2,P,bucket2,fastbits,shift,pairs);
        a106_step(u3+2*k,&p3,P,bucket2,fastbits,shift,pairs);
        a106_step(u4+2*k,&p4,P,bucket2,fastbits,shift,pairs);
        a106_step(u5+2*k,&p5,P,bucket2,fastbits,shift,pairs);
        a106_step(u6+2*k,&p6,P,bucket2,fastbits,shift,pairs);
        a106_step(u7+2*k,&p7,P,bucket2,fastbits,shift,pairs);
#if A106_LANES == 16
        a106_step(u8+2*k,&p8,P,bucket2,fastbits,shift,pairs);
        a106_step(u9+2*k,&p9,P,bucket2,fastbits,shift,pairs);
        a106_step(u10+2*k,&p10,P,bucket2,fastbits,shift,pairs);
        a106_step(u11+2*k,&p11,P,bucket2,fastbits,shift,pairs);
        a106_step(u12+2*k,&p12,P,bucket2,fastbits,shift,pairs);
        a106_step(u13+2*k,&p13,P,bucket2,fastbits,shift,pairs);
        a106_step(u14+2*k,&p14,P,bucket2,fastbits,shift,pairs);
        a106_step(u15+2*k,&p15,P,bucket2,fastbits,shift,pairs);
#endif
    }
}
/* Public experimental entrypoint. Larger blocks and unusual valid rate
 * conventions fall back to the unmodified library. As with A102, this
 * experiment is scoped to valid encoder-produced streams, not untrusted
 * input hardening. No new disk format or change to checkpoint density. */
int32_t a106_unbwt_aux(const uint8_t *T,uint8_t *U,int32_t *A,int32_t n,
    const int32_t *freq,int32_t r,const int32_t *I) {
    if(!T||!U||!A||!I||n<0)return -1;
    if(n<2||(uint32_t)n>A106_MASK||r<2||(r&(r-1)))
        return libsais_unbwt_aux(T,U,A,n,freq,r,I);
    for(fast_sint_t t=0;t<=(n-1)/r;++t)if(I[t]<=0||I[t]>n)return -1;
    const sa_uint_t *indexes=(const sa_uint_t *)I;
    sa_uint_t *P=(sa_uint_t *)A;
    fast_uint_t shift=0;
    while((n>>shift)>((sa_sint_t)1<<UNBWT_FASTBITS))++shift;
    sa_uint_t *bucket2=(sa_uint_t *)libsais_alloc_aligned(65536*sizeof(sa_uint_t),4096);
    uint16_t *fastbits=(uint16_t *)libsais_alloc_aligned((1+(size_t)(n>>shift))*sizeof(uint16_t),4096);
    if(!bucket2||!fastbits){libsais_free_aligned(fastbits);libsais_free_aligned(bucket2);return -2;}
    uint16_t pairs[256]={0};
    uint64_t covered=0;
#ifdef A106_TAGGED
    a106_tagged_init(T,P,n,freq,indexes,bucket2,fastbits,pairs,&covered);
#else
    libsais_unbwt_init_single(T,P,n,freq,indexes,bucket2,fastbits);
#endif
    fast_uint_t blocks=1+((fast_uint_t)n-1)/(fast_uint_t)r;
    fast_uint_t remainder=(fast_uint_t)n-(blocks-1)*(fast_uint_t)r;
    fast_uint_t block=0;
    /* Preserve full-group width, decode final (possibly odd-length) block
     * exactly as scalar recurrence. Last byte follows the vendored routine. */
    while(blocks-block>A106_LANES) {
        a106_full_group(U+block*(fast_uint_t)r,P,bucket2,fastbits,shift,(fast_uint_t)r,indexes+block,pairs);
        block+=A106_LANES;
    }
    for(;block<blocks;++block) {
        fast_uint_t row=indexes[block],len=(block+1==blocks)?remainder:(fast_uint_t)r;
        uint8_t *dest=U+block*(fast_uint_t)r;
        for(fast_uint_t k=0;k<(len>>1);++k)a106_step(dest+2*k,&row,P,bucket2,fastbits,shift,pairs);
    }
    U[n-1]=T[0];
    libsais_free_aligned(fastbits);libsais_free_aligned(bucket2);
#ifdef A106_REPORT
    fprintf(stderr,"A106_INVERSE lanes=%d tagged_pairs_covered=%llu input_bytes=%d\n",A106_LANES,(unsigned long long)covered,n);
#else
    (void)covered;
#endif
    return 0;
}
