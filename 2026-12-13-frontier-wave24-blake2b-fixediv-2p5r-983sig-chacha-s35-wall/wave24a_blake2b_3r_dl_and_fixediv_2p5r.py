#!/usr/bin/env python3
"""
WAVE 24A — `BLAKE2b` (`64`-BIT ARX, `(32, 24, 16, 63)`):
  1) Hunting LIVE **`3.0`-ROUND (`6` HALF-ROUNDS!!)** `1,024`-bit `BLAKE2b` `DL` directly from our Wave 23B
     `Δs[8].b63 -> s_1.5[10].b0` (`c = 0.5895 = 2^-0.76`!!) + `3`-half-round (`1.5r`: Diag + Col + Diag) `64`-bit `SAT` `xlp^+`!
  2) Testing our `LAT_w = 1` `c`-register `1.0`-round linear mask on **REAL FIXED-IV RFC 7693 `BLAKE2b` AT `2.5r`**
     (with REAL random messages `m`, scanning `Δm[w] = 1ULL << b` for `1.5r` `c`-register LSBs `s_1.5[8..11].b0` first!)!
"""
import subprocess, tempfile, os, time, math
from concurrent.futures import ProcessPoolExecutor

G_COL = [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)]
G_DIG = [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]

class CNF64:
    def __init__(self): self.nv = 0; self.cl = []
    def v(self): self.nv += 1; return self.nv
    def v64(self): return [self.v() for _ in range(64)]
    def fix(self, lit, val): self.cl.append((lit,) if val else (-lit,))
    def xor2(self, a, b):
        o = self.v(); self.cl.extend([(-a,-b,-o),(a,b,-o),(a,-b,o),(-a,b,o)]); return o
    def xor64(self, a, b): return [self.xor2(a[i], b[i]) for i in range(64)]
    def ror64(self, a, r): return [a[(i + r) & 63] for i in range(64)]
    def xlp_add(self, ma, mb, mc, w_lits):
        z = [self.v() for _ in range(65)]
        self.fix(z[64], 0)
        for i in range(63, -1, -1):
            zi1, ai, bi, ci, zi = z[i+1], ma[i], mb[i], mc[i], z[i]
            self.cl.extend([(zi1,-ai,bi),(zi1,ai,-bi),(zi1,-bi,ci),(zi1,bi,-ci)])
            for vz1 in (0,1):
                for va in (0,1):
                    for vb in (0,1):
                        for vc in (0,1):
                            vz = (vz1 ^ va ^ vb ^ vc) ^ 1
                            self.cl.append(((-zi1 if vz1 else zi1), (-ai if va else ai), (-bi if vb else bi), (-ci if vc else ci), (-zi if vz else zi)))
        w_lits.extend(z[1:64])
    def at_most_k(self, lits, k):
        n = len(lits)
        if k >= n: return
        if k == 0:
            for x in lits: self.cl.append((-x,))
            return
        s = [[self.v() for _ in range(k)] for _ in range(n)]
        self.cl.append((-lits[0], s[0][0]))
        for j in range(1, k): self.cl.append((-s[0][j],))
        for i in range(1, n):
            self.cl.append((-lits[i], s[i][0])); self.cl.append((-s[i-1][0], s[i][0]))
            for j in range(1, k):
                self.cl.append((-lits[i], -s[i-1][j-1], s[i][j])); self.cl.append((-s[i-1][j], s[i][j]))
            self.cl.append((-lits[i], -s[i-1][k-1]))

def apply_B2B_G_lin(cnf, ma, mb, mc, md, w_lits):
    mb_add1 = cnf.v64(); mb_xor4 = cnf.xor64(mb, mb_add1)
    ma1 = cnf.v64(); cnf.xlp_add(ma, mb_add1, ma1, w_lits)
    ma1_to_add5 = cnf.xor64(ma1, md)
    md1 = cnf.ror64(md, 32)
    md1_add3 = cnf.v64(); md1_xor6 = cnf.xor64(md1, md1_add3)
    mc1 = cnf.v64(); cnf.xlp_add(mc, md1_add3, mc1, w_lits)
    mc1_to_add7 = cnf.xor64(mc1, mb_xor4)
    mb1 = cnf.ror64(mb_xor4, 24)
    mb1_add5 = cnf.v64(); mb1_xor8 = cnf.xor64(mb1, mb1_add5)
    ma2_raw = cnf.v64(); cnf.xlp_add(ma1_to_add5, mb1_add5, ma2_raw, w_lits)
    ma2 = cnf.xor64(ma2_raw, md1_xor6)
    md2_raw = cnf.ror64(md1_xor6, 16)
    md2_add7 = cnf.v64(); md2 = cnf.xor64(md2_raw, md2_add7)
    mc2_raw = cnf.v64(); cnf.xlp_add(mc1_to_add7, md2_add7, mc2_raw, w_lits)
    mc2 = cnf.xor64(mc2_raw, mb1_xor8)
    mb2 = cnf.ror64(mb1_xor8, 63)
    return ma2, mb2, mc2, md2

