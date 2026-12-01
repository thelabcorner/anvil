/* A122: joint direct-head/length-class decoder, exact experimental wire.
 * Research-only; valid encoder-produced frame scope, not hostile-input certification.
 * Reuse CRC, scalar little-endian helpers and publication discipline from A107.
 */
#define A107_PACKED 0
#define main a107_unused_main
#include "a107_fused_decoder.c"
#undef main
#define CAP114 1048576u
typedef struct {
    Table tables[12];
    uint8_t map[256],prev,bits;
    uint32_t mask,lower,x,left;
    Cursor data;
    int raw;
} Region;
static int file_var(FILE *in,uint32_t *v){
    uint8_t buf[5];
    for(unsigned i=0;i<5;++i){
        int b=fgetc(in);if(b==EOF)return 0;buf[i]=(uint8_t)b;
        if(!(b&128)){Cursor c={buf,buf+i+1};return uvar(&c,v)&&c.p==c.e;}
    }
    return 0;
}
static int model_read(Cursor *c,Table *t,uint32_t total){
    uint32_t nz,sum=0;
    memset(t->freq,0,sizeof(t->freq));
    if(!uvar(c,&nz)||nz==0||nz>256)return 0;
    for(uint32_t i=0;i<nz;++i){
        uint8_t s;uint32_t f;
        if(!u8(c,&s)||!uvar(c,&f)||!f||f>total-sum||t->freq[s])return 0;
        t->freq[s]=(uint16_t)f;sum+=f;
    }
    if(sum!=total)return 0;
    uint32_t start=0;
    for(unsigned s=0;s<256;++s){
        t->start[s]=(uint16_t)start;
        if(t->freq[s])memset(t->slot+start,(int)s,t->freq[s]);
        start+=t->freq[s];
    }
    return 1;
}
static int region_open(Region *r,const uint8_t *wire,size_t len,uint32_t bound){
    Cursor c={wire,wire+len};
    uint8_t mode,k=1;uint32_t n;
    if(!u8(&c,&mode)||!uvar(&c,&n)||n>bound)return 0;
    r->raw=mode==0;r->left=n;r->prev=0;r->x=0;
    if(r->raw){
        if((size_t)(c.e-c.p)!=n)return 0;
        r->data=c;return 1;
    }
    if(n==0)return 0;
    switch(mode){
        case 1:case 6:r->bits=12;r->lower=1u<<23;break;
        case 2:r->bits=9;r->lower=1u<<17;break;
        case 3:r->bits=8;r->lower=1u<<16;break;
        default:return 0;
    }
    uint32_t total=1u<<r->bits;r->mask=total-1;
    memset(r->map,0,sizeof(r->map));
    if(mode==6){
        if(!u8(&c,&k)||k==0||k>12)return 0;
        for(unsigned i=0;i<256;++i)if(!u8(&c,&r->map[i])||r->map[i]>=k)return 0;
    }
    for(unsigned i=0;i<k;++i)if(!model_read(&c,r->tables+i,total))return 0;
    if(!substream(&c,&r->data)||c.p!=c.e||!u32(&r->data,&r->x)||
       r->x<r->lower||r->x>=r->lower*256u)return 0;
    return 1;
}
static inline int region_next(Region *r,uint8_t *v){
    if(!r->left)return 0;
    if(r->raw){if(!u8(&r->data,v))return 0;--r->left;return 1;}
    Table *t=r->tables+r->map[r->prev];
    uint32_t slot=r->x&r->mask;
    uint8_t s=t->slot[slot];
    uint32_t x=(uint32_t)t->freq[s]*(r->x>>r->bits)+slot-t->start[s];
    while(x<r->lower){uint8_t b;if(!u8(&r->data,&b))return 0;x=(x<<8)|b;}
    r->x=x;r->prev=s;--r->left;*v=s;return 1;
}
static int region_done(const Region *r){
    return !r->left&&r->data.p==r->data.e&&(r->raw||r->x==r->lower);
}
static int region_run(Region *r,uint32_t *value){
    uint8_t b[5];
    for(unsigned i=0;i<5;++i){
        if(!region_next(r,&b[i]))return 0;
        if(!(b[i]&128)){Cursor c={b,b+i+1};return uvar(&c,value)&&c.p==c.e;}
    }
    return 0;
}
/* The original encoder always selects a stream no larger than its raw arm:
 * one mode byte + <=5 length bytes + raw bytes. Bound allocations accordingly.
 */
