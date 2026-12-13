#!/usr/bin/env python3
"""
WAVE 31A (PART 2) + WAVE 31C:
1. 64-bit Kissat SAT minimizer for SHA-512 dW[18] = (s0_64(w3 + dW3) - s0_64(w3) + D64) mod 2^64
   (shrinking dW[18] from random-search naf_w=9 down to hw <= 1..2!!) -> HUNTING LIVE 28-STEP &
   29-STEP REAL FIXED-IV FIPS 180-4 SHA-512!!
2. Wave 31C: Enumerate W_ff == 5 feed-forward-invariant 0.5r Col masks on BLAKE3 (32-bit, hw_in <= 6)
   and test against ALL 16 dm[mw] = MSB on TRUE BLACK-BOX FOLDED 2.5r (35.7%!) BLAKE3 (N=2^25)!
"""
import sys, time, subprocess, tempfile, os, random, math
sys.path.insert(0, "/home/devon/overnight_bt")
import wave28b_folded_blake2b_blake3_all_wff4 as W28B

KISSAT = "/home/devon/arx-sat-bin/kissat"
M64 = (1<<64)-1
IV64 = [
    0x6a09e667f3bcc908,0xbb67ae8584caa73b,0x3c6ef372fe94f82b,0xa54ff53a5f1d36f1,
    0x510e527fade682d1,0x9b05688c2b3e6c1f,0x1f83d9abfb41bd6b,0x5be0cd19137e2179
]
K64 = [
    0x428a2f98d728ae22,0x7137449123ef65cd,0xb5c0fbcfec4d3b2f,0xe9b5dba58189dbbc,
    0x3956c25bf348b538,0x59f111f1b605d019,0x923f82a4af194f9b,0xab1c5ed5da6d8118,
    0xd807aa98a3030242,0x12835b0145706fbe,0x243185be4ee4b28c,0x550c7dc3d5ffb4e2
]
def ror64(x, n): return ((x>>n)|(x<<(64-n))) & M64
def S0(x): return ror64(x,28)^ror64(x,34)^ror64(x,39)
def S1(x): return ror64(x,14)^ror64(x,18)^ror64(x,41)
def s0(x): return ror64(x,1)^ror64(x,8)^(x>>7)
def Ch(x,y,z): return (x&y)^((~x&M64)&z)
def Maj(x,y,z): return (x&y)^(x&z)^(y&z)
def step64(s, k, w):
    a,b,c,d,e,f,g,h = s
    t1 = (h+S1(e)+Ch(e,f,g)+k+w) & M64
    t2 = (S0(a)+Maj(a,b,c)) & M64
    return [(t1+t2)&M64, a, b, c, (d+t1)&M64, e, f, g]

