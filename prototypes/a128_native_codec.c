/* A128: native C encoder for the exact A118 wire.
 * The encoder is a source-derived port of the frozen A118 model and
 * selection rules, not a new compression representation.
 * Reuse the A120 decoder, CRC and publication discipline.
 * Research valid-input scope; no hostile-input certification.
 */
#include "a127_decoder_entry.c"
#include <limits.h>
#include <sys/types.h>
#define A128_REGION 65536u
#define A128_CONTEXTS 12u
typedef struct { uint8_t *p;size_t n,cap; } Buf128;
typedef struct { uint16_t freq[256],start[256]; } Model128;
typedef struct { Model128 m[A128_CONTEXTS];uint8_t map[256],k; } Context128;
typedef struct { uint32_t bits,tot,lower; } Spec128;
static const Spec128 specs128[3]={{12,4096,1u<<23},{9,512,1u<<17},{8,256,1u<<16}};
static void release128(Buf128 *b){free(b->p);memset(b,0,sizeof(*b));}
static int append128(Buf128 *b,const void *p,size_t n){
    if(n>SIZE_MAX-b->n)return 0;
    size_t need=b->n+n;
    if(need>b->cap){
        size_t cap=b->cap?b->cap:64;
        while(cap<need){if(cap>SIZE_MAX/2){cap=need;break;}cap*=2;}
        uint8_t *q=realloc(b->p,cap);if(!q)return 0;
        b->p=q;b->cap=cap;
    }
    if(n)memcpy(b->p+b->n,p,n);
    b->n=need;return 1;
}
static int byte128(Buf128 *b,uint8_t v){return append128(b,&v,1);}
static unsigned varbytes128(uint32_t v,uint8_t a[5]){
    unsigned n=0;
    while(v>=128){a[n++]=(uint8_t)(v|128u);v>>=7;}
    a[n++]=(uint8_t)v;return n;
}
static int var128(Buf128 *b,uint32_t v){uint8_t a[5];unsigned n=varbytes128(v,a);return append128(b,a,n);}
static int filevar128(FILE *f,uint32_t v){uint8_t a[5];unsigned n=varbytes128(v,a);return fwrite(a,1,n,f)==n;}
static void le128(uint32_t v,uint8_t a[4]){
    a[0]=(uint8_t)v;a[1]=(uint8_t)(v>>8);a[2]=(uint8_t)(v>>16);a[3]=(uint8_t)(v>>24);
}
static int file32_128(FILE *f,uint32_t v){uint8_t a[4];le128(v,a);return fwrite(a,1,4,f)==4;}
static int model128(Model128 *m,const uint32_t count[256],uint32_t n,uint32_t tot){
    double exact[256]={0};uint32_t sum=0;
    memset(m,0,sizeof(*m));
    if(!n)return 0;
    for(unsigned i=0;i<256;++i)if(count[i]){
        exact[i]=(double)count[i]*tot/n;
        /* Positive values: conversion is the original floor operation. */
        uint32_t f=(uint32_t)exact[i];if(!f)f=1;
        m->freq[i]=(uint16_t)f;sum+=f;
    }
    while(sum<tot){
        int best=-1;double score=-1e100;
        for(int i=0;i<256;++i)if(count[i]){
            double sc=exact[i]-m->freq[i];if(sc>score){score=sc;best=i;}
        }
        if(best<0)return 0;
        ++m->freq[best];++sum;
    }
    while(sum>tot){
        int best=-1;double score=-1e100;
        for(int i=0;i<256;++i)if(m->freq[i]>1){
            double sc=m->freq[i]-exact[i];if(sc>score){score=sc;best=i;}
        }
        if(best<0)return 0;
        --m->freq[best];--sum;
    }
    uint32_t st=0;
    for(unsigned i=0;i<256;++i){m->start[i]=(uint16_t)st;st+=m->freq[i];}
    return st==tot;
}
/* sqrt arguments are sums of squares. Hosted x86-64 build lowers the
 * builtin to hardware sqrt with -fno-math-errno, no libm dependency.
 * Keep original floating-point operation order and no fast-math. */
