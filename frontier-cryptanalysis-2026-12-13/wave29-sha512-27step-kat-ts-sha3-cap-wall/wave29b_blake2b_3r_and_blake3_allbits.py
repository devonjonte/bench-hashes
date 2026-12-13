#!/usr/bin/env python3
"""
WAVE 29B PART 2:
1. Honest 1-round-only (Diag0 hw(ds_1.0)==4, ZERO s_1.5 peeking!) confirmation on TRUE BLACK-BOX
   FOLDED 2.5r BLAKE2b (dm[11]=MSB, mask#5, N=2^28) — verifying how much came from 1-round Diag0 vs s_1.5!
2. Scan ALL 32 bit positions b=0..31 of dm[15] = 2^b (and dm[11] = 2^b) on TRUE BLACK-BOX FOLDED
   2.5r BLAKE3 (35.7%!) across ALL 9 W_ff=4 masks x 4 cols (with honest Diag0 zero-carry)!
3. Exact Wallen SAT for 0.5r Diag feed-forward-invariant masks (v[i]^v[i+8]) on BLAKE2b (64-bit)
   at cap_w = 5, 6 -> test TRUE BLACK-BOX FOLDED-DIGEST 3.0-ROUND BLAKE2b LIVE!!
"""
import sys, time, subprocess, math, tempfile, os
sys.path.insert(0, "/home/devon/overnight_bt")
import wave28b_folded_blake2b_blake3_all_wff4 as W28B

KISSAT = "/home/devon/arx-sat-bin/kissat"

