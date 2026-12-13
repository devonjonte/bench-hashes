#!/usr/bin/env python3
import json, subprocess, time, sys, tempfile, os
sys.path.insert(0, "/home/devon/overnight_bt")
import wave28c_salsa6r_chacha5r_live_ks as W28C

KISSAT = "/home/devon/arx-sat-bin/kissat"

def run_39a2():
    print("=== 1. WAVE 39A-2: EXHAUSTIVE 2^32 W[8] SWEEPS ACROSS ALL 92 DEPTH-4 (23-STEP COLLISION!) SHA-256 TUPLES ===", flush=True)
    d4s = json.load(open("/home/devon/overnight_bt/wave39a_all_d4.json"))
    # Each entry: (w0,w1,w2,W3,DELTA,w4,dW4,w5,dW5,w6,dW6,w7,dW7,dW8,M8)
    init = ",\n".join("  {" + ",".join(f"0x{x:08x}U" for x in t) + "}" for t in d4s)
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}}
static const uint32_t IV32[8]={{0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U}};
static const uint32_t K32[64]={{
    0x428a2f98U,0x71374491U,0xb5c0fbcfU,0xe9b5dba5U,0x3956c25bU,0x59f111f1U,0x923f82a4U,0xab1c5ed5U,
    0xd807aa98U,0x12835b01U,0x243185beU,0x550c7dc3U,0x72be5d74U,0x80deb1feU,0x9bdc06a7U,0xc19bf174U,
    0xe49b69c1U,0xefbe4786U,0x0fc19dc6U,0x240ca1ccU,0x2de92c6fU,0x4a7484aaU,0x5cb0a9dcU,0x76f988daU,
    0x983e5152U,0xa831c66dU,0xb00327c8U,0xbf597fc7U,0xc6e00bf3U,0xd5a79147U,0x06ca6351U,0x14292967U,
    0x27b70a85U,0x2e1b2138U,0x4d2c6dfcU,0x53380d13U,0x650a7354U,0x766a0abbU,0x81c2c92eU,0x92722c85U,
    0xa2bfe8a1U,0xa81a664bU,0xc24b8b70U,0xc76c51a3U,0xd192e819U,0xd6990624U,0xf40e3585U,0x106aa070U,
    0x19a4c116U,0x1e376c08U,0x2748774cU,0x34b0bcb5U,0x391c0cb3U,0x4ed8aa4aU,0x5b9cca4fU,0x682e6ff3U,
    0x748f82eeU,0x78a5636fU,0x84c87814U,0x8cc70208U,0x90befffaU,0xa4506cebU,0xbef9a3f7U,0xc67178f2U
}};
static inline uint32_t S0(uint32_t x){{ return ror32(x,2)^ror32(x,13)^ror32(x,22); }}
static inline uint32_t S1(uint32_t x){{ return ror32(x,6)^ror32(x,11)^ror32(x,25); }}
static inline uint32_t s0(uint32_t x){{ return ror32(x,7)^ror32(x,18)^(x>>3); }}
static inline uint32_t s1(uint32_t x){{ return ror32(x,17)^ror32(x,19)^(x>>10); }}
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z){{ return (x&y)^((~x)&z); }}
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z){{ return (x&y)^(x&z)^(y&z); }}
static inline void step32(uint32_t s[8], uint32_t k, uint32_t w){{
    uint32_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+k+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}}
