/* A111 exact partition-oracle frame decoder. Research-only, not production.
 * Reuse the frozen A107 split-table block decoder and file publication pattern.
 * Every block has an explicit original length and complete A102 wire length.
 */
#define main a107_unused_main
#include "a107_fused_decoder.c"
#undef main

static int decode_partition(FILE *in,FILE *out) {
    uint8_t magic[5];uint32_t total,cap,count;
    if(fread(magic,1,5,in)!=5||memcmp(magic,"A111\x01",5)||
       !read32(in,&total)||!read32(in,&cap)||!read32(in,&count)||
       total<65536||total>MAX_FILE||cap!=1048576||
       count==0||count>total/65536)return 0;
    uint32_t remaining=total;
    for(uint32_t i=0;i<count;++i){
        uint32_t raw,len;
        if(!read32(in,&raw)||!read32(in,&len)||raw<65536||raw>cap||
           raw>remaining||len<5||len>4ull*raw)return 0;
        uint8_t *wire=malloc(len);if(!wire)return 0;
        if(fread(wire,1,len,in)!=len){free(wire);return 0;}
        if(!block_decode(wire,len,raw,out))return 0;
        remaining-=raw;
    }
    return remaining==0&&fgetc(in)==EOF&&!ferror(in);
}
int main(int argc,char **argv){
    if(argc!=4||strcmp(argv[1],"d"))return 2;
    FILE *in=fopen(argv[2],"rb");if(!in)return 1;
    size_t n=strlen(argv[3]);char *tmp=malloc(n+32);
    if(!tmp){fclose(in);return 1;}
    snprintf(tmp,n+32,"%s.a111-part-XXXXXX",argv[3]);
    int fd=mkstemp(tmp);
    if(fd<0){free(tmp);fclose(in);return 1;}
    FILE *out=fdopen(fd,"wb");int ok=0;
    if(out){crc_init();ok=decode_partition(in,out);if(fclose(out)!=0)ok=0;}
    else close(fd);
    fclose(in);if(ok&&link(tmp,argv[3])!=0)ok=0;
    unlink(tmp);free(tmp);return ok?0:1;
}
