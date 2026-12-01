/* A125: exact run-span biPSI construction on frozen libsais.
 * Both production-timing arms share the wrapper, allocation, histogram,
 * bucket setup and traversal; only the scatter loop differs.
 * A125_CHECK is a separately compiled differential build, never timed.
 */
#define _POSIX_C_SOURCE 200809L
#include "libsais.c"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifndef A125_SPAN
#define A125_SPAN 1
#endif
#ifndef A125_CHECK
#define A125_CHECK 0
#endif
typedef struct { uint64_t span_rows,scalar_rows,skipped; } Counts125;
static inline uint64_t load125(const uint8_t *p){
    uint64_t v;memcpy(&v,p,8);return v;
}
static inline uint64_t repeat125(uint8_t v){
    return (uint64_t)v*UINT64_C(0x0101010101010101);
}
/* Same row order and sentinel exclusion as the original calculate_biPSI.
 * A span is legal ONLY if both source and matched F-interval consist of
 * eight identical bytes and the latter does not straddle the sentinel.
 * Then all eight writes target one monotonically advancing pair bucket.
 */
static void span_segment125(const uint8_t *T,sa_uint_t *P,sa_uint_t *b1,
                            sa_uint_t *b2,uint32_t n,uint32_t index,
                            uint32_t row,uint32_t end,uint32_t adjust,
                            Counts125 *counts){
    while(row<end){
        const uint8_t *src=T+row-adjust;
        uint32_t c=*src,p=b1[c];
        if(end-row>=8&&src[1]==c&&load125(src)==repeat125((uint8_t)c)&&
           ((p+7<index)||(p>index&&p+7<=n))){
            const uint8_t *target=T+p-(p>index);
            uint8_t d=*target;
            if(load125(target)==repeat125(d)){
                uint32_t w=((uint32_t)d<<8)|c;
                uint32_t base=b2[w];
                b1[c]=p+8;b2[w]=base+8;
                for(uint32_t k=0;k<8;++k)P[base+k]=row+k;
#if A125_CHECK
                counts->span_rows+=8;
#endif
                row+=8;continue;
            }
        }
        b1[c]=p+1;
        if(p!=index){
            uint32_t w=((uint32_t)T[p-(p>index)]<<8)|c;
            P[b2[w]++]=row;
#if A125_CHECK
            ++counts->scalar_rows;
#endif
        }
#if A125_CHECK
        else ++counts->skipped;
#endif
        ++row;
    }
    (void)counts;
}
static void init125(const uint8_t *T,sa_uint_t *P,sa_sint_t n,
                    const sa_sint_t *freq,const sa_uint_t *I,
                    sa_uint_t *b2,uint16_t *fastbits,Counts125 *counts){
#if A125_SPAN
    sa_uint_t b1[256];
    if(freq)memcpy(b1,freq,sizeof(b1));
    else{
        memset(b1,0,sizeof(b1));
        libsais_unbwt_compute_histogram(T,n,b1);
    }
    memset(b2,0,65536*sizeof(*b2));
    uint32_t index=I[0];
    unsigned shift=0;while((n>>shift)>(1<<UNBWT_FASTBITS))++shift;
    libsais_unbwt_compute_bigram_histogram_single(T,b1,b2,index);
    libsais_unbwt_calculate_fastbits(b2,fastbits,T[0],shift);
    span_segment125(T,P,b1,b2,(uint32_t)n,index,0,index,0,counts);
    span_segment125(T,P,b1,b2,(uint32_t)n,index,index+1,(uint32_t)n+1,1,counts);
#else
    (void)counts;
    libsais_unbwt_init_single(T,P,n,freq,I,b2,fastbits);
#endif
}
int32_t a125_inverse(const uint8_t *T,uint8_t *U,int32_t *A,int32_t n,
                    const int32_t *freq,int32_t r,const int32_t *I){
    if(!T||!U||!A||!I||n<2||n>1048576||r<2||r>n||(r&(r-1)))return -1;
    for(int32_t i=0;i<1+(n-1)/r;++i)if(I[i]<1||I[i]>n)return -1;
    unsigned shift=0;while((n>>shift)>(1<<UNBWT_FASTBITS))++shift;
    size_t fastbytes=(1+(size_t)(n>>shift))*sizeof(uint16_t);
    size_t pbytes=((size_t)n+1)*sizeof(sa_uint_t),bbytes=65536*sizeof(sa_uint_t);
    sa_uint_t *P=(sa_uint_t *)A;
    sa_uint_t *b2=libsais_alloc_aligned(bbytes,4096);
    uint16_t *fastbits=libsais_alloc_aligned(fastbytes,4096);
    Counts125 counts={0};int result=-1;
#if A125_CHECK
    sa_uint_t *refP=NULL,*refB=NULL;uint16_t *refF=NULL;
#endif
    if(!b2||!fastbits)goto done;
#if A125_CHECK
    memset(P,0xff,pbytes);memset(fastbits,0,fastbytes);
    refP=malloc(pbytes);refB=malloc(bbytes);refF=malloc(fastbytes);
    if(!refP||!refB||!refF)goto done;
    memset(refP,0xff,pbytes);memset(refF,0,fastbytes);
    libsais_unbwt_init_single(T,refP,n,freq,(const sa_uint_t *)I,refB,refF);
#endif
    init125(T,P,n,freq,(const sa_uint_t *)I,b2,fastbits,&counts);
#if A125_CHECK
    if(memcmp(P,refP,pbytes)||memcmp(b2,refB,bbytes)||memcmp(fastbits,refF,fastbytes)||
       counts.span_rows+counts.scalar_rows+counts.skipped!=(uint32_t)n||counts.skipped!=1){
        fprintf(stderr,"A125_DIFFERENTIAL_FAILURE n=%d primary=%d\n",n,I[0]);goto done;
    }
    fprintf(stderr,"A125_SPAN n=%d primary=%d span_rows=%llu scalar_rows=%llu skipped=%llu\n",
        n,I[0],(unsigned long long)counts.span_rows,(unsigned long long)counts.scalar_rows,
        (unsigned long long)counts.skipped);
#endif
    libsais_unbwt_decode_omp(T,U,P,n,r,(const sa_uint_t *)I,b2,fastbits,1);
    result=0;
done:
#if A125_CHECK
    free(refP);free(refB);free(refF);
#endif
    libsais_free_aligned(fastbits);libsais_free_aligned(b2);
    (void)pbytes;
    return result;
}
