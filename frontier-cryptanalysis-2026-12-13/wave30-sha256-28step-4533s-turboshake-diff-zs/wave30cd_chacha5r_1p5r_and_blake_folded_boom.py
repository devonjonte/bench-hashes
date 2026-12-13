#!/usr/bin/env python3
"""
WAVE 30C (PART 2) + WAVE 30D:
1. WAVE 30C PART 2: Exact 1.5-round (second half of Diag4 + full Col5!) keystream-invariant Wallen SAT
   on RFC 8439 ChaCha20 (starting from ANY single bit of s_3.5!) -> HUNTING LIVE UNKNOWN-KEY BLACK-BOX
   5-ROUND RFC 8439 ChaCha20 KEYSTREAM!!
2. WAVE 30D:
   (a) BLAKE3 Diag0 2-word local-cancellation diffs (dm[2k], dm[2k+1]) killing Delta_a at end of Diag0
       tested against ALL 9 W_ff == 4 folded-digest masks on TRUE BLACK-BOX FOLDED 2.5r (35.7%!) BLAKE3!
   (b) Direct head-to-head comparison of TRUE FOLDED-DIGEST (y[i] = v[i]^v[i+8]) 3.0-round Boomerang
       on 32-bit BLAKE3 vs. 64-bit BLAKE2b (checking if feed-forward destroys 3.0r Boomerangs or preserves them!)
"""
import sys, time, subprocess, math, tempfile, os
sys.path.insert(0, "/home/devon/overnight_bt")
import wave28c_salsa6r_chacha5r_live_ks as W28C
import wave28b_folded_blake2b_blake3_all_wff4 as W28B

KISSAT = "/home/devon/arx-sat-bin/kissat"

def chacha_half2_qr_backward_wallen(clauses, new_v, w_bits, ga_out, gb_out, gc_out, gd_out):
    """Exact backward Wallen LAT through ONLY the SECOND HALF of a ChaCha20 quarter-round:
      a += b; d = rol(d^a, 8); c += d; b = rol(b^c, 7);"""
    w = 32
    def new_w(): return [new_v() for _ in range(w)]
    def eq(x, y): clauses.append(f"{-x} {y} 0"); clauses.append(f"{x} {-y} 0")
    def xor2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} {b} 0"); clauses.append(f"{c} {-a} {b} 0")
        clauses.append(f"{c} {a} {-b} 0"); clauses.append(f"{-c} {-a} {-b} 0")
        return c
    def xor_w(A, B): return [xor2(A[i], B[i]) for i in range(w)]
    def ror(A, r): return [A[(i+r)%w] for i in range(w)]
    def wallen(go):
        gx = new_w(); gy = new_w(); s = [None]*(w+1)
        for i in range(w-1, -1, -1):
            if i == w-1: eq(gx[i], go[i]); eq(gy[i], go[i]); s[i] = go[i]
            else:
                sp = s[i+1]
                clauses.append(f"{sp} {-gx[i]} {go[i]} 0"); clauses.append(f"{sp} {gx[i]} {-go[i]} 0")
                clauses.append(f"{sp} {-gy[i]} {go[i]} 0"); clauses.append(f"{sp} {gy[i]} {-go[i]} 0")
                s[i] = xor2(xor2(sp, go[i]), xor2(gx[i], gy[i]))
        for j in range(1, w): w_bits.append(s[j])
        return gx, gy
    a, b, c, d = ga_out, gb_out, gc_out, gd_out
    br = ror(b, 7); b = br; c = xor_w(c, br)
    c, da = wallen(c); d = xor_w(d, da)
    dr = ror(d, 8); d = dr; a = xor_w(a, dr)
    a, ba = wallen(a); b = xor_w(b, ba)
    return a, b, c, d

