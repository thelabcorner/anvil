// Q8 E19-2 zigzag probe (standalone replication of the production decode-site
// expression in src/anvil.cpp modes 12/15/16, e.g. `int64_t dlt = (zz & 1) ?
// -int64_t((zz + 1) >> 1) : int64_t(zz >> 1); int64_t dd = ld + dlt;`).
// This probe does NOT invoke production block decoders; it extracts the site
// semantics verbatim (REVIEWED SOURCE replication) and compares the current
// formula against the wrap-free fixed formula (b) from
// 19-format-security-fledge.md ss3.6 under UBSan/ASan.
// Usage: zz_probe <Z1..Z6> <cur|fixed>   (run per-case so a sanitizer abort
// in one case does not mask the others; the workflow loops all cases.)
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <stdexcept>

namespace {

struct Outcome {
    bool rejected = false;
    int64_t dlt = 0;
    int64_t dd = 0;
};

// Current production-site expression, verbatim (overflow-seeking).
Outcome decode_cur(uint64_t zz, int64_t ld) {
    int64_t dlt = (zz & 1) ? -int64_t((zz + 1) >> 1) : int64_t(zz >> 1);
    int64_t dd = int64_t(ld) + dlt;
    if (dd <= 0 || dd > 0xFFFFFFFFll) throw std::runtime_error("bad delta");
    return {false, dlt, dd};
}

// Fixed formula (b) + out-of-domain guard (fledge ss3.6 option a+b).
Outcome decode_fixed(uint64_t zz, int64_t ld) {
    if (zz >= 0xFFFFFFFFFFFFFFFEull) throw std::runtime_error("bad zigzag varint");
    int64_t dlt = (zz & 1) ? -int64_t(zz >> 1) - 1 : int64_t(zz >> 1);
    int64_t dd = int64_t(ld) + dlt;
    if (dd <= 0 || dd > 0xFFFFFFFFll) throw std::runtime_error("bad delta");
    return {false, dlt, dd};
}

uint64_t zz_value(const char* name) {
    if (!std::strcmp(name, "Z1")) return 0ull;
    if (!std::strcmp(name, "Z2")) return 0xFFFFFFFFFFFFFFFFull;
    if (!std::strcmp(name, "Z3")) return 0xFFFFFFFFFFFFFFFEull;
    if (!std::strcmp(name, "Z4")) return 0xFFFFFFFFFFFFFFFDull;
    if (!std::strcmp(name, "Z5")) return 0x8000000000000000ull;
    if (!std::strcmp(name, "Z6")) return 0ull;  // value of non-canonical 80 00; canonicality is a varint-layer property, recorded separately
    throw std::runtime_error("unknown case");
}

}  // namespace

int main(int argc, char** argv) {
    if (argc != 3) {
        std::fprintf(stderr, "usage: zz_probe <Z1..Z6> <cur|fixed>\n");
        return 2;
    }
    const char* case_name = argv[1];
    const bool fixed = !std::strcmp(argv[2], "fixed");
    const int64_t ld = 1;
    try {
        Outcome o = fixed ? decode_fixed(zz_value(case_name), ld)
                          : decode_cur(zz_value(case_name), ld);
        std::printf("%s formula=%s ACCEPT dlt=%lld dd=%lld\n", case_name,
                    fixed ? "fixed" : "cur", (long long)o.dlt, (long long)o.dd);
        return 0;
    } catch (const std::exception& e) {
        std::printf("%s formula=%s REJECT (%s)\n", case_name,
                    fixed ? "fixed" : "cur", e.what());
        return 0;
    }
}