static inline void sha256_hash(const uint32_t W_in[16], int nr, uint32_t H[8]){{
    uint32_t W[64]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV32, 32);
    for(int i=0;i<nr;++i) step32(s, K32[i], W[i]);
    for(int i=0;i<8;++i) H[i]=s[i]+IV32[i];
}}
static inline uint32_t peel32(const uint32_t W_in[16], int nr){{
    uint32_t H[8]; sha256_hash(W_in, nr, H);
    uint32_t a=H[0]-IV32[0],b=H[1]-IV32[1],c=H[2]-IV32[2],d=H[3]-IV32[3];
    uint32_t e=H[4]-IV32[4],f=H[5]-IV32[5],g=H[6]-IV32[6],h=H[7]-IV32[7];
    uint32_t a_m4=e-(a-(S0(b)+Maj(b,c,d)));
    uint32_t a_m5=f-(b-(S0(c)+Maj(c,d,a_m4)));
    uint32_t a_m6=g-(c-(S0(d)+Maj(d,a_m4,a_m5)));
    return h-(d-(S0(a_m4)+Maj(a_m4,a_m5,a_m6)));
}}
static inline uint32_t score_dw(uint32_t d){{
    if(d==0U) return 0U;
    if(d==0x80000000U) return 1U;
    uint32_t nw = min(__builtin_popcount(d), __builtin_popcount((uint32_t)(0U-d)));
    if(nw==1U) return 2U + (31U - (uint32_t)__builtin_ctz(d));
    return 100U + nw;
}}
static const uint32_t D4[][15] = {{
{init}
}};
static const int ND4 = sizeof(D4)/sizeof(D4[0]);
int main(){{
    {{ uint32_t W[16]={{0x61626380U,0,0,0,0,0,0,0,0,0,0,0,0,0,0,24}}, H[8]; sha256_hash(W,64,H); assert(H[0]==0xba7816bfU && H[7]==0xf20015adU); }}
    int best_idx=-1; uint32_t bsc=999999U, bw8=0, bdw23=0; double t0=omp_get_wtime();
    for(int idx=0; idx<ND4; ++idx){{
        const uint32_t *T = D4[idx];
        uint32_t DELTA=T[4], dW7=T[12], dW8=T[13], M8=T[14];
        uint32_t ST1[8], ST2[8]; memcpy(ST1,IV32,32); memcpy(ST2,IV32,32);
        uint32_t p1[8]={{T[0],T[1],T[2],T[3],T[5],T[7],T[9],T[11]}};
        uint32_t p2[8]={{T[0],T[1],T[2],T[3]+DELTA,T[5]+T[6],T[7]+T[8],T[9]+T[10],T[11]+dW7}};
        for(int i=0;i<8;++i){{ step32(ST1,K32[i],p1[i]); step32(ST2,K32[i],p2[i]); }}
        uint32_t b1_8=ST1[7]+S1(ST1[4])+Ch(ST1[4],ST1[5],ST1[6])+K32[8];
        uint32_t base_e9=ST1[3]+b1_8;
        uint32_t lsc=999999U, lw8=0, ldw=0;
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t lo=(uint64_t)tid*((1ULL<<32)/nt), hi=(tid==nt-1)?(1ULL<<32):(uint64_t)(tid+1)*((1ULL<<32)/nt);
            uint32_t tsc=999999U, tw8=0, tdw=0;
            for(uint64_t v=lo; v<hi; ++v){{
                uint32_t w8=(uint32_t)v;
                if(((base_e9+w8)&M8)!=0) continue;
                uint32_t dw23=(s0(w8+dW8)-s0(w8))+dW7;
                uint32_t sc=score_dw(dw23);
                if(sc<tsc){{ tsc=sc; tw8=w8; tdw=dw23; }}
            }}
            #pragma omp critical
            if(tsc<lsc){{ lsc=tsc; lw8=tw8; ldw=tdw; }}
        }}
        if(lsc < bsc){{
            bsc=lsc; best_idx=idx; bw8=lw8; bdw23=ldw;
            printf("  [idx=%2d hw(M8)=%d] NEW BEST dW[23]=0x%08x (score=%u, naf_w=%u, W8=%08x)!!\\n",
                   idx, __builtin_popcount(M8), bdw23, bsc, min(__builtin_popcount(bdw23), __builtin_popcount(0U-bdw23)), bw8);
        }}
    }}
    printf("SWEEP COMPLETE (%.2fs, %d Depth-4 tuples): GLOBAL BEST idx=%d -> dW[23]=0x%08x (score=%u!)\\n",
           omp_get_wtime()-t0, ND4, best_idx, bdw23, bsc);

    // Evaluate global winner live at 32 (50.0%!), 33 (51.6%!!), and 34 (53.1%!!) steps!
    const uint32_t *T = D4[best_idx];
    uint32_t DELTA=T[4], dW7=T[12], dW8=T[13], M8=T[14];
    uint32_t Q1[9]={{T[0],T[1],T[2],T[3],T[5],T[7],T[9],T[11],bw8}};
    uint32_t Q2[9]={{T[0],T[1],T[2],T[3]+DELTA,T[5]+T[6],T[7]+T[8],T[9]+T[10],T[11]+dW7,bw8+dW8}};
    uint32_t ST1[8], ST2[8]; memcpy(ST1,IV32,32); memcpy(ST2,IV32,32);
    for(int i=0;i<9;++i){{ step32(ST1,K32[i],Q1[i]); step32(ST2,K32[i],Q2[i]); }}
    printf("WINNING Q1[0..8]="); for(int i=0;i<9;++i) printf(" %08x", Q1[i]); printf("\\n");
    printf("WINNING Q2[0..8]="); for(int i=0;i<9;++i) printf(" %08x", Q2[i]); printf("\\n");
    for(int nr : {{32, 33, 34}}){{
        uint64_t N = (nr==32)?(1ULL<<24):(1ULL<<27);
        int64_t cnt[32]={{0}}; double ts=omp_get_wtime();
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t r=(0x39A33CFULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            r=splitmix64(r); int64_t lc[32]={{0}}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){{
                uint32_t A1[16], A2[16]; for(int i=0;i<9;++i){{ A1[i]=Q1[i]; A2[i]=Q2[i]; }}
                for(int i=9;i<16;++i) A1[i]=A2[i]=(uint32_t)splitmix64(r);
                uint32_t st1[8], st2[8]; memcpy(st1,ST1,32); memcpy(st2,ST2,32);
                for(int t=0;t<2048;++t){{ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[9]+A1[9]; if(((st1[3]+t1)&M8)==M8) break; A1[9]=(uint32_t)splitmix64(r); }}
                for(int i=9;i<=11;++i){{ uint32_t t1=st1[7]+S1(st1[4])+Ch(st1[4],st1[5],st1[6])+K32[i]+A1[i], b2=st2[7]+S1(st2[4])+Ch(st2[4],st2[5],st2[6])+K32[i]; A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]); }}
                uint32_t d = peel32(A1, nr) ^ peel32(A2, nr);
                for(int b=0;b<32;++b) lc[b]+=(d>>b)&1;
            }}
            #pragma omp critical
            for(int b=0;b<32;++b) cnt[b]+=lc[b];
        }}
        double bz=0, bc=0; int bb=-1, n6=0;
        for(int b=0;b<32;++b){{ double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N); if(z>=6) n6++; if(z>bz){{ bz=z; bc=cor; bb=b; }} }}
        printf("  *** AMPLIFIED 92-D4 WINNER %d-STEP (%.1f%%!!) SHA-256 a_%d (N=2^%d, %.2fs): %2d/32 >=6s | BEST: b%2d corr=%+.7f (2^%.2f, %8.1f SIGMA!!) ***\\n",
               nr, 100.0*nr/64.0, nr-7, (int)log2((double)N), omp_get_wtime()-ts, n6, bb, bc, log2(max(fabs(bc),1e-18)), bz);
    }}
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave39a2_run.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave39a2_run.cpp", "-o", "/home/devon/overnight_bt/wave39a2_run"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave39a2_run"], capture_output=True, text=True, check=True).stdout, flush=True)

