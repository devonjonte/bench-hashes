#!/usr/bin/env python3
"""
WAVE 52A & 52B:
1. Extract ALL 9 exact W_ff=4 Col masks (B3 #0..#8, incl. Wave 39C's 8/3 geometric-hull masks!) from wave39c_run.cpp.
2. Print exact BLAKE3 (B3_PERM) vs BLAKE2b (SIG) message-word schedule across Rounds 0..2!
3. Run 64-core C++ scan on TRUE BLACK-BOX FOLDED OFFICIAL BLAKE3:
   (a) 2.5r (35.7%!) ALL 16 m[0..15].b31 x ALL 4 cols x ALL 9 B3 W_ff=4 masks = 576 tests at N=2^26 (67.1M pairs/word!)
   (b) 2.0r (28.6%!) m[9].b31 x ALL 4 diag rotations of W_ff=6 Diag mask {2:0x10, 5:0x20000000} + 2.0r folded near-collision (N=2^24)!
   (c) 2.0r official BLAKE3 keyed_hash (flags=27) across 16 random 256-bit keys: check ALL 256 single folded bits for key-bit leakage (sd > 0.03)!
"""
import re, subprocess

src39 = open("/home/devon/overnight_bt/wave39c_run.cpp").read()
m = re.search(r'static const uint32_t B3\[\]\[6\]=\{(.*?)\};', src39, re.S)
b3_decl = "static const uint32_t B3[][6]={" + m.group(1) + "};"

# Print exact column-skipping message-word trajectories for BLAKE3 vs BLAKE2b!
B3_PERM = [2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8]
print("=== MESSAGE-WORD HALF-ROUND SCHEDULE (Col=0..7, Diag=8..15) ===", flush=True)
pos = list(range(16))
trajs = {w: [] for w in range(16)}
for r in range(3):
    for i, w in enumerate(pos): trajs[w].append((r, "C" if i < 8 else "D", i))
    pos = [pos[p] for p in B3_PERM]
for w in range(16):
    if all(t[1] == "D" for t in trajs[w][:2]):
        print(f"  BLAKE3  m[{w:2d}]: R0={trajs[w][0][1]}{trajs[w][0][2]:2d} -> R1={trajs[w][1][1]}{trajs[w][1][2]:2d} -> R2={trajs[w][2][1]}{trajs[w][2][2]:2d}", flush=True)