def solve_b2b_3hr(cap):
    cnf = CNF64(); v = [cnf.v64() for _ in range(16)]
    for i in range(16):
        for b in range(64): cnf.fix(v[i][b], 1 if (i == 10 and b == 0) else 0)
    w_lits = []; cur = list(v)
    for is_diag in (True, False, True): # 3 half-rounds (`1.5r`: Dig1 + Col2 + Dig2 -> `3.0r` total!)
        for ia, ib, ic, id_ in (G_DIG if is_diag else G_COL):
            cur[ia], cur[ib], cur[ic], cur[id_] = apply_B2B_G_lin(cnf, cur[ia], cur[ib], cur[ic], cur[id_], w_lits)
    cnf.at_most_k(w_lits, cap)
    t0 = time.time()
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=18", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    if p.returncode != 10: return cap, ("UNSAT" if p.returncode==20 else "TO"), dt, None, None
    vals = {}
    for ln in p.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                vv = int(tok)
                if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
    tw = sum(vals.get(x, 0) for x in w_lits)
    mout = [sum((vals.get(cur[i][b], 0) << b) for b in range(64)) for i in range(16)]
    return cap, "SAT", dt, tw, mout

if __name__ == "__main__":
    print("=== WAVE 24A-1: `64`-BIT `BLAKE2b` `3`-HALF-ROUND (`1.5r -> 3.0r`!) `SAT` `xlp^+` FROM `s_1.5[10].b0` (c=0.5895!!) ===", flush=True)
    best = None
    with ProcessPoolExecutor(max_workers=8) as ex:
        for cap, st, dt, tw, mout in ex.map(solve_b2b_3hr, [3, 4, 5, 6, 7, 8, 9, 10]):
            hw = sum(x.bit_count() for x in mout) if mout else -1
            print(f"  cap<={cap:2d}: {st:6s} ({dt:5.2f}s) tw={tw} hw={hw}b", flush=True)
            if st == "SAT" and (best is None or tw < best[0]): best = (tw, mout)

    # Run LIVE `3.0r` `BLAKE2b` permutation verification if SAT (AND ALSO test REAL FIXED-IV `2.5r` `BLAKE2b` with random `m`!)!
    # Also quickly solve `1.0r` (`2` hr) `LAT_w = 1` mask for `s_1.5[10].b0` to test on REAL FIXED-IV `2.5r` `BLAKE2b`!
    cnf1 = CNF64(); v1 = [cnf1.v64() for _ in range(16)]
    for i in range(16):
        for b in range(64): cnf1.fix(v1[i][b], 1 if (i == 10 and b == 0) else 0)
    wl1 = []; c1 = list(v1)
    for is_diag in (True, False):
        for ia, ib, ic, id_ in (G_DIG if is_diag else G_COL):
            c1[ia], c1[ib], c1[ic], c1[id_] = apply_B2B_G_lin(cnf1, c1[ia], c1[ib], c1[ic], c1[id_], wl1)
    cnf1.at_most_k(wl1, 1)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf1.nv} {len(cnf1.cl)}\n")
        for cl in cnf1.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=5", fn], capture_output=True, text=True)
    os.unlink(fn)
    vals = {}
    for ln in p.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                vv = int(tok)
                if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
    m25_1r = [sum((vals.get(c1[i][b], 0) << b) for b in range(64)) for i in range(16)]

    m30_arr = ",".join(f"0x{x:016x}ULL" for x in (best[1] if best else [0]*16))
    m25_arr = ",".join(f"0x{x:016x}ULL" for x in m25_1r)
    cpp = f"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint64_t B2B_IV[8] = {{0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL}};
