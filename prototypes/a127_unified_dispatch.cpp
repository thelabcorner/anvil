// A127: minimal dispatch-only hybrid. Encoding and decoding are compiled
// from the exact frozen A118/A120 primitives. No new format or codec mode.
#include <cstring>
extern "C" int a127_encode_entry(int,char**);
extern "C" int a127_decode_entry(int,char**);
int main(int argc,char **argv){
    if(argc<2)return 2;
    if(std::strcmp(argv[1],"c")==0)return a127_encode_entry(argc,argv);
    if(std::strcmp(argv[1],"d")==0)return a127_decode_entry(argc,argv);
    return 2;
}
