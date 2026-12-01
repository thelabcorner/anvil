/* A121: exact compact-page biPSI feasibility oracle and dense stage probe.
 * Includes the immutable vendored libsais translation unit. This is NOT a
 * deployable inverse: dense P, compact P, and a second output coexist in
 * oracle mode. Compact resident table bytes exclude construction peak.
 */
#define _POSIX_C_SOURCE 200809L
#include "libsais.c"
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <limits.h>
#if __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error A121 oracle currently requires little endian
#endif
#define PAGE_SHIFT 6u
#define PAGE_ROWS (1u<<PAGE_SHIFT)
#define HOLE UINT32_MAX
static uint64_t ns121(void) {
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t))abort();
    return (uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;
}
typedef struct {
    uint32_t offset,base;
    uint8_t bits,affine;
    uint16_t reserved;
} Page121;
typedef struct {
    Page121 *pages;
    uint8_t *bytes;
    uint32_t n,page_count,bytes_count;
    uint64_t affine_pages,zero_pages,holes;
} Pack121;
static unsigned width121(uint32_t x) {
    return x?32u-(unsigned)__builtin_clz(x):0;
}
static uint32_t value121(uint32_t p,uint32_t v,uint32_t n,int affine) {
    if(v==HOLE)return affine?2*n+1:n+1;
    return affine?(uint32_t)((int64_t)v-(int64_t)p+n):v;
}
static void free121(Pack121 *q) {
    free(q->pages);free(q->bytes);memset(q,0,sizeof(*q));
}
static int pack121(const sa_uint_t *P,uint32_t n,Pack121 *q) {
    q->n=n;q->page_count=(n+PAGE_ROWS)/PAGE_ROWS;
    q->pages=calloc(q->page_count,sizeof(Page121));
    if(!q->pages)return 0;
    uint64_t offset=0;
    for(uint32_t page=0;page<q->page_count;++page){
        uint32_t lo=page*PAGE_ROWS,hi=lo+PAGE_ROWS;
        if(hi>n+1)hi=n+1;
        uint32_t amin=UINT32_MAX,amax=0,dmin=UINT32_MAX,dmax=0;
        for(uint32_t i=lo;i<hi;++i){
            uint32_t v=P[i];
            if(v==HOLE)++q->holes;
            else if(v>n)goto fail;
            uint32_t a=value121(i,v,n,0),d=value121(i,v,n,1);
            if(a<amin)amin=a;if(a>amax)amax=a;
            if(d<dmin)dmin=d;if(d>dmax)dmax=d;
        }
        unsigned aw=width121(amax-amin),dw=width121(dmax-dmin);
        Page121 *h=q->pages+page;
        h->affine=dw<aw;h->bits=(uint8_t)(h->affine?dw:aw);
        h->base=h->affine?dmin:amin;
        q->affine_pages+=h->affine;q->zero_pages+=h->bits==0;
        if(offset>UINT32_MAX)goto fail;
        h->offset=(uint32_t)offset;
        offset+=((uint64_t)(hi-lo)*h->bits+7)/8;
    }
    if(q->holes!=2||offset>UINT32_MAX-8)goto fail;
    q->bytes_count=(uint32_t)offset;
    q->bytes=calloc((size_t)q->bytes_count+8,1);
    if(!q->bytes)goto fail;
    for(uint32_t p=0;p<=n;++p){
        const Page121 *h=q->pages+(p>>PAGE_SHIFT);
        uint32_t v=value121(p,P[p],n,h->affine)-h->base;
        if(!h->bits){if(v)goto fail;continue;}
        uint32_t bit=(p&(PAGE_ROWS-1))*h->bits;
        uint8_t *dst=q->bytes+h->offset+(bit>>3);
        uint64_t lane;memcpy(&lane,dst,8);
        lane|=(uint64_t)v<<(bit&7);
        memcpy(dst,&lane,8);
    }
    return 1;
fail:
    free121(q);return 0;
}
static inline uint32_t get121(const Pack121 *q,uint32_t p) {
    const Page121 *h=q->pages+(p>>PAGE_SHIFT);
    uint32_t v=h->base;
    if(h->bits){
        uint32_t bit=(p&(PAGE_ROWS-1))*h->bits;
        uint64_t lane;memcpy(&lane,q->bytes+h->offset+(bit>>3),8);
        v+=(uint32_t)((lane>>(bit&7))&((UINT64_C(1)<<h->bits)-1));
    }
    if(h->affine)return v==2*q->n+1?HOLE:(uint32_t)((int64_t)v+p-q->n);
    return v==q->n+1?HOLE:v;
}
/* Deliberately straightforward checked walk, grouped by the existing
 * independent checkpoints. Diagnostic traversal, NOT speed comparison. */
