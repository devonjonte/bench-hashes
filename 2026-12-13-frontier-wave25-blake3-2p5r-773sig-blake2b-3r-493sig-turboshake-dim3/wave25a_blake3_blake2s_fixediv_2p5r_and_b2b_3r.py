#!/usr/bin/env python3
"""
WAVE 25A — `BLAKE3` (`BLAKE2s`) & `BLAKE2b`:
TESTING ALL FOUR `LAT_w = 1` `c`-REGISTER (`s_1.5[8..11].b0`) `1.0`-ROUND LINEAR MASKS ON:
  1) **REAL FIXED-IV `BLAKE3` AT `2.5` ROUNDS (`35.7%` OF FULL `7`-ROUND `BLAKE3`!!)** across ALL 16 `Δm[w] = MSB`!
  2) **REAL FIXED-IV RFC 7693 `BLAKE2s` AT `2.5` ROUNDS** across ALL 16 `Δm[w] = MSB`!
  3) **REAL FIXED-IV RFC 7693 `BLAKE2b` AT `3.0` ROUNDS (`6` HALF-ROUNDS!)** across ALL 16 `Δm[w] = MSB`!
"""
import subprocess, tempfile, os, sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8

# Synthesize all 4 exact `LAT_w = 1` `1.0`-round (`Diag + Col`) masks for `BLAKE3`/`BLAKE2s` (`c_reg = 8, 9, 10, 11`)!
def get_b3_masks(rounds_seq):
    masks = []
    for w_in in (8, 9, 10, 11):
        cnf = W8.CNF(); v = [cnf.v32() for _ in range(16)]
        for i in range(16):
            for b in range(32): cnf.fix(v[i][b], 1 if (i == w_in and b == 0) else 0)
        wl = []; cur = list(v)
        for is_diag in rounds_seq:
            for ia, ib, ic, id_ in (W8.G_DIAG if is_diag else W8.G_COL):
                cur[ia], cur[ib], cur[ic], cur[id_] = W8.apply_G_linear(cnf, cur[ia], cur[ib], cur[ic], cur[id_], wl)
        cnf.at_most_k(wl, 1)
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
            fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=5", fn], capture_output=True, text=True)
        os.unlink(fn); assert p.returncode == 10
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        masks.append([sum((vals.get(cur[i][b], 0) << b) for b in range(32)) for i in range(16)])
    return masks

b3_m25 = get_b3_masks([True, False]) # Diag + Col -> 2.5r!
# Also extract `BLAKE2b` `Col + Diag` (`2.0r -> 3.0r`!) 4 masks via `wave23b` `CNF64`:
import wave24a_blake2b_3r_dl_and_fixediv_2p5r as W24A
def get_b2b_masks(rounds_seq):
    masks = []
    for w_in in (8, 9, 10, 11):
        cnf = W24A.CNF64(); v = [cnf.v64() for _ in range(16)]
        for i in range(16):
            for b in range(64): cnf.fix(v[i][b], 1 if (i == w_in and b == 0) else 0)
        wl = []; cur = list(v)
        for is_diag in rounds_seq:
            for ia, ib, ic, id_ in (W24A.G_DIG if is_diag else W24A.G_COL):
                cur[ia], cur[ib], cur[ic], cur[id_] = W24A.apply_B2B_G_lin(cnf, cur[ia], cur[ib], cur[ic], cur[id_], wl)
        cnf.at_most_k(wl, 1)
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
            fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=5", fn], capture_output=True, text=True)
        os.unlink(fn); assert p.returncode == 10
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        masks.append([sum((vals.get(cur[i][b], 0) << b) for b in range(64)) for i in range(16)])
    return masks
b2b_m30 = get_b2b_masks([False, True]) # Col2 + Dig2 -> 3.0r!

cpp = f"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint32_t IV32[8] = {{0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u}};
static const uint64_t IV64[8] = {{0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL}};
static const uint8_t B3_SIG[3][16] = {{{{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}},{{2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8}},{{3,4,10,12,13,2,7,14,6,5,9,0,11,15,8,1}}}};
static const uint8_t B2_SIG[3][16] = {{{{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}},{{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3}},{{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}}}};
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint64_t ror64(uint64_t x, int n){{ return (x>>n)|(x<<(64-n)); }}
static inline uint64_t splitmix64(uint64_t &x){{ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }}
static inline void G32(uint32_t s[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){{
    s[a]+=s[b]+mx; s[d]=ror32(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror32(s[b]^s[c],12);
    s[a]+=s[b]+my; s[d]=ror32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=ror32(s[b]^s[c], 7);
}}
static inline void G64(uint64_t s[16], int a, int b, int c, int d, uint64_t mx, uint64_t my){{
    s[a]+=s[b]+mx; s[d]=ror64(s[d]^s[a],32); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],24);
    s[a]+=s[b]+my; s[d]=ror64(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],63);
}}
static const uint32_t M32[4][16] = {{ {','.join('{'+','.join(f'0x{x:08x}u' for x in m)+'}' for m in b3_m25)} }};
static const uint64_t M64[4][16] = {{ {','.join('{'+','.join(f'0x{x:016x}ULL' for x in m)+'}' for m in b2b_m30)} }};