static const uint8_t SIG[3][16] = {{{{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}},{{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3}},{{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}}}};
static inline uint64_t ror64(uint64_t x, int n){{ return (x>>n)|(x<<(64-n)); }}
static inline uint64_t splitmix64(uint64_t &x){{ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }}
static inline void G(uint64_t s[16], int a, int b, int c, int d, uint64_t mx, uint64_t my){{
    s[a]+=s[b]+mx; s[d]=ror64(s[d]^s[a],32); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],24);
    s[a]+=s[b]+my; s[d]=ror64(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],63);
}}
static inline void b2b_hr_m(uint64_t v[16], const uint64_t m[16], int nhr){{
    for(int hr=0; hr<nhr; hr++){{
        const uint8_t *s = SIG[hr/2];
        if((hr&1)==0){{ G(v,0,4,8,12,m[s[0]],m[s[1]]); G(v,1,5,9,13,m[s[2]],m[s[3]]); G(v,2,6,10,14,m[s[4]],m[s[5]]); G(v,3,7,11,15,m[s[6]],m[s[7]]); }}
        else         {{ G(v,0,5,10,15,m[s[8]],m[s[9]]); G(v,1,6,11,12,m[s[10]],m[s[11]]); G(v,2,7,8,13,m[s[12]],m[s[13]]); G(v,3,4,9,14,m[s[14]],m[s[15]]); }}
    }}
}}
int main(){{
    const uint64_t M30[16] = {{{m30_arr}}};
    const uint64_t M25[16] = {{{m25_arr}}};
    // 1. LIVE 3.0r BLAKE2b PERMUTATION (if best found!)
    if({1 if best else 0}){{
        uint64_t N = 1ULL << 30; int64_t bias = 0; double t0 = omp_get_wtime();
        #pragma omp parallel reduction(+:bias)
        {{
            uint64_t seed=0x24a12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
            uint64_t per_t = N / omp_get_num_threads(); int64_t lb = 0; uint64_t zm[16]={{0}};
            for(uint64_t k=0;k<per_t;k++){{
                uint64_t s1[16], s2[16]; for(int i=0;i<16;i++) s1[i]=splitmix64(seed);
                memcpy(s2,s1,128); s2[8]^=(1ULL<<63);
                b2b_hr_m(s1, zm, 6); b2b_hr_m(s2, zm, 6);
                int p=0; for(int i=0;i<16;i++) if(M30[i]) p^=__builtin_popcountll((s1[i]^s2[i])&M30[i]);
                lb += (p&1)?-1:1;
            }}
            bias += lb;
        }}
        double emp = (double)bias / N, z = fabs(emp)*sqrt((double)N);
        printf("=== WAVE 24A-2: LIVE FULL `3.0r` (`6` HR) `BLAKE2b` `DL` (tw={best[0] if best else -1}, N=2^30, %.2fs): emp=%+.7f (2^%6.2f, %7.1fσ!!) %s ===\\n",
               omp_get_wtime()-t0, emp, log2(max(1e-12,fabs(emp))), z, z>=6.0 ? "*** LIVE 3.0r BLAKE2b DL!! ***" : "");
    }}
    // 2. LIVE REAL FIXED-IV RFC 7693 `BLAKE2b` `2.5r` (testing `Δm[w] = MSB` across ALL 16 message words on internal state `v` with M25!)
    printf("=== WAVE 24A-3: LIVE REAL FIXED-IV RFC 7693 `BLAKE2b` `2.5r` (`LAT_w=1` `20`-BIT MASK, N=2^25/word) ===\\n");
    uint64_t N2 = 1ULL << 25;
    for(int mw=0; mw<16; mw++){{
        int64_t bias = 0;
        #pragma omp parallel reduction(+:bias)
        {{
            uint64_t seed=0x24a22026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + mw*997);
            uint64_t per_t = N2 / omp_get_num_threads(); int64_t lb = 0;
            for(uint64_t k=0;k<per_t;k++){{
                uint64_t m1[16], m2[16]; for(int i=0;i<16;i++) m1[i]=splitmix64(seed);
                memcpy(m2,m1,128); m2[mw]^=(1ULL<<63);
                uint64_t v1[16], v2[16];
                for(int i=0;i<8;i++){{ v1[i]=B2B_IV[i]; v1[i+8]=B2B_IV[i]; }}
                v1[0]^=0x01010040ULL; v1[12]^=128ULL; v1[14]=~v1[14];
                memcpy(v2,v1,128);
                b2b_hr_m(v1, m1, 5); b2b_hr_m(v2, m2, 5);
                int p=0; for(int i=0;i<16;i++) if(M25[i]) p^=__builtin_popcountll((v1[i]^v2[i])&M25[i]);
                lb += (p&1)?-1:1;
            }}
            bias += lb;
        }}
        double emp = (double)bias / N2, z = fabs(emp)*sqrt((double)N2);
        if(z >= 5.0 || mw == 15)
            printf("  FIXED-IV BLAKE2b 2.5r Δm[%2d]=MSB: emp=%+.7f (2^%6.2f, %7.1fσ!!) %s\\n",
                   mw, emp, log2(max(1e-12,fabs(emp))), z, z>=6.0 ? "*** LIVE 2.5r FIXED-IV BLAKE2b DL!! ***" : "");
    }}
    return 0;
}}
"""
    open("/home/devon/overnight_bt/wave24a_b2b_live.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave24a_b2b_live.cpp", "-o", "/home/devon/overnight_bt/wave24a_b2b_live"], check=True)
    subprocess.run(["/home/devon/overnight_bt/wave24a_b2b_live"], check=True)