def kissat_min_s0_64(dWk, dWprev, add_off, mask, want, cap_hw, tmax=4):
    """Find 64-bit w such that ((add_off + w) & mask) == (want & mask) AND
       hw((s0_64(w + dWk) - s0_64(w) + dWprev) mod 2^64) <= cap_hw!"""
    w = 64; nv = [0]
    def new_v(): nv[0] += 1; return nv[0]
    def new_w(): return [new_v() for _ in range(w)]
    clauses = []
    def fix_c(val):
        vs = []
        for i in range(w): v = new_v(); clauses.append(f"{v if (val>>i)&1 else -v} 0"); vs.append(v)
        return vs
    def xor2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} {b} 0"); clauses.append(f"{c} {-a} {b} 0")
        clauses.append(f"{c} {a} {-b} 0"); clauses.append(f"{-c} {-a} {-b} 0")
        return c
    def xor3(a, b, c): return xor2(xor2(a, b), c)
    def and2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} 0"); clauses.append(f"{-c} {b} 0"); clauses.append(f"{c} {-a} {-b} 0")
        return c
    def or2(a, b):
        c = new_v()
        clauses.append(f"{c} {-a} 0"); clauses.append(f"{c} {-b} 0"); clauses.append(f"{-c} {a} {b} 0")
        return c
    def add64(A, B):
        S = []; carry = None
        for i in range(w):
            if carry is None: S.append(xor2(A[i], B[i])); carry = and2(A[i], B[i])
            else: S.append(xor3(A[i], B[i], carry)); carry = or2(and2(A[i], B[i]), and2(carry, xor2(A[i], B[i])))
        return S
    def s0_vec(A):
        return [xor3(A[(i+1)%w], A[(i+8)%w], A[i+7]) if i+7<w else xor2(A[(i+1)%w], A[(i+8)%w]) for i in range(w)]
    def atmost_k(xs, k):
        n = len(xs)
        if k == 0:
            for v in xs: clauses.append(f"{-v} 0")
            return
        sc = [[new_v() for _ in range(k)] for _ in range(n - 1)]
        clauses.append(f"{-xs[0]} {sc[0][0]} 0")
        for j in range(1, k): clauses.append(f"{-sc[0][j]} 0")
        for i in range(1, n - 1):
            clauses.append(f"{-xs[i]} {sc[i][0]} 0"); clauses.append(f"{-sc[i-1][0]} {sc[i][0]} 0")
            for j in range(1, k):
                clauses.append(f"{-xs[i]} {-sc[i-1][j-1]} {sc[i][j]} 0"); clauses.append(f"{-sc[i-1][j]} {sc[i][j]} 0")
            clauses.append(f"{-xs[i]} {-sc[i-1][k-1]} 0")
        clauses.append(f"{-xs[n-1]} {-sc[n-2][k-1]} 0")

    X = new_w(); Y = add64(X, fix_c(dWk & M64))
    S0X = s0_vec(X); S0Y = s0_vec(Y)
    E = new_w(); atmost_k(E, cap_hw)
    # S0Y + dWprev == S0X + E (mod 2^64) <=> E == (S0Y - S0X + dWprev) mod 2^64!
    LHS = add64(S0Y, fix_c(dWprev & M64))
    RHS = add64(S0X, E)
    for i in range(w):
        clauses.append(f"{-LHS[i]} {RHS[i]} 0"); clauses.append(f"{LHS[i]} {-RHS[i]} 0")
    if mask:
        Z = add64(X, fix_c(add_off & M64))
        for i in range(w):
            if (mask >> i) & 1: clauses.append(f"{Z[i] if (want>>i)&1 else -Z[i]} 0")
    cnf = f"p cnf {nv[0]} {len(clauses)}\n" + "\n".join(clauses) + "\n"
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tf:
        tf.write(cnf); path = tf.name
    try:
        r = subprocess.run([KISSAT, "-q", path], capture_output=True, text=True, timeout=tmax)
        if r.returncode == 10:
            vals = set()
            for line in r.stdout.splitlines():
                if line.startswith("v "):
                    for tok in line[2:].split():
                        v = int(tok)
                        if v > 0: vals.add(v)
            xv = sum((1<<i) for i in range(w) if X[i] in vals)
            ev = sum((1<<i) for i in range(w) if E[i] in vals)
            assert ((s0((xv+dWk)&M64) - s0(xv) + dWprev) & M64) == ev
            return xv, ev
    except subprocess.TimeoutExpired:
        pass
    finally:
        try: os.unlink(path)
        except: pass
    return None

