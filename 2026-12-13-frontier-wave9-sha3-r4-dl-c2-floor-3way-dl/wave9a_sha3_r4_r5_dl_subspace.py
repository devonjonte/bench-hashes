#!/usr/bin/env python3
"""
WAVE 9A — `H2` (`SHA3-256`):
1) Confirm Wave 8B's `4.9σ` (`2^-9.22`) `r = 4` `SHA3-256` `DL` signal on 2-bit CP-kernel `(0,0)+(0,1)` at `N = 2^27` (`~2.5s`)!
2) SUBSPACE `DL` BREAKTHROUGH TEST: Restrict messages to our Wave 1 certified 135-byte NIST FIPS 202 `SHA3-256`
   `64`-bit 2-round linear subspace (`BASE`, `BU`, `BV`, `BW` from `frontier_h2_sha3_r7_zerosum.cpp`) and measure exact
   differential-linear bias of `M(t)` vs `M(t ^ e_k)` across `r = 3, 4, 5, 6` (`N = 2^25` pairs, `~2s`)!!
   Remember: `A_2(M(t)) ^ A_2(M(t ^ e_k))` is 100% CONSTANT (`prob = 1.000000`!) after 2 FULL ROUNDS!!
"""
import re, subprocess

src = open("/home/devon/overnight_bt/frontier_h2_sha3_r7_zerosum.cpp").read()
base_decl = re.search(r"static const uint64_t BASE\[25\] = \{[^}]+\};", src).group(0)
bu_decl   = re.search(r"static const uint64_t BU\[64\] = \{[^}]+\};", src).group(0)
bv_decl   = re.search(r"static const uint64_t BV\[64\] = \{[^}]+\};", src).group(0)
bw_decl   = re.search(r"static const uint64_t BW\[64\] = \{[^}]+\};", src).group(0)

cpp = f"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
{base_decl}
{bu_decl}
{bv_decl}
{bw_decl}
static const uint64_t RC[24] = {{
    0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL,
    0x000000000000808bULL,0x0000000080000001ULL,0x8000000080008081ULL,0x8000000000008009ULL
}};
static inline uint64_t rol(uint64_t x, int n){{ return (x<<n)|(x>>(64-n)); }}
static inline void keccak_1r(uint64_t A[25], int r){{
    uint64_t C0=A[0]^A[5]^A[10]^A[15]^A[20], C1=A[1]^A[6]^A[11]^A[16]^A[21],
             C2=A[2]^A[7]^A[12]^A[17]^A[22], C3=A[3]^A[8]^A[13]^A[18]^A[23],
             C4=A[4]^A[9]^A[14]^A[19]^A[24];
    uint64_t D0=C4^rol(C1,1), D1=C0^rol(C2,1), D2=C1^rol(C3,1), D3=C2^rol(C4,1), D4=C3^rol(C0,1);
    uint64_t b0=A[0]^D0, b10=rol(A[1]^D1,1), b20=rol(A[2]^D2,62), b5=rol(A[3]^D3,28), b15=rol(A[4]^D4,27);
    uint64_t b16=rol(A[5]^D0,36), b1=rol(A[6]^D1,44), b11=rol(A[7]^D2,6), b21=rol(A[8]^D3,55), b6=rol(A[9]^D4,20);
    uint64_t b7=rol(A[10]^D0,3), b17=rol(A[11]^D1,10), b2=rol(A[12]^D2,43), b12=rol(A[13]^D3,25), b22=rol(A[14]^D4,39);
    uint64_t b23=rol(A[15]^D0,41), b8=rol(A[16]^D1,45), b18=rol(A[17]^D2,15), b3=rol(A[18]^D3,21), b13=rol(A[19]^D4,8);
    uint64_t b14=rol(A[20]^D0,18), b24=rol(A[21]^D1,2), b9=rol(A[22]^D2,61), b19=rol(A[23]^D3,56), b4=rol(A[24]^D4,14);
    A[0]=b0^((~b1)&b2)^RC[r]; A[1]=b1^((~b2)&b3); A[2]=b2^((~b3)&b4); A[3]=b3^((~b4)&b0); A[4]=b4^((~b0)&b1);
    A[5]=b5^((~b6)&b7); A[6]=b6^((~b7)&b8); A[7]=b7^((~b8)&b9); A[8]=b8^((~b9)&b5); A[9]=b9^((~b5)&b6);
    A[10]=b10^((~b11)&b12); A[11]=b11^((~b12)&b13); A[12]=b12^((~b13)&b14); A[13]=b13^((~b14)&b10); A[14]=b14^((~b10)&b11);
    A[15]=b15^((~b16)&b17); A[16]=b16^((~b17)&b18); A[17]=b17^((~b18)&b19); A[18]=b18^((~b19)&b15); A[19]=b19^((~b15)&b16);
    A[20]=b20^((~b21)&b22); A[21]=b21^((~b22)&b23); A[22]=b22^((~b23)&b24); A[23]=b23^((~b24)&b20); A[24]=b24^((~b20)&b21);
}}
static inline uint64_t splitmix64(uint64_t &x){{ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }}