def solve_chacha_1p5r_ks(cap_w, allowed_in_bits=None):
    """Exact 1.5-round (half2-Diag4 + full-Col5) keystream-invariant Wallen SAT for ChaCha20!"""
    pub = {0, 1, 2, 3, 12, 13, 14, 15}
    nv = [0]
    def new_v(): nv[0] += 1; return nv[0]
    clauses = []; w_bits = []
    g5 = [[new_v() for _ in range(32)] for _ in range(16)]
    for i in range(16):
        if i not in pub:
            for b in range(1, 32): clauses.append(f"{-g5[i][b]} 0")
    clauses.append(" ".join(str(v) for W in g5 for v in W) + " 0")
    # Backward through full Col5!
    g4 = [None]*16
    for (ia,ib,ic,id_) in [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)]:
        g4[ia], g4[ib], g4[ic], g4[id_] = W28C.chacha_qr_backward_wallen(clauses, new_v, w_bits, g5[ia], g5[ib], g5[ic], g5[id_])
    # Backward through second half of Diag4!
    g35 = [None]*16
    for (ia,ib,ic,id_) in [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]:
        g35[ia], g35[ib], g35[ic], g35[id_] = chacha_half2_qr_backward_wallen(clauses, new_v, w_bits, g4[ia], g4[ib], g4[ic], g4[id_])
    # Single-bit input mask at s_3.5 (or restricted to allowed_in_bits!)
    if allowed_in_bits is not None:
        for i in range(16):
            for b in range(32):
                if (i, b) not in allowed_in_bits: clauses.append(f"{-g35[i][b]} 0")
    g_flat = [v for W in g35 for v in W]
    n = len(g_flat); sc = [new_v() for _ in range(n - 1)]
    clauses.append(f"{-g_flat[0]} {sc[0]} 0")
    for i in range(1, n - 1):
        clauses.append(f"{-g_flat[i]} {sc[i]} 0"); clauses.append(f"{-sc[i-1]} {sc[i]} 0"); clauses.append(f"{-g_flat[i]} {-sc[i-1]} 0")
    clauses.append(f"{-g_flat[n-1]} {-sc[n-2]} 0")

    if cap_w == 0:
        for wb in w_bits: clauses.append(f"{-wb} 0")
    else:
        nw = len(w_bits); sw = [[new_v() for _ in range(cap_w)] for _ in range(nw - 1)]
        clauses.append(f"{-w_bits[0]} {sw[0][0]} 0")
        for j in range(1, cap_w): clauses.append(f"{-sw[0][j]} 0")
        for i in range(1, nw - 1):
            clauses.append(f"{-w_bits[i]} {sw[i][0]} 0"); clauses.append(f"{-sw[i-1][0]} {sw[i][0]} 0")
            for j in range(1, cap_w):
                clauses.append(f"{-w_bits[i]} {-sw[i-1][j-1]} {sw[i][j]} 0"); clauses.append(f"{-sw[i-1][j]} {sw[i][j]} 0")
            clauses.append(f"{-w_bits[i]} {-sw[i-1][cap_w-1]} 0")
        clauses.append(f"{-w_bits[nw-1]} {-sw[nw-2][cap_w-1]} 0")

    cnf = f"p cnf {nv[0]} {len(clauses)}\n" + "\n".join(clauses) + "\n"
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tf:
        tf.write(cnf); path = tf.name
    t0 = time.time()
    try:
        r = subprocess.run([KISSAT, "-q", path], capture_output=True, text=True, timeout=15)
        dt = time.time() - t0
        if r.returncode == 10:
            vals = set()
            for line in r.stdout.splitlines():
                if line.startswith("v "):
                    for tok in line[2:].split():
                        v = int(tok)
                        if v > 0: vals.add(v)
            def rd(W): return sum((1<<b) for b in range(32) if W[b] in vals)
            gin = {i: rd(g35[i]) for i in range(16) if rd(g35[i])}
            gout = {i: rd(g5[i]) for i in range(16) if rd(g5[i])}
            return "SAT", dt, (sum(1 for v in w_bits if v in vals), gin, gout)
        return ("UNSAT" if r.returncode == 20 else "ERR"), dt, None
    except subprocess.TimeoutExpired:
        return "TO", time.time() - t0, None
    finally:
        try: os.unlink(path)
        except: pass

if __name__ == "__main__":
    print("=== WAVE 30C PART 2: EXACT 1.5-ROUND (s_3.5 -> s_5_ks) KEYSTREAM-INVARIANT SAT ON ChaCha20 ===", flush=True)
    cc5_sol = None
    for cap in range(0, 8):
        st, dt, sol = solve_chacha_1p5r_ks(cap)
        print(f"  ChaCha20 1.5r (s_3.5 -> s_5_ks) 1-bit-in cap_w={cap}: {st:5s} ({dt:.2f}s)", end="", flush=True)
        if sol:
            ws, gi, go = sol
            print(f" -> *** JACKPOT!! W_ks={ws}, s_3.5={ {k:hex(v) for k,v in gi.items()} }, out_ks={ {k:hex(v) for k,v in go.items()} }!! ***", flush=True)
            cc5_sol = (ws, gi, go)
            break
        print("", flush=True)
        if st == "TO": break

    # If SAT with W_ks <= 6, IMMEDIATELY test against ALL 128 single-bit public inputs LIVE ON 5-ROUND ChaCha20!!
    sols_b3 = W28B.enumerate_wff_G_masks(32, (16,12,8,7), cap_w=4, max_sols=32)
    m32_lines = [f"{{{oa}U, {ob}U}}" for _, (oa, ob), _ in sols_b3]
    cc5_arr = ",".join(f"{cc5_sol[2].get(i,0)}U" for i in range(16)) if cc5_sol else ",".join(["0U"]*16)

    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){{ return (x<<n)|(x>>(32-n)); }}
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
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
static const uint32_t CC5M[16] = {{{cc5_arr}}};
static const uint32_t IV32[8] = {{0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U}};
static const int B3P[16] = {{2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8}};
static int SIGB3[7][16];
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){{
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}}
static const int NM32 = {len(sols_b3)};
static const uint32_t M32[{len(sols_b3)}][2] = {{ {", ".join(m32_lines)} }};

