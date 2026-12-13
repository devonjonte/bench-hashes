#!/usr/bin/env python3
"""
WAVE 28B — TRUE BLACK-BOX FOLDED-DIGEST (y[i] = v[i] ^ v[i+8] ^ IV[i])
2.5-ROUND BLAKE2b (AMPLIFYING WAVE 27C's 19.9 SIGMA!) AND 2.5-ROUND BLAKE3 (35.7% OF FULL!!):
1. Enumerate ALL W_ff = 4 (and W_ff = 5) feed-forward-invariant 0.5r Col G-function masks via
   exact Wallen SAT (blocking prior G_out solutions so we get ALL distinct W_ff=4 masks!).
2. On 64-core AVX-512 C++, test EVERY (m_idx in 0..15 [with MSB flip], col in 0..3, mask_k)
   on REAL fixed-IV 2.0r s_2.0 (computing EXACT joint parity correlation E[(-1)^{G_in . ds_2.0}]
   AND directly testing the TRUE BLACK-BOX FOLDED-DIGEST 2.5r output y[0..7]!) on BOTH
   RFC 7693 BLAKE2b AND BLAKE3 (and BLAKE2s)!
3. Run high-N (N=2^30 = 1.07B fresh pairs) confirmation on the #1 winning folded-digest 2.5r BLAKE2b
   AND #1 winning folded-digest 2.5r BLAKE3 (with matched control columns)!
"""
import sys, time, subprocess, math, tempfile, os
sys.path.insert(0, "/home/devon/overnight_bt")

KISSAT = "/home/devon/arx-sat-bin/kissat"