int main(){{
    // PART 1: Confirm Wave 8B's 4.9σ signal at r=4 on 2-bit CP-kernel (0,0)+(0,1) at N = 2^27!
    {{
        uint64_t N = 1ULL << 27;
        uint64_t cnt[256] = {{0}};
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {{
            uint64_t lc[256] = {{0}};
            uint64_t seed = 0xabcdef9876543210ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){{
                uint64_t A1[25]={{0}}, A2[25]={{0}};
                for(int i=0;i<16;i++) A1[i]=splitmix64(seed);
                A1[16] = (splitmix64(seed) & 0x00FFFFFFFFFFFFFFULL) | (0x86ULL << 56);
                memcpy(A2, A1, sizeof(A1));
                A2[0] ^= 1ULL; A2[5] ^= 1ULL;
                for(int r=0;r<4;r++){{ keccak_1r(A1,r); keccak_1r(A2,r); }}
                for(int w=0;w<4;w++){{ uint64_t d=A1[w]^A2[w]; while(d){{ lc[64*w+__builtin_ctzll(d)]++; d&=d-1; }} }}
            }}
            #pragma omp critical
            for(int i=0;i<256;i++) cnt[i]+=lc[i];
        }}
        double mb=0; int bi=0, nsig=0;
        for(int i=0;i<256;i++){{
            double c=fabs(1.0-2.0*(double)cnt[i]/N);
            if(c*sqrt((double)N)>=6.0) nsig++;
            if(c>mb){{ mb=c; bi=i; }}
        }}
        printf("=== WAVE 9A-1: 2-BIT CP-KERNEL `SHA3-256-r4` CONFIRMATION (N=2^27, %.2fs) ===\\n", omp_get_wtime()-t0);
        printf("  r=4 max|corr| = 2^%6.2f (lane %d bit %2d, %7.1f sigma, %3d/256 bits >=6σ) %s\\n\\n",
               log2(max(1e-12,mb)), bi/64, bi%64, mb*sqrt((double)N), nsig,
               mb*sqrt((double)N) >= 6.0 ? "*** LIVE 4-ROUND NIST SHA3-256 DL CONFIRMED!! ***" : "(Wave 8B 4.9σ was noise!)");
    }}

    // PART 2: SUBSPACE `DL` ON OUR VERIFIED 64-BIT 2R-LINEAR SUBSPACE (`M(t)` vs `M(t ^ e_0)`, N = 2^25) ACROSS r = 3, 4, 5, 6!!
    {{
        uint64_t N = 1ULL << 25;
        uint64_t cnt[4][256]; memset(cnt, 0, sizeof(cnt)); // r = 3, 4, 5, 6!
        double t0 = omp_get_wtime();
        #pragma omp parallel
        {{
            uint64_t lc[4][256]; memset(lc, 0, sizeof(lc));
            uint64_t seed = 0x9988776655443311ULL ^ (uint64_t)(omp_get_thread_num()*999979);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){{
                uint64_t t = splitmix64(seed);
                uint64_t u=0, v=0, w=0;
                uint64_t tmp = t;
                while(tmp){{ int b=__builtin_ctzll(tmp); u^=BU[b]; v^=BV[b]; w^=BW[b]; tmp&=tmp-1; }}
                uint64_t A1[25], A2[25];
                memcpy(A1, BASE, sizeof(A1));
                A1[0]^=u; A1[10]^=u; A1[1]^=v; A1[11]^=v; A1[4]^=w; A1[14]^=w;
                memcpy(A2, A1, sizeof(A1));
                // Flip basis bit 0 (`e_0`):
                A2[0]^=BU[0]; A2[10]^=BU[0]; A2[1]^=BV[0]; A2[11]^=BV[0]; A2[4]^=BW[0]; A2[14]^=BW[0];
                for(int r=0; r<6; r++){{
                    keccak_1r(A1, r); keccak_1r(A2, r);
                    if(r >= 2){{ // r=2 -> 3 rounds .. r=5 -> 6 rounds!
                        int idx = r - 2;
                        for(int ln=0; ln<4; ln++){{
                            uint64_t d = A1[ln] ^ A2[ln];
                            while(d){{ lc[idx][64*ln+__builtin_ctzll(d)]++; d&=d-1; }}
                        }}
                    }}
                }}
            }}
            #pragma omp critical
            for(int idx=0;idx<4;idx++) for(int i=0;i<256;i++) cnt[idx][i]+=lc[idx][i];
        }}
        printf("=== WAVE 9A-2: SUBSPACE `DL` ON 64-BIT 2R-LINEAR `SHA3-256` (`M(t)` vs `M(t^e_0)`, N=2^25, %.2fs) ===\\n", omp_get_wtime()-t0);
        for(int idx=0; idx<4; idx++){{
            double mb=0; int bi=0, nsig=0;
            for(int i=0;i<256;i++){{
                double c=fabs(1.0-2.0*(double)cnt[idx][i]/N);
                if(c*sqrt((double)N)>=6.0) nsig++;
                if(c>mb){{ mb=c; bi=i; }}
            }}
            printf("  r=%d: max|corr| = 2^%6.2f (lane %d bit %2d, %7.1f sigma, %3d/256 bits >=6σ) %s\\n",
                   idx+3, log2(max(1e-12,mb)), bi/64, bi%64, mb*sqrt((double)N), nsig,
                   mb*sqrt((double)N) >= 6.0 ? "*** LIVE SUBSPACE SHA3-256 DL!! ***" : "");
        }}
    }}
    return 0;
}}
"""
open("/home/devon/overnight_bt/wave9a_sha3_r4_r5_dl.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave9a_sha3_r4_r5_dl.cpp", "-o", "/home/devon/overnight_bt/wave9a_sha3_r4_r5_dl"], check=True)
subprocess.run(["/home/devon/overnight_bt/wave9a_sha3_r4_r5_dl"], check=True)