def find_diag_wff_mask(w, rots, cap_w):
    """Exact Wallen SAT for 0.5r Diag (4 parallel G functions: (0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14))
    with feed-forward output invariance G_out[i] == G_out[i+8] for i=0..7 and total weight <= cap_w!"""
    r1, r2, r3, r4 = rots
    nv = [0]
    def new_v(): nv[0] += 1; return nv[0]
    def new_w(): return [new_v() for _ in range(w)]
    clauses = []; w_bits = []
    def eq(x, y): clauses.append(f"{-x} {y} 0"); clauses.append(f"{x} {-y} 0")
    def xor2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} {b} 0"); clauses.append(f"{c} {-a} {b} 0")
        clauses.append(f"{c} {a} {-b} 0"); clauses.append(f"{-c} {-a} {-b} 0")
        return c
    def xor_w(A, B): return [xor2(A[i], B[i]) for i in range(w)]
    def rol(A, r): return [A[(i-r)%w] for i in range(w)]
    def wallen(go):
        gx = new_w(); gy = new_w()
        s = [None]*(w+1)
        for i in range(w-1, -1, -1):
            if i == w-1:
                eq(gx[i], go[i]); eq(gy[i], go[i]); s[i] = go[i]
            else:
                sp = s[i+1]
                clauses.append(f"{sp} {-gx[i]} {go[i]} 0"); clauses.append(f"{sp} {gx[i]} {-go[i]} 0")
                clauses.append(f"{sp} {-gy[i]} {go[i]} 0"); clauses.append(f"{sp} {gy[i]} {-go[i]} 0")
                s[i] = xor2(xor2(sp, go[i]), xor2(gx[i], gy[i]))
        for j in range(1, w): w_bits.append(s[j])
        return gx, gy

    # 8 output words y[0..7] -> v[i] and v[i+8] share mask go[i]!
    go8 = [new_w() for _ in range(8)]
    clauses.append(" ".join(str(v) for W in go8 for v in W) + " 0")
    go16 = [go8[i%8] for i in range(16)]
    gi16 = [None]*16
    for (ia, ib, ic, id_) in [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]:
        ga4, gb4, gc4, gd4 = go16[ia], go16[ib], go16[ic], go16[id_]
        gb4_r = rol(gb4, r4); gb3 = gb4_r; gc3_a = xor_w(gc4, gb4_r)
        gc2, gd3_add = wallen(gc3_a); gd3 = xor_w(gd4, gd3_add)
        gd3_r = rol(gd3, r3); gd2 = gd3_r; ga2_a = xor_w(ga4, gd3_r)
        ga1, gb3_add = wallen(ga2_a); gb2 = xor_w(gb3, gb3_add)
        gb2_r = rol(gb2, r2); gb1 = gb2_r; gc1_a = xor_w(gc2, gb2_r)
        gc0, gd1_add = wallen(gc1_a); gd1 = xor_w(gd2, gd1_add)
        gd1_r = rol(gd1, r1); gd0 = gd1_r; ga0_a = xor_w(ga1, gd1_r)
        ga_in, gb_in_add = wallen(ga0_a); gb_in = xor_w(gb1, gb_in_add)
        gi16[ia], gi16[ib], gi16[ic], gi16[id_] = ga_in, gb_in, gc0, gd0

    n = len(w_bits)
    sc = [[new_v() for _ in range(cap_w)] for _ in range(n - 1)]
    clauses.append(f"{-w_bits[0]} {sc[0][0]} 0")
    for j in range(1, cap_w): clauses.append(f"{-sc[0][j]} 0")
    for i in range(1, n - 1):
        clauses.append(f"{-w_bits[i]} {sc[i][0]} 0"); clauses.append(f"{-sc[i-1][0]} {sc[i][0]} 0")
        for j in range(1, cap_w):
            clauses.append(f"{-w_bits[i]} {-sc[i-1][j-1]} {sc[i][j]} 0")
            clauses.append(f"{-sc[i-1][j]} {sc[i][j]} 0")
        clauses.append(f"{-w_bits[i]} {-sc[i-1][cap_w-1]} 0")
    clauses.append(f"{-w_bits[n-1]} {-sc[n-2][cap_w-1]} 0")
    cnf = f"p cnf {nv[0]} {len(clauses)}\n" + "\n".join(clauses) + "\n"
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tf:
        tf.write(cnf); path = tf.name
    t0 = time.time()
    try:
        r = subprocess.run([KISSAT, "-q", path], capture_output=True, text=True, timeout=20)
        dt = time.time() - t0
        if r.returncode == 10:
            vals = set()
            for line in r.stdout.splitlines():
                if line.startswith("v "):
                    for tok in line[2:].split():
                        v = int(tok)
                        if v > 0: vals.add(v)
            def rd(W): return sum((1<<b) for b in range(w) if W[b] in vals)
            return "SAT", dt, ([rd(W) for W in go8], [rd(W) for W in gi16], sum(1 for v in w_bits if v in vals))
        return ("UNSAT" if r.returncode == 20 else "ERR"), dt, None
    except subprocess.TimeoutExpired:
        return "TO", time.time() - t0, None
    finally:
        try: os.unlink(path)
        except: pass