static int walk121(const Pack121 *q,uint8_t *U,uint8_t lastc,
                   uint32_t r,const int32_t *I,const sa_uint_t *bucket2,
                   const uint16_t *fastbits,unsigned shift) {
    uint32_t n=q->n,blocks=1+(n-1)/r;
    for(uint32_t base=0;base<blocks;base+=8){
        uint32_t lanes=blocks-base<8?blocks-base:8;
        uint32_t rows[8],steps[8];
        for(uint32_t l=0;l<lanes;++l){
            rows[l]=(uint32_t)I[base+l];
            uint32_t len=(base+l+1==blocks)?n-(base+l)*r:r;
            steps[l]=len/2;
        }
        for(uint32_t k=0;k<r/2;++k){
            for(uint32_t l=0;l<lanes;++l){
                if(k>=steps[l])continue;
                uint32_t p=rows[l];if(!p||p>n)return 0;
                uint32_t c=fastbits[p>>shift];
                while(c<65536&&bucket2[c]<=p)++c;
                if(c>=65536)return 0;
                uint32_t next=get121(q,p);
                if(next==HOLE||next>n)return 0;
                size_t pos=(size_t)(base+l)*r+2*k;
                U[pos]=(uint8_t)(c>>8);U[pos+1]=(uint8_t)c;
                rows[l]=next;
            }
        }
    }
    U[n-1]=lastc;return 1;
}
/* Public research entry, same arguments as the frozen inverse.
 * Profile mode does not construct compact pages, and uses the library's
 * actual dense walk. Oracle mode first verifies every dense row, then
 * reconstructs a second output independently via the exact packed table.
 */
int32_t a121_inverse(const uint8_t *T,uint8_t *U,int32_t *A,int32_t n,
                    const int32_t *freq,int32_t r,const int32_t *I) {
    if(!T||!U||!A||!I||n<2||n>134217728||r<2||r>n||(r&(r-1)))return -1;
    for(int32_t i=0;i<1+(n-1)/r;++i)if(I[i]<1||I[i]>n)return -1;
    const int oracle=getenv("A121_ORACLE")!=NULL;
    const uint8_t lastc=T[0];
    unsigned shift=0;while((n>>shift)>(1<<UNBWT_FASTBITS))++shift;
    size_t fastbytes=(1+(size_t)(n>>shift))*sizeof(uint16_t);
    sa_uint_t *bucket2=libsais_alloc_aligned(65536*sizeof(sa_uint_t),4096);
    uint16_t *fastbits=libsais_alloc_aligned(fastbytes,4096);
    Pack121 pack={0};uint8_t *other=NULL;int result=-1;
    if(!bucket2||!fastbits)goto done;
    sa_uint_t *P=(sa_uint_t *)A;
    if(oracle)memset(P,0xff,((size_t)n+1)*sizeof(*P));
    uint64_t t=ns121();
    libsais_unbwt_init_single(T,P,n,freq,(const sa_uint_t *)I,bucket2,fastbits);
    uint64_t init=ns121()-t,packing=0,verify=0,packedwalk=0;
    if(oracle){
        t=ns121();
        if(!pack121(P,(uint32_t)n,&pack))goto done;
        packing=ns121()-t;t=ns121();
        for(uint32_t p=0;p<=(uint32_t)n;++p)if(get121(&pack,p)!=P[p])goto done;
        verify=ns121()-t;
        other=malloc((size_t)n);if(!other)goto done;
        t=ns121();
        if(!walk121(&pack,other,lastc,(uint32_t)r,I,bucket2,fastbits,shift))goto done;
        packedwalk=ns121()-t;
    }
    t=ns121();
    libsais_unbwt_decode_omp(T,U,P,n,r,(const sa_uint_t *)I,bucket2,fastbits,1);
    uint64_t densewalk=ns121()-t;
    if(oracle&&memcmp(other,U,(size_t)n))goto done;
    uint64_t dense=((uint64_t)n+1)*sizeof(*P);
    uint64_t meta=(uint64_t)pack.page_count*sizeof(Page121);
    uint64_t compact=oracle?meta+pack.bytes_count+8:0;
    fprintf(stderr,"A121_INVERSE n=%d rate=%d oracle=%d init_ns=%llu dense_walk_ns=%llu packing_ns=%llu verify_ns=%llu packed_walk_ns=%llu dense_bytes=%llu compact_bytes=%llu page_bytes=%llu payload_bytes=%u affine_pages=%llu zero_pages=%llu holes=%llu bucket_bytes=%zu fastbits_bytes=%zu\n",
        n,r,oracle,(unsigned long long)init,(unsigned long long)densewalk,
        (unsigned long long)packing,(unsigned long long)verify,(unsigned long long)packedwalk,
        (unsigned long long)dense,(unsigned long long)compact,(unsigned long long)meta,pack.bytes_count,
        (unsigned long long)pack.affine_pages,(unsigned long long)pack.zero_pages,
        (unsigned long long)pack.holes,65536*sizeof(sa_uint_t),fastbytes);
    result=0;
done:
    free(other);free121(&pack);
    libsais_free_aligned(fastbits);libsais_free_aligned(bucket2);return result;
}
