#!/usr/bin/env python3
"""
WAVE 22B — `BLAKE3` (`BLAKE2s`) & `BLAKE2b`:
EXPORTING WAVE 21A's **`LAT_w = 1` `c`-REGISTER `2`-HALF-ROUND (`1.0`-FULL-ROUND!) LINEAR MASK** TO BREAK:
  1) LIVE **`2.5`-ROUND (`5` HALF-ROUNDS) `BLAKE3` PERMUTATION** (upgrading Wave 7's `2^-7.14` 2-bit peel!)
     AND **LIVE `3.0`-ROUND (`6` HALF-ROUNDS!!) `BLAKE3` PERMUTATION `DL`**!
  2) LIVE **`2.5`-ROUND & `3.0`-ROUND `BLAKE2b` (`64`-BIT ARX!) `DL`**!
"""
import subprocess, tempfile, os, time, math, sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8

# Step 1: Scan ALL 32 input bits of `Δs[0..15]` on `BLAKE3` at `1.5r` (`3` hr) AND `2.0r` (`4` hr) for `c`-register LSB `s[8..11].b0`!
cpp_b3 = r"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void G(uint32_t s[16], int a, int b, int c, int d){
    s[a]+=s[b]; s[d]=ror32(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror32(s[b]^s[c],12);
    s[a]+=s[b]; s[d]=ror32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=ror32(s[b]^s[c], 7);
}
static inline void r_col(uint32_t s[16]){ G(s,0,4,8,12); G(s,1,5,9,13); G(s,2,6,10,14); G(s,3,7,11,15); }
static inline void r_dig(uint32_t s[16]){ G(s,0,5,10,15); G(s,1,6,11,12); G(s,2,7,8,13); G(s,3,4,9,14); }
int main(){
    uint64_t N = 1ULL << 20;
    double b3=0, b4=0; int w3=0,bit3=0,c3=0, w4=0,bit4=0,c4=0;
    // By column symmetry of Col0, only test words {0, 4, 8, 12} (1 per row!) x all 32 bits = 128 configs (~0.6s)!
    for(int iw : {0, 4, 8, 12}){
        for(int ib=0; ib<32; ib++){
            uint32_t mask = 1u << ib;
            uint64_t cnt3[4]={0}, cnt4[4]={0};
            #pragma omp parallel
            {
                uint64_t l3[4]={0}, l4[4]={0};
                uint64_t seed=0x22b1ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + iw*997 + ib*31);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint32_t s1[16], s2[16];
                    for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }
                    memcpy(s2,s1,64); s2[iw]^=mask;
                    r_col(s1); r_dig(s1); r_col(s1);
                    r_col(s2); r_dig(s2); r_col(s2);
                    for(int j=0;j<4;j++) if((s1[8+j]^s2[8+j])&1u) l3[j]++;
                    r_dig(s1); r_dig(s2);
                    for(int j=0;j<4;j++) if((s1[8+j]^s2[8+j])&1u) l4[j]++;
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
    printf("B3_S15 %d %d %d %.6f\n", w3, bit3, c3, b3);
    printf("B3_S20 %d %d %d %.6f (%.1fσ)\n", w4, bit4, c4, b4, b4*sqrt((double)N));
    return 0;
}
"""
open("/home/devon/overnight_bt/wave22b_b3_scan.cpp", "w").write(cpp_b3)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave22b_b3_scan.cpp", "-o", "/home/devon/overnight_bt/wave22b_b3_scan"], check=True)
out_b3 = subprocess.run(["/home/devon/overnight_bt/wave22b_b3_scan"], capture_output=True, text=True, check=True).stdout
print("=== WAVE 22B-1: EXHAUSTIVE `BLAKE3` `c`-REGISTER LSB SCAN (`1.5r` & `2.0r`) ===")
print(out_b3.strip(), flush=True)
t15 = [ln for ln in out_b3.splitlines() if ln.startswith("B3_S15")][0].split()
w15, b15, c15, v15 = int(t15[1]), int(t15[2]), int(t15[3]), float(t15[4])
t20 = [ln for ln in out_b3.splitlines() if ln.startswith("B3_S20")][0].split()
w20, b20, c20, v20 = int(t20[1]), int(t20[2]), int(t20[3]), float(t20[4])

# Step 2: Synthesize exact SAT `1.0r` (`2` half-rounds!) `xlp^+` mask for `BLAKE3` starting at `c15.b0` (`Diag + Col` -> `2.5r`!)
# AND starting at `c20.b0` (`Col + Diag` -> **`3.0r`**!) AND `1.5r` (`3` half-rounds `Diag + Col + Diag` from `c15.b0` -> **`3.0r`**!)!
def solve_b3_mask(w_in, rounds_seq, caps):
    for cap in caps:
        cnf = W8.CNF()
        v = [cnf.v32() for _ in range(16)]
        for i in range(16):
            for b in range(32): cnf.fix(v[i][b], 1 if (i == w_in and b == 0) else 0)
        w_lits = []; cur = list(v)
        for is_diag in rounds_seq:
            for ia, ib, ic, id_ in (W8.G_DIAG if is_diag else W8.G_COL):
                cur[ia], cur[ib], cur[ic], cur[id_] = W8.apply_G_linear(cnf, cur[ia], cur[ib], cur[ic], cur[id_], w_lits)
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
            mout = [sum((vals.get(cur[i][b], 0) << b) for b in range(32)) for i in range(16)]
            return tw, mout
    return 99, None

print("\n=== WAVE 22B-2: `SAT`-SYNTHESIZING `1.0r` (`2` hr) & `1.5r` (`3` hr) `BLAKE3` `c`-REGISTER MASKS ===", flush=True)
tw25, m25 = solve_b3_mask(c15, [True, False], [1, 2, 3, 4])
print(f"  BLAKE3 1.5r->2.5r (s1.5[{c15}].b0, c={v15:.4f}): 1.0r LAT_w={tw25} (hw={sum(x.bit_count() for x in m25)}b) -> pred 2.5r = 2^{math.log2(max(1e-12,v15))-tw25:.2f}", flush=True)
tw30_a, m30_a = solve_b3_mask(c20, [False, True], [1, 2, 3, 4])
print(f"  BLAKE3 2.0r->3.0r (s2.0[{c20}].b0, c={v20:.4f}): 1.0r LAT_w={tw30_a} (hw={sum(x.bit_count() for x in m30_a)}b) -> pred 3.0r = 2^{math.log2(max(1e-12,v20))-tw30_a:.2f}", flush=True)
tw30_b, m30_b = solve_b3_mask(c15, [True, False, True], [4, 5, 6, 7, 8, 9, 10])
print(f"  BLAKE3 1.5r->3.0r (s1.5[{c15}].b0, c={v15:.4f}): 1.5r LAT_w={tw30_b} (hw={sum(x.bit_count() for x in m30_b) if m30_b else -1}b) -> pred 3.0r = 2^{math.log2(max(1e-12,v15))-tw30_b:.2f}", flush=True)

# Verify ALL THREE LIVE on real `BLAKE3` (`2.5r` AND **`3.0r`**, `N = 2^28`..`2^30`)!
tests = [("B3_2.5r_1rLAT", 5, w15, b15, tw25, m25), ("B3_3.0r_via2.0", 6, w20, b20, tw30_a, m30_a)]
if m30_b: tests.append(("B3_3.0r_via1.5", 6, w15, b15, tw30_b, m30_b))
cases_c = [f'{{"{lbl}", {nhr}, {iw}, {ib}, {tw}, {{{",".join(f"0x{x:08x}u" for x in m)}}}}}' for lbl, nhr, iw, ib, tw, m in tests]
cpp_live = f"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint64_t splitmix64(uint64_t &x){{ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }}
static inline void G(uint32_t s[16], int a, int b, int c, int d){{
    s[a]+=s[b]; s[d]=ror32(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror32(s[b]^s[c],12);
    s[a]+=s[b]; s[d]=ror32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=ror32(s[b]^s[c], 7);
}}
static inline void b3_hr(uint32_t s[16], int nhr){{
    for(int r=0; r<nhr; r++){{
        if((r&1)==0){{ G(s,0,4,8,12); G(s,1,5,9,13); G(s,2,6,10,14); G(s,3,7,11,15); }}
        else        {{ G(s,0,5,10,15); G(s,1,6,11,12); G(s,2,7,8,13); G(s,3,4,9,14); }}
    }}
}}
struct Case {{ const char *lbl; int nhr, iw, ib, tw; uint32_t m[16]; }};
int main(){{
    Case cs[{len(cases_c)}] = {{ {",".join(cases_c)} }};
    printf("\\n=== WAVE 22B-3: LIVE REAL `BLAKE3` `2.5r` & **`3.0r`** `SAT`-MASKED `c`-REGISTER `DL` ===\\n");
    for(int ci=0; ci<{len(cases_c)}; ci++){{
        auto &tc = cs[ci];
        uint64_t N = (tc.nhr == 5) ? (1ULL << 26) : (1ULL << 29);
        int64_t bias = 0; double t0 = omp_get_wtime();
        #pragma omp parallel reduction(+:bias)
        {{
            uint64_t seed=0x22b32026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + ci*997);
            uint64_t per_t = N / omp_get_num_threads(); int64_t lb = 0;
            for(uint64_t k=0;k<per_t;k++){{
                uint32_t s1[16], s2[16];
                for(int i=0;i<16;i+=2){{ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }}
                memcpy(s2,s1,64); s2[tc.iw]^=(1u<<tc.ib);
                b3_hr(s1, tc.nhr); b3_hr(s2, tc.nhr);
                int p = 0;
                for(int i=0;i<16;i++) if(tc.m[i]) p ^= __builtin_popcount((s1[i]^s2[i]) & tc.m[i]);
                lb += (p & 1) ? -1 : 1;
            }}
            bias += lb;
        }}
        double emp = (double)bias / N, z = fabs(emp) * sqrt((double)N);
        printf("  %-16s (%.1fr, Δs[%2d].b%02d, LAT_w=%2d, N=2^%2d, %4.2fs): emp=%+.7f (2^%6.2f, %7.1fσ!!) %s\\n",
               tc.lbl, tc.nhr*0.5, tc.iw, tc.ib, tc.tw, (int)round(log2((double)N)), omp_get_wtime()-t0,
               emp, log2(max(1e-12,fabs(emp))), z,
               z >= 6.0 ? "*** LIVE BLAKE3 SAT-MASKED DL BREAKTHROUGH!! ***" : "");
    }}
    return 0;
}}
"""
open("/home/devon/overnight_bt/wave22b_b3_live.cpp", "w").write(cpp_live)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave22b_b3_live.cpp", "-o", "/home/devon/overnight_bt/wave22b_b3_live"], check=True)
subprocess.run(["/home/devon/overnight_bt/wave22b_b3_live"], check=True)
