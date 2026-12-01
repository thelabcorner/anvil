/* A127 matched minimal two-way liblzma wrapper. Frozen xz -9e,
 * single-thread, CRC64; exact stock wire identity required on every input.
 * Scope: regular file -> fresh regular file; no stock CLI parity assertion.
 */
#define _POSIX_C_SOURCE 200809L
#include <lzma.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
static int transfer(FILE *in,FILE *out,int encode){
    lzma_stream s=LZMA_STREAM_INIT;
    lzma_ret init=encode?lzma_easy_encoder(&s,9u|LZMA_PRESET_EXTREME,LZMA_CHECK_CRC64):
        lzma_stream_decoder(&s,UINT64_C(128)*1024*1024,LZMA_CONCATENATED);
    if(init!=LZMA_OK)return 0;
    uint8_t ib[65536],ob[65536];int eof=0,ok=0;
    for(;;){
        if(!s.avail_in&&!eof){
            size_t n=fread(ib,1,sizeof(ib),in);
            if(ferror(in))break;
            eof=feof(in);s.next_in=ib;s.avail_in=n;
        }
        s.next_out=ob;s.avail_out=sizeof(ob);
        lzma_ret r=lzma_code(&s,eof?LZMA_FINISH:LZMA_RUN);
        size_t n=sizeof(ob)-s.avail_out;
        if(fwrite(ob,1,n,out)!=n)break;
        if(r==LZMA_STREAM_END){ok=eof&&!s.avail_in;break;}
        if(r!=LZMA_OK)break;
    }
    lzma_end(&s);return ok;
}
int main(int argc,char **argv){
    if(argc==2&&!strcmp(argv[1],"--version")){puts(lzma_version_string());return 0;}
    if(argc!=4||(strcmp(argv[1],"c")&&strcmp(argv[1],"d")))return 2;
    FILE *in=fopen(argv[2],"rb");if(!in)return 1;
    size_t n=strlen(argv[3]);char *tmp=malloc(n+32);
    if(!tmp){fclose(in);return 1;}
    snprintf(tmp,n+32,"%s.xz-part-XXXXXX",argv[3]);
    int fd=mkstemp(tmp);if(fd<0){free(tmp);fclose(in);return 1;}
    FILE *out=fdopen(fd,"wb");int ok=0;
    if(out){ok=transfer(in,out,!strcmp(argv[1],"c"));if(fclose(out)!=0)ok=0;}
    else close(fd);
    fclose(in);if(ok&&link(tmp,argv[3])!=0)ok=0;
    unlink(tmp);free(tmp);return ok?0:1;
}