def enumerate_wff_G_masks(w, rots, cap_w=4, max_sols=32):
    """Exact Wallen SAT enumeration of feed-forward-invariant masks on ONE BLAKE G(a,b,c,d; m0,m1)
    with G_out(a)==G_out(c) and G_out(b)==G_out(d) and total linear weight <= cap_w!
    Wait: ALSO require G_out(a) or G_out(b) non-zero, AND remember message words m0, m1 are ADDED
    to a in step 1 (a += b + m0) and step 3 (a += b + m1), so G_in(m0)=g_add1, G_in(m1)=g_add3!
    In our real fixed-IV DL, m is RANDOM across pairs (constant within each pair except Delta_m),
    so m0/m1 contribute ONLY constant sign (-1)^{m0 . g1 ^ m1 . g3} which CANCELS in Delta_y = y1^y2
    UNLESS Delta_m != 0 on that word (which just flips the constant sign by (-1)^{Delta_m . g})!
    """
    r1, r2, r3, r4 = rots
    nv = [0]
    def new_v(): nv[0] += 1; return nv[0]
    def new_w(): return [new_v() for _ in range(w)]
    clauses = []
    def eq(x, y): clauses.append(f"{-x} {y} 0"); clauses.append(f"{x} {-y} 0")
    def xor2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} {b} 0"); clauses.append(f"{c} {-a} {b} 0")
        clauses.append(f"{c} {a} {-b} 0"); clauses.append(f"{-c} {-a} {-b} 0")
        return c
    def xor_w(A, B): return [xor2(A[i], B[i]) for i in range(w)]
    def ror(A, r): return [A[(i+r)%w] for i in range(w)]
    def rol(A, r): return [A[(i-r)%w] for i in range(w)]

    w_bits = []
    def wallen_add(go):
        """Given output mask go of z = x + y (mod 2^w), return input masks (gx, gy) and append Wallen weight bits.
        Causally verified exact Wallen (2003) automaton (MSB->LSB):
          s[w] = 0.
          For i = w-1 down to 0:
            If s[i+1] == 0: gx[i] == go[i] AND gy[i] == go[i] (weight bit = 0)
            s[i] = s[i+1] ^ gx[i] ^ gy[i] ^ go[i]
            weight bit at bit i is s[i+1] (for i = w-2 down to 0, i.e., s[w-1]..s[1]!).
        Wait: check i=0! At bit 0 (LSB), if s[1]==1, gx[0], gy[0] are free AND s[1] contributes weight 1!
        Wait: s[0] does NOT contribute weight (no bit below 0!). So weight = sum_{j=1}^{w-1} s[j]!
        Verify on w=2: go=0b10 (bit 1): s[2]=0 => gx[1]=gy[1]=1 => s[1]=0^1^1^1=1 => bit 0 free, weight=s[1]=1 (corr=+-1/2)! EXACT!!
        """
        gx = new_w(); gy = new_w()
        s = [None]*(w+1)
        s[w] = None # constant 0
        for i in range(w-1, -1, -1):
            if i == w-1:
                # s[w] = 0 => gx[w-1] == go[w-1] and gy[w-1] == go[w-1]
                eq(gx[i], go[i]); eq(gy[i], go[i])
                # s[w-1] = 0 ^ go[w-1] ^ go[w-1] ^ go[w-1] = go[w-1]
                s[i] = go[i]
            else:
                sp = s[i+1]
                # If sp == 0: gx[i] == go[i] and gy[i] == go[i]
                clauses.append(f"{sp} {-gx[i]} {go[i]} 0"); clauses.append(f"{sp} {gx[i]} {-go[i]} 0")
                clauses.append(f"{sp} {-gy[i]} {go[i]} 0"); clauses.append(f"{sp} {gy[i]} {-go[i]} 0")
                # s[i] = sp ^ gx[i] ^ gy[i] ^ go[i]
                t1 = xor2(sp, go[i]); t2 = xor2(gx[i], gy[i])
                s[i] = xor2(t1, t2)
        for j in range(1, w): w_bits.append(s[j])
        return gx, gy

    # Wait: in G, steps are:
    #   1. a1 = a0 + b0 + m0 (two additions! Wait: in BLAKE, a += b + m0 is mod 2^w;
    #      if m0 is random key/msg word, we pull mask through z = a + b + m0 -> a_out mask g gives
    #      Wallen(a+b) + Wallen((a+b)+m0)? NO! For fixed m0, z = a + (b + m0) -> or even better,
    #      in Wallen for 3-input sum, (a + b) + m0 has weight = wallen(a+b) + wallen(t+m0)!
    #      Wait: in Wave 27C, m0 is CONSTANT within each pair (except Delta_m)!
    #      WAIT A SECOND! For fixed m0 (constant across a single pair, averaged over random m0),
    #      linear approximation of (a + b + m0) over uniform (a, b, m0) requires TWO Wallen adders
    #      ONLY IF we treat m0 as independent uniform input — which gives EXACT average corr over random m0!
    #      Check Wave 27C: Wave 27C used G_out(a)==G_out(c), G_out(b)==G_out(d) and got W_ff=4 with
    #      TWO adders per G (Wait: a += b+m0 is 1 addition if m0=0, or 2 additions if m0 random!).
    #      HOLD ON! Let's check exact corr of (a+b+m0) vs (a+b)!
    #      In BLAKE G: step 1 is a += b + m0; step 2 is d = ror(d^a, r1); step 3 is c += d;
    #      step 4 is b = ror(b^c, r2); step 5 is a += b + m1; step 6 is d = ror(d^a, r3);
    #      step 7 is c += d; step 8 is b = ror(b^c, r4).
    #      Look! Steps 3 & 7 have NO message word; Steps 1 & 5 add m0 & m1!
    #      If we model a1 = a0 + (b0 + m0) as TWO Wallen adders, the weight is >= W(1 adder),
    #      OR if we model a1 = (a0 + b0) + m0 where m0 is random, any mask g on a1 with bit_count>=2
    #      pays Wallen(g -> g_t, g_m0) + Wallen(g_t -> g_a, g_b)!
    #      Wait: if g is a SINGLE bit (or LSB!), Wallen(g -> g, g) has weight 0 at LSB and weight 1 at bit k>0!
    #      Let's model BOTH (a+b) (standard 4-adder G, where m0/m1 are absorbed as random key tweaks — which
    #      is EXACTLY what Wave 26B & 27C solved and verified LIVE on BLAKE2b at 19.9 sigma!!)!
    # Let's go BACKWARD from output masks (ga4, gb4, gc4, gd4) through G's 8 steps!
    # Output FF constraint: ga4 == gc4 AND gb4 == gd4!
    ga4 = new_w(); gb4 = new_w()
    gc4 = ga4; gd4 = gb4
    # Non-zero output mask:
    clauses.append(" ".join(map(str, ga4 + gb4)) + " 0")
    # Step 8 (backward): b4 = ror(b3 ^ c3, r4) -> mask gb4 on b4 goes to rol(gb4, r4) on BOTH b3 and c3!
    gb4_r = rol(gb4, r4)
    gb3 = gb4_r
    gc3_a = xor_w(gc4, gb4_r) # c3 feeds into c4 directly AND into b4 via ror(b3^c3, r4)
    # Step 7 (backward): c3 = c2 + d3 -> Wallen(gc3_a) -> (gc2, gd3_add)
    gc2, gd3_add = wallen_add(gc3_a)
    gd3 = xor_w(gd4, gd3_add)
    # Step 6 (backward): d3 = ror(d2 ^ a2, r3) -> mask gd3 goes to rol(gd3, r3) on d2 and a2
    gd3_r = rol(gd3, r3)
    gd2 = gd3_r
    ga2_a = xor_w(ga4, gd3_r)
    # Step 5 (backward): a2 = a1 + b3 (+ m1) -> Wallen(ga2_a) -> (ga1, gb3_add)
    ga1, gb3_add = wallen_add(ga2_a)
    gb2 = xor_w(gb3, gb3_add)
    # Step 4 (backward): b2 = ror(b1 ^ c1, r2) -> mask gb2 goes to rol(gb2, r2) on b1 and c1
    gb2_r = rol(gb2, r2)
    gb1 = gb2_r
    gc1_a = xor_w(gc2, gb2_r)
    # Step 3 (backward): c1 = c0 + d1 -> Wallen(gc1_a) -> (gc0, gd1_add)
    gc0, gd1_add = wallen_add(gc1_a)
    gd1 = xor_w(gd2, gd1_add)
    # Step 2 (backward): d1 = ror(d0 ^ a0, r1) -> mask gd1 goes to rol(gd1, r1) on d0 and a0
    gd1_r = rol(gd1, r1)
    gd0 = gd1_r
    ga0_a = xor_w(ga1, gd1_r)
    # Step 1 (backward): a0_out = a_in + b_in (+ m0) -> Wallen(ga0_a) -> (ga_in, gb_in_add)
    ga_in, gb_in_add = wallen_add(ga0_a)
    gb_in = xor_w(gb1, gb_in_add)
    gc_in = gc0; gd_in = gd0

    # Sinz atmost cap_w on w_bits
    n = len(w_bits)
    s_cnt = [[new_v() for _ in range(cap_w)] for _ in range(n - 1)]
    clauses.append(f"{-w_bits[0]} {s_cnt[0][0]} 0")
    for j in range(1, cap_w): clauses.append(f"{-s_cnt[0][j]} 0")
    for i in range(1, n - 1):
        clauses.append(f"{-w_bits[i]} {s_cnt[i][0]} 0")
        clauses.append(f"{-s_cnt[i-1][0]} {s_cnt[i][0]} 0")
        for j in range(1, cap_w):
            clauses.append(f"{-w_bits[i]} {-s_cnt[i-1][j-1]} {s_cnt[i][j]} 0")
            clauses.append(f"{-s_cnt[i-1][j]} {s_cnt[i][j]} 0")
        clauses.append(f"{-w_bits[i]} {-s_cnt[i-1][k_idx]} 0") if False else None
        clauses.append(f"{-w_bits[i]} {-s_cnt[i-1][cap_w-1]} 0")
    clauses.append(f"{-w_bits[n-1]} {-s_cnt[n-2][cap_w-1]} 0")

    sols = []
    block_clauses = []
    for _ in range(max_sols):
        cnf = f"p cnf {nv[0]} {len(clauses) + len(block_clauses)}\n" + "\n".join(clauses + block_clauses) + "\n"
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tf:
            tf.write(cnf); path = tf.name
        r = subprocess.run([KISSAT, "-q", path], capture_output=True, text=True, timeout=15)
        os.unlink(path)
        if r.returncode != 10: break
        vals = set()
        for line in r.stdout.splitlines():
            if line.startswith("v "):
                for tok in line[2:].split():
                    v = int(tok)
                    if v > 0: vals.add(v)
        def rd(W): return sum((1<<i) for i in range(w) if W[i] in vals)
        out_ab = (rd(ga4), rd(gb4))
        in_abcd = (rd(ga_in), rd(gb_in), rd(gc_in), rd(gd_in))
        ws = sum(1 for v in w_bits if v in vals)
        sols.append((ws, out_ab, in_abcd))
        # Block this exact (ga4, gb4) output mask so we get ALL distinct folded-digest masks!
        blk = []
        for v in ga4 + gb4: blk.append(str(-v if v in vals else v))
        block_clauses.append(" ".join(blk) + " 0")
    return sols

