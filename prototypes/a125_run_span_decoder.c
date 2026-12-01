/* A125: unchanged maximal-run reconstruction with controlled inverse initializer.
 * Research-only; valid encoder-produced frame scope, not hostile-input certification.
 * Reuse CRC, scalar little-endian helpers and publication discipline from A107.
 */
#define A107_PACKED 0
#define main a107_unused_main
#include "a107_fused_decoder.c"
#undef main
#define CAP114 1048576u
extern int32_t a125_inverse(const uint8_t*,uint8_t*,int32_t*,int32_t,const int32_t*,int32_t,const int32_t*);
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
static int decode_block120(FILE *in,FILE *out,uint32_t n,uint32_t mode,Region *heads,Region *lengths){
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
    uint8_t list[256],prev=0;for(unsigned i=0;i<256;++i)list[i]=(uint8_t)i;
    uint32_t pos=0,remaining=nt;
    for(uint32_t i=0;i<nr;++i){
        uint32_t expected=remaining<65536u?remaining:65536u,hl,ll;
        if(!read_region(in,expected,&hw,&hl)||!read_region(in,n,&lw,&ll)||
           !region_open(heads,hw,hl,expected)||heads->left!=expected||!region_open(lengths,lw,ll,n))goto done;
        while(heads->left){
            uint8_t head,s;
            uint32_t len;
            if(pos==n||!region_next(heads,&head)||!length120(lengths,&len)||len>=n-pos)goto done;
            if(mode){
                s=list[head];
                if(head){memmove(list+1,list,head);list[0]=s;}
            }else s=head;
            if(pos&&s==prev)goto done;
            prev=s;
            if(!len)bwt[pos++]=s;
            else {++len;memset(bwt+pos,s,len);pos+=len;}
        }
        if(!region_done(heads)||!region_done(lengths))goto done;
        free(hw);hw=NULL;free(lw);lw=NULL;
        remaining-=expected;
    }
    if(remaining||pos!=n)goto done;
    scratch=malloc(((size_t)n+1)*sizeof(*scratch));if(!scratch)goto done;
    if(a125_inverse(bwt,bwt,scratch,(int32_t)n,NULL,(int32_t)rate,indexes)!=0)goto done;
    if(crc32_bytes(bwt,n)!=crc||fwrite(bwt,1,n,out)!=n)goto done;
    ok=1;
done:
    free(indexes);free(scratch);free(bwt);free(hw);free(lw);return ok;
}
static int decode120(FILE *in,FILE *out){
    uint8_t magic[5];uint32_t total,cap,region,mode,count;
    if(fread(magic,1,5,in)!=5||memcmp(magic,"A118\x01",5)||
       !file_var(in,&total)||total<2||total>MAX_FILE||!file_var(in,&cap)||cap!=CAP114||
       !file_var(in,&region)||region!=65536u||!file_var(in,&mode)||mode>1||
       !file_var(in,&count)||count!=(total+cap-1)/cap)return 0;
    Region *heads=malloc(sizeof(*heads)),*lengths=malloc(sizeof(*lengths));
    if(!heads||!lengths){free(heads);free(lengths);return 0;}
    uint32_t rem=total;int ok=1;
    for(uint32_t i=0;i<count;++i){
        uint32_t n=rem==cap+1?cap-1:(rem<cap?rem:cap);
        if(n<2||!decode_block120(in,out,n,mode,heads,lengths)){ok=0;break;}
        rem-=n;
    }
    free(heads);free(lengths);return ok&&rem==0&&fgetc(in)==EOF&&!ferror(in);
}
int main(int argc,char **argv){
    if(argc!=4||strcmp(argv[1],"d"))return 2;
    FILE *in=fopen(argv[2],"rb");if(!in)return 1;
    size_t len=strlen(argv[3]);char *tmp=malloc(len+32);
    if(!tmp){fclose(in);return 1;}
    snprintf(tmp,len+32,"%s.a125-part-XXXXXX",argv[3]);
    int fd=mkstemp(tmp);if(fd<0){free(tmp);fclose(in);return 1;}
    FILE *out=fdopen(fd,"wb");int ok=0;
    if(out){crc_init();ok=decode120(in,out);if(fclose(out)!=0)ok=0;}else close(fd);
    fclose(in);if(ok&&link(tmp,argv[3])!=0)ok=0;
    unlink(tmp);free(tmp);return ok?0:1;
}