static int read_region(FILE *in,uint32_t bound,uint8_t **wire,uint32_t *len){
    if(!file_var(in,len)||!*len||*len>bound+6u)return 0;
    *wire=malloc(*len);if(!*wire)return 0;
    return fread(*wire,1,*len,in)==*len;
}
/* A120: same bounded regional entropy implementation as A114. Each
 * maximal run carries exactly one direct byte or MTF rank and one length.
 * Both lanes share the same parser and length fast path. */
static int length120(Region *r,uint32_t *v){
    uint8_t first;
    if(!region_next(r,&first))return 0;
    if(first<128){*v=first;return 1;}
    uint8_t bytes[5]={first};
    for(unsigned i=1;i<5;++i){
        if(!region_next(r,bytes+i))return 0;
        if(!(bytes[i]&128)){
            Cursor c={bytes,bytes+i+1};return uvar(&c,v)&&c.p==c.e;
        }
    }
    return 0;
}
/* Joint entropy format: 9-bit symbol, 12-bit frequency-minus-one,
 * 12-bit offset in the symbol interval. One 64-bit indexed load per step.
 * Single and four-state lanes preserve the same previous-head context.
 */
#define JOINT_L (1u<<23)
typedef struct {
    uint64_t entries[12][4096];
    uint8_t map[256],prev,mode,lanes,next;
    uint32_t x[4],left,bits;
    unsigned have;
    Cursor data;
} Joint122;
static int joint_open(Joint122 *j,const uint8_t *wire,size_t len,uint32_t n,uint32_t lanes){
    Cursor c={wire,wire+len};
    uint8_t mode,k=1;
    if(!u8(&c,&mode)||!n||n>65536u||(lanes!=1&&lanes!=4))return 0;
    j->mode=mode;j->lanes=(uint8_t)lanes;j->prev=0;j->next=0;j->left=n;j->bits=0;j->have=0;
    if(mode==0){
        if((size_t)(c.e-c.p)!=((size_t)9*n+7)/8)return 0;
        j->data=c;return 1;
    }
    if(mode!=1&&mode!=2)return 0;
    memset(j->map,0,sizeof(j->map));
    if(mode==2){
        if(!u8(&c,&k)||!k||k>12)return 0;
        for(unsigned i=0;i<256;++i)if(!u8(&c,&j->map[i])||j->map[i]>=k)return 0;
    }
    for(unsigned g=0;g<k;++g){
        uint16_t freq[512]={0};
        uint32_t nz,sum=0;
        if(!uvar(&c,&nz)||!nz||nz>512)return 0;
        for(uint32_t t=0;t<nz;++t){
            uint32_t s,f;
            if(!uvar(&c,&s)||s>=512||!uvar(&c,&f)||!f||f>4096-sum||freq[s])return 0;
            freq[s]=(uint16_t)f;sum+=f;
        }
        if(sum!=4096)return 0;
        uint32_t start=0;
        for(uint32_t s=0;s<512;++s){
            uint32_t f=freq[s];
            if(!f)continue;
            uint64_t base=(uint64_t)s|((uint64_t)(f-1)<<9);
            for(uint32_t o=0;o<f;++o)j->entries[g][start+o]=base|((uint64_t)o<<21);
            start+=f;
        }
    }
    for(unsigned i=0;i<lanes;++i){
        if(!u32(&c,&j->x[i])||j->x[i]<JOINT_L||j->x[i]>=JOINT_L*256u)return 0;
    }
    j->data=c;return 1;
}
static inline int joint_next(Joint122 *j,uint16_t *s){
    if(!j->left)return 0;
    if(j->mode==0){
        while(j->have<9){
            uint8_t b;if(!u8(&j->data,&b))return 0;
            j->bits|=(uint32_t)b<<j->have;j->have+=8;
        }
        *s=(uint16_t)(j->bits&511u);j->bits>>=9;j->have-=9;
    }else{
        unsigned i=j->next;
        uint32_t x=j->x[i],slot=x&4095u;
        uint64_t entry=j->entries[j->map[j->prev]][slot];
        uint32_t f=(uint32_t)((entry>>9)&4095u)+1;
        x=f*(x>>12)+(uint32_t)(entry>>21);
        while(x<JOINT_L){uint8_t b;if(!u8(&j->data,&b))return 0;x=(x<<8)|b;}
        j->x[i]=x;j->next=(uint8_t)((i+1)&(j->lanes-1));
        *s=(uint16_t)(entry&511u);j->prev=(uint8_t)*s;
    }
    --j->left;return 1;
}
static int joint_done(const Joint122 *j){
    if(j->left||j->data.p!=j->data.e)return 0;
    if(j->mode==0)return j->bits==0;
    for(unsigned i=0;i<j->lanes;++i)if(j->x[i]!=JOINT_L)return 0;
    return 1;
}
static int decode_block122(FILE *in,FILE *out,uint32_t n,uint32_t lanes,Joint122 *heads,Region *lengths){
    int ok=0;
    uint32_t raw,crc,rate,count,nt,nr;
    int32_t *indexes=NULL,*scratch=NULL;
    uint8_t *bwt=NULL,*hw=NULL,*lw=NULL;
    if(!file_var(in,&raw)||raw!=n||!read32(in,&crc)||!file_var(in,&rate)||
       rate<2||rate>n||(rate&(rate-1))||!file_var(in,&count)||count!=1+(n-1)/rate)return 0;
    indexes=malloc((size_t)count*sizeof(*indexes));if(!indexes)goto done;
    for(uint32_t i=0;i<count;++i){
        uint32_t v;if(!read32(in,&v)||v<1||v>n)goto done;indexes[i]=(int32_t)v;
    }
    if(!file_var(in,&nt)||!nt||nt>n||!file_var(in,&nr)||nr!=(nt+65535u)/65536u)goto done;
    bwt=malloc(n);if(!bwt)goto done;
    uint8_t prev=0;uint32_t pos=0,remaining=nt;
    for(uint32_t i=0;i<nr;++i){
        uint32_t expected=remaining<65536u?remaining:65536u,hl,ll;
        uint32_t bound=(9*expected+7)/8;
        if(!read_region(in,bound,&hw,&hl)||hl>bound+1||
           !read_region(in,n,&lw,&ll)||
           !joint_open(heads,hw,hl,expected,lanes)||!region_open(lengths,lw,ll,n))goto done;
        while(heads->left){
            uint16_t token;
            if(pos==n||!joint_next(heads,&token))goto done;
            uint8_t s=(uint8_t)token;
            if(pos&&s==prev)goto done;
            prev=s;
            if(!(token&256u))bwt[pos++]=s;
            else{
                uint32_t len;
                if(n-pos<2||!length120(lengths,&len)||len>n-pos-2)goto done;
                len+=2;memset(bwt+pos,s,len);pos+=len;
            }
        }
        if(!joint_done(heads)||!region_done(lengths))goto done;
        free(hw);hw=NULL;free(lw);lw=NULL;remaining-=expected;
    }
    if(remaining||pos!=n)goto done;
    scratch=malloc(((size_t)n+1)*sizeof(*scratch));if(!scratch)goto done;
    if(libsais_unbwt_aux(bwt,bwt,scratch,(int32_t)n,NULL,(int32_t)rate,indexes)!=0)goto done;
    if(crc32_bytes(bwt,n)!=crc||fwrite(bwt,1,n,out)!=n)goto done;
    ok=1;
done:
    free(indexes);free(scratch);free(bwt);free(hw);free(lw);return ok;
}
static int decode122(FILE *in,FILE *out){
    uint8_t magic[5];uint32_t total,cap,region,lanes,count;
    if(fread(magic,1,5,in)!=5||memcmp(magic,"A122\x01",5)||
       !file_var(in,&total)||total<2||total>MAX_FILE||!file_var(in,&cap)||cap!=CAP114||
       !file_var(in,&region)||region!=65536u||!file_var(in,&lanes)||(lanes!=1&&lanes!=4)||
       !file_var(in,&count)||count!=(total+cap-1)/cap)return 0;
    Joint122 *heads=malloc(sizeof(*heads));Region *lengths=malloc(sizeof(*lengths));
    if(!heads||!lengths){free(heads);free(lengths);return 0;}
    uint32_t rem=total;int ok=1;
    for(uint32_t i=0;i<count;++i){
        uint32_t n=rem==cap+1?cap-1:(rem<cap?rem:cap);
        if(n<2||!decode_block122(in,out,n,lanes,heads,lengths)){ok=0;break;}
        rem-=n;
    }
    free(heads);free(lengths);return ok&&rem==0&&fgetc(in)==EOF&&!ferror(in);
}
int main(int argc,char **argv){
    if(argc!=4||strcmp(argv[1],"d"))return 2;
    FILE *in=fopen(argv[2],"rb");if(!in)return 1;
    size_t len=strlen(argv[3]);char *tmp=malloc(len+32);
    if(!tmp){fclose(in);return 1;}
    snprintf(tmp,len+32,"%s.a122-part-XXXXXX",argv[3]);
    int fd=mkstemp(tmp);if(fd<0){free(tmp);fclose(in);return 1;}
    FILE *out=fdopen(fd,"wb");int ok=0;
    if(out){crc_init();ok=decode122(in,out);if(fclose(out)!=0)ok=0;}else close(fd);
    fclose(in);if(ok&&link(tmp,argv[3])!=0)ok=0;
    unlink(tmp);free(tmp);return ok?0:1;
}