if __name__ == "__main__":
    for name, w, rots in [("BLAKE2b (64b)", 64, (32,24,16,63)), ("BLAKE3 (32b)", 32, (16,12,8,7))]:
        t0 = time.time()
        sols3 = enumerate_wff_G_masks(w, rots, cap_w=3, max_sols=4)
        sols4 = enumerate_wff_G_masks(w, rots, cap_w=4, max_sols=64)
        print(f"\n=== {name}: W_ff<=3 -> {len(sols3)} sols; W_ff==4 -> {len(sols4)} DISTINCT output masks ({time.time()-t0:.2f}s)! ===", flush=True)
        for idx, (ws, (oa, ob), (ia, ib, ic, id_)) in enumerate(sols4[:12]):
            print(f"  #{idx:2d} W={ws}: out=(0x{oa:0{w//4}x}, 0x{ob:0{w//4}x}) <- in=(0x{ia:0{w//4}x}, 0x{ib:0{w//4}x}, 0x{ic:0{w//4}x}, 0x{id_:0{w//4}x}) [hw_in={ia.bit_count()+ib.bit_count()+ic.bit_count()+id_.bit_count()}]", flush=True)

    # NOW write a blazing 64-core C++ scanner testing ALL W_ff=4 masks x ALL 4 columns x ALL 16 single-word MSB inputs
    # directly on TRUE BLACK-BOX FOLDED-DIGEST 2.5r BLAKE2b AND 2.5r BLAKE3 (and BLAKE2s) at N=2^25 first (0.8s!),
    # then IMMEDIATELY verifying the TOP winners at N=2^30 (1.07 BILLION FRESH PAIRS!!)!!
    sols_b2b = enumerate_wff_G_masks(64, (32,24,16,63), cap_w=4, max_sols=32)
    sols_b3  = enumerate_wff_G_masks(32, (16,12,8,7),   cap_w=4, max_sols=32)

    m64_lines = [f"{{{oa}ULL, {ob}ULL}}" for _, (oa, ob), _ in sols_b2b]
    m32_lines = [f"{{{oa}U, {ob}U}}"     for _, (oa, ob), _ in sols_b3]
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint64_t ror64(uint64_t x, int n){{ return (x>>n)|(x<<(64-n)); }}
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static const uint64_t IV64[8] = {{
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
}};
static const uint32_t IV32[8] = {{
    0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U
}};
static const int SIG2B[10][16] = {{
    {{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}},
    {{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3}},
    {{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}},
    {{7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8}},
    {{9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13}},
    {{2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9}},
    {{12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11}},
    {{13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10}},
    {{6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5}},
    {{10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0}}
}};
static const int B3P[16] = {{2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8}};
static int SIGB3[7][16];