static double invnorm128(const uint32_t row[256]){
    double n2=0;
    for(unsigned s=0;s<256;++s)n2+=(double)row[s]*row[s];
    return n2>0?1.0/__builtin_sqrt(n2):0;
}
static void assign128(const uint32_t (*cnt)[256],const uint32_t pt[256],
                      const double (*centroid)[256],const double cnorm[A128_CONTEXTS],
                      uint8_t group[256]){
    for(unsigned p=0;p<256;++p){
        if(!pt[p]){group[p]=0;continue;}
        double inv=invnorm128(cnt[p]),best=1e300;uint8_t bg=0;
        for(unsigned g=0;g<A128_CONTEXTS;++g){
            if(cnorm[g]<=0)continue;
            double ct=0;
            for(unsigned s=0;s<256;++s)ct+=(double)cnt[p][s]*inv*centroid[g][s];
            double d=1.0-ct;if(d<best){best=d;bg=(uint8_t)g;}
        }
        group[p]=bg;
    }
}
static int ctx128(Context128 *cm,const uint8_t *src,uint32_t n){
    uint32_t (*cnt)[256]=calloc(256,sizeof(*cnt));
    if(!cnt)return 0;
    uint32_t pt[256]={0};uint8_t group[256]={0},seeded[256]={0};
    double centroid[A128_CONTEXTS][256]={{0}},cnorm[A128_CONTEXTS]={0};
    uint8_t prev=0;int ok=0;memset(cm,0,sizeof(*cm));
    for(uint32_t i=0;i<n;++i){++cnt[prev][src[i]];++pt[prev];prev=src[i];}
    /* Reverse lexicographic ordering of (previous total, byte). */
    for(unsigned g=0;g<A128_CONTEXTS;++g){
        int best=-1;
        for(int p=0;p<256;++p)if(pt[p]&&!seeded[p]&&
            (best<0||pt[p]>pt[best]||(pt[p]==pt[best]&&p>best)))best=p;
        if(best<0)break;
        seeded[best]=1;double inv=invnorm128(cnt[best]);
        for(unsigned s=0;s<256;++s){
            centroid[g][s]=(double)cnt[best][s]*inv;
            cnorm[g]+=centroid[g][s]*centroid[g][s];
        }
        cnorm[g]=__builtin_sqrt(cnorm[g]);
    }
    for(unsigned it=0;it<3;++it){
        assign128(cnt,pt,centroid,cnorm,group);
        double sum[A128_CONTEXTS][256]={{0}},c2[A128_CONTEXTS]={0};
        for(unsigned p=0;p<256;++p){
            unsigned g=group[p];double inv=invnorm128(cnt[p]);
            for(unsigned s=0;s<256;++s){
                double v=(double)cnt[p][s]*inv;sum[g][s]+=v;c2[g]+=v*v;
            }
        }
        for(unsigned g=0;g<A128_CONTEXTS;++g){
            if(c2[g]>0){
                double inv=1.0/__builtin_sqrt(c2[g]);
                for(unsigned s=0;s<256;++s)centroid[g][s]=sum[g][s]*inv;
                cnorm[g]=1.0;
            }else{memset(centroid[g],0,sizeof(centroid[g]));cnorm[g]=0;}
        }
    }
    assign128(cnt,pt,centroid,cnorm,group);
    uint8_t renum[A128_CONTEXTS]={0},keff=0;
    uint32_t gc[A128_CONTEXTS][256]={{0}};
    for(unsigned g=0;g<A128_CONTEXTS;++g){
        int any=0;
        for(unsigned p=0;p<256;++p)if(group[p]==g&&pt[p])any=1;
        if(!any)continue;
        renum[g]=keff++;
        for(unsigned p=0;p<256;++p)if(group[p]==g)
            for(unsigned s=0;s<256;++s)gc[renum[g]][s]+=cnt[p][s];
    }
    if(!keff)goto done;
    cm->k=keff;
    for(unsigned p=0;p<256;++p)cm->map[p]=renum[group[p]];
    for(unsigned g=0;g<keff;++g){
        uint32_t total=0;for(unsigned s=0;s<256;++s)total+=gc[g][s];
        /* Original synthetic stream is exactly this histogram. */
        if(!model128(&cm->m[g],gc[g],total,4096))goto done;
    }
    ok=1;
done:
    free(cnt);return ok;
}
static int write_model128(Buf128 *b,const Model128 *m){
    uint32_t nz=0;for(unsigned i=0;i<256;++i)nz+=m->freq[i]!=0;
    if(!var128(b,nz))return 0;
    for(unsigned i=0;i<256;++i)if(m->freq[i])
        if(!byte128(b,(uint8_t)i)||!var128(b,m->freq[i]))return 0;
    return 1;
}
static int payload128(Buf128 *b,const uint8_t *src,uint32_t n,const Context128 *cm,Spec128 sp){
    Buf128 emitted={0};uint32_t x=sp.lower;int ok=0;
    for(uint32_t i=n;i-->0;){
        const Model128 *m=&cm->m[cm->map[i?src[i-1]:0]];
        uint32_t f=m->freq[src[i]],st=m->start[src[i]];
        if(!f)goto done;
        uint32_t xmax=((sp.lower>>sp.bits)<<8)*f;
        while(x>=xmax){if(!byte128(&emitted,(uint8_t)x))goto done;x>>=8;}
        x=((x/f)<<sp.bits)+(x%f)+st;
    }
    if(emitted.n>UINT32_MAX-4||!var128(b,(uint32_t)emitted.n+4))goto done;
    uint8_t a[4];le128(x,a);if(!append128(b,a,4))goto done;
    for(size_t i=emitted.n;i-->0;)if(!byte128(b,emitted.p[i]))goto done;
    ok=1;
done:
    release128(&emitted);return ok;
}
static int stream128(const uint8_t *src,uint32_t n,Buf128 *best){
    best->n=0;
    if(!byte128(best,0)||!var128(best,n)||!append128(best,src,n))return 0;
    if(n<16)return 1;
    uint32_t count[256]={0};for(uint32_t i=0;i<n;++i)++count[src[i]];
    Buf128 trial={0};Context128 cm;int ok=0;
    for(unsigned mode=1;mode<=4;++mode){
        if(mode==4&&n<4096)break;
        memset(&cm,0,sizeof(cm));cm.k=1;trial.n=0;
        unsigned wiremode=mode==4?6:mode;
        Spec128 sp=specs128[mode==4?0:mode-1];
        if(mode==4){if(!ctx128(&cm,src,n))goto done;}
        else if(!model128(&cm.m[0],count,n,sp.tot))goto done;
        if(!byte128(&trial,(uint8_t)wiremode)||!var128(&trial,n))goto done;
        if(mode==4&&(!byte128(&trial,cm.k)||!append128(&trial,cm.map,256)))goto done;
        for(unsigned g=0;g<cm.k;++g)if(!write_model128(&trial,&cm.m[g]))goto done;
        if(!payload128(&trial,src,n,&cm,sp))goto done;
        if(trial.n<best->n){Buf128 tmp=*best;*best=trial;trial=tmp;}
    }
    ok=1;
done:
    release128(&trial);return ok;
}
static int write_stream128(FILE *out,const Buf128 *b){
    return b->n<=UINT32_MAX&&filevar128(out,(uint32_t)b->n)&&fwrite(b->p,1,b->n,out)==b->n;
}
static int block128(FILE *out,const uint8_t *src,uint32_t n,int mode){
    uint8_t *bwt=malloc(n);int32_t *scratch=malloc((size_t)n*sizeof(*scratch));
    uint32_t rate=2,target=(n+1023)/1024;
    while(rate<target)rate<<=1;
    uint32_t count=1+(n-1)/rate;
    int32_t *indexes=malloc((size_t)count*sizeof(*indexes));
    Buf128 heads={0},lengths={0},hs={0},ls={0};int ok=0;
    if(!bwt||!scratch||!indexes)goto done;
    if(libsais_bwt_aux(src,bwt,scratch,(int32_t)n,0,NULL,(int32_t)rate,indexes)!=0)goto done;
    free(scratch);scratch=NULL;
    uint32_t nruns=1;
    for(uint32_t i=1;i<n;++i)nruns+=bwt[i]!=bwt[i-1];
    if(!filevar128(out,n)||!file32_128(out,crc32_bytes(src,n))||!filevar128(out,rate)||!filevar128(out,count))goto done;
    for(uint32_t i=0;i<count;++i)if(indexes[i]<1||(uint32_t)indexes[i]>n||!file32_128(out,(uint32_t)indexes[i]))goto done;
    if(!filevar128(out,nruns)||!filevar128(out,(nruns+A128_REGION-1)/A128_REGION))goto done;
    uint8_t list[256],pos[256];
    for(unsigned i=0;i<256;++i)list[i]=pos[i]=(uint8_t)i;
    uint32_t emitted=0,at=0;
    while(at<n){
        heads.n=lengths.n=0;
        while(at<n&&heads.n<A128_REGION){
            uint8_t v=bwt[at],head=v;uint32_t end=at+1;
            while(end<n&&bwt[end]==v)++end;
            if(mode){
                unsigned rank=pos[v];head=(uint8_t)rank;
                for(unsigned j=rank;j>0;--j){list[j]=list[j-1];pos[list[j]]=(uint8_t)j;}
                list[0]=v;pos[v]=0;
            }
            if(!byte128(&heads,head)||!var128(&lengths,end-at-1))goto done;
            at=end;
        }
        if(!stream128(heads.p,(uint32_t)heads.n,&hs)||!stream128(lengths.p,(uint32_t)lengths.n,&ls)||
           !write_stream128(out,&hs)||!write_stream128(out,&ls))goto done;
        emitted+=(uint32_t)heads.n;
    }
    ok=emitted==nruns&&at==n;
done:
    free(bwt);free(scratch);free(indexes);
    release128(&heads);release128(&lengths);release128(&hs);release128(&ls);
    return ok;
}
static int encode128(FILE *in,FILE *out,int mode){
    if(fseeko(in,0,SEEK_END)!=0)return 0;
    off_t end=ftello(in);
    if(end<2||end>MAX_FILE||fseeko(in,0,SEEK_SET)!=0)return 0;
    uint32_t total=(uint32_t)end,cap=CAP114,remain=total;
    uint8_t *src=malloc(cap);if(!src)return 0;
    int ok=0;
    if(fwrite("A118\x01",1,5,out)!=5||!filevar128(out,total)||!filevar128(out,cap)||
       !filevar128(out,A128_REGION)||!filevar128(out,(uint32_t)mode)||!filevar128(out,(total+cap-1)/cap))goto done;
    while(remain){
        uint32_t n=remain==cap+1?cap-1:(remain<cap?remain:cap);
        if(n<2||fread(src,1,n,in)!=n||!block128(out,src,n,mode))goto done;
        remain-=n;
    }
    ok=fgetc(in)==EOF&&!ferror(in);
done:
    free(src);return ok;
}
int main(int argc,char **argv){
    if(argc>=2&&!strcmp(argv[1],"d"))return a127_decode_entry(argc,argv);
    if(argc!=5||strcmp(argv[1],"c")||(strcmp(argv[4],"direct")&&strcmp(argv[4],"rank")))return 2;
    FILE *in=fopen(argv[2],"rb");if(!in)return 1;
    size_t len=strlen(argv[3]);char *tmp=malloc(len+32);
    if(!tmp){fclose(in);return 1;}
    snprintf(tmp,len+32,"%s.a128-part-XXXXXX",argv[3]);
    int fd=mkstemp(tmp);if(fd<0){free(tmp);fclose(in);return 1;}
    FILE *out=fdopen(fd,"wb");int ok=0;
    if(out){crc_init();ok=encode128(in,out,!strcmp(argv[4],"rank"));if(fclose(out)!=0)ok=0;}
    else close(fd);
    fclose(in);if(ok&&link(tmp,argv[3])!=0)ok=0;
    unlink(tmp);free(tmp);return ok?0:1;
}
