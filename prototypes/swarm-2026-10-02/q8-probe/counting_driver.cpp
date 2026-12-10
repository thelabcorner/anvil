// Q8 counting-sink driver: invokes the production decompress() with a
// discard counting stream as the DecodeSink destination (the same streaming
// mechanism decompress_to_file uses). sink.written counts every byte the
// decoder hands over, including bytes produced before a later truncation
// abort -- exactly the produced-before-abort evidence the CLI path cannot
// observe. No decode logic is reimplemented. Prints one JSON line.
#define ANVIL_NO_MAIN
#include "../../../src/anvil.cpp"

#include <chrono>
#include <cstdio>
#include <exception>
#include <ostream>
#include <streambuf>
#include <string>

namespace {
class CountingBuf : public std::streambuf {
protected:
    int overflow(int c) override { return c; }
    std::streamsize xsputn(const char*, std::streamsize n) override { return n; }
};

std::string json_escape(const std::string& s) {
    std::string out;
    for (char c : s) {
        if (c == '"' || c == '\\') { out.push_back('\\'); out.push_back(c); }
        else if (static_cast<unsigned char>(c) < 0x20) out += '?';
        else out.push_back(c);
    }
    return out;
}
}  // namespace

int main(int argc, char** argv) {
    if (argc < 2) {
        std::fprintf(stderr, "usage: counting_driver <probe.anv>\n");
        return 2;
    }
    using namespace anvil;
    std::vector<uint8_t> in;
    try {
        in = read_file(argv[1]);
    } catch (const std::exception& e) {
        std::printf("{\"written\":0,\"ok\":false,\"error\":\"%s\",\"seconds\":0}\n",
                    json_escape(e.what()).c_str());
        return 1;
    }
    Options opt;
    CountingBuf buf;
    std::ostream os(&buf);
    DecodeSink sink;
    sink.out = &os;
    auto t0 = std::chrono::steady_clock::now();
    bool ok = false;
    std::string err;
    try {
        auto outbuf = decompress(std::move(in), opt, &sink);
        if (!outbuf.empty()) sink.write_only(outbuf.data(), outbuf.size());
        ok = true;
    } catch (const std::exception& e) {
        err = e.what();
    }
    auto t1 = std::chrono::steady_clock::now();
    double sec = std::chrono::duration<double>(t1 - t0).count();
    std::printf("{\"written\":%llu,\"ok\":%s,\"error\":\"%s\",\"seconds\":%.3f}\n",
                (unsigned long long)sink.written, ok ? "true" : "false",
                json_escape(err).c_str(), sec);
    std::fflush(stdout);
    return ok ? 0 : 1;
}