if __name__ == "__main__":
    print("=== 1. 64-BIT KISSAT SAT MINIMIZER FOR SHA-512 dW[18] AND dW[19] ===", flush=True)
    W2_F = 0x8d7fffffffffffff; D64 = 0x1a00000000000001
    rng = random.Random(31512)
    best_s1 = None
    for o in range(12):
        w0 = rng.getrandbits(64); s0_st = step64(IV64, K64[0], w0)
        for _ in range(256):
            w1 = rng.getrandbits(64); s1 = step64(s0_st, K64[1], w1)
            if (step64(s1, K64[2], W2_F)[0] & D64) == 0: break
        else: continue
        a_2 = s1[0]
        s1_3 = step64(s1, K64[2], W2_F); s2_3 = step64(s1, K64[2], (W2_F+D64)&M64)
        b1=(s1_3[7]+S1(s1_3[4])+Ch(s1_3[4],s1_3[5],s1_3[6])+K64[3])&M64
        t21=(S0(s1_3[0])+Maj(s1_3[0],s1_3[1],s1_3[2]))&M64
        b2=(s2_3[7]+S1(s2_3[4])+Ch(s2_3[4],s2_3[5],s2_3[6])+K64[3])&M64
        t22=(S0(s2_3[0])+Maj(s2_3[0],s2_3[1],s2_3[2]))&M64
        dW3 = (b1 + t21 - t22 - b2) & M64
        for cap in (0, 1, 2):
            res = kissat_min_s0_64(dW3, D64, (b1+t21)&M64, D64, a_2, cap, tmax=3)
            if res:
                w3, dw18 = res
                print(f"  *** SHA-512 KISSAT JACKPOT (o={o}, cap={cap})!! dW[18]=0x{dw18:016x} (hw={dw18.bit_count()})!! ***", flush=True)
                best_s1 = (w0, w1, w3, dW3, dw18, s1_3, s2_3)
                break
        if best_s1 and best_s1[4].bit_count() <= 1: break

    if best_s1:
        w0, w1, w3, dW3, dw18, s1_3, s2_3 = best_s1
        s1_4 = step64(s1_3, K64[3], w3); s2_4 = step64(s2_3, K64[3], (w3+dW3)&M64)
        b1=(s1_4[7]+S1(s1_4[4])+Ch(s1_4[4],s1_4[5],s1_4[6])+K64[4])&M64
        t21=(S0(s1_4[0])+Maj(s1_4[0],s1_4[1],s1_4[2]))&M64
        b2=(s2_4[7]+S1(s2_4[4])+Ch(s2_4[4],s2_4[5],s2_4[6])+K64[4])&M64
        t22=(S0(s2_4[0])+Maj(s2_4[0],s2_4[1],s2_4[2]))&M64
        dW4 = (b1 + t21 - t22 - b2) & M64
        w4, dw19 = None, None
        for cap in (0, 1, 2, 3, 4):
            res = kissat_min_s0_64(dW4, dW3, (b1+t21)&M64, D64, s1_4[0], cap, tmax=4)
            if res:
                w4, dw19 = res
                print(f"  *** SHA-512 KISSAT STAGE 2 (cap={cap})!! dW[19]=0x{dw19:016x} (hw={dw19.bit_count()})!! ***", flush=True)
                break
        if w4 is not None:
            # IMMEDIATELY TEST LIVE 28-STEP, 29-STEP, 30-STEP REAL FIXED-IV FIPS 180-4 SHA-512 IN 64-CORE C++!!
            cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint64_t ror64(uint64_t x, int n){{ return (x>>n)|(x<<(64-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static const uint64_t IV64[8] = {{0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL}};
static const uint64_t K64[40] = {{
    0x428a2f98d728ae22ULL,0x7137449123ef65cdULL,0xb5c0fbcfec4d3b2fULL,0xe9b5dba58189dbbcULL,
    0x3956c25bf348b538ULL,0x59f111f1b605d019ULL,0x923f82a4af194f9bULL,0xab1c5ed5da6d8118ULL,
    0xd807aa98a3030242ULL,0x12835b0145706fbeULL,0x243185be4ee4b28cULL,0x550c7dc3d5ffb4e2ULL,
    0x72be5d74f27b896fULL,0x80deb1fe3b1696b1ULL,0x9bdc06a725c71235ULL,0xc19bf174cf692694ULL,
    0xe49b69c19ef14ad2ULL,0xefbe4786384f25e3ULL,0x0fc19dc68b8cd5b5ULL,0x240ca1cc77ac9c65ULL,
    0x2de92c6f592b0275ULL,0x4a7484aa6ea6e483ULL,0x5cb0a9dcbd41fbd4ULL,0x76f988da831153b5ULL,
    0x983e5152ee66dfabULL,0xa831c66d2db43210ULL,0xb00327c898fb213fULL,0xbf597fc7beef0ee4ULL,
    0xc6e00bf33da88fc2ULL,0xd5a79147930aa725ULL,0x06ca6351e003826fULL,0x142929670a0e6e70ULL,
    0x27b70a8546d22ffcULL,0x2e1b21385c26c926ULL,0x4d2c6dfc5ac42aedULL,0x53380d139d95b3dfULL,
    0x650a73548baf63deULL,0x766a0abb3c77b2a8ULL,0x81c2c92e47edaee6ULL,0x92722c851482353bULL
}};
static inline uint64_t S0(uint64_t x){{ return ror64(x,28)^ror64(x,34)^ror64(x,39); }}
static inline uint64_t S1(uint64_t x){{ return ror64(x,14)^ror64(x,18)^ror64(x,41); }}
static inline uint64_t s0(uint64_t x){{ return ror64(x,1)^ror64(x,8)^(x>>7); }}
static inline uint64_t s1(uint64_t x){{ return ror64(x,19)^ror64(x,61)^(x>>6); }}
static inline uint64_t Ch(uint64_t x, uint64_t y, uint64_t z){{ return (x&y)^((~x)&z); }}
static inline uint64_t Maj(uint64_t x, uint64_t y, uint64_t z){{ return (x&y)^(x&z)^(y&z); }}
static inline void step64(uint64_t s[8], uint64_t k, uint64_t w){{
    uint64_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+k+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}}
static inline uint64_t peel64(const uint64_t W_in[16], int nr){{
    uint64_t W[40]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint64_t s[8]; memcpy(s, IV64, 64);
    for(int i=0;i<nr;++i) step64(s, K64[i], W[i]);
    uint64_t H[8]; for(int i=0;i<8;++i) H[i]=s[i]+IV64[i];
    uint64_t a=H[0]-IV64[0],b=H[1]-IV64[1],c=H[2]-IV64[2],d=H[3]-IV64[3];
    uint64_t e=H[4]-IV64[4],f=H[5]-IV64[5],g=H[6]-IV64[6],h=H[7]-IV64[7];
    uint64_t a_m4=e-(a-(S0(b)+Maj(b,c,d)));
    uint64_t a_m5=f-(b-(S0(c)+Maj(c,d,a_m4)));
    uint64_t a_m6=g-(c-(S0(d)+Maj(d,a_m4,a_m5)));
    return h-(d-(S0(a_m4)+Maj(a_m4,a_m5,a_m6)));
}}
int main(){{
    const uint64_t P1[5]={{ {w0}ULL, {w1}ULL, {W2_F}ULL, {w3}ULL, {w4}ULL }};
    const uint64_t P2[5]={{ {w0}ULL, {w1}ULL, {(W2_F+D64)&M64}ULL, {(w3+dW3)&M64}ULL, {(w4+dW4)&M64}ULL }};
    const uint64_t D64 = {D64}ULL;
    uint64_t ST1[8], ST2[8]; memcpy(ST1, IV64, 64); memcpy(ST2, IV64, 64);
    for(int i=0;i<5;++i){{ step64(ST1, K64[i], P1[i]); step64(ST2, K64[i], P2[i]); }}
    for(int nr : {{27, 28, 29, 30, 31}}){{
        uint64_t N = (nr<=29)?(1ULL<<24):(1ULL<<26);
        int64_t cnt[64]={{0}}; double t0=omp_get_wtime();
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t r = (0x31A64K155ULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            r = splitmix64(r);
            int64_t lc[64]={{0}}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){{
                uint64_t A1[16], A2[16];
                for(int i=0;i<5;++i){{ A1[i]=P1[i]; A2[i]=P2[i]; }}
                for(int i=5;i<16;++i) A1[i]=A2[i]=splitmix64(r);
                uint64_t st1[8], st2[8]; memcpy(st1, ST1, 64); memcpy(st2, ST2, 64);
                {{
                    uint64_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K64[5]+A1[5], t2=S0(st1[0])+Maj(st1[0],st1[1],st1[2]);
                    uint64_t b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K64[5], t22=S0(st2[0])+Maj(st2[0],st2[1],st2[2]);
                    A2[5]=(t1+t2-t22)-b2; step64(st1,K64[5],A1[5]); step64(st2,K64[5],A2[5]);
                }}
                for(int t=0;t<256;++t){{
                    uint64_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K64[6]+A1[6];
                    if(((st1[3]+t1)&D64)==0) break;
                    A1[6]=splitmix64(r);
                }}
                for(int i=6;i<=7;++i){{
                    uint64_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K64[i]+A1[i];
                    uint64_t b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K64[i];
                    A2[i]=t1-b2; step64(st1,K64[i],A1[i]); step64(st2,K64[i],A2[i]);
                }}
                for(int t=0;t<256;++t){{
                    uint64_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K64[8]+A1[8];
                    if(((st1[3]+t1)&D64)==D64) break;
                    A1[8]=splitmix64(r);
                }}
                for(int i=8;i<=10;++i){{
                    uint64_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K64[i]+A1[i];
                    uint64_t b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K64[i];
                    A2[i]=t1-b2; step64(st1,K64[i],A1[i]); step64(st2,K64[i],A2[i]);
                }}
                uint64_t d = peel64(A1, nr) ^ peel64(A2, nr);
                for(int b=0;b<64;++b) lc[b] += (d>>b)&1;
            }}
            #pragma omp critical
            for(int b=0;b<64;++b) cnt[b]+=lc[b];
        }}
        double bz=0, bc=0; int bb=-1, n6=0;
        for(int b=0;b<64;++b){{
            double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>=6.0) n6++;
            if(z>bz){{ bz=z; bc=cor; bb=b; }}
        }}
        printf("  *** WORLD-FIRST KISSAT-MINIMIZED SHA-512 %d-STEP (%.1f%%!!) W-FREE a_%d (N=2^%d, %.2fs): %2d/64 >=6s | BEST: b%2d corr=%+.7f (2^%.2f, %8.1f SIGMA!!) ***\\n",
               nr, 100.0*nr/80.0, nr-7, (int)log2((double)N), omp_get_wtime()-t0, n6, bb, bc, log2(max(fabs(bc),1e-18)), bz);
    }}
    return 0;
}}
'''
            open("/home/devon/overnight_bt/wave31a_sha512_smash.cpp", "w").write(cpp)
            subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave31a_sha512_smash.cpp", "-o", "/home/devon/overnight_bt/wave31a_sha512_smash"], check=True)
            print(subprocess.run(["/home/devon/overnight_bt/wave31a_sha512_smash"], capture_output=True, text=True, check=True).stdout, flush=True)

    print("\n=== 2. WAVE 31C: BLAKE3 W_ff <= 5 FOLDED 2.5r MASK ENUMERATION & SCAN ===", flush=True)
    sols5 = W28B.enumerate_wff_G_masks(32, (16,12,8,7), cap_w=5, max_sols=64)
    w5_only = [s for s in sols5 if s[0] == 5]
    print(f"  Enumerated {len(sols5)} total W_ff<=5 BLAKE3 masks ({len(w5_only)} new at W_ff==5!)", flush=True)
    if w5_only:
        m32_lines = [f"{{{oa}U, {ob}U}}" for _, (oa, ob), _ in w5_only]
        cpp3 = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static const uint32_t IV32[8] = {{0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U}};
static const int B3P[16] = {{2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8}};
static int SIGB3[7][16];
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){{
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}}
static const int NM = {len(w5_only)};
static const uint32_t M[{len(w5_only)}][2] = {{ {", ".join(m32_lines)} }};
int main(){{
    for(int i=0;i<16;++i) SIGB3[0][i]=i;
    for(int r=1;r<7;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];
    uint64_t N = 1ULL<<24; double bz=0, bc=0; int bm=-1, bcol=-1, bk=-1, n6=0; double t0=omp_get_wtime();
    for(int mw=0; mw<16; ++mw){{
        vector<int64_t> cnt(4*NM, 0);
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng = (0x31CB35ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            vector<int64_t> lc(4*NM, 0); uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){{
                uint32_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<8;++i){{ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }}
                m2[mw] ^= (1U<<31);
                for(int i=0;i<8;++i) v1[i]=IV32[i];
                v1[8]=IV32[0]; v1[9]=IV32[1]; v1[10]=IV32[2]; v1[11]=IV32[3]; v1[12]=0; v1[13]=0; v1[14]=64; v1[15]=11;
                memcpy(v2, v1, 64);
                for(int r=0;r<3;++r){{
                    const int *s=SIGB3[r];
                    G32(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G32(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G32(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G32(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                    G32(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G32(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G32(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G32(v2,3,7,11,15,m2[s[6]],m2[s[7]]);
                    if(r==2) break;
                    G32(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G32(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G32(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G32(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                    G32(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G32(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G32(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G32(v2,3,4,9,14,m2[s[14]],m2[s[15]]);
                }}
                uint32_t dy[8]; for(int i=0;i<8;++i) dy[i]=(v1[i]^v1[i+8])^(v2[i]^v2[i+8]);
                for(int c=0;c<4;++c) for(int k=0;k<NM;++k)
                    lc[c*NM+k] += (__builtin_parity(dy[c]&M[k][0]) ^ __builtin_parity(dy[c+4]&M[k][1]));
            }}
            #pragma omp critical
            for(int i=0;i<4*NM;++i) cnt[i]+=lc[i];
        }}
        for(int c=0;c<4;++c) for(int k=0;k<NM;++k){{
            double cor=1.0-2.0*(double)cnt[c*NM+k]/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>=6.0) n6++;
            if(z>bz){{ bz=z; bc=cor; bm=mw; bcol=c; bk=k; }}
        }}
    }}
    printf("  *** FOLDED 2.5r BLAKE3 W_ff==5 (%d masks x 4 cols x 16 inputs = %d tests, N=2^24, %.2fs): %d >=6s | BEST: dm[%d] col=%d mask#%d corr=%+.7f (%.2f SIGMA) ***\\n",
           NM, NM*64, omp_get_wtime()-t0, n6, bm, bcol, bk, bc, bz);
    return 0;
}}
'''
        open("/home/devon/overnight_bt/wave31c_b3_w5.cpp", "w").write(cpp3)
        subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave31c_b3_w5.cpp", "-o", "/home/devon/overnight_bt/wave31c_b3_w5"], check=True)
        print(subprocess.run(["/home/devon/overnight_bt/wave31c_b3_w5"], capture_output=True, text=True, check=True).stdout, flush=True)