cpp = f'''#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}}
static const uint32_t B3_IV[8]={{0x6A09E667U,0xBB67AE85U,0x3C6EF372U,0xA54FF53AU,0x510E527FU,0x9B05688CU,0x1F83D9ABU,0x5BE0CD19U}};
static const int B3_PERM[16]={{2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8}};
{b3_decl}
static inline void b3_G(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){{
    v[a]=v[a]+v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]=v[c]+v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]=v[a]+v[b]+y; v[d]=ror32(v[d]^v[a], 8); v[c]=v[c]+v[d]; v[b]=ror32(v[b]^v[c], 7);
}}
static inline void b3_hr(const uint32_t cv[8], const uint32_t m_in[16], uint32_t flags, int nhr, uint32_t out[8]){{
    uint32_t v[16], m[16], nm[16];
    for(int i=0;i<8;++i) v[i]=cv[i];
    v[8]=B3_IV[0]; v[9]=B3_IV[1]; v[10]=B3_IV[2]; v[11]=B3_IV[3];
    v[12]=0; v[13]=0; v[14]=64; v[15]=flags;
    memcpy(m, m_in, 64);
    for(int hr=0; hr<nhr; ++hr){{
        if((hr&1)==0){{
            b3_G(v,0,4,8,12,m[0],m[1]); b3_G(v,1,5,9,13,m[2],m[3]);
            b3_G(v,2,6,10,14,m[4],m[5]); b3_G(v,3,7,11,15,m[6],m[7]);
        }} else {{
            b3_G(v,0,5,10,15,m[8],m[9]); b3_G(v,1,6,11,12,m[10],m[11]);
            b3_G(v,2,7,8,13,m[12],m[13]); b3_G(v,3,4,9,14,m[14],m[15]);
            for(int i=0;i<16;++i) nm[i]=m[B3_PERM[i]];
            memcpy(m, nm, 64);
        }}
    }}
    for(int i=0;i<8;++i) out[i] = v[i] ^ v[i+8];
}}

int main(){{
    const int NM = sizeof(B3)/sizeof(B3[0]);
    // 1. WAVE 52A: 2.5r (35.7%!) TRUE FOLDED OFFICIAL BLAKE3 — ALL 16 m[0..15].b31 x ALL 4 cols x ALL 9 B3 W_ff=4 masks (N=2^26)!
    printf("\\n=== 1. WAVE 52A: 2.5r (35.7%%!) TRUE FOLDED OFFICIAL BLAKE3 — ALL 16 x 4 x %d = %d TESTS (N=2^26!!) ===\\n", NM, 64*NM);
    {{
        uint64_t N = 1ULL<<26;
        struct Hit {{ double z, c; int mw, col, mi; }};
        vector<Hit> hits; double max_z=0, max_c=0; int bmw=0, bc=0, bmi=0;
        for(int mw=0; mw<16; ++mw){{
            int64_t cnt[4][16]={{0}};
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x52AB325ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                int64_t lc[4][16]={{0}};
                for(uint64_t it=0;it<N/nt;++it){{
                    uint32_t m1[16], m2[16], o1[8], o2[8];
                    for(int i=0;i<8;++i){{ uint64_t r=splitmix64(rng); m1[2*i]=(uint32_t)r; m1[2*i+1]=(uint32_t)(r>>32); }}
                    memcpy(m2,m1,64); m2[mw]^=(1U<<31);
                    b3_hr(B3_IV, m1, 11U, 5, o1); b3_hr(B3_IV, m2, 11U, 5, o2);
                    uint32_t d[8]; for(int i=0;i<8;++i) d[i]=o1[i]^o2[i];
                    for(int col=0;col<4;++col) for(int mi=0;mi<NM;++mi)
                        lc[col][mi] += __builtin_parity(d[col]&B3[mi][4]) ^ __builtin_parity(d[col+4]&B3[mi][5]);
                }}
                #pragma omp critical
                for(int col=0;col<4;++col) for(int mi=0;mi<NM;++mi) cnt[col][mi]+=lc[col][mi];
            }}
            for(int col=0;col<4;++col) for(int mi=0;mi<NM;++mi){{
                double c=1.0-2.0*(double)cnt[col][mi]/N, z=fabs(c)*sqrt((double)N);
                if(z>max_z){{ max_z=z; max_c=c; bmw=mw; bc=col; bmi=mi; }}
                if(z>=6.0) hits.push_back({{z,c,mw,col,mi}});
            }}
        }}
        sort(hits.begin(), hits.end(), [](const Hit&x, const Hit&y){{ return x.z>y.z; }});
        printf("  2.5r FOLDED BLAKE3 (N=2^26, %d tests): hits>=6s=%zu | PEAK m[%2d].b31 Col%d B3#%d: corr=%+.6f (2^%.2f, %5.1f SIGMA!!)\\n",
               64*NM, hits.size(), bmw, bc, bmi, max_c, log2(max(fabs(max_c),1e-18)), max_z);
        for(size_t i=0;i<min((size_t)8,hits.size());++i)
            printf("    HIT #%zu: m[%2d].b31 Col%d B3#%d corr=%+.6f (2^%.2f, %6.1f SIGMA!!)\\n",
                   i, hits[i].mw, hits[i].col, hits[i].mi, hits[i].c, log2(fabs(hits[i].c)), hits[i].z);
    }}

    // 2. WAVE 52A-2 & 52B: 2.0r OFFICIAL BLAKE3 — ALL 4 Diag W_ff=6 rotations on m[9], m[11], m[13], m[15] + 2.0r near-collision + 16-key leakage audit!
    printf("\\n=== 2. WAVE 52A-2 & 52B: 2.0r OFFICIAL BLAKE3 Diag W_ff=6 + FOLDED NEAR-COLLISION + 16-KEY LEAKAGE AUDIT ===\\n");
    {{
        // Check all 4 cyclic column rotations of Wave 32C Diag W_ff=6 mask (out[2]&0x10 ^ out[5]&0x20000000 -> out[r]&0x10 ^ out[4+(r+3)%4]&0x20000000? Let's check exact!)
        // Wait: Diag rotations permute (0,1,2,3)->(1,2,3,0) and (4,5,6,7)->(5,6,7,4), so (2,5) shifts to (3,6), (0,7), (1,4)!
        uint64_t N=1ULL<<24;
        for(int mw : {{9, 11, 13, 15, 14, 10}}){{
            int64_t cnt[4]={{0}};
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x52A2000ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                int64_t lc[4]={{0}};
                for(uint64_t it=0;it<N/nt;++it){{
                    uint32_t m1[16], m2[16], o1[8], o2[8];
                    for(int i=0;i<8;++i){{ uint64_t r=splitmix64(rng); m1[2*i]=(uint32_t)r; m1[2*i+1]=(uint32_t)(r>>32); }}
                    memcpy(m2,m1,64); m2[mw]^=(1U<<31);
                    b3_hr(B3_IV, m1, 11U, 4, o1); b3_hr(B3_IV, m2, 11U, 4, o2);
                    uint32_t d[8]; for(int i=0;i<8;++i) d[i]=o1[i]^o2[i];
                    for(int rot=0;rot<4;++rot)
                        lc[rot] += __builtin_parity((d[(2+rot)&3]&0x10U) ^ (d[4+((1+rot)&3)]&0x20000000U));
                }}
                #pragma omp critical
                for(int rot=0;rot<4;++rot) cnt[rot]+=lc[rot];
            }}
            double bz=0, bc=0; int br=0;
            for(int rot=0;rot<4;++rot){{ double c=1.0-2.0*(double)cnt[rot]/N, z=fabs(c)*sqrt((double)N); if(z>bz){{ bz=z; bc=c; br=rot; }} }}
            printf("  2.0r BLAKE3 m[%2d].b31 Diag W_ff=6 (N=2^24): best rot=%d corr=%+.6f (%6.1f SIGMA!)\\n", mw, br, bc, bz);
        }}
        // 2.0r BLAKE3 folded near-collision (N=2^24, m[9].b31 vs control m[0].b0)!
        for(int mode : {{0, 1}}){{
            int best_hw=999; double sum_hw=0;
            #pragma omp parallel reduction(min:best_hw) reduction(+:sum_hw)
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x52B2000ULL ^ ((uint64_t)mode<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N/nt;++it){{
                    uint32_t m1[16], m2[16], o1[8], o2[8];
                    for(int i=0;i<8;++i){{ uint64_t r=splitmix64(rng); m1[2*i]=(uint32_t)r; m1[2*i+1]=(uint32_t)(r>>32); }}
                    memcpy(m2,m1,64); if(mode==0) m2[9]^=(1U<<31); else m2[0]^=1U;
                    b3_hr(B3_IV, m1, 11U, 4, o1); b3_hr(B3_IV, m2, 11U, 4, o2);
                    int hw=0; for(int i=0;i<8;++i) hw+=__builtin_popcount(o1[i]^o2[i]);
                    if(hw<best_hw) best_hw=hw; sum_hw+=hw;
                }}
            }}
            printf("  2.0r BLAKE3 folded near-coll (%s, N=2^24): mean_hw=%.2f/256 | MIN hw=%3d/256 (%3d/256 matching bits!)\\n",
                   mode==0?"m[9].b31":"control ", sum_hw/N, best_hw, 256-best_hw);
        }}
        // 2.0r official BLAKE3 keyed_hash 16-key leakage scan across ALL 256 single folded bits (m[9].b31, N=2^16/key)!
        const int NK=16; uint64_t Nk=1ULL<<16;
        uint64_t rk=0x52B9900ULL; vector<array<uint32_t,8>> keys(NK);
        for(int ki=0;ki<NK;++ki) for(int i=0;i<4;++i){{ uint64_t r=splitmix64(rk); keys[ki][2*i]=(uint32_t)r; keys[ki][2*i+1]=(uint32_t)(r>>32); }}
        vector<array<double,256>> C(NK);
        #pragma omp parallel for schedule(dynamic)
        for(int ki=0;ki<NK;++ki){{
            uint64_t rng=(0x52BA000ULL ^ ((uint64_t)ki<<40))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int64_t cnt[256]={{0}};
            for(uint64_t it=0;it<Nk;++it){{
                uint32_t m1[16], m2[16], o1[8], o2[8];
                for(int i=0;i<8;++i){{ uint64_t r=splitmix64(rng); m1[2*i]=(uint32_t)r; m1[2*i+1]=(uint32_t)(r>>32); }}
                memcpy(m2,m1,64); m2[9]^=(1U<<31);
                b3_hr(keys[ki].data(), m1, 27U, 4, o1); b3_hr(keys[ki].data(), m2, 27U, 4, o2);
                for(int w=0;w<8;++w){{ uint32_t d=o1[w]^o2[w]; for(int k=0;k<32;++k) cnt[32*w+k]+=(d>>k)&1; }}
            }}
            for(int k=0;k<256;++k) C[ki][k]=1.0-2.0*(double)cnt[k]/Nk;
        }}
        double max_sd=0, mi=0, ma=0; int bk=0, nkd=0;
        for(int k=0;k<256;++k){{
            double mn=0, lmi=2, lma=-2; for(int ki=0;ki<NK;++ki){{ mn+=C[ki][k]; lmi=min(lmi,C[ki][k]); lma=max(lma,C[ki][k]); }}
            mn/=NK; double v=0; for(int ki=0;ki<NK;++ki) v+=(C[ki][k]-mn)*(C[ki][k]-mn);
            double sd=sqrt(v/NK);
            if(sd>0.03) nkd++;
            if(sd>max_sd){{ max_sd=sd; bk=k; mi=lmi; ma=lma; }}
        }}
        printf("  2.0r BLAKE3 keyed_hash 16-key leakage (noise=%.4f): bits sd>0.03: %d/256 | MAX sd=%.4f at out[%d].b%02d ([%+.4f..%+.4f])\\n",
               1.0/sqrt((double)Nk), nkd, max_sd, bk/32, bk%32, mi, ma);
    }}
    return 0;
}}
'''
open("/home/devon/overnight_bt/wave52ab_run.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave52ab_run.cpp", "-o", "/home/devon/overnight_bt/wave52ab_run"], check=True)
print(subprocess.run(["/home/devon/overnight_bt/wave52ab_run"], capture_output=True, text=True, check=True).stdout, flush=True)
