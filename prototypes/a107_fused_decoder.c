/* A107 research-only decoder for valid A103/A102 encoder output.
 * No changes to existing wire bytes. Packed and split lookup are isolated
 * at compile time. Inverse BWT uses the pinned libsais documented U==T API.
 * Not a production hostile-input security certification.
 */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include "libsais.h"

#define MAX_FILE (128u*1024u*1024u)
#define TOT 4096u
#define RANS_L (1u<<23)
#ifndef A107_PACKED
#define A107_PACKED 0
#endif
typedef struct {const uint8_t *p,*e;} Cursor;
typedef struct {
#if A107_PACKED
    uint32_t slot[TOT];
#else
    uint8_t slot[TOT];
    uint16_t freq[256],start[256];
#endif
} Table;
typedef struct {
    Table *tab;
    uint8_t map[256],prev;
    Cursor data;
    uint32_t x,left;
} Rans;
static int u8(Cursor *c,uint8_t *v) {
    if(c->p==c->e)return 0;
    *v=*c->p++;return 1;
}
static int uvar(Cursor *c,uint32_t *v) {
    uint32_t x=0;
    for(unsigned i=0;i<5;++i){
        uint8_t b;if(!u8(c,&b)||(i==4&&b>15))return 0;
        x|=(uint32_t)(b&127)<<(7*i);
        if(b<128){if(i&&b==0)return 0;*v=x;return 1;}
    }
    return 0;
}
static uint32_t load32(const uint8_t *p){
    return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static int u32(Cursor *c,uint32_t *v){
    if((size_t)(c->e-c->p)<4)return 0;
    *v=load32(c->p);c->p+=4;return 1;
}
static int substream(Cursor *c,Cursor *d){
    uint32_t n;if(!uvar(c,&n)||n>(size_t)(c->e-c->p))return 0;
    d->p=c->p;d->e=c->p+n;c->p+=n;return 1;
}
static int table_read(Cursor *c,Table *t){
    uint32_t nz,f[256]={0},sum=0;
    if(!uvar(c,&nz)||nz>256||nz==0)return 0;
    for(uint32_t i=0;i<nz;++i){
        uint8_t sym;uint32_t v;
        if(!u8(c,&sym)||!uvar(c,&v)||!v||v>TOT||f[sym]||v>TOT-sum)return 0;
        f[sym]=v;sum+=v;
    }
    if(sum!=TOT)return 0;
    uint32_t start=0;
    for(unsigned sym=0;sym<256;++sym){
#if !A107_PACKED
        t->freq[sym]=(uint16_t)f[sym];t->start[sym]=(uint16_t)start;
#endif
        for(uint32_t off=0;off<f[sym];++off){
#if A107_PACKED
            /* 8-bit symbol, 12-bit frequency-minus-one, 12-bit slot offset.
             * Offset is relative to the start, so even freq=4096 fits. */
            t->slot[start+off]=((uint32_t)sym<<24)|((f[sym]-1)<<12)|off;
#else
            t->slot[start+off]=(uint8_t)sym;
#endif
        }
        start+=f[sym];
    }
    return 1;
}
static int rans_open(Rans *r,Cursor c,uint8_t mode,uint32_t bound){
    uint8_t m,k=1;uint32_t n;
    if(!u8(&c,&m)||m!=mode||!uvar(&c,&n)||n==0||n>bound)return 0;
    /* Empty streams are rejected just as the frozen A103 decoder rejects
     * their zero-frequency model. Do not silently extend the format. */
    if(mode==6){
        if(!u8(&c,&k)||!k||k>12)return 0;
        for(unsigned i=0;i<256;++i)if(!u8(&c,&r->map[i])||r->map[i]>=k)return 0;
    }
    r->tab=calloc(k,sizeof(Table));
    if(!r->tab)return 0;
    for(unsigned i=0;i<k;++i)if(!table_read(&c,r->tab+i))return 0;
    if(!substream(&c,&r->data)||c.p!=c.e||!u32(&r->data,&r->x)||r->x<RANS_L||r->x>=UINT32_C(0x80000000))return 0;
    r->left=n;r->prev=0;return 1;
}
static inline int rans_next(Rans *r,uint8_t *v){
    if(!r->left)return 0;
    Table *t=r->tab+r->map[r->prev];
    uint32_t slot=r->x&(TOT-1),x;
#if A107_PACKED
    uint32_t e=t->slot[slot];
    uint8_t sym=(uint8_t)(e>>24);
    x=(((e>>12)&(TOT-1))+1)*(r->x>>12)+(e&(TOT-1));
#else
    uint8_t sym=t->slot[slot];
    x=(uint32_t)t->freq[sym]*(r->x>>12)+slot-t->start[sym];
#endif
    while(x<RANS_L){
        uint8_t b;if(!u8(&r->data,&b))return 0;
        x=(x<<8)|b;
    }
    r->x=x;r->prev=sym;--r->left;*v=sym;return 1;
}
static int rans_done(const Rans *r){return r->left==0&&r->data.p==r->data.e&&r->x==RANS_L;}
static int run_len(Rans *r,uint32_t *value){
    uint32_t v=0;
    for(unsigned i=0;i<5;++i){
        uint8_t b;if(!rans_next(r,&b)||(i==4&&b>15))return 0;
        v|=(uint32_t)(b&127)<<(7*i);
        if(b<128){if(i&&b==0)return 0;*value=v;return 1;}
    }
    return 0;
}
static uint32_t crc_tab[8][256];
static void crc_init(void){
    for(unsigned i=0;i<256;++i){
        uint32_t c=i;
        for(unsigned k=0;k<8;++k)c=(c>>1)^((c&1)?UINT32_C(0xedb88320):0);
        crc_tab[0][i]=c;
    }
    for(unsigned j=1;j<8;++j)for(unsigned i=0;i<256;++i){
        uint32_t c=crc_tab[j-1][i];crc_tab[j][i]=(c>>8)^crc_tab[0][c&255];
    }
}
static uint32_t crc32_bytes(const uint8_t *p,size_t n){
    uint32_t c=UINT32_MAX;
    while(n>=8){
        uint32_t a=load32(p)^c,b=load32(p+4);
        c=crc_tab[7][a&255]^crc_tab[6][(a>>8)&255]^crc_tab[5][(a>>16)&255]^crc_tab[4][a>>24]^
          crc_tab[3][b&255]^crc_tab[2][(b>>8)&255]^crc_tab[1][(b>>16)&255]^crc_tab[0][b>>24];
        p+=8;n-=8;
    }
    while(n--){c=(c>>8)^crc_tab[0][(c^*p++)&255];}
    return ~c;
}
static int block_decode(uint8_t *wire,size_t wire_n,uint32_t expected,FILE *out){
    int ok=0;uint8_t *bwt=NULL;int32_t *indexes=NULL,*scratch=NULL;
    Rans tok={0},runs={0};Cursor c={wire,wire+wire_n},ts,rs;
    uint32_t n,crc,rate,count;
    if(wire_n<5||memcmp(wire,"A102\x01",5))goto done;
    c.p+=5;
    if(!uvar(&c,&n)||n!=expected||n<2||n>MAX_FILE||!u32(&c,&crc)||!uvar(&c,&rate)||rate<2||rate>n||(rate&(rate-1))||
       !uvar(&c,&count)||count!=1+(n-1)/rate||count>(1u<<20)||count>(size_t)(c.e-c.p)/4)goto done;
    indexes=malloc((size_t)count*sizeof(*indexes));if(!indexes)goto done;
    for(uint32_t i=0;i<count;++i){uint32_t j;if(!u32(&c,&j)||j<1||j>n)goto done;indexes[i]=(int32_t)j;}
    if(!substream(&c,&ts)||!substream(&c,&rs)||c.p!=c.e||
       !rans_open(&tok,ts,6,n)||!rans_open(&runs,rs,1,n))goto done;
    bwt=malloc(n);if(!bwt)goto done;
    uint8_t list[256];for(unsigned i=0;i<256;++i)list[i]=(uint8_t)i;
    uint32_t pos=0;
    while(tok.left){
        uint8_t rank;
        if(pos==n||!rans_next(&tok,&rank))goto done;
        if(rank==0){
            uint32_t len;
            if(!run_len(&runs,&len)||len>=n-pos)goto done;
            ++len;memset(bwt+pos,list[0],len);pos+=len;
        }else{
            uint8_t sym=list[rank];bwt[pos++]=sym;
            memmove(list+1,list,rank);list[0]=sym;
        }
    }
    if(pos!=n||!rans_done(&tok)||!rans_done(&runs))goto done;
    /* Eliminate both materialized entropy streams and the second n-byte
     * inverse output array. Release model/wire memory before inverse. */
    free(tok.tab);tok.tab=NULL;free(runs.tab);runs.tab=NULL;
    free(wire);wire=NULL;
    scratch=malloc(((size_t)n+1)*sizeof(*scratch));if(!scratch)goto done;
    if(libsais_unbwt_aux(bwt,bwt,scratch,(int32_t)n,NULL,(int32_t)rate,indexes)!=0)goto done;
    if(crc32_bytes(bwt,n)!=crc||fwrite(bwt,1,n,out)!=n)goto done;
    ok=1;
done:
    free(scratch);free(indexes);free(bwt);free(tok.tab);free(runs.tab);free(wire);
    return ok;
}
static int read32(FILE *in,uint32_t *v){
    uint8_t b[4];if(fread(b,1,4,in)!=4)return 0;*v=load32(b);return 1;
}
static int decode_file(FILE *in,FILE *out){
    uint8_t magic[5];uint32_t total,cap,count;
    if(fread(magic,1,5,in)!=5||memcmp(magic,"A103\x01",5)||!read32(in,&total)||
       !read32(in,&cap)||!read32(in,&count)||total<2||total>MAX_FILE||
       (cap!=262144&&cap!=1048576&&cap!=4194304)||count!=(total+cap-1)/cap)return 0;
    uint32_t remaining=total;
    for(uint32_t i=0;i<count;++i){
        uint32_t expected=remaining==cap+1?cap-1:(remaining<cap?remaining:cap),len;
        if(expected<2||!read32(in,&len)||len<5||len>4ull*expected)return 0;
        uint8_t *wire=malloc(len);if(!wire)return 0;
        if(fread(wire,1,len,in)!=len){free(wire);return 0;}
        if(!block_decode(wire,len,expected,out))return 0;
        remaining-=expected;
    }
    return remaining==0&&fgetc(in)==EOF&&!ferror(in);
}
int main(int argc,char **argv){
    if(argc!=4||strcmp(argv[1],"d")){fputs("usage: a107 d INPUT OUTPUT\n",stderr);return 2;}
    FILE *in=fopen(argv[2],"rb");if(!in){perror("input");return 1;}
    size_t len=strlen(argv[3]);char *tmp=malloc(len+32);
    if(!tmp){fclose(in);return 1;}
    snprintf(tmp,len+32,"%s.a107-part-XXXXXX",argv[3]);
    int fd=mkstemp(tmp);
    if(fd<0){perror("temporary output");free(tmp);fclose(in);return 1;}
    FILE *out=fdopen(fd,"wb");int ok=0;
    if(out){
        crc_init();ok=decode_file(in,out);
        if(fclose(out)!=0)ok=0;
    }else close(fd);
    fclose(in);
    /* Publish only complete, checksummed output, never overwrite a path. */
    if(ok&&link(tmp,argv[3])!=0)ok=0;
    unlink(tmp);free(tmp);
    if(!ok){fputs("a107: decode rejected or output failed\n",stderr);return 1;}
    return 0;
}