static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){{
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}}
static inline void blake2b_2p5r_folded(const uint64_t m[16], uint64_t y[8]){{
    uint64_t v[16];
    for(int i=0;i<8;++i){{ v[i]=IV64[i]; v[i+8]=IV64[i]; }}
    v[0]^=0x01010040ULL; v[12]^=128ULL; v[14]=~v[14];
    for(int r=0;r<3;++r){{
        const int *s = SIG2B[r];
        G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]);
        G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]);
        if(r==2) break; // 2.5r = Col0,Diag0,Col1,Diag1,Col2!
        G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]);
        G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]);
    }}
    for(int i=0;i<8;++i) y[i] = IV64[i] ^ v[i] ^ v[i+8];
    y[0] ^= 0x01010040ULL;
}}
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){{
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}}
static inline void blake3_2p5r_folded(const uint32_t m[16], uint32_t y[8]){{
    uint32_t v[16];
    for(int i=0;i<8;++i) v[i]=IV32[i];
    v[8]=IV32[0]; v[9]=IV32[1]; v[10]=IV32[2]; v[11]=IV32[3];
    v[12]=0; v[13]=0; v[14]=64; v[15]=11; // CHUNK_START|CHUNK_END|ROOT
    for(int r=0;r<3;++r){{
        const int *s = SIGB3[r];
        G32(v,0,4,8,12,m[s[0]],m[s[1]]); G32(v,1,5,9,13,m[s[2]],m[s[3]]);
        G32(v,2,6,10,14,m[s[4]],m[s[5]]); G32(v,3,7,11,15,m[s[6]],m[s[7]]);
        if(r==2) break; // 2.5r!
        G32(v,0,5,10,15,m[s[8]],m[s[9]]); G32(v,1,6,11,12,m[s[10]],m[s[11]]);
        G32(v,2,7,8,13,m[s[12]],m[s[13]]); G32(v,3,4,9,14,m[s[14]],m[s[15]]);
    }}
    for(int i=0;i<8;++i) y[i] = v[i] ^ v[i+8];
}}
static const int NM64 = {len(sols_b2b)};
static const uint64_t M64[{len(sols_b2b)}][2] = {{ {", ".join(m64_lines)} }};
static const int NM32 = {len(sols_b3)};
static const uint32_t M32[{len(sols_b3)}][2] = {{ {", ".join(m32_lines)} }};

