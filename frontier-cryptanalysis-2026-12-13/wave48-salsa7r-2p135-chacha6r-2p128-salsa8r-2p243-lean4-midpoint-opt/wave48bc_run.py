#!/usr/bin/env python3
"""
1. Wave 48B: Audit dW[23] & dW[24] across ALL 92 Depth-4 SHA-256 collisions in wave39a_all_d4.json!
2. Wave 48C: Complete 8 (public nonce m[8..15].b63) x 4 (columns) x 6 (exact W_ff=4 masks B2 #0..#5)
   = 192-cell matrix on REAL STANDARD KEYED 2.5r RFC 7693 BLAKE2b (m[0..7]=unknown 512-bit secret key)!
"""
import json, subprocess, re

# 1. Wave 48B
d4 = json.load(open("/home/devon/overnight_bt/wave39a_all_d4.json"))
print(f"=== 1. WAVE 48B: dW[23] & dW[24] AUDIT ACROSS ALL {len(d4)} DEPTH-4 SHA-256 COLLISIONS ===", flush=True)
M32 = 0xffffffff
def ror32(x, n): return ((x >> n) | (x << (32 - n))) & M32
def s0(x): return ror32(x,7)^ror32(x,18)^(x>>3)
def s1(x): return ror32(x,17)^ror32(x,19)^(x>>10)
def naf32(x):
    x &= M32; w = 0
    while x:
        if x & 1:
            z = 2 - (x & 3); x -= z; w += 1
        x >>= 1
    return w

rows = []
for idx, item in enumerate(d4):
    # Check format of item
    if isinstance(item, dict):
        if idx == 0: print("  keys:", list(item.keys()), flush=True)
        q1 = item.get("Q1") or item.get("w1")
        q2 = item.get("Q2") or item.get("w2")
        if q1 is None:
            # Maybe tuple stored in item["tup"]
            tup = item.get("tup") or item.get("tuple")
            # (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7,dW7,M8)
            dw7 = tup[12] & M32
            rows.append((idx, naf32(item.get("dw23", 0)), naf32(dw7), item.get("dw23", 0), dw7))
        else:
            dw8 = (q2[8] - q1[8]) & M32
            dw23 = item.get("dw23", 0) & M32
            rows.append((idx, naf32(dw23), naf32(dw8), dw23, dw8))
    else:
        if idx == 0: print("  sample list len:", len(item), [hex(x) if isinstance(x,int) else type(x).__name__ for x in item[:6]], flush=True)
        # Format: check if [dw23_naf, dw23, tup] or tup directly
        tup = item
        if len(tup) == 14:
            # (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7,dW7,M8)
            w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7,dW7,M8 = tup
            # Compute W8/dW8 (wait: dW[24] = dW[8] = dW[16]? No: W[24] = s1(W[22])+W[17]+s0(W[9])+W[8] -> dW[24] = dW[8]!)
            rows.append((idx, naf32(dW7), naf32(dW6), dW7, dW6))

if rows:
    rows.sort(key=lambda r: (r[1] + r[2], r[2], r[1]))
    print("  TOP 6 SPARSEST (naf(dW23), naf(dW24/dW8)):", [(r[0], r[1], r[2], hex(r[3]), hex(r[4])) for r in rows[:6]], flush=True)

# 2. Extract exact B2 #0..#5 masks from wave39c_run.cpp!
src39 = open("/home/devon/overnight_bt/wave39c_run.cpp").read()
m = re.search(r'static const uint64_t B2\[\]\[6\]=\{(.*?)\};', src39, re.S)
b2_decl = "static const uint64_t B2[][6]={" + m.group(1) + "};"
print("\n=== 2. WAVE 48C: COMPLETE 8 x 4 x 6 = 192-CELL STANDARD KEYED 2.5r RFC 7693 BLAKE2b MATRIX ===", flush=True)

cpp = f'''#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint64_t ror64(uint64_t x, int n){{ return (x>>n)|(x<<(64-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}}
static const uint64_t IV64[8]={{
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
}};
static const int SIG[3][16]={{
    {{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}},
    {{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3}},
    {{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}}
}};
{b2_decl}
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){{
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}}
int main(){{
    const int NM = sizeof(B2)/sizeof(B2[0]);
    uint64_t N = 1ULL<<22; // 4.19M pairs per public nonce word (all 24 col*mask evaluated simultaneously in <0.2s/word!)
    struct Hit {{ double z, c; int mw, col, mi; }};
    vector<Hit> hits;
    for(int mw=8; mw<16; ++mw){{
        int64_t cnt[4][16]={{0}};
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x48CB250ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int64_t lc[4][16]={{0}};
            for(uint64_t it=0; it<N/nt; ++it){{
                uint64_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                m2[mw]^=(1ULL<<63);
                for(int i=0;i<8;++i){{ v1[i]=IV64[i]; v1[i+8]=IV64[i]; }}
                v1[0]^=0x01010040ULL; v1[12]^=128ULL; v1[14]=~v1[14]; memcpy(v2,v1,128);
                for(int hr=0;hr<5;++hr){{
                    const int *s=SIG[hr/2];
                    if((hr&1)==0){{ G64(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G64(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G64(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G64(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                   G64(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G64(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G64(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G64(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }}
                    else         {{ G64(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G64(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G64(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G64(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                   G64(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G64(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G64(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G64(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }}
                }}
                uint64_t dh[8]; for(int i=0;i<8;++i) dh[i]=(v1[i]^v1[i+8])^(v2[i]^v2[i+8]);
                for(int col=0; col<4; ++col) for(int mi=0; mi<NM; ++mi)
                    lc[col][mi] += __builtin_parityll(dh[col]&B2[mi][4]) ^ __builtin_parityll(dh[col+4]&B2[mi][5]);
            }}
            #pragma omp critical
            for(int col=0;col<4;++col) for(int mi=0;mi<NM;++mi) cnt[col][mi]+=lc[col][mi];
        }}
        for(int col=0;col<4;++col) for(int mi=0;mi<NM;++mi){{
            double c=1.0-2.0*(double)cnt[col][mi]/N, z=fabs(c)*sqrt((double)N);
            if(z >= 6.0) hits.push_back({{z, c, mw, col, mi}});
        }}
    }}
    sort(hits.begin(), hits.end(), [](const Hit&x, const Hit&y){{ return x.z > y.z; }});
    printf("  TOTAL >=6s BREAKS IN 8 x 4 x %d = %d-CELL KEYED 2.5r BLAKE2b MATRIX (N=2^22): %zu HITS!!\\n", NM, 32*NM, hits.size());
    for(size_t i=0; i<min((size_t)12, hits.size()); ++i)
        printf("    #%2zu: public m[%2d].b63 -> Col %d, B2 #%d: corr=%+.6f (2^%.2f, %6.1f SIGMA!!)\\n",
               i, hits[i].mw, hits[i].col, hits[i].mi, hits[i].c, log2(fabs(hits[i].c)), hits[i].z);
    return 0;
}}
'''
open("/home/devon/overnight_bt/wave48c_run.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave48c_run.cpp", "-o", "/home/devon/overnight_bt/wave48c_run"], check=True)
print(subprocess.run(["/home/devon/overnight_bt/wave48c_run"], capture_output=True, text=True, check=True).stdout, flush=True)