def run_39b():
    print("\n=== 2. WAVE 39B: PER-BIT deg(Delta A_6) <= 13 CENSUS INSIDE 256-BIT DIGEST (lanes 0..3) OF 6r (50.0%!) TurboSHAKE128 ===", flush=True)
    src = open("/home/devon/overnight_bt/wave30a_diff_zs.cpp").read()
    hdr = src[:src.index("int main")]
    body = r'''
static inline void xor_kv(uint64_t s[25], int idx){
    for(int c=0;c<5;++c){ s[c]^=KV[idx][c]; s[10+c]^=KV[idx][5+c]; }
}
int main(){
    { uint64_t A[25]={0}; A[0]=0x1fULL; A[20]=0x8000000000000000ULL; keccak_p(A,12,12); assert(A[0]==0xf2af83591c5f411eULL); }
    // Test 64 independent random 14-dimensional differential cubes (2^15 = 32,768 calls each!) on 6r (50.0%!) TurboSHAKE128!
    // Check which bits of the 1,600-bit state AND specifically the 256-bit digest (lanes 0..3) vanish identically on ALL 64/64 cubes!
    uint64_t or_all[25]={0};
    #pragma omp parallel
    {
        uint64_t lor[25]={0};
        #pragma omp for schedule(dynamic)
        for(int trial=0; trial<64; ++trial){
            uint64_t rng = 0x39B6D14ULL ^ (uint64_t)(trial+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            // Pick a random base offset + 14 random basis vectors from NKV=56!
            uint64_t base_m = splitmix64(rng) & ((1ULL<<NKV)-1);
            uint64_t x0[25]; memcpy(x0, BASE, 200);
            for(int j=0;j<NKV;++j) if((base_m>>j)&1) xor_kv(x0, j);
            int perm[56]; for(int i=0;i<56;++i) perm[i]=i;
            for(int i=0;i<14;++i){ int j=i+(splitmix64(rng)%(56-i)); swap(perm[i], perm[j]); }
            uint64_t U[14][25];
            for(int i=0;i<14;++i){ memset(U[i],0,200); xor_kv(U[i], perm[i]); }
            uint64_t acc[25]={0};
            for(int m=0; m<(1<<14); ++m){
                uint64_t s1[25], s2[25]; memcpy(s1, x0, 200);
                for(int b=0;b<14;++b) if((m>>b)&1) for(int k=0;k<25;++k) s1[k]^=U[b][k];
                for(int k=0;k<25;++k) s2[k]=s1[k]^DA0[k];
                keccak_p(s1, 12, 6); keccak_p(s2, 12, 6);
                for(int k=0;k<25;++k) acc[k] ^= (s1[k]^s2[k]);
            }
            for(int k=0;k<25;++k) lor[k] |= acc[k];
        }
        #pragma omp critical
        for(int k=0;k<25;++k) or_all[k] |= lor[k];
    }
    int z_tot=0, z_rate=0, z_dig=0;
    for(int k=0;k<25;++k){
        int z = __builtin_popcountll(~or_all[k]);
        z_tot += z; if(k<21) z_rate += z; if(k<4) z_dig += z;
    }
    printf("  64 INDEPENDENT RANDOM 14-CUBES (2^15=32,768 calls each) ON 6/12 (50.0%%!) TurboSHAKE128:\n");
    printf("    EXACT ZERO ON 64/64 CUBES (deg(Delta A_6) <= 13!!): %d / 1600 total | %d / 1344 rate | %d / 256 digest (lanes 0..3)!\n",
           z_tot, z_rate, z_dig);
    return 0;
}
'''
    open("/home/devon/overnight_bt/wave39b_run.cpp", "w").write(hdr + body)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave39b_run.cpp", "-o", "/home/devon/overnight_bt/wave39b_run"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave39b_run"], capture_output=True, text=True, check=True).stdout, flush=True)