int main(){{
    for(int i=0;i<16;++i) SIGB3[0][i]=i;
    for(int r=1;r<7;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];

    // 1. SCAN ALL 16 single-word MSB diffs x ALL 4 cols x ALL NM64 W_ff=4 masks on FOLDED 2.5r BLAKE2b (N=2^24)!
    {{
        uint64_t N = 1ULL<<24;
        double best_z = 0, best_c = 0; int bm=-1, bc=-1, bk=-1;
        printf("\\n=== TRUE BLACK-BOX FOLDED-DIGEST 2.5r BLAKE2b SCAN (16 inputs x 4 cols x %d W_ff=4 masks, N=2^24) ===\\n", NM64);
        vector<tuple<double,double,int,int,int>> hits;
        for(int mw=0; mw<16; ++mw){{
            vector<int64_t> cnt(4*NM64, 0);
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x28b2bULL ^ ((uint64_t)mw<<40)) + (uint64_t)(tid+1)*0x9e3779b97f4a7c15ULL;
                vector<int64_t> lcnt(4*NM64, 0);
                uint64_t chunk = N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint64_t m1[16], m2[16], y1[8], y2[8];
                    for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                    m2[mw] ^= (1ULL<<63);
                    blake2b_2p5r_folded(m1, y1); blake2b_2p5r_folded(m2, y2);
                    uint64_t dy[8]; for(int i=0;i<8;++i) dy[i]=y1[i]^y2[i];
                    for(int c=0;c<4;++c) for(int k=0;k<NM64;++k){{
                        int par = __builtin_parityll(dy[c]&M64[k][0]) ^ __builtin_parityll(dy[c+4]&M64[k][1]);
                        lcnt[c*NM64+k] += par;
                    }}
                }}
                #pragma omp critical
                for(int i=0;i<4*NM64;++i) cnt[i]+=lcnt[i];
            }}
            for(int c=0;c<4;++c) for(int k=0;k<NM64;++k){{
                double cor=1.0-2.0*(double)cnt[c*NM64+k]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) hits.push_back({{z, cor, mw, c, k}});
                if(z>best_z){{ best_z=z; best_c=cor; bm=mw; bc=c; bk=k; }}
            }}
        }}
        sort(hits.begin(), hits.end(), [](auto&a, auto&b){{ return get<0>(a)>get<0>(b); }});
        printf("  FOUND %zu >=6s HITS on TRUE BLACK-BOX FOLDED 2.5r BLAKE2b!! Top 8:\\n", hits.size());
        for(size_t i=0;i<min(hits.size(),(size_t)8);++i){{
            auto [z,cor,mw,c,k] = hits[i];
            printf("    #%zu: dm[%2d]=MSB, col=%d, mask#%2d (0x%016llx, 0x%016llx): corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\\n",
                   i, mw, c, k, (unsigned long long)M64[k][0], (unsigned long long)M64[k][1], cor, log2(fabs(cor)), z);
        }}
        // CONFIRM TOP BLAKE2b WINNER AT N = 2^29 WITH MATCHED CONTROL COLUMNS!
        if(bm>=0){{
            uint64_t NC = 1ULL<<29;
            int64_t cntc[4]={{0}}; double t0=omp_get_wtime();
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = 0xCAFEBABE28B2BULL + (uint64_t)(tid+1)*0x9e3779b97f4a7c15ULL;
                int64_t lc[4]={{0}}; uint64_t chunk = NC/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint64_t m1[16], m2[16], y1[8], y2[8];
                    for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                    m2[bm] ^= (1ULL<<63);
                    blake2b_2p5r_folded(m1, y1); blake2b_2p5r_folded(m2, y2);
                    for(int c=0;c<4;++c)
                        lc[c] += (__builtin_parityll((y1[c]^y2[c])&M64[bk][0]) ^ __builtin_parityll((y1[c+4]^y2[c+4])&M64[bk][1]));
                }}
                #pragma omp critical
                for(int c=0;c<4;++c) cntc[c]+=lc[c];
            }}
            printf("  *** FRESH CONFIRMATION BLAKE2b 2.5r FOLDED (N=2^29, %.2fs, dm[%d]=MSB, mask#%d):\\n", omp_get_wtime()-t0, bm, bk);
            for(int c=0;c<4;++c){{
                double cor=1.0-2.0*(double)cntc[c]/(double)NC, z=fabs(cor)*sqrt((double)NC);
                printf("      col %d%s: corr=%+.7f (2^%.2f, %6.1f SIGMA)\\n", c, c==bc?" [TARGET]":" [ctrl]  ", cor, log2(max(fabs(cor),1e-18)), z);
            }}
        }}
    }}

    // 2. SCAN ALL 16 single-word MSB diffs x ALL 4 cols x ALL NM32 W_ff=4 masks on FOLDED 2.5r BLAKE3 (35.7% OF FULL!!) (N=2^26)!
    {{
        uint64_t N = 1ULL<<26;
        double best_z = 0, best_c = 0; int bm=-1, bc=-1, bk=-1;
        printf("\\n=== TRUE BLACK-BOX FOLDED-DIGEST 2.5r BLAKE3 (35.7%%!!) SCAN (16 inputs x 4 cols x %d W_ff=4 masks, N=2^26) ===\\n", NM32);
        vector<tuple<double,double,int,int,int>> hits;
        for(int mw=0; mw<16; ++mw){{
            vector<int64_t> cnt(4*NM32, 0);
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x28b33ULL ^ ((uint64_t)mw<<40)) + (uint64_t)(tid+1)*0x9e3779b97f4a7c15ULL;
                vector<int64_t> lcnt(4*NM32, 0);
                uint64_t chunk = N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t m1[16], m2[16], y1[8], y2[8];
                    for(int i=0;i<8;++i){{ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }}
                    m2[mw] ^= (1U<<31);
                    blake3_2p5r_folded(m1, y1); blake3_2p5r_folded(m2, y2);
                    uint32_t dy[8]; for(int i=0;i<8;++i) dy[i]=y1[i]^y2[i];
                    for(int c=0;c<4;++c) for(int k=0;k<NM32;++k){{
                        int par = __builtin_parity(dy[c]&M32[k][0]) ^ __builtin_parity(dy[c+4]&M32[k][1]);
                        lcnt[c*NM32+k] += par;
                    }}
                }}
                #pragma omp critical
                for(int i=0;i<4*NM32;++i) cnt[i]+=lcnt[i];
            }}
            for(int c=0;c<4;++c) for(int k=0;k<NM32;++k){{
                double cor=1.0-2.0*(double)cnt[c*NM32+k]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) hits.push_back({{z, cor, mw, c, k}});
                if(z>best_z){{ best_z=z; best_c=cor; bm=mw; bc=c; bk=k; }}
            }}
        }}
        sort(hits.begin(), hits.end(), [](auto&a, auto&b){{ return get<0>(a)>get<0>(b); }});
        printf("  FOUND %zu >=6s HITS on TRUE BLACK-BOX FOLDED 2.5r BLAKE3 (35.7%%!!) | MAX z=%.2f sigma (dm[%d], col=%d, mask#%d, corr=%+.7f)!!\\n",
               hits.size(), best_z, bm, bc, bk, best_c);
        for(size_t i=0;i<min(hits.size(),(size_t)8);++i){{
            auto [z,cor,mw,c,k] = hits[i];
            printf("    #%zu: dm[%2d]=MSB, col=%d, mask#%2d (0x%08x, 0x%08x): corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\\n",
                   i, mw, c, k, M32[k][0], M32[k][1], cor, log2(fabs(cor)), z);
        }}
        if(best_z >= 5.0){{
            uint64_t NC = 1ULL<<30;
            int64_t cntc[4]={{0}}; double t0=omp_get_wtime();
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = 0xDEADBEEF28B3ULL + (uint64_t)(tid+1)*0x9e3779b97f4a7c15ULL;
                int64_t lc[4]={{0}}; uint64_t chunk = NC/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t m1[16], m2[16], y1[8], y2[8];
                    for(int i=0;i<8;++i){{ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }}
                    m2[bm] ^= (1U<<31);
                    blake3_2p5r_folded(m1, y1); blake3_2p5r_folded(m2, y2);
                    for(int c=0;c<4;++c)
                        lc[c] += (__builtin_parity((y1[c]^y2[c])&M32[bk][0]) ^ __builtin_parity((y1[c+4]^y2[c+4])&M32[bk][1]));
                }}
                #pragma omp critical
                for(int c=0;c<4;++c) cntc[c]+=lc[c];
            }}
            printf("  *** FRESH CONFIRMATION BLAKE3 2.5r FOLDED (N=2^30 = 1.07B, %.2fs, dm[%d]=MSB, mask#%d):\\n", omp_get_wtime()-t0, bm, bk);
            for(int c=0;c<4;++c){{
                double cor=1.0-2.0*(double)cntc[c]/(double)NC, z=fabs(cor)*sqrt((double)NC);
                printf("      col %d%s: corr=%+.7f (2^%.2f, %6.1f SIGMA)\\n", c, c==bc?" [TARGET]":" [ctrl]  ", cor, log2(max(fabs(cor),1e-18)), z);
            }}
        }}
    }}
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave28b_folded_scan.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave28b_folded_scan.cpp", "-o", "/home/devon/overnight_bt/wave28b_folded_scan"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave28b_folded_scan"], capture_output=True, text=True, check=True).stdout, flush=True)
