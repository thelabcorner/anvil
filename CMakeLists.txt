cmake_minimum_required(VERSION 3.16)
project(anvil LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/third_party/install/lib")
  set(_TP "${CMAKE_CURRENT_SOURCE_DIR}/third_party/install")
endif()
find_path(BROTLI_INCLUDE_DIR brotli/encode.h PATHS "${_TP}/include")
find_library(BROTLIENC_LIBRARY NAMES brotlienc PATHS "${_TP}/lib")
find_library(BROTLIDEC_LIBRARY NAMES brotlidec PATHS "${_TP}/lib")
find_library(BROTLICOMMON_LIBRARY NAMES brotlicommon PATHS "${_TP}/lib")

add_executable(anvil src/anvil.cpp)

option(ANVIL_STAGE_PROFILE "Emit Q4b stage timers in BWT decode (diagnostic builds only)" OFF)
if(ANVIL_STAGE_PROFILE)
  add_compile_definitions(ANVIL_STAGE_PROFILE=1)
endif()

# Pinned Apache-2.0 PivCo-Huffman core vendored at commit
# 16b48fcfcbd5cd71d945eb48e2702eec398bb36b (see FASTLZ-G0-AMENDMENT).
# Structure mirrors upstream CMake: codec compiled once at the x86-64-v2
# floor; prims/tables.c compiled per backend tier (scalar/x86/x86_avx2).
# FSE integration OFF by recorded deviation (FASTLZ-G0-AMENDMENT erratum):
# upstream FSE glue needs pthread.h (absent on Windows clang-cl); plain
# PivCo-Huffman layout keeps GH/Linux and local builds byte-identical.
if(NOT MSVC)
  add_library(pivco_codec_prims OBJECT src/pivco/src/pivco_huffman_codec.c)
  target_include_directories(pivco_codec_prims PRIVATE src/pivco/include)
  target_compile_definitions(pivco_codec_prims PRIVATE PIVCO_HAS_SSE4=1 PIVCO_BUILT_AVX2=1)
  target_compile_options(pivco_codec_prims PRIVATE -O3 -DNDEBUG -march=x86-64-v2 -mtune=generic -msse4.1 -mpopcnt)
  add_library(pivco_prims_scalar OBJECT src/pivco/src/prims/tables.c)
  target_include_directories(pivco_prims_scalar PRIVATE src/pivco/include)
  target_compile_definitions(pivco_prims_scalar PRIVATE PIVCO_BACKEND_SCALAR=1)
  target_compile_options(pivco_prims_scalar PRIVATE -O3 -DNDEBUG)
  add_library(pivco_prims_x86 OBJECT src/pivco/src/prims/tables.c)
  target_include_directories(pivco_prims_x86 PRIVATE src/pivco/include)
  target_compile_definitions(pivco_prims_x86 PRIVATE PIVCO_BACKEND_X86=1 PIVCO_HAS_SSE4=1)
  target_compile_options(pivco_prims_x86 PRIVATE -O3 -DNDEBUG -msse4.1 -mpopcnt)
  add_library(pivco_prims_x86_avx2 OBJECT src/pivco/src/prims/tables.c)
  target_include_directories(pivco_prims_x86_avx2 PRIVATE src/pivco/include)
  target_compile_definitions(pivco_prims_x86_avx2 PRIVATE PIVCO_BACKEND_X86=1 PIVCO_HAS_AVX2=1 PIVCO_HAS_SSE4=1)
  target_compile_options(pivco_prims_x86_avx2 PRIVATE -O3 -DNDEBUG -mavx2 -mbmi2 -msse4.1 -mpopcnt)
  add_library(anvil_pivco STATIC
    src/pivco/src/huffman_table.c
    src/pivco/src/joint_lengths.c
    src/pivco/src/pivco_cpu.c
    src/pivco/src/pivco_huffman.c
    src/pivco/src/pivco_instrumentation.c
    src/pivco/src/pivco_nph.c
    src/pivco/src/pivco_prof.c
    src/pivco/src/shake_lengths.c
    src/pivco/src/traditional_huffman.c
    src/pivco/src/prims/x86_tables.c
    $<TARGET_OBJECTS:pivco_codec_prims>
    $<TARGET_OBJECTS:pivco_prims_scalar>
    $<TARGET_OBJECTS:pivco_prims_x86>
    $<TARGET_OBJECTS:pivco_prims_x86_avx2>)
  target_include_directories(anvil_pivco PUBLIC
    src/pivco/include src/pivco/src)
  target_compile_definitions(anvil_pivco PRIVATE
    PIVCO_HAS_SSE4=1 PIVCO_BUILT_AVX2=1)
  target_compile_options(anvil_pivco PRIVATE -O3 -DNDEBUG)
  if(UNIX AND NOT APPLE)
    target_link_libraries(anvil_pivco PUBLIC m)
  endif()
  target_compile_definitions(anvil PRIVATE ANVIL_HAVE_PIVCO=1)
  target_link_libraries(anvil PRIVATE anvil_pivco)
endif()

# Pinned Apache-2.0 libsais primitive used by ANVIL's own BWT backend.  We
# vendor only libsais.c/libsais.h, not libbsc or its entropy/post-transform code.
if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/third_party/libsais/src/libsais.c")
  add_library(anvil_libsais STATIC third_party/libsais/src/libsais.c)
  target_include_directories(anvil_libsais PUBLIC third_party/libsais/include)
  target_compile_definitions(anvil PRIVATE ANVIL_HAVE_LIBSAIS=1)
  target_link_libraries(anvil PRIVATE anvil_libsais)
  if(MSVC)
    target_compile_options(anvil_libsais PRIVATE /O2 /DNDEBUG)
  else()
    target_compile_options(anvil_libsais PRIVATE -O3 -DNDEBUG)
  endif()
endif()
if(BROTLI_INCLUDE_DIR AND BROTLIENC_LIBRARY AND BROTLIDEC_LIBRARY AND BROTLICOMMON_LIBRARY)
  target_compile_definitions(anvil PRIVATE ANVIL_HAVE_BROTLI=1)
  target_include_directories(anvil PRIVATE ${BROTLI_INCLUDE_DIR})
  target_link_libraries(anvil PRIVATE ${BROTLIENC_LIBRARY} ${BROTLIDEC_LIBRARY} ${BROTLICOMMON_LIBRARY})

  add_executable(brotli_lw tools/brotli_lw.cpp)
  target_include_directories(brotli_lw PRIVATE ${BROTLI_INCLUDE_DIR})
  target_link_libraries(brotli_lw PRIVATE ${BROTLIENC_LIBRARY} ${BROTLIDEC_LIBRARY} ${BROTLICOMMON_LIBRARY})
  if(MSVC)
    target_compile_options(brotli_lw PRIVATE /O2 /EHsc /DNDEBUG)
  else()
    target_compile_options(brotli_lw PRIVATE -O3 -DNDEBUG)
  endif()
endif()
if(MSVC)
  target_compile_options(anvil PRIVATE /O2 /EHsc)
  target_link_options(anvil PRIVATE /STACK:8388608)
  if(TARGET anvil_bench)
    target_link_options(anvil_bench PRIVATE /STACK:8388608)
  endif()
else()
  target_compile_options(anvil PRIVATE -O3 -DNDEBUG -Wall -Wextra -Wpedantic)
endif()

option(ANVIL_BUILD_NATIVE_BENCH "Build Brotli/Zstd comparison benchmark" ON)
if(ANVIL_BUILD_NATIVE_BENCH)
  find_path(ZSTD_INCLUDE_DIR zstd.h PATHS "${_TP}/include")
  find_library(ZSTD_LIBRARY NAMES zstd zstd_static PATHS "${_TP}/lib")
  if(BROTLIENC_LIBRARY AND BROTLIDEC_LIBRARY AND BROTLICOMMON_LIBRARY AND ZSTD_LIBRARY)
    add_executable(anvil_bench tools/bench_native.cpp)
    target_include_directories(anvil_bench PRIVATE ${BROTLI_INCLUDE_DIR} ${ZSTD_INCLUDE_DIR})
    target_link_libraries(anvil_bench PRIVATE ${BROTLIENC_LIBRARY} ${BROTLIDEC_LIBRARY} ${BROTLICOMMON_LIBRARY} ${ZSTD_LIBRARY})
    if(MSVC)
      target_compile_options(anvil_bench PRIVATE /O2 /EHsc /DNDEBUG)
    else()
      target_compile_options(anvil_bench PRIVATE -O3 -DNDEBUG)
    endif()
  else()
    message(STATUS "Brotli/Zstd development libraries not found; skipping anvil_bench")
  endif()
endif()
