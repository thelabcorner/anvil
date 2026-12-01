// A95/A91 feasibility oracle, not an ANVIL codec change or an early-abort implementation.
// Compile only on hosted CI. All output is retained; no success-path or fallback
// equivalence is assumed until independently checked for this exact input.
#include <brotli/encode.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <ctime>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <limits>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

using Clock=std::chrono::steady_clock;
using Bytes=std::vector<uint8_t>;
static void require(bool ok,const char* message) { if(!ok) throw std::runtime_error(message); }
static double elapsed(Clock::time_point t) { return std::chrono::duration<double>(Clock::now()-t).count(); }
static double cpu(std::clock_t t) {
    auto now=std::clock();
    require(now!=static_cast<std::clock_t>(-1) && t!=static_cast<std::clock_t>(-1),"CPU clock unavailable");
    return double(now-t)/CLOCKS_PER_SEC;
}
static void write(const std::string& p,const Bytes& v) {
    std::ofstream f(p,std::ios::binary);
    require(bool(f),"output open");
    f.write(reinterpret_cast<const char*>(v.data()),static_cast<std::streamsize>(v.size()));
    require(bool(f),"output write");
}
int main(int argc,char** argv) {
    try {
        require(argc==4,"usage: oracle INPUT COMPLETE_BWT_WIRE_BYTES OUT_DIRECTORY");
        std::ifstream f(argv[1],std::ios::binary);
        require(bool(f),"input open");
        Bytes input((std::istreambuf_iterator<char>(f)),std::istreambuf_iterator<char>());
        require(!input.empty() && input.size()<=uint64_t{128}*1024*1024,"single-block discovery input size");
        size_t incumbent=std::stoull(argv[2]);
        const std::string out=argv[3];
        const size_t cap=BrotliEncoderMaxCompressedSize(input.size());
        require(cap>0,"one-shot bound");
        Bytes one(cap);
        size_t one_size=cap;
        auto wall0=Clock::now(); auto cpu0=std::clock();
        require(BrotliEncoderCompress(11,30,BROTLI_MODE_GENERIC,input.size(),input.data(),&one_size,one.data()),"one-shot encode");
        const double one_cpu=cpu(cpu0),one_wall=elapsed(wall0);
        one.resize(one_size);
        write(out+"/one-shot.br",one);

        using State=std::unique_ptr<BrotliEncoderState,decltype(&BrotliEncoderDestroyInstance)>;
        State state(BrotliEncoderCreateInstance(nullptr,nullptr,nullptr),BrotliEncoderDestroyInstance);
        require(bool(state),"encoder allocation");
        auto param=[&](BrotliEncoderParameter key,uint32_t value) {
            require(BrotliEncoderSetParameter(state.get(),key,value),"stream parameter rejected");
        };
        param(BROTLI_PARAM_QUALITY,11);
        param(BROTLI_PARAM_LGWIN,30);
        param(BROTLI_PARAM_MODE,BROTLI_MODE_GENERIC);
        param(BROTLI_PARAM_SIZE_HINT,static_cast<uint32_t>(input.size()));
        param(BROTLI_PARAM_LARGE_WINDOW,1);
        size_t available_in=input.size(),total_out=0;
        const uint8_t* next_in=input.data();
        Bytes stream;
        stream.reserve(cap);
        std::array<uint8_t,16384> chunk{};
        std::ofstream log(out+"/stream-progress.csv");
        require(bool(log),"progress output open");
        log<<"call,input_consumed,emitted_bytes,cpu_s,wall_s,finished,crossed_conservative_bound\n";
        log<<std::setprecision(17);
        wall0=Clock::now(); cpu0=std::clock();
        bool crossed=false;
        double crossing_cpu=0,crossing_wall=0;
        size_t crossing_input=0,crossing_bytes=0;
        size_t call=0;
        do {
            size_t before=available_in,available_out=chunk.size();
            uint8_t* next_out=chunk.data();
            require(BrotliEncoderCompressStream(state.get(),BROTLI_OPERATION_FINISH,&available_in,&next_in,&available_out,&next_out,&total_out),"stream encode failed; no fallback equivalence claim");
            const size_t produced=chunk.size()-available_out;
            require(stream.size()<=cap && produced<=cap-stream.size(),"stream exceeded one-shot allocation bound");
            stream.insert(stream.end(),chunk.begin(),chunk.begin()+produced);
            require(total_out==stream.size(),"stream output accounting");
            const bool finished=BrotliEncoderIsFinished(state.get());
            require(finished || before!=available_in || produced!=0,"stream did not advance");
            const double current_cpu=cpu(cpu0),current_wall=elapsed(wall0);
            if(!crossed && stream.size()>incumbent) {
                crossed=true;
                crossing_cpu=current_cpu; crossing_wall=current_wall;
                crossing_input=input.size()-available_in; crossing_bytes=stream.size();
            }
            log<<++call<<','<<input.size()-available_in<<','<<stream.size()<<','<<current_cpu<<','<<current_wall<<','<<finished<<','<<(stream.size()>incumbent)<<'\n';
            log.flush();
            require(bool(log),"progress write");
        } while(!BrotliEncoderIsFinished(state.get()));
        const double stream_cpu=cpu(cpu0),stream_wall=elapsed(wall0);
        require(available_in==0,"stream did not consume complete input");
        write(out+"/stream.br",stream);
        const bool equal=one==stream;
        std::ofstream report(out+"/oracle.json");
        require(bool(report),"report output open");
        report<<std::boolalpha<<std::setprecision(17)
              <<"{\"input_bytes\":"<<input.size()
              <<",\"brotli_encoder_version_numeric\":"<<BrotliEncoderVersion()
              <<",\"bwt_complete_wire_bytes\":"<<incumbent
              <<",\"one_shot_payload_bytes\":"<<one.size()
              <<",\"stream_payload_bytes\":"<<stream.size()
              <<",\"stream_equals_one_shot\":"<<equal
              <<",\"one_shot_cpu_s\":"<<one_cpu
              <<",\"one_shot_wall_s\":"<<one_wall
              <<",\"stream_cpu_s\":"<<stream_cpu
              <<",\"stream_wall_s\":"<<stream_wall
              <<",\"calls\":"<<call
              <<",\"conservative_success_path_bound_crossed\":"<<crossed
              <<",\"crossing_cpu_s\":"<<crossing_cpu
              <<",\"crossing_wall_s\":"<<crossing_wall
              <<",\"crossing_input_bytes\":"<<crossing_input
              <<",\"crossing_emitted_bytes\":"<<crossing_bytes
              <<",\"fallback_certified\":false,\"early_abort_executed\":false}\n";
        require(bool(report),"report write");
        if(!equal) std::cerr<<"PARK: streaming and one-shot compressed payload differ\n";
        return 0;
    } catch(const std::exception& e) { std::cerr<<"A95_ORACLE_ERROR "<<e.what()<<'\n'; return 1; }
}
