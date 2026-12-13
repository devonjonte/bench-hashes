#!/usr/bin/env python3
"""
WAVE 23B — `BLAKE2b` (`64`-BIT ARX, `(32, 24, 16, 63)`):
EXPORTING WAVE 21A/22B's `LAT_w = 1` `c`-REGISTER `1.0`-ROUND (`2`-HALF-ROUND!) LINEAR MASK TO `64`-BIT `BLAKE2b`!!
Tests our Universal `32`-Bit vs `64`-Bit Sparse-Diffusion Law prediction:
  - Does `64`-bit `BLAKE2b` `2.5r` strongly beat `32`-bit `BLAKE3`'s `19.8σ` (`2^-8.69`)?
  - Does `64`-bit `BLAKE2b` break LIVE into **`3.0r` (`6` half-rounds!) `DL`**?!
"""
import subprocess, tempfile, os, time, math

# Step 1: C++ all-64-bit scan of `BLAKE2b` `s_1.5[8..11].b0` & `s_2.0[8..11].b0` (words {0, 4, 8, 12} x 64 bits = 256 configs, ~1.2s)!
cpp_scan = r"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void G(uint64_t s[16], int a, int b, int c, int d){
    s[a]+=s[b]; s[d]=ror64(s[d]^s[a],32); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],24);
    s[a]+=s[b]; s[d]=ror64(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],63);
}
static inline void r_col(uint64_t s[16]){ G(s,0,4,8,12); G(s,1,5,9,13); G(s,2,6,10,14); G(s,3,7,11,15); }
static inline void r_dig(uint64_t s[16]){ G(s,0,5,10,15); G(s,1,6,11,12); G(s,2,7,8,13); G(s,3,4,9,14); }
int main(){
    uint64_t N = 1ULL << 20;
    double b3=0, b4=0; int w3=0,bit3=0,c3=0, w4=0,bit4=0,c4=0;
    for(int iw : {0, 4, 8, 12}){
        for(int ib=0; ib<64; ib++){
            uint64_t mask = 1ULL << ib;
            uint64_t cnt3[4]={0}, cnt4[4]={0};
            #pragma omp parallel
            {
                uint64_t l3[4]={0}, l4[4]={0};
                uint64_t seed=0x23b1ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + iw*997 + ib*31);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint64_t s1[16], s2[16];
                    for(int i=0;i<16;i++) s1[i]=splitmix64(seed);
                    memcpy(s2,s1,128); s2[iw]^=mask;
                    r_col(s1); r_dig(s1); r_col(s1);
                    r_col(s2); r_dig(s2); r_col(s2);
                    for(int j=0;j<4;j++) if((s1[8+j]^s2[8+j])&1ULL) l3[j]++;
                    r_dig(s1); r_dig(s2);
                    for(int j=0;j<4;j++) if((s1[8+j]^s2[8+j])&1ULL) l4[j]++;
                }
                #pragma omp critical
                for(int j=0;j<4;j++){ cnt3[j]+=l3[j]; cnt4[j]+=l4[j]; }
            }
            for(int j=0;j<4;j++){
                double v3=fabs(1.0-2.0*(double)cnt3[j]/N), v4=fabs(1.0-2.0*(double)cnt4[j]/N);
                if(v3>b3){b3=v3;w3=iw;bit3=ib;c3=8+j;}
                if(v4>b4){b4=v4;w4=iw;bit4=ib;c4=8+j;}
            }
        }
    }
    printf("B2B_S15 %d %d %d %.6f\n", w3, bit3, c3, b3);
    printf("B2B_S20 %d %d %d %.6f (%.1fσ)\n", w4, bit4, c4, b4, b4*sqrt((double)N));
    return 0;
}
"""
open("/home/devon/overnight_bt/wave23b_b2b_scan.cpp", "w").write(cpp_scan)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave23b_b2b_scan.cpp", "-o", "/home/devon/overnight_bt/wave23b_b2b_scan"], check=True)
out_b2 = subprocess.run(["/home/devon/overnight_bt/wave23b_b2b_scan"], capture_output=True, text=True, check=True).stdout
print("=== WAVE 23B-1: EXHAUSTIVE ALL-64-BIT `BLAKE2b` `c`-REGISTER LSB SCAN (`1.5r` & `2.0r`) ===")
print(out_b2.strip(), flush=True)
t15 = [ln for ln in out_b2.splitlines() if ln.startswith("B2B_S15")][0].split()
w15, b15, c15, v15 = int(t15[1]), int(t15[2]), int(t15[3]), float(t15[4])
t20 = [ln for ln in out_b2.splitlines() if ln.startswith("B2B_S20")][0].split()
w20, b20, c20, v20 = int(t20[1]), int(t20[2]), int(t20[3]), float(t20[4])

# Step 2: Exact 64-bit `BLAKE2b` Wallén `xlp^+` SAT solver for `1.0r` (`2` half-rounds!) from `c15.b0` & `c20.b0`!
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
        # Exact Wallén 64-bit linear addition automaton (same 2-state MSB->LSB recurrence as Wave 7B/8A!):
        z = [self.v() for _ in range(65)]
        self.fix(z[64], 0)
        for i in range(63, -1, -1):
            # Transition `(z[i+1], ma[i], mb[i], mc[i]) -> z[i]`:
            # Valid iff `(z[i+1]==0 => ma[i]==mb[i]==mc[i])` AND `z[i] = z[i+1] ^ ma[i] ^ mb[i] ^ mc[i]`!
            zi1, ai, bi, ci, zi = z[i+1], ma[i], mb[i], mc[i], z[i]
            # If zi1 == 0: ai == bi == ci (forbid (0, a, b, c) where not all equal!):
            self.cl.extend([(zi1,-ai,bi),(zi1,ai,-bi),(zi1,-bi,ci),(zi1,bi,-ci)])
            # `zi == zi1 ^ ai ^ bi ^ ci`:
            for vz1 in (0,1):
                for va in (0,1):
                    for vb in (0,1):
                        for vc in (0,1):
                            vz = (vz1 ^ va ^ vb ^ vc) ^ 1
                            self.cl.append(((-zi1 if vz1 else zi1), (-ai if va else ai), (-bi if vb else bi), (-ci if vc else ci), (-zi if vz else zi)))
        w_lits.extend(z[:64]) # weight = sum_{i=0..63} z[i] (Wait: check z[0]! At i=0, z[1] is carry-in weight -> wait: Wallén weight is `sum_{i=1..63} z[i]`!! In wave8a `w_lits.extend(z[1:32])` -> here `z[1:64]`!!)
        w_lits.pop(len(w_lits)-64) # remove z[0] so exact weight = sum(z[1..63])!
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

def solve_b2b_1r(w_in, rounds_seq, caps):
    for cap in caps:
        cnf = CNF64(); v = [cnf.v64() for _ in range(16)]
        for i in range(16):
            for b in range(64): cnf.fix(v[i][b], 1 if (i == w_in and b == 0) else 0)
        w_lits = []; cur = list(v)
        for is_diag in rounds_seq:
            for ia, ib, ic, id_ in (G_DIG if is_diag else G_COL):
                cur[ia], cur[ib], cur[ic], cur[id_] = apply_B2B_G_lin(cnf, cur[ia], cur[ib], cur[ic], cur[id_], w_lits)
        cnf.at_most_k(w_lits, cap)
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
            fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=10", fn], capture_output=True, text=True)
        os.unlink(fn)
        if p.returncode == 10:
            vals = {}
            for ln in p.stdout.splitlines():
                if ln.startswith("v "):
                    for tok in ln.split()[1:]:
                        vv = int(tok)
                        if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
            tw = sum(vals.get(x, 0) for x in w_lits)
            mout = [sum((vals.get(cur[i][b], 0) << b) for b in range(64)) for i in range(16)]
            return tw, mout
    return 99, None

print("\n=== WAVE 23B-2: `SAT`-SYNTHESIZING `64`-BIT `BLAKE2b` `1.0r` (`2` hr) `LAT_w = 1` `c`-REGISTER MASKS ===", flush=True)
tw25, m25 = solve_b2b_1r(c15, [True, False], [1, 2, 3])
print(f"  BLAKE2b 1.5r->2.5r (s1.5[{c15}].b0, c={v15:.4f}): 1.0r LAT_w={tw25} (hw={sum(x.bit_count() for x in m25)}b) -> pred 2.5r = 2^{math.log2(max(1e-12,v15))-tw25:.2f}", flush=True)
tw30, m30 = solve_b2b_1r(c20, [False, True], [1, 2, 3])
print(f"  BLAKE2b 2.0r->3.0r (s2.0[{c20}].b0, c={v20:.4f}): 1.0r LAT_w={tw30} (hw={sum(x.bit_count() for x in m30)}b) -> pred 3.0r = 2^{math.log2(max(1e-12,v20))-tw30:.2f}", flush=True)

cases_c = [
    f'{{"B2B_2.5r_1rLAT", 5, {w15}, {b15}, {tw25}, {{{",".join(f"0x{x:016x}ULL" for x in m25)}}}}}',
    f'{{"B2B_3.0r_1rLAT", 6, {w20}, {b20}, {tw30}, {{{",".join(f"0x{x:016x}ULL" for x in m30)}}}}}',
]
cpp_live = f"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint64_t ror64(uint64_t x, int n){{ return (x>>n)|(x<<(64-n)); }}
static inline uint64_t splitmix64(uint64_t &x){{ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }}
static inline void G(uint64_t s[16], int a, int b, int c, int d){{
    s[a]+=s[b]; s[d]=ror64(s[d]^s[a],32); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],24);
    s[a]+=s[b]; s[d]=ror64(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],63);
}}
static inline void b2b_hr(uint64_t s[16], int nhr){{
    for(int r=0; r<nhr; r++){{
        if((r&1)==0){{ G(s,0,4,8,12); G(s,1,5,9,13); G(s,2,6,10,14); G(s,3,7,11,15); }}
        else        {{ G(s,0,5,10,15); G(s,1,6,11,12); G(s,2,7,8,13); G(s,3,4,9,14); }}
    }}
}}
struct Case {{ const char *lbl; int nhr, iw, ib, tw; uint64_t m[16]; }};
int main(){{
    Case cs[2] = {{ {",".join(cases_c)} }};
    printf("\\n=== WAVE 23B-3: LIVE REAL `64`-BIT `BLAKE2b` `2.5r` & **`3.0r`** `SAT`-MASKED `DL` ===\\n");
    for(int ci=0; ci<2; ci++){{
        auto &tc = cs[ci];
        uint64_t N = (tc.nhr == 5) ? (1ULL << 26) : (1ULL << 29);
        int64_t bias = 0; double t0 = omp_get_wtime();
        #pragma omp parallel reduction(+:bias)
        {{
            uint64_t seed=0x23b32026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + ci*997);
            uint64_t per_t = N / omp_get_num_threads(); int64_t lb = 0;
            for(uint64_t k=0;k<per_t;k++){{
                uint64_t s1[16], s2[16];
                for(int i=0;i<16;i++) s1[i]=splitmix64(seed);
                memcpy(s2,s1,128); s2[tc.iw]^=(1ULL<<tc.ib);
                b2b_hr(s1, tc.nhr); b2b_hr(s2, tc.nhr);
                int p = 0;
                for(int i=0;i<16;i++) if(tc.m[i]) p ^= __builtin_popcountll((s1[i]^s2[i]) & tc.m[i]);
                lb += (p & 1) ? -1 : 1;
            }}
            bias += lb;
        }}
        double emp = (double)bias / N, z = fabs(emp) * sqrt((double)N);
        printf("  %-16s (%.1fr, Δs[%2d].b%02d, LAT_w=%2d, N=2^%2d, %4.2fs): emp=%+.7f (2^%6.2f, %7.1fσ!!) %s\\n",
               tc.lbl, tc.nhr*0.5, tc.iw, tc.ib, tc.tw, (int)round(log2((double)N)), omp_get_wtime()-t0,
               emp, log2(max(1e-12,fabs(emp))), z,
               z >= 6.0 ? "*** LIVE BLAKE2b SAT-MASKED DL BREAKTHROUGH!! ***" : "");
    }}
    return 0;
}}
"""
open("/home/devon/overnight_bt/wave23b_b2b_live.cpp", "w").write(cpp_live)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave23b_b2b_live.cpp", "-o", "/home/devon/overnight_bt/wave23b_b2b_live"], check=True)
subprocess.run(["/home/devon/overnight_bt/wave23b_b2b_live"], check=True)