if __name__ == "__main__":
    print("=== 1. EXACT 0.5r Diag FEED-FORWARD-INVARIANT SAT FOR BLAKE2b (64-bit) ===", flush=True)
    b2b_diag_sol = None
    for cap in [5, 6, 7, 8]:
        st, dt, sol = find_diag_wff_mask(64, (32,24,16,63), cap)
        print(f"  BLAKE2b 0.5r Diag W_ff<={cap}: {st:5s} ({dt:.2f}s)", end="", flush=True)
        if sol:
            go8, gi16, ws = sol
            print(f" -> W={ws}, out={ {i:hex(v) for i,v in enumerate(go8) if v} }, hw_in={sum(x.bit_count() for x in gi16)}", flush=True)
            b2b_diag_sol = go8
            break
        print("", flush=True)

    sols_b3 = W28B.enumerate_wff_G_masks(32, (16,12,8,7), cap_w=4, max_sols=32)
    m32_lines = [f"{{{oa}U, {ob}U}}" for _, (oa, ob), _ in sols_b3]
    diag_arr = ",".join(f"{x}ULL" for x in (b2b_diag_sol or [0]*8))
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint64_t ror64(uint64_t x, int n){{ return (x>>n)|(x<<(64-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static const uint32_t IV32[8] = {{0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U}};
static const uint64_t IV64[8] = {{0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL}};
static const int B3P[16] = {{2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8}};
static int SIGB3[7][16];
static const int SIG2B[10][16] = {{
    {{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}},{{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3}},
    {{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}},{{7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8}},
    {{9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13}},{{2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9}},
    {{12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11}},{{13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10}},
    {{6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5}},{{10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0}}
}};
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){{
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}}
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){{
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}}
static inline void col64(uint64_t v[16], const uint64_t m[16], const int s[16]){{
    G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]);
    G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]);
}}
static inline void diag64(uint64_t v[16], const uint64_t m[16], const int s[16]){{
    G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]);
    G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]);
}}
static inline void b2b_init(uint64_t v[16]){{
    for(int i=0;i<8;++i){{ v[i]=IV64[i]; v[i+8]=IV64[i]; }}
    v[0]^=0x01010040ULL; v[12]^=128ULL; v[14]=~v[14];
}}
static const int NM32 = {len(sols_b3)};
static const uint32_t M32[{len(sols_b3)}][2] = {{ {", ".join(m32_lines)} }};
static const uint64_t DIAG64[8] = {{{diag_arr}}};