int main(){{
    uint64_t N = 1ULL << 25;
    // 1. REAL FIXED-IV `BLAKE3` `2.5r` (35.7% OF FULL 7-ROUND BLAKE3!!) across ALL 16 `Δm[w]=MSB` x ALL 4 `LAT_w=1` masks!
    printf("=== WAVE 25A-1: LIVE REAL FIXED-IV `BLAKE3` `2.5r` (`35.7%%` OF FULL!) ALL-16-WORD `LAT_w=1` `20`-BIT MASKS (N=2^25) ===\\n");
    double b3_best=0; int b3_w=0, b3_m=0, b3_sig=0;
    for(int mw=0; mw<16; mw++){{
        int64_t bias[4]={{0}};
        #pragma omp parallel
        {{
            int64_t lb[4]={{0}};
            uint64_t seed=0x25a1ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + mw*997);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){{
                uint32_t m1[16], m2[16];
                for(int i=0;i<16;i+=2){{ uint64_t r=splitmix64(seed); m1[i]=(uint32_t)r; m1[i+1]=(uint32_t)(r>>32); }}
                memcpy(m2,m1,64); m2[mw]^=0x80000000u;
                uint32_t v1[16]={{IV32[0],IV32[1],IV32[2],IV32[3],IV32[4],IV32[5],IV32[6],IV32[7],IV32[0],IV32[1],IV32[2],IV32[3],0,0,64,11}};
                uint32_t v2[16]; memcpy(v2,v1,64);
                for(int hr=0; hr<5; hr++){{
                    const uint8_t *s=B3_SIG[hr/2];
                    if((hr&1)==0){{ G32(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G32(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G32(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G32(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                    G32(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G32(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G32(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G32(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }}
                    else         {{ G32(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G32(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G32(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G32(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                    G32(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G32(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G32(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G32(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }}
                }}
                for(int mi=0;mi<4;mi++){{ int p=0; for(int i=0;i<16;i++) if(M32[mi][i]) p^=__builtin_popcount((v1[i]^v2[i])&M32[mi][i]); lb[mi]+=(p&1)?-1:1; }}
            }}
            #pragma omp critical
            for(int mi=0;mi<4;mi++) bias[mi]+=lb[mi];
        }}
        double mm=0; int bm=0;
        for(int mi=0;mi<4;mi++){{ double v=fabs((double)bias[mi]/N); if(v>mm){{mm=v;bm=mi;}} }}
        if(mm*sqrt((double)N)>=6.0){{ b3_sig++; printf("  FIXED-IV BLAKE3 2.5r Δm[%2d]=MSB (c%d): |corr|=2^%6.2f (%7.1fσ!!) *** LIVE 2.5r FIXED-IV BLAKE3 DL!! ***\\n", mw, 8+bm, log2(mm), mm*sqrt((double)N)); }}
        if(mm>b3_best){{b3_best=mm;b3_w=mw;b3_m=bm;}}
    }}
    printf("  BLAKE3 FIXED-IV 2.5r SUMMARY: %2d/16 words >=6σ | best Δm[%2d] (c%d) = 2^%.2f (%.1fσ)\\n", b3_sig, b3_w, 8+b3_m, log2(max(1e-12,b3_best)), b3_best*sqrt((double)N));

    // 2. REAL FIXED-IV `BLAKE2s` `2.5r` across ALL 16 `Δm[w]=MSB`!
    printf("\\n=== WAVE 25A-2: LIVE REAL FIXED-IV RFC 7693 `BLAKE2s` `2.5r` ALL-16-WORD `LAT_w=1` `20`-BIT MASKS (N=2^25) ===\\n");
    double b2s_best=0; int b2s_w=0, b2s_m=0, b2s_sig=0;
    for(int mw=0; mw<16; mw++){{
        int64_t bias[4]={{0}};
        #pragma omp parallel
        {{
            int64_t lb[4]={{0}};
            uint64_t seed=0x25a2ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + mw*997);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){{
                uint32_t m1[16], m2[16];
                for(int i=0;i<16;i+=2){{ uint64_t r=splitmix64(seed); m1[i]=(uint32_t)r; m1[i+1]=(uint32_t)(r>>32); }}
                memcpy(m2,m1,64); m2[mw]^=0x80000000u;
                uint32_t v1[16]={{IV32[0]^0x01010020u,IV32[1],IV32[2],IV32[3],IV32[4],IV32[5],IV32[6],IV32[7],IV32[0],IV32[1],IV32[2],IV32[3],IV32[4]^64u,IV32[5],~IV32[6],IV32[7]}};
                uint32_t v2[16]; memcpy(v2,v1,64);
                for(int hr=0; hr<5; hr++){{
                    const uint8_t *s=B2_SIG[hr/2];
                    if((hr&1)==0){{ G32(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G32(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G32(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G32(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                    G32(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G32(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G32(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G32(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }}
                    else         {{ G32(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G32(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G32(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G32(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                    G32(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G32(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G32(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G32(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }}
                }}
                for(int mi=0;mi<4;mi++){{ int p=0; for(int i=0;i<16;i++) if(M32[mi][i]) p^=__builtin_popcount((v1[i]^v2[i])&M32[mi][i]); lb[mi]+=(p&1)?-1:1; }}
            }}
            #pragma omp critical
            for(int mi=0;mi<4;mi++) bias[mi]+=lb[mi];
        }}
        double mm=0; int bm=0;
        for(int mi=0;mi<4;mi++){{ double v=fabs((double)bias[mi]/N); if(v>mm){{mm=v;bm=mi;}} }}
        if(mm*sqrt((double)N)>=6.0){{ b2s_sig++; printf("  FIXED-IV BLAKE2s 2.5r Δm[%2d]=MSB (c%d): |corr|=2^%6.2f (%7.1fσ!!) *** LIVE 2.5r FIXED-IV BLAKE2s DL!! ***\\n", mw, 8+bm, log2(mm), mm*sqrt((double)N)); }}
        if(mm>b2s_best){{b2s_best=mm;b2s_w=mw;b2s_m=bm;}}
    }}
    printf("  BLAKE2s FIXED-IV 2.5r SUMMARY: %2d/16 words >=6σ | best Δm[%2d] (c%d) = 2^%.2f (%.1fσ)\\n", b2s_sig, b2s_w, 8+b2s_m, log2(max(1e-12,b2s_best)), b2s_best*sqrt((double)N));

    // 3. REAL FIXED-IV `BLAKE2b` **`3.0r` (`6` HALF-ROUNDS!!)** across ALL 16 `Δm[w]=MSB`!
    printf("\\n=== WAVE 25A-3: LIVE REAL FIXED-IV RFC 7693 `BLAKE2b` **`3.0r` (`6` HR!)** ALL-16-WORD `LAT_w=1` `20`-BIT MASKS (N=2^25) ===\\n");
    double b2b_best=0; int b2b_w=0, b2b_m=0, b2b_sig=0;
    for(int mw=0; mw<16; mw++){{
        int64_t bias[4]={{0}};
        #pragma omp parallel
        {{
            int64_t lb[4]={{0}};
            uint64_t seed=0x25a3ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + mw*997);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){{
                uint64_t m1[16], m2[16]; for(int i=0;i<16;i++) m1[i]=splitmix64(seed);
                memcpy(m2,m1,128); m2[mw]^=(1ULL<<63);
                uint64_t v1[16], v2[16];
                for(int i=0;i<8;i++){{ v1[i]=IV64[i]; v1[i+8]=IV64[i]; }}
                v1[0]^=0x01010040ULL; v1[12]^=128ULL; v1[14]=~v1[14]; memcpy(v2,v1,128);
                for(int hr=0; hr<6; hr++){{
                    const uint8_t *s=B2_SIG[hr/2];
                    if((hr&1)==0){{ G64(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G64(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G64(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G64(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                    G64(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G64(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G64(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G64(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }}
                    else         {{ G64(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G64(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G64(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G64(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                    G64(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G64(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G64(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G64(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }}
                }}
                for(int mi=0;mi<4;mi++){{ int p=0; for(int i=0;i<16;i++) if(M64[mi][i]) p^=__builtin_popcountll((v1[i]^v2[i])&M64[mi][i]); lb[mi]+=(p&1)?-1:1; }}
            }}
            #pragma omp critical
            for(int mi=0;mi<4;mi++) bias[mi]+=lb[mi];
        }}
        double mm=0; int bm=0;
        for(int mi=0;mi<4;mi++){{ double v=fabs((double)bias[mi]/N); if(v>mm){{mm=v;bm=mi;}} }}
        if(mm*sqrt((double)N)>=6.0){{ b2b_sig++; printf("  FIXED-IV BLAKE2b 3.0r Δm[%2d]=MSB (c%d): |corr|=2^%6.2f (%7.1fσ!!) *** LIVE 3.0r FIXED-IV BLAKE2b DL!! ***\\n", mw, 8+bm, log2(mm), mm*sqrt((double)N)); }}
        if(mm>b2b_best){{b2b_best=mm;b2b_w=mw;b2b_m=bm;}}
    }}
    printf("  BLAKE2b FIXED-IV 3.0r SUMMARY: %2d/16 words >=6σ | best Δm[%2d] (c%d) = 2^%.2f (%.1fσ)\\n", b2b_sig, b2b_w, 8+b2b_m, log2(max(1e-12,b2b_best)), b2b_best*sqrt((double)N));
    return 0;
}}
"""
open("/home/devon/overnight_bt/wave25a_fixediv_all.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave25a_fixediv_all.cpp", "-o", "/home/devon/overnight_bt/wave25a_fixediv_all"], check=True)
subprocess.run(["/home/devon/overnight_bt/wave25a_fixediv_all"], check=True)
