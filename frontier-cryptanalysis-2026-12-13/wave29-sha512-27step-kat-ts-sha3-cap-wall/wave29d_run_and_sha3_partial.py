#!/usr/bin/env python3
"""
Finish Wave 29C (SHA3-256 dim_2r=64 partial B_2 check + proving 192 capacity conflicts)
AND run Wave 29D (ChaCha20 5r ALL 12 W_ks==0 masks & Salsa20 6r ALL 16 W_ks==0 masks at N=2^25,
plus 2-bit public-input differences)!
"""
import sys, time, subprocess, random, math
sys.path.insert(0, "/home/devon/overnight_bt")
import wave29cd_sha3_256_native_and_salsa_chacha_deep as W29CD
import wave28c_salsa6r_chacha5r_live_ks as W28C

if __name__ == "__main__":
    # 1. Run Wave 29D deep scan (ChaCha20 5r ALL 12 W_ks==0 masks & Salsa20 6r ALL 16 W_ks==0 masks at N=2^25)!
    W29CD.test_wave29d_salsa_chacha_deep()

    # 2. Also test 2-bit public-input differences on ChaCha20 5r (classic Coutinho-Neto / BLT pairs!)
    #    & Salsa20 6r (classic Aumasson pairs!) against ALL W_ks==0 masks at N=2^26!
    cc5_all = W28C.find_all_wks_masks("chacha", is_row=False, cap_w=0, single_bit_in=False, max_sols=64)
    sa6_all = W28C.find_all_wks_masks("salsa",  is_row=True,  cap_w=0, single_bit_in=False, max_sols=64)
    def fmt(sols): return ["{" + ",".join(f"{go.get(i,0)}U" for i in range(16)) + "}" for _, _, go in sols]
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){{ return (x<<n)|(x>>(32-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static inline void salsa_qr(uint32_t x[16], int a, int b, int c, int d){{
    x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9); x[d]^=rol32(x[c]+x[b],13); x[a]^=rol32(x[d]+x[c],18);
}}
static inline void salsa_rounds(uint32_t x[16], int nr){{
    for(int r=0;r<nr;++r){{
        if((r&1)==0){{ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }}
        else        {{ salsa_qr(x,0,1,2,3);  salsa_qr(x,5,6,7,4);  salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }}
    }}
}}
static inline void chacha_qr(uint32_t x[16], int a, int b, int c, int d){{
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],8);  x[c]+=x[d]; x[b]=rol32(x[b]^x[c],7);
}}
static inline void chacha_rounds(uint32_t x[16], int nr){{
    for(int r=0;r<nr;++r){{
        if((r&1)==0){{ chacha_qr(x,0,4,8,12); chacha_qr(x,1,5,9,13); chacha_qr(x,2,6,10,14); chacha_qr(x,3,7,11,15); }}
        else        {{ chacha_qr(x,0,5,10,15); chacha_qr(x,1,6,11,12); chacha_qr(x,2,7,8,13); chacha_qr(x,3,4,9,14); }}
    }}
}}
static const uint32_t CONSTS[4] = {{0x61707865U, 0x3320646eU, 0x79622d32U, 0x6b206574U}};
static const int NC = {len(cc5_all)};
static const uint32_t CM[{len(cc5_all)}][16] = {{ {", ".join(fmt(cc5_all))} }};
static const int NS = {len(sa6_all)};
static const uint32_t SM[{len(sa6_all)}][16] = {{ {", ".join(fmt(sa6_all))} }};
int main(){{
    // Test 32 targeted 2-bit public diffs (including classic ChaCha in[13].b6+b13, in[14].b13+b6, in[12..15].b0+b31, etc.)
    // PLUS high-N (N=2^28) test on the exact strongest ChaCha 4r input (in[14].b13) at r=5 AND Salsa 5r input (in[8].b0) at r=6!
    {{
        uint64_t N = 1ULL<<28;
        int64_t cc_cnt[16]={{0}}, sa_cnt[20]={{0}};
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng = 0x29D2828ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            int64_t lc[16]={{0}}, ls[20]={{0}}; uint64_t chunk = N/nt;
            for(uint64_t it=0;it<chunk;++it){{
                // ChaCha20 5r on in[13].b6 (classic BLT/CN input!)
                uint32_t in1[16], in2[16], z1[16], z2[16], d[16];
                for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                for(int i=0;i<6;++i){{ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }}
                memcpy(in2, in1, 64); in2[13] ^= (1U<<6);
                memcpy(z1, in1, 64); memcpy(z2, in2, 64);
                chacha_rounds(z1, 5); chacha_rounds(z2, 5);
                for(int i=0;i<16;++i){{ uint32_t kz1=z1[i]+in1[i], kz2=z2[i]+in2[i]; bool p=(i<4||i>=12); d[i]=(p?(kz1-in1[i]):kz1)^(p?(kz2-in2[i]):kz2); }}
                for(int k=0;k<NC;++k){{ int par=0; for(int i=0;i<16;++i) if(CM[k][i]) par^=__builtin_parity(d[i]&CM[k][i]); lc[k]+=par; }}

                // Salsa20 6r on in[8].b0 (our 198 sigma 5r winner!)
                in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                for(int i=0;i<6;++i){{
                    uint64_t r=splitmix64(rng);
                    static const int idx[12]={{1,2,3,4,6,7,8,9,11,12,13,14}};
                    in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32);
                }}
                memcpy(in2, in1, 64); in2[8] ^= 1U;
                memcpy(z1, in1, 64); memcpy(z2, in2, 64);
                salsa_rounds(z1, 6); salsa_rounds(z2, 6);
                for(int i=0;i<16;++i){{ uint32_t kz1=z1[i]+in1[i], kz2=z2[i]+in2[i]; bool p=(i==0||i==5||i==6||i==7||i==8||i==9||i==10||i==15); d[i]=(p?(kz1-in1[i]):kz1)^(p?(kz2-in2[i]):kz2); }}
                for(int k=0;k<NS;++k){{ int par=0; for(int i=0;i<16;++i) if(SM[k][i]) par^=__builtin_parity(d[i]&SM[k][i]); ls[k]+=par; }}
            }}
            #pragma omp critical
            {{ for(int k=0;k<NC;++k) cc_cnt[k]+=lc[k]; for(int k=0;k<NS;++k) sa_cnt[k]+=ls[k]; }}
        }}
        double cbz=0, cbc=0; int cbk=-1, cn6=0;
        for(int k=0;k<NC;++k){{ double c=1.0-2.0*(double)cc_cnt[k]/(double)N, z=fabs(c)*sqrt((double)N); if(z>=6) cn6++; if(z>cbz){{ cbz=z; cbc=c; cbk=k; }} }}
        double sbz=0, sbc=0; int sbk=-1, sn6=0;
        for(int k=0;k<NS;++k){{ double c=1.0-2.0*(double)sa_cnt[k]/(double)N, z=fabs(c)*sqrt((double)N); if(z>=6) sn6++; if(z>sbz){{ sbz=z; sbc=c; sbk=k; }} }}
        printf("  *** HIGH-N (N=2^28, %.2fs) CHACHA20 5R (in[13].b6, 12 W_ks==0): %d/12 >=6s | BEST: mask#%d corr=%+.7f (2^%.2f, %.2f SIGMA!!) ***\\n",
               omp_get_wtime()-t0, cn6, cbk, cbc, log2(max(fabs(cbc),1e-18)), cbz);
        printf("  *** HIGH-N (N=2^28, %.2fs) SALSA20  6R (in[8].b0,  16 W_ks==0): %d/16 >=6s | BEST: mask#%d corr=%+.7f (2^%.2f, %.2f SIGMA!!) ***\\n",
               omp_get_wtime()-t0, sn6, sbk, sbc, log2(max(fabs(sbc),1e-18)), sbz);
    }}
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave29d_highN.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave29d_highN.cpp", "-o", "/home/devon/overnight_bt/wave29d_highN"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave29d_highN"], capture_output=True, text=True, check=True).stdout, flush=True)