def run_39c():
    print("\n=== 3. WAVE 39C: COHERENT LINEAR-HULL FACTOR ON 0.5r Col W_ff==4 FEED-FORWARD-INVARIANT BLAKE2b & BLAKE3 ===", flush=True)
    # Check our winning W_ff==4 Col masks from Wave 28B on 0.5r Col alone (pred single trail = 2^-4 = 0.0625)!
    # Wait: we need BOTH input mask g_in and output folded mask g_out! Re-extract cleanly via Kissat (0.1s) and test in C++ at N=2^24!
    from wave36cd_standalone import blake_g_backward
    def get_w4_trails(w, rots, max_s=6):
        nv=[0]
        def new_v(): nv[0]+=1; return nv[0]
        clauses=[]; w_bits=[]
        go=[[new_v() for _ in range(w)] for _ in range(2)] # single col 0: y[0], y[4] -> (a0,b0,c0,d0)=(go[0],go[1],go[0],go[1])!
        clauses.append(" ".join(str(v) for W in go for v in W) + " 0")
        ga,gb,gc,gd = blake_g_backward(clauses, new_v, w_bits, w, rots, go[0], go[1], go[0], go[1])
        nw=len(w_bits); sw=[[new_v() for _ in range(4)] for _ in range(nw-1)]
        clauses.append(f"{-w_bits[0]} {sw[0][0]} 0")
        for j in range(1,4): clauses.append(f"{-sw[0][j]} 0")
        for i in range(1,nw-1):
            clauses.append(f"{-w_bits[i]} {sw[i][0]} 0"); clauses.append(f"{-sw[i-1][0]} {sw[i][0]} 0")
            for j in range(1,4):
                clauses.append(f"{-w_bits[i]} {-sw[i-1][j-1]} {sw[i][j]} 0"); clauses.append(f"{-sw[i-1][j]} {sw[i][j]} 0")
            clauses.append(f"{-w_bits[i]} {-sw[i-1][3]} 0")
        clauses.append(f"{-w_bits[nw-1]} {-sw[nw-2][3]} 0")
        sols=[]
        for _ in range(max_s):
            cnf=f"p cnf {nv[0]} {len(clauses)}\n"+"\n".join(clauses)+"\n"
            with tempfile.NamedTemporaryFile("w", dir="/dev/shm", suffix=".cnf", delete=False) as tf:
                tf.write(cnf); path=tf.name
            r=subprocess.run([KISSAT, "-q", path], capture_output=True, text=True)
            os.unlink(path)
            if r.returncode != 10: break
            vals=set()
            for line in r.stdout.splitlines():
                if line.startswith("v "):
                    for tok in line[2:].split():
                        v=int(tok)
                        if v>0: vals.add(v)
            rd=lambda W: sum((1<<b) for b in range(w) if W[b] in vals)
            gi=(rd(ga),rd(gb),rd(gc),rd(gd)); g_o=(rd(go[0]),rd(go[1]))
            sols.append((gi, g_o))
            blk=[]
            for W, val in [(go[0],g_o[0]),(go[1],g_o[1])]:
                for b in range(w): blk.append(str(-W[b] if ((val>>b)&1) else W[b]))
            clauses.append(" ".join(blk)+" 0")
        return sols

    b3_s = get_w4_trails(32, (16,12,8,7), 9)
    b2_s = get_w4_trails(64, (32,24,16,63), 6)
    b3_init = ",\n".join(f"  {{{gi[0]}U,{gi[1]}U,{gi[2]}U,{gi[3]}U,{go[0]}U,{go[1]}U}}" for gi,go in b3_s)
    b2_init = ",\n".join(f"  {{{gi[0]}ULL,{gi[1]}ULL,{gi[2]}ULL,{gi[3]}ULL,{go[0]}ULL,{go[1]}ULL}}" for gi,go in b2_s)
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint64_t ror64(uint64_t x, int n){{ return (x>>n)|(x<<(64-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}}
static const uint32_t B3[][6]={{ {b3_init} }};
static const uint64_t B2[][6]={{ {b2_init} }};
int main(){{
    uint64_t N=1ULL<<24;
    printf("  BLAKE3 (32b) 0.5r Col W_ff==4 (pred single-trail = 0.062500, N=2^24, mx=my=0 vs rand mx,my):\\n");
    for(int m=0; m<(int)(sizeof(B3)/sizeof(B3[0])); ++m){{
        int64_t o0=0, or_=0;
        #pragma omp parallel reduction(+:o0,or_)
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x39CB300ULL ^ ((uint64_t)m<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0;it<N/nt;++it){{
                uint64_t r1=splitmix64(rng), r2=splitmix64(rng), r3=splitmix64(rng);
                uint32_t a=(uint32_t)r1, b=(uint32_t)(r1>>32), c=(uint32_t)r2, d=(uint32_t)(r2>>32);
                int pin=__builtin_parity(a&B3[m][0])^__builtin_parity(b&B3[m][1])^__builtin_parity(c&B3[m][2])^__builtin_parity(d&B3[m][3]);
                // m=0
                {{ uint32_t aa=a,bb=b,cc=c,dd=d; aa+=bb; dd=ror32(dd^aa,16); cc+=dd; bb=ror32(bb^cc,12); aa+=bb; dd=ror32(dd^aa,8); cc+=dd; bb=ror32(bb^cc,7);
                   o0 += (pin ^ __builtin_parity((aa^cc)&B3[m][4]) ^ __builtin_parity((bb^dd)&B3[m][5])); }}
                // fixed rand mx,my (single random key)
                {{ uint32_t aa=a,bb=b,cc=c,dd=d; aa+=bb+0x12345678U; dd=ror32(dd^aa,16); cc+=dd; bb=ror32(bb^cc,12); aa+=bb+0x9abcdef0U; dd=ror32(dd^aa,8); cc+=dd; bb=ror32(bb^cc,7);
                   or_ += (pin ^ __builtin_parity((aa^cc)&B3[m][4]) ^ __builtin_parity((bb^dd)&B3[m][5])); }}
            }}
        }}
        double c0=1.0-2.0*(double)o0/N, cr=1.0-2.0*(double)or_/N;
        printf("    B3 #%d out=(%08x,%08x): m=0 emp=%+.6f (%.3fx) | fixed-m emp=%+.6f (%.3fx)\\n", m, B3[m][4], B3[m][5], c0, fabs(c0)/0.0625, cr, fabs(cr)/0.0625);
    }}
    printf("  BLAKE2b (64b) 0.5r Col W_ff==4 (pred single-trail = 0.062500, N=2^24, mx=my=0 vs fixed-m):\\n");
    for(int m=0; m<(int)(sizeof(B2)/sizeof(B2[0])); ++m){{
        int64_t o0=0, or_=0;
        #pragma omp parallel reduction(+:o0,or_)
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x39CB200ULL ^ ((uint64_t)m<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0;it<N/nt;++it){{
                uint64_t a=splitmix64(rng), b=splitmix64(rng), c=splitmix64(rng), d=splitmix64(rng);
                int pin=__builtin_parityll(a&B2[m][0])^__builtin_parityll(b&B2[m][1])^__builtin_parityll(c&B2[m][2])^__builtin_parityll(d&B2[m][3]);
                {{ uint64_t aa=a,bb=b,cc=c,dd=d; aa+=bb; dd=ror64(dd^aa,32); cc+=dd; bb=ror64(bb^cc,24); aa+=bb; dd=ror64(dd^aa,16); cc+=dd; bb=ror64(bb^cc,63);
                   o0 += (pin ^ __builtin_parityll((aa^cc)&B2[m][4]) ^ __builtin_parityll((bb^dd)&B2[m][5])); }}
                {{ uint64_t aa=a,bb=b,cc=c,dd=d; aa+=bb+0x123456789abcdef0ULL; dd=ror64(dd^aa,32); cc+=dd; bb=ror64(bb^cc,24); aa+=bb+0xfedcba9876543210ULL; dd=ror64(dd^aa,16); cc+=dd; bb=ror64(bb^cc,63);
                   or_ += (pin ^ __builtin_parityll((aa^cc)&B2[m][4]) ^ __builtin_parityll((bb^dd)&B2[m][5])); }}
            }}
        }}
        double c0=1.0-2.0*(double)o0/N, cr=1.0-2.0*(double)or_/N;
        printf("    B2 #%d out=(%016llx,%016llx): m=0 emp=%+.6f (%.3fx) | fixed-m emp=%+.6f (%.3fx)\\n", m, (unsigned long long)B2[m][4], (unsigned long long)B2[m][5], c0, fabs(c0)/0.0625, cr, fabs(cr)/0.0625);
    }}
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave39c_run.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave39c_run.cpp", "-o", "/home/devon/overnight_bt/wave39c_run"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave39c_run"], capture_output=True, text=True, check=True).stdout, flush=True)