int main(){{
    for(int i=0;i<16;++i) SIGB3[0][i]=i;
    for(int r=1;r<7;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];

    // A. PURE 1-ROUND-ONLY (hw(ds_1.0)==4, ZERO s_1.5 peeking!) on FOLDED 2.5r BLAKE2b (N=2^28)!
    {{
        uint64_t N = 1ULL<<28; int64_t cnt[4]={{0}}; double t0=omp_get_wtime();
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng = 0x29B1F001ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            int64_t lc[4]={{0}}; uint64_t chunk=N/nt;
            for(uint64_t it=0;it<chunk;++it){{
                uint64_t m1[16], m2[16], v1[16], v2[16];
                while(true){{
                    for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                    m2[11] ^= (1ULL<<63);
                    b2b_init(v1); col64(v1, m1, SIG2B[0]); memcpy(v2, v1, 128);
                    diag64(v1, m1, SIG2B[0]); diag64(v2, m2, SIG2B[0]);
                    int hw=0; for(int i=0;i<16;++i) hw += __builtin_popcountll(v1[i]^v2[i]);
                    if(hw == 4) break; // 1 bit condition in Diag0!
                }}
                col64(v1, m1, SIG2B[1]);  col64(v2, m2, SIG2B[1]);
                diag64(v1, m1, SIG2B[1]); diag64(v2, m2, SIG2B[1]);
                col64(v1, m1, SIG2B[2]);  col64(v2, m2, SIG2B[2]);
                for(int c=0;c<4;++c){{
                    uint64_t d0=(v1[c]^v1[c+8])^(v2[c]^v2[c+8]);
                    uint64_t d1=(v1[c+4]^v1[c+12])^(v2[c+4]^v2[c+12]);
                    lc[c] += (__builtin_parityll(d0&0x38001ULL) ^ __builtin_parityll(d1&0x30002ULL));
                }}
            }}
            #pragma omp critical
            for(int c=0;c<4;++c) cnt[c]+=lc[c];
        }}
        printf("\\n=== PURE 1-ROUND-ONLY (hw(ds_1.0)==4) FOLDED 2.5r BLAKE2b (N=2^28, %.2fs, dm[11]=MSB, mask#5) ===\\n", omp_get_wtime()-t0);
        for(int c=0;c<4;++c){{
            double cor=1.0-2.0*(double)cnt[c]/(double)N, z=fabs(cor)*sqrt((double)N);
            printf("  col %d%s: corr=%+.7f (2^%.2f, %6.1f SIGMA)\\n", c, c==3?" [TARGET]":" [ctrl]  ", cor, log2(max(fabs(cor),1e-18)), z);
        }}
    }}

    // B. TEST FOLDED 3.0-ROUND BLAKE2b (with Diag2 W_ff mask) across ALL 16 dm[mw]=MSB (N=2^25)!
    if({1 if b2b_diag_sol else 0}){{
        uint64_t N = 1ULL<<25; double bz=0, bc=0; int bmw=-1; double t0=omp_get_wtime();
        for(int mw=0; mw<16; ++mw){{
            int64_t ones = 0;
            #pragma omp parallel reduction(+:ones)
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x29B302BULL ^ ((uint64_t)mw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint64_t m1[16], m2[16], v1[16], v2[16];
                    for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                    m2[mw] ^= (1ULL<<63);
                    b2b_init(v1); memcpy(v2, v1, 128);
                    for(int r=0;r<3;++r){{
                        col64(v1,m1,SIG2B[r]); diag64(v1,m1,SIG2B[r]);
                        col64(v2,m2,SIG2B[r]); diag64(v2,m2,SIG2B[r]);
                    }}
                    int par=0;
                    for(int i=0;i<8;++i) if(DIAG64[i]) par ^= __builtin_parityll(((v1[i]^v1[i+8])^(v2[i]^v2[i+8])) & DIAG64[i]);
                    ones += par;
                }}
            }}
            double cor=1.0-2.0*(double)ones/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>bz){{ bz=z; bc=cor; bmw=mw; }}
        }}
        printf("\\n=== TRUE BLACK-BOX FOLDED 3.0r BLAKE2b (16 inputs, N=2^25, %.2fs): BEST z=%.2f sigma (dm[%d]=MSB, corr=%+.7f, 2^%.2f) ===\\n",
               omp_get_wtime()-t0, bz, bmw, bc, log2(max(fabs(bc),1e-18)));
    }}

    // C. ALL 32 BIT POSITIONS b=0..31 of dm[15]=2^b on FOLDED 2.5r BLAKE3 (35.7%!) x ALL 36 (col, W_ff=4) masks (N=2^22)!
    {{
        uint64_t N = 1ULL<<22; double bz=0, bc=0; int bb=-1, bcol=-1, bk=-1, n6=0; double t0=omp_get_wtime();
        for(int inb=0; inb<32; ++inb){{
            vector<int64_t> cnt(4*NM32, 0);
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x29B3332ULL ^ ((uint64_t)inb<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                vector<int64_t> lc(4*NM32, 0); uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t m1[16], m2[16], v1[16], v2[16];
                    for(int i=0;i<8;++i){{ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }}
                    m2[15] ^= (1U<<inb);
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
                    for(int c=0;c<4;++c) for(int k=0;k<NM32;++k)
                        lc[c*NM32+k] += (__builtin_parity(dy[c]&M32[k][0]) ^ __builtin_parity(dy[c+4]&M32[k][1]));
                }}
                #pragma omp critical
                for(int i=0;i<4*NM32;++i) cnt[i]+=lc[i];
            }}
            for(int c=0;c<4;++c) for(int k=0;k<NM32;++k){{
                double cor=1.0-2.0*(double)cnt[c*NM32+k]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) n6++;
                if(z>bz){{ bz=z; bc=cor; bb=inb; bcol=c; bk=k; }}
            }}
        }}
        printf("\\n=== FOLDED 2.5r BLAKE3 ALL 32 BITS dm[15]=2^b x 36 W_ff=4 (N=2^22, %.2fs): %d/1152 >=6s | BEST: b%2d col=%d mask#%d corr=%+.7f (%.2f SIGMA) ===\\n",
               omp_get_wtime()-t0, n6, bb, bcol, bk, bc, bz);
    }}
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave29b_p2.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave29b_p2.cpp", "-o", "/home/devon/overnight_bt/wave29b_p2"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave29b_p2"], capture_output=True, text=True, check=True).stdout, flush=True)