int main(){{
    for(int i=0;i<16;++i) SIGB3[0][i]=i;
    for(int r=1;r<7;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];

    // A. Test 1.5r SAT mask on LIVE 5-ROUND UNKNOWN-KEY BLACK-BOX ChaCha20 KEYSTREAM (all 128 single-bit pub inputs)!
    if({1 if cc5_sol else 0}){{
        uint64_t N = 1ULL<<24; double bz=0, bc=0; int bw=-1, bb=-1, n6=0; double t0=omp_get_wtime();
        for(int pw=12; pw<=15; ++pw) for(int pb=0; pb<32; ++pb){{
            int64_t ones = 0;
            #pragma omp parallel reduction(+:ones)
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x30CC55ULL ^ ((uint64_t)(pw*32+pb)<<32)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                uint64_t chunk = N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){{ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }}
                    memcpy(in2, in1, 64); in2[pw] ^= (1U<<pb);
                    memcpy(z1, in1, 64); memcpy(z2, in2, 64);
                    chacha_rounds(z1, 5); chacha_rounds(z2, 5);
                    int par=0;
                    for(int i=0;i<16;++i) if(CC5M[i]){{
                        uint32_t kz1=z1[i]+in1[i], kz2=z2[i]+in2[i]; bool p=(i<4||i>=12);
                        uint32_t d=(p?(kz1-in1[i]):kz1)^(p?(kz2-in2[i]):kz2);
                        par ^= __builtin_parity(d & CC5M[i]);
                    }}
                    ones += par;
                }}
            }}
            double cor=1.0-2.0*(double)ones/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>=6.0) n6++;
            if(z>bz){{ bz=z; bc=cor; bw=pw; bb=pb; }}
        }}
        printf("\\n*** LIVE 5-ROUND UNKNOWN-KEY ChaCha20 KEYSTREAM (1.5r SAT mask, N=2^24, %.2fs): %d/128 >=6s | BEST: in[%d].b%d corr=%+.7f (2^%.2f, %.2f SIGMA!!) ***\\n",
               omp_get_wtime()-t0, n6, bw, bb, bc, log2(max(fabs(bc),1e-18)), bz);
    }}

    // B. WAVE 30D: BLAKE3 Diag0 2-WORD LOCAL-CANCELLATION DIFFS (dm[2k]=MSB, dm[2k+1]=-(2^31+2^3)=0x7ffffff8 -> Delta_a==0 at end of Diag0!!)
    //    tested against ALL 36 (col, W_ff=4) masks on TRUE BLACK-BOX FOLDED 2.5r (35.7%!) BLAKE3 at N=2^25!
    printf("\\n=== WAVE 30D: BLAKE3 Diag0 2-WORD DELTA_a-CANCELLING DIFFS ON FOLDED 2.5r BLAKE3 (35.7%%!) ===\\n");
    for(int pair_i = 0; pair_i < 4; ++pair_i){{
        int m_even = 8 + 2*pair_i, m_odd = 9 + 2*pair_i;
        uint64_t N = 1ULL<<25; vector<int64_t> cnt(4*NM32, 0); double t0=omp_get_wtime();
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng = (0x30DB32ULL ^ ((uint64_t)pair_i<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            vector<int64_t> lc(4*NM32, 0); uint64_t chunk = N/nt;
            for(uint64_t it=0;it<chunk;++it){{
                uint32_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<8;++i){{ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }}
                // Exact Delta_a == 0 in Diag0 G-function: dm_even = +2^31, dm_odd = -(2^31 + 2^3) = 0x7ffffff8!
                m2[m_even] = m1[m_even] + 0x80000000U;
                m2[m_odd]  = m1[m_odd]  + 0x7ffffff8U;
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
        double bz=0, bc=0; int bcol=-1, bk=-1, n6=0;
        for(int c=0;c<4;++c) for(int k=0;k<NM32;++k){{
            double cor=1.0-2.0*(double)cnt[c*NM32+k]/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>=6.0) n6++;
            if(z>bz){{ bz=z; bc=cor; bcol=c; bk=k; }}
        }}
        printf("  Diag0 pair (m[%2d], m[%2d]) (N=2^25, %.2fs): %d/36 >=6s | BEST: col=%d mask#%d corr=%+.7f (%.2f SIGMA)\\n",
               m_even, m_odd, omp_get_wtime()-t0, n6, bcol, bk, bc, bz);
    }}
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave30cd_run.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave30cd_run.cpp", "-o", "/home/devon/overnight_bt/wave30cd_run"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave30cd_run"], capture_output=True, text=True, check=True).stdout, flush=True)