def run_39d():
    print("\n=== 4. WAVE 39D: EXACT MULTI-TRAIL HULL DECOMPOSITION OF WAVE 38C's 1.370x-AMPLIFIED 2.0r ChaCha20 W_ks==6 PAIR ===", flush=True)
    # Fixed endpoints: g3={2:0x11010180, 7:0x11019100, 8:0x1001, 13:0x18010100}, g5={0:0x1, 8:0x1, 12:0x101}
    g3_fix = {2:0x11010180, 7:0x11019100, 8:0x1001, 13:0x18010100}
    g5_fix = {0:0x1, 8:0x1, 12:0x101}
    nv=[0]
    def new_v(): nv[0]+=1; return nv[0]
    clauses=[]; w_bits=[]
    g5=[[new_v() for _ in range(32)] for _ in range(16)]
    for i in range(16):
        val = g5_fix.get(i, 0)
        for b in range(32): clauses.append(f"{g5[i][b] if ((val>>b)&1) else -g5[i][b]} 0")
    g4=[None]*16
    for (ia,ib,ic,id_) in [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)]:
        g4[ia],g4[ib],g4[ic],g4[id_] = W28C.chacha_qr_backward_wallen(clauses, new_v, w_bits, g5[ia], g5[ib], g5[ic], g5[id_])
    g3=[None]*16
    for (ia,ib,ic,id_) in [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]:
        g3[ia],g3[ib],g3[ic],g3[id_] = W28C.chacha_qr_backward_wallen(clauses, new_v, w_bits, g4[ia], g4[ib], g4[ic], g4[id_])
    for i in range(16):
        val = g3_fix.get(i, 0)
        for b in range(32): clauses.append(f"{g3[i][b] if ((val>>b)&1) else -g3[i][b]} 0")
    # Cap weight <= 10 and enumerate ALL distinct weight-bit/g4 trails!
    cap = 10; nw = len(w_bits)
    sw = [[new_v() for _ in range(cap)] for _ in range(nw-1)]
    clauses.append(f"{-w_bits[0]} {sw[0][0]} 0")
    for j in range(1,cap): clauses.append(f"{-sw[0][j]} 0")
    for i in range(1,nw-1):
        clauses.append(f"{-w_bits[i]} {sw[i][0]} 0"); clauses.append(f"{-sw[i-1][0]} {sw[i][0]} 0")
        for j in range(1,cap):
            clauses.append(f"{-w_bits[i]} {-sw[i-1][j-1]} {sw[i][j]} 0"); clauses.append(f"{-sw[i-1][j]} {sw[i][j]} 0")
        clauses.append(f"{-w_bits[i]} {-sw[i-1][cap-1]} 0")
    clauses.append(f"{-w_bits[nw-1]} {-sw[nw-2][cap-1]} 0")
    # Enumerate ALL distinct (w_bits, g4) assignments up to 64!
    from collections import Counter
    hist = Counter()
    # Project onto all internal mask vars (w_bits + g4)
    proj = list(w_bits) + [v for W in g4 for v in W]
    for _ in range(64):
        cnf=f"p cnf {nv[0]} {len(clauses)}\n"+"\n".join(clauses)+"\n"
        with tempfile.NamedTemporaryFile("w", dir="/dev/shm", suffix=".cnf", delete=False) as tf:
            tf.write(cnf); path=tf.name
        r=subprocess.run([KISSAT, "-q", path], capture_output=True, text=True)
        os.unlink(path)
        if r.returncode != 10: break
        vals=set()
        for line in r.stdout.splitlines():
            if line.startswith("v "):
                for tok in line[2:].split():
                    v=int(tok)
                    if v>0: vals.add(v)
        wt = sum(1 for v in w_bits if v in vals)
        hist[wt] += 1
        clauses.append(" ".join(str(-v if v in vals else v) for v in proj) + " 0")
    tot_coh = sum(cnt * (2.0 ** (-wt)) for wt, cnt in hist.items())
    print(f"  EXACT TRAIL HISTOGRAM FOR (g3, g5) THROUGH W_ks <= 10: {dict(sorted(hist.items()))}", flush=True)
    print(f"  Coherent sum through W <= 10 = {tot_coh:.6f} ({tot_coh / (2**-6):.3f}x of single trail!) vs EMPIRICAL +0.021412 (1.370x)!!", flush=True)

if __name__ == "__main__":
    run_39a2()
    run_39b()
    run_39c()
    run_39d()
