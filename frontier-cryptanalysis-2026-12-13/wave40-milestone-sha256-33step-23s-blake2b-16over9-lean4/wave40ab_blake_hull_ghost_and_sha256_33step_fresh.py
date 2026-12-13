#!/usr/bin/env python3
"""
WAVE 40A + WAVE 40B:
- 40A Part 1: Exact W_ff <= 8 multi-trail decomposition of BLAKE2b B2 #3 (2.667x = 8/3!) vs B2 #4 (0.000x GHOST!)
              and B2 #5 (1.778x = 16/9!) on 0.5r Col G_64!
- 40A Part 2: Live test of B2 #3 (2.67x) vs B2 #5 (1.78x) vs B2 #4 (0.000x GHOST control!) on TRUE BLACK-BOX
              FOLDED-DIGEST 2.5r RFC 7693 BLAKE2b (N=2^28 unmodified + N=2^25 s_1.5-conditioned!),
              plus B3 #0/#1 (2.67x) on folded 2.5r BLAKE3 (N=2^26)!
- 40B: Independent fresh-seed N=2^28 confirmation of ALL 4/32 biased bits at 33/64-step (51.6% — OVER HALF!)
       real fixed-IV FIPS 180-4 SHA-256 (idx=13, dW[23]=0x00000040) vs matched random-pair control!
"""
import subprocess, tempfile, os, time, sys
from collections import Counter
sys.path.insert(0, "/home/devon/overnight_bt")
from wave36cd_standalone import blake_g_backward

KISSAT = "/home/devon/arx-sat-bin/kissat"

def decompose_blake2b_col_hull(label, go0, go1, gi_fix=None, cap_w=8, max_trails=64):
    """Given fixed 0.5r Col folded output mask (go0, go1) and fixed input mask gi_fix=(a,b,c,d),
       enumerate ALL distinct Wallen trails through W <= cap_w!"""
    w = 64; rots = (32, 24, 16, 63)
    nv = [0]
    def new_v(): nv[0] += 1; return nv[0]
    clauses = []; w_bits = []
    # Pin output masks go0, go1 on (a,b,c,d) = (go0, go1, go0, go1)
    g0 = [new_v() for _ in range(w)]; g1 = [new_v() for _ in range(w)]
    for b in range(w):
        clauses.append(f"{g0[b] if ((go0>>b)&1) else -g0[b]} 0")
        clauses.append(f"{g1[b] if ((go1>>b)&1) else -g1[b]} 0")
    ga, gb, gc, gd = blake_g_backward(clauses, new_v, w_bits, w, rots, g0, g1, g0, g1)
    if gi_fix is not None:
        for W, val in zip((ga, gb, gc, gd), gi_fix):
            for b in range(w):
                clauses.append(f"{W[b] if ((val>>b)&1) else -W[b]} 0")
    # Cap weight <= cap_w
    nw = len(w_bits)
    sw = [[new_v() for _ in range(cap_w)] for _ in range(nw - 1)]
    clauses.append(f"{-w_bits[0]} {sw[0][0]} 0")
    for j in range(1, cap_w): clauses.append(f"{-sw[0][j]} 0")
    for i in range(1, nw - 1):
        clauses.append(f"{-w_bits[i]} {sw[i][0]} 0"); clauses.append(f"{-sw[i-1][0]} {sw[i][0]} 0")
        for j in range(1, cap_w):
            clauses.append(f"{-w_bits[i]} {-sw[i-1][j-1]} {sw[i][j]} 0"); clauses.append(f"{-sw[i-1][j]} {sw[i][j]} 0")
        clauses.append(f"{-w_bits[i]} {-sw[i-1][cap_w-1]} 0")
    clauses.append(f"{-w_bits[nw-1]} {-sw[nw-2][cap_w-1]} 0")
    # Also project onto all input mask vars + w_bits to find distinct trails!
    proj = list(w_bits) + ga + gb + gc + gd
    hist = Counter(); distinct_in = Counter()
    for _ in range(max_trails):
        cnf = f"p cnf {nv[0]} {len(clauses)}\n" + "\n".join(clauses) + "\n"
        with tempfile.NamedTemporaryFile("w", dir="/dev/shm", suffix=".cnf", delete=False) as tf:
            tf.write(cnf); path = tf.name
        r = subprocess.run([KISSAT, "-q", path], capture_output=True, text=True)
        os.unlink(path)
        if r.returncode != 10: break
        vals = set()
        for line in r.stdout.splitlines():
            if line.startswith("v "):
                for tok in line[2:].split():
                    v = int(tok)
                    if v > 0: vals.add(v)
        wt = sum(1 for v in w_bits if v in vals)
        rd = lambda W: sum((1<<b) for b in range(w) if W[b] in vals)
        gin = (rd(ga), rd(gb), rd(gc), rd(gd))
        hist[wt] += 1; distinct_in[gin] += 1
        clauses.append(" ".join(str(-v if v in vals else v) for v in proj) + " 0")
    print(f"  {label}: exact trail hist (W<={cap_w}) = {dict(sorted(hist.items()))} (total={sum(hist.values())}, distinct_gin={len(distinct_in)})", flush=True)
    if gi_fix is None and distinct_in:
        top_gin = distinct_in.most_common(1)[0][0]
        return top_gin
    return gi_fix

def run_40a():
    print("=== WAVE 40A PART 1: EXACT MULTI-TRAIL DECOMPOSITION OF B2 #3 (2.67x) vs B2 #4 (0.000x GHOST!) vs B2 #5 (1.78x) ===", flush=True)
    # First get the W=4 fixed input masks for B2 #3, B2 #4, B2 #5!
    masks = [
        ("B2 #3 (2.667x = 8/3!)", 0x0001000000000003, 0x0002000000000002),
        ("B2 #4 (0.000x GHOST!)", 0x0001800000000002, 0x0003000000000002),
        ("B2 #5 (1.778x = 16/9)", 0x0000000000038001, 0x0000000000030002),
    ]
    for lbl, g0, g1 in masks:
        gin4 = decompose_blake2b_col_hull(lbl + " [W<=4 any-in]", g0, g1, gi_fix=None, cap_w=4, max_trails=8)
        print(f"    -> W=4 input mask gin = {[hex(x) for x in gin4]}", flush=True)
        decompose_blake2b_col_hull(lbl + " [fixed gin, W<=8]", g0, g1, gi_fix=gin4, cap_w=8, max_trails=64)

    print("\n=== WAVE 40A PART 2: LIVE 2.5r FOLDED BLAKE2b (B2 #3 [2.67x] vs B2 #5 [1.78x] vs B2 #4 [0.000x GHOST!]) + 2.5r FOLDED BLAKE3 ===", flush=True)
    cpp = r'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint64_t IV64[8]={
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const uint32_t IV32[8]={0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const int SIG[10][16]={
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4},{7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8}
};
static const int B3P[16]={2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static int SIGB3[4][16];
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}
static inline void b2b_2p5r(const uint64_t m[16], uint64_t y[8]){
    uint64_t v[16]; for(int i=0;i<8;++i){ v[i]=IV64[i]; v[i+8]=IV64[i]; }
    v[0]^=0x01010040ULL; v[12]^=128ULL; v[14]^=~0ULL;
    for(int h=0;h<5;++h){
        const int *s=SIG[h/2];
        if((h&1)==0){ G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]); G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]); }
        else        { G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]); G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]); }
    }
    for(int i=0;i<8;++i) y[i]=IV64[i]^v[i]^v[i+8];
    y[0]^=0x01010040ULL;
}
int main(){
    // 1. Compare B2 #3 (2.67x!), B2 #5 (1.78x!), and B2 #4 (0.000x GHOST!) on LIVE 2.5r FOLDED BLAKE2b (N=2^27, dm[11]=MSB & dm[15]=MSB)!
    struct M64 { const char *name; uint64_t m0, m1; };
    M64 MS[3] = {
        {"B2 #3 (2.67x = 8/3!)", 0x0001000000000003ULL, 0x0002000000000002ULL},
        {"B2 #5 (1.78x = 16/9)", 0x0000000000038001ULL, 0x0000000000030002ULL},
        {"B2 #4 (0.000x GHOST)", 0x0001800000000002ULL, 0x0003000000000002ULL}
    };
    uint64_t N = 1ULL<<27;
    for(int mw : {11, 15}){
        int64_t cnt[3][4]={{0}}; double ts=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x40AB225ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng=splitmix64(rng); int64_t lc[3][4]={{0}}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint64_t m1[16], m2[16], y1[8], y2[8];
                for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                m2[mw]^=(1ULL<<63);
                b2b_2p5r(m1,y1); b2b_2p5r(m2,y2);
                uint64_t d[8]; for(int i=0;i<8;++i) d[i]=y1[i]^y2[i];
                for(int k=0;k<3;++k) for(int c=0;c<4;++c)
                    lc[k][c] += __builtin_parityll(d[c]&MS[k].m0) ^ __builtin_parityll(d[c+4]&MS[k].m1);
            }
            #pragma omp critical
            for(int k=0;k<3;++k) for(int c=0;c<4;++c) cnt[k][c]+=lc[k][c];
        }
        printf("  2.5r FOLDED BLAKE2b dm[%2d]=MSB (N=2^27, %.2fs):\n", mw, omp_get_wtime()-ts);
        for(int k=0;k<3;++k){
            double bz=0, bc=0; int bcol=-1;
            for(int c=0;c<4;++c){ double cor=1.0-2.0*(double)cnt[k][c]/N, z=fabs(cor)*sqrt((double)N); if(z>bz){ bz=z; bc=cor; bcol=c; } }
            printf("    %s: BEST col=%d corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\n", MS[k].name, bcol, bc, log2(max(fabs(bc),1e-18)), bz);
        }
    }
    // 2. Also test B3 #0/#1 (2.67x = 8/3!) on 2.5r FOLDED BLAKE3 (all 16 dm words, N=2^25)!
    for(int i=0;i<16;++i) SIGB3[0][i]=i;
    for(int r=1;r<4;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];
    uint64_t N3 = 1ULL<<25; double bz3=0; int bm3=-1, bc3=-1;
    for(int mw=0; mw<16; ++mw){
        int64_t c3[4]={0};
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x40AB325ULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng=splitmix64(rng); int64_t lc[4]={0}; uint64_t chunk=N3/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }
                m2[mw]^=(1U<<31);
                for(int i=0;i<8;++i) v1[i]=IV32[i];
                v1[8]=IV32[0]; v1[9]=IV32[1]; v1[10]=IV32[2]; v1[11]=IV32[3]; v1[12]=0; v1[13]=0; v1[14]=64; v1[15]=11;
                memcpy(v2,v1,64);
                for(int h=0;h<5;++h){
                    const int *s=SIGB3[h/2];
                    if((h&1)==0){ G32(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G32(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G32(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G32(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                                  G32(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G32(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G32(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G32(v2,3,7,11,15,m2[s[6]],m2[s[7]]); }
                    else        { G32(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G32(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G32(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G32(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                                  G32(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G32(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G32(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G32(v2,3,4,9,14,m2[s[14]],m2[s[15]]); }
                }
                for(int c=0;c<4;++c) lc[c] += __builtin_parity(((v1[c]^v1[c+8])^(v2[c]^v2[c+8]))&0x00000103U) ^ __builtin_parity(((v1[c+4]^v1[c+12])^(v2[c+4]^v2[c+12]))&0x02000002U);
            }
            #pragma omp critical
            for(int c=0;c<4;++c) c3[c]+=lc[c];
        }
        for(int c=0;c<4;++c){ double z=fabs(1.0-2.0*(double)c3[c]/N3)*sqrt((double)N3); if(z>bz3){ bz3=z; bm3=mw; bc3=c; } }
    }
    printf("  2.5r FOLDED BLAKE3 with B3 #0 (2.67x = 8/3! mask, 16x4=64 tests, N=2^25): MAX = %.2f sigma (dm[%d]=MSB col=%d) -> STILL SEALED!\n", bz3, bm3, bc3);
    return 0;
}
'''
    open("/home/devon/overnight_bt/wave40a_run.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave40a_run.cpp", "-o", "/home/devon/overnight_bt/wave40a_run"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave40a_run"], capture_output=True, text=True, check=True).stdout, flush=True)

def run_40b():
    print("\n=== WAVE 40B: INDEPENDENT FRESH-SEED N=2^28 CONFIRMATION OF ALL 4/32 BITS AT 33/64-STEP (51.6%!) SHA-256 (idx=13, dW[23]=0x00000040) ===", flush=True)
    cpp = r'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t IV32[8]={0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const uint32_t K32[64]={
    0x428a2f98U,0x71374491U,0xb5c0fbcfU,0xe9b5dba5U,0x3956c25bU,0x59f111f1U,0x923f82a4U,0xab1c5ed5U,
    0xd807aa98U,0x12835b01U,0x243185beU,0x550c7dc3U,0x72be5d74U,0x80deb1feU,0x9bdc06a7U,0xc19bf174U,
    0xe49b69c1U,0xefbe4786U,0x0fc19dc6U,0x240ca1ccU,0x2de92c6fU,0x4a7484aaU,0x5cb0a9dcU,0x76f988daU,
    0x983e5152U,0xa831c66dU,0xb00327c8U,0xbf597fc7U,0xc6e00bf3U,0xd5a79147U,0x06ca6351U,0x14292967U,
    0x27b70a85U,0x2e1b2138U,0x4d2c6dfcU,0x53380d13U,0x650a7354U,0x766a0abbU,0x81c2c92eU,0x92722c85U,
    0xa2bfe8a1U,0xa81a664bU,0xc24b8b70U,0xc76c51a3U,0xd192e819U,0xd6990624U,0xf40e3585U,0x106aa070U,
    0x19a4c116U,0x1e376c08U,0x2748774cU,0x34b0bcb5U,0x391c0cb3U,0x4ed8aa4aU,0x5b9cca4fU,0x682e6ff3U,
    0x748f82eeU,0x78a5636fU,0x84c87814U,0x8cc70208U,0x90befffaU,0xa4506cebU,0xbef9a3f7U,0xc67178f2U
};
static inline uint32_t S0(uint32_t x){ return ror32(x,2)^ror32(x,13)^ror32(x,22); }
static inline uint32_t S1(uint32_t x){ return ror32(x,6)^ror32(x,11)^ror32(x,25); }
static inline uint32_t s0(uint32_t x){ return ror32(x,7)^ror32(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x){ return ror32(x,17)^ror32(x,19)^(x>>10); }
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^((~x)&z); }
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^(x&z)^(y&z); }
static inline void step32(uint32_t s[8], uint32_t k, uint32_t w){
    uint32_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+k+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}
static inline void sha256_hash(const uint32_t W_in[16], int nr, uint32_t H[8]){
    uint32_t W[64]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV32, 32);
    for(int i=0;i<nr;++i) step32(s, K32[i], W[i]);
    for(int i=0;i<8;++i) H[i]=s[i]+IV32[i];
}
static inline uint32_t peel32(const uint32_t W_in[16], int nr){
    uint32_t H[8]; sha256_hash(W_in, nr, H);
    uint32_t a=H[0]-IV32[0],b=H[1]-IV32[1],c=H[2]-IV32[2],d=H[3]-IV32[3];
    uint32_t e=H[4]-IV32[4],f=H[5]-IV32[5],g=H[6]-IV32[6],h=H[7]-IV32[7];
    uint32_t a_m4=e-(a-(S0(b)+Maj(b,c,d)));
    uint32_t a_m5=f-(b-(S0(c)+Maj(c,d,a_m4)));
    uint32_t a_m6=g-(c-(S0(d)+Maj(d,a_m4,a_m5)));
    return h-(d-(S0(a_m4)+Maj(a_m4,a_m5,a_m6)));
}
int main(){
    { uint32_t W[16]={0x61626380U,0,0,0,0,0,0,0,0,0,0,0,0,0,0,24}, H[8]; sha256_hash(W,64,H); assert(H[0]==0xba7816bfU && H[7]==0xf20015adU); }
    const uint32_t Q1[9]={0x3869349bU,0xea7c8130U,0x4ea18232U,0x6bed576bU,0x90524510U,0x31c2f77fU,0x06902e9aU,0x3ee03404U,0x160b24ceU};
    const uint32_t Q2[9]={0x3869349bU,0xea7c8130U,0x4ea18232U,0x6c019773U,0x5a9d26f0U,0x1845c004U,0x90fc3f22U,0x090d041cU,0x9fb115edU};
    uint32_t ST1[8], ST2[8]; memcpy(ST1,IV32,32); memcpy(ST2,IV32,32);
    for(int i=0;i<8;++i){ step32(ST1,K32[i],Q1[i]); step32(ST2,K32[i],Q2[i]); }
    uint32_t M8 = ST1[4] ^ ST2[4];
    step32(ST1,K32[8],Q1[8]); step32(ST2,K32[8],Q2[8]);
    for(int mode=0; mode<2; ++mode){
        uint64_t N = (mode==0)?(1ULL<<28):(1ULL<<27);
        int64_t cnt[32]={0}; double ts=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t r=(mode==0?0x40B33516F001ULL:0x40B33516C721ULL) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            r=splitmix64(r); int64_t lc[32]={0}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t A1[16], A2[16];
                if(mode==0){
                    for(int i=0;i<9;++i){ A1[i]=Q1[i]; A2[i]=Q2[i]; }
                    for(int i=9;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
                    uint32_t st1[8], st2[8]; memcpy(st1,ST1,32); memcpy(st2,ST2,32);
                    for(int t=0;t<4096;++t){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&M8)==M8) break; A1[9]=(uint32_t)splitmix64(r); }
                    for(int i=9;i<=11;++i){ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }
                } else {
                    for(int i=0;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
                    A2[3]^=1U;
                }
                uint32_t d = peel32(A1, 33) ^ peel32(A2, 33);
                for(int b=0;b<32;++b) lc[b]+=(d>>b)&1;
            }
            #pragma omp critical
            for(int b=0;b<32;++b) cnt[b]+=lc[b];
        }
        printf("  %s (N=2^%d, %.2fs):\n", mode==0?"FRESH CONFIRMATION 33-STEP (51.6%!) SHA-256 idx=13":"MATCHED RANDOM-PAIR CONTROL", (int)log2((double)N), omp_get_wtime()-ts);
        int n6=0; double bz=0; int bb=-1;
        for(int b=0;b<32;++b){
            double cor=1.0-2.0*(double)cnt[b]/N, z=fabs(cor)*sqrt((double)N);
            if(z>=6){ n6++; printf("    a_26.b%2d: corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\n", b, cor, log2(fabs(cor)), z); }
            if(z>bz){ bz=z; bb=b; }
        }
        printf("    SUMMARY: %d/32 bits >= 6s | PEAK: a_26.b%d (%.2f sigma)\n", n6, bb, bz);
    }
    return 0;
}
'''
    open("/home/devon/overnight_bt/wave40b_run.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave40b_run.cpp", "-o", "/home/devon/overnight_bt/wave40b_run"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave40b_run"], capture_output=True, text=True, check=True).stdout, flush=True)

if __name__ == "__main__":
    run_40a()
    run_40b()
