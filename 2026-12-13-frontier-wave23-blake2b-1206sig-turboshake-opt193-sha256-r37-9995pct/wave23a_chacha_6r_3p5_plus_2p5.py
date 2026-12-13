#!/usr/bin/env python3
"""
WAVE 23A — `ChaCha` (RFC 8439): **`3.5r + 2.5r` HUNT FOR LIVE `6`-ROUND (`3.0` DOUBLE-ROUND!!) `ChaCha` `DL`!!**
  1) Scan ALL 128 public `(counter, nonce)` single-bit inputs on `s_3.5` (after Col0, Dig0, Col1, FIRST HALF of Dig1:
     `a+=b; d=rol(d^a,16); c+=d; b=rol(b^c,12)`) measuring ALL 16 LSBs `s_3.5[0..15].b0`!
  2) Feed `kissat` the exact `2.5`-round `ChaCha` `xlp^+` linear propagation (`SECOND HALF of Dig1` + `Col2` + `Dig2`)
     starting from the top `s_3.5` LSB biases (`a1[0], b1[0], c1[0], d1[0]`)!
     NOTE: Starting from `c1[0]` in `s_3.5`, SECOND HALF of Dig1 maps `c1[0] -> c2[0] ^ d2[0]` (`LAT_w = 0`, 2 LSBs!!)!
  3) Verify the optimal `6`-round `SAT`-synthesized linear mask LIVE on real RFC 8439 **`6`-round `ChaCha` (`N = 2^30`)**!!
"""
import subprocess, tempfile, os, time, math, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8

# Step 1: C++ all-128-bit scan of `s_3.5[0..15].b0` (N = 2^21/bit, ~1.5s)!
cpp_s35 = r"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void QR_h1(uint32_t s[16], int a, int b, int c, int d){ s[a]+=s[b]; s[d]=rol32(s[d]^s[a],16); s[c]+=s[d]; s[b]=rol32(s[b]^s[c],12); }
static inline void QR_h2(uint32_t s[16], int a, int b, int c, int d){ s[a]+=s[b]; s[d]=rol32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=rol32(s[b]^s[c], 7); }
static inline void QR(uint32_t s[16], int a, int b, int c, int d){ QR_h1(s,a,b,c,d); QR_h2(s,a,b,c,d); }
static inline void r_col(uint32_t s[16]){ QR(s,0,4,8,12); QR(s,1,5,9,13); QR(s,2,6,10,14); QR(s,3,7,11,15); }
static inline void r_dig(uint32_t s[16]){ QR(s,0,5,10,15); QR(s,1,6,11,12); QR(s,2,7,8,13); QR(s,3,4,9,14); }
static inline void r_dig_h1(uint32_t s[16]){ QR_h1(s,0,5,10,15); QR_h1(s,1,6,11,12); QR_h1(s,2,7,8,13); QR_h1(s,3,4,9,14); }
int main(){
    const uint32_t C[4]={0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u};
    uint64_t N = 1ULL << 21;
    // Track best across ALL 4 register types (a:0..3, b:4..7, c:8..11, d:12..15)!
    vector<tuple<double,int,int,int>> top[4];
    for(int iw=12; iw<16; iw++){
        for(int ib=0; ib<32; ib++){
            uint32_t mask = 1u << ib; uint64_t cnt[16]={0};
            #pragma omp parallel
            {
                uint64_t lc[16]={0};
                uint64_t seed=0x23a1ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + iw*997 + ib*31);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint32_t s1[16], s2[16];
                    for(int i=0;i<4;i++) s1[i]=C[i];
                    for(int i=4;i<16;i+=2){ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }
                    memcpy(s2,s1,64); s2[iw]^=mask;
                    r_col(s1); r_dig(s1); r_col(s1); r_dig_h1(s1);
                    r_col(s2); r_dig(s2); r_col(s2); r_dig_h1(s2);
                    for(int w=0;w<16;w++) if((s1[w]^s2[w])&1u) lc[w]++;
                }
                #pragma omp critical
                for(int w=0;w<16;w++) cnt[w]+=lc[w];
            }
            for(int w=0;w<16;w++){
                double v = fabs(1.0 - 2.0*(double)cnt[w]/N);
                if(v >= 0.005) top[w/4].push_back({v, iw, ib, w});
            }
        }
    }
    const char *rnm[4] = {"A(0..3)", "B(4..7)", "C(8..11)", "D(12..15)"};
    for(int r=0; r<4; r++){
        sort(top[r].rbegin(), top[r].rend());
        if(!top[r].empty()){
            auto [v, iw, ib, w] = top[r][0];
            printf("BEST_S35_%d %s %d %d %d %.6f (%.1fσ)\n", r, rnm[r], iw, ib, w, v, v*sqrt((double)N));
        }
    }
    return 0;
}
"""
open("/home/devon/overnight_bt/wave23a_s35_scan.cpp", "w").write(cpp_s35)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave23a_s35_scan.cpp", "-o", "/home/devon/overnight_bt/wave23a_s35_scan"], check=True)
out_s35 = subprocess.run(["/home/devon/overnight_bt/wave23a_s35_scan"], capture_output=True, text=True, check=True).stdout
print("=== WAVE 23A-1: EXHAUSTIVE ALL-128-BIT `s_3.5` LSB SCAN (`a, b, c, d` ROWS!) ===")
print(out_s35.strip(), flush=True)

def rol32_vars(w, r): return [w[(i - r) & 31] for i in range(32)]
def apply_QR_h2_linear(cnf, ma1, mb1, mc1, md1, w_lits):
    # Second half of ChaCha QR: `a2 = a1 + b1; d2 = rol(d1 ^ a2, 8); c2 = c1 + d2; b2 = rol(b1 ^ c2, 7)`!
    mb1_add5 = cnf.v32(); mb1_xor8 = cnf.xor32(mb1, mb1_add5)
    ma2_raw = cnf.v32(); cnf.xlp_add(ma1, mb1_add5, ma2_raw, w_lits)
    ma2 = cnf.xor32(ma2_raw, md1)
    md2_raw = rol32_vars(md1, 8)
    md2_add7 = cnf.v32(); md2 = cnf.xor32(md2_raw, md2_add7)
    mc2_raw = cnf.v32(); cnf.xlp_add(mc1, md2_add7, mc2_raw, w_lits)
    mc2 = cnf.xor32(mc2_raw, mb1_xor8)
    mb2 = rol32_vars(mb1_xor8, 7)
    return ma2, mb2, mc2, md2

def apply_QR_full_linear(cnf, ma, mb, mc, md, w_lits):
    mb_add1 = cnf.v32(); mb_xor4 = cnf.xor32(mb, mb_add1)
    ma1 = cnf.v32(); cnf.xlp_add(ma, mb_add1, ma1, w_lits)
    ma1_to_add5 = cnf.xor32(ma1, md)
    md1 = rol32_vars(md, 16)
    md1_add3 = cnf.v32(); md1_xor6 = cnf.xor32(md1, md1_add3)
    mc1 = cnf.v32(); cnf.xlp_add(mc, md1_add3, mc1, w_lits)
    mc1_to_add7 = cnf.xor32(mc1, mb_xor4)
    mb1 = rol32_vars(mb_xor4, 12)
    return apply_QR_h2_linear(cnf, ma1_to_add5, mb1, mc1_to_add7, md1_xor6, w_lits)

def solve_2p5r(job):
    lbl, iw, ib, w_in, c35, caps = job
    for cap in caps:
        cnf = W8.CNF()
        v = [cnf.v32() for _ in range(16)]
        for i in range(16):
            for b in range(32): cnf.fix(v[i][b], 1 if (i == w_in and b == 0) else 0)
        w_lits = []; cur = list(v)
        # 2.5 rounds: SECOND HALF of Dig1 (`r=3.5 -> 4`), then FULL Col2 (`r=4 -> 5`), then FULL Dig2 (`r=5 -> 6`)!
        for ia, ib_, ic, id_ in W8.G_DIAG:
            cur[ia], cur[ib_], cur[ic], cur[id_] = apply_QR_h2_linear(cnf, cur[ia], cur[ib_], cur[ic], cur[id_], w_lits)
        for is_diag in (False, True):
            for ia, ib_, ic, id_ in (W8.G_DIAG if is_diag else W8.G_COL):
                cur[ia], cur[ib_], cur[ic], cur[id_] = apply_QR_full_linear(cnf, cur[ia], cur[ib_], cur[ic], cur[id_], w_lits)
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
            return lbl, iw, ib, w_in, c35, tw, mout
    return lbl, iw, ib, w_in, c35, 99, None

if __name__ == "__main__":
    jobs = []
    for ln in out_s35.splitlines():
        toks = ln.split()
        if toks[0].startswith("BEST_S35_"):
            jobs.append((toks[1], int(toks[2]), int(toks[3]), int(toks[4]), float(toks[5]), [2, 3, 4, 5, 6, 7, 8, 9, 10]))
    print("\n=== WAVE 23A-2: `SAT`-SYNTHESIZING OPTIMAL `2.5`-ROUND (`s_3.5 -> s_6`) `ChaCha` `xlp^+` MASKS ===", flush=True)
    found = []
    with ProcessPoolExecutor(max_workers=4) as ex:
        for res in ex.map(solve_2p5r, jobs):
            lbl, iw, ib, w_in, c35, tw, mout = res
            hw = sum(x.bit_count() for x in mout) if mout else -1
            print(f"  {lbl:10s} Δin[{iw}].b{ib:02d}->s3.5[{w_in:2d}].b0 (c35={c35:.4f}): 2.5r LAT_w={tw:2d} (hw={hw:3d}b) | pred 6r=2^{math.log2(max(1e-12,c35))-tw:6.2f}", flush=True)
            if mout is not None: found.append(res)
    if found:
        cases_c = [f'{{"{lbl}", {iw}, {ib}, {w_in}, {tw}, {c35:.6f}, {{{",".join(f"0x{x:08x}u" for x in mout)}}}}}'
                   for lbl, iw, ib, w_in, c35, tw, mout in found]
        cpp_6r = f"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){{ return (x<<n)|(x>>(32-n)); }}
static inline uint64_t splitmix64(uint64_t &x){{ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }}
static inline void QR(uint32_t s[16], int a, int b, int c, int d){{
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a],16); s[c]+=s[d]; s[b]=rol32(s[b]^s[c],12);
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=rol32(s[b]^s[c], 7);
}}
static inline void chacha6(uint32_t s[16]){{
    for(int r=0; r<6; r++){{
        if((r&1)==0){{ QR(s,0,4,8,12); QR(s,1,5,9,13); QR(s,2,6,10,14); QR(s,3,7,11,15); }}
        else        {{ QR(s,0,5,10,15); QR(s,1,6,11,12); QR(s,2,7,8,13); QR(s,3,4,9,14); }}
    }}
}}
struct Case {{ const char *lbl; int iw, ib, win, tw; double c35; uint32_t m[16]; }};
int main(){{
    const uint32_t C[4]={{0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u}};
    Case cs[{len(cases_c)}] = {{ {",".join(cases_c)} }};
    printf("\\n=== WAVE 23A-3: LIVE REAL RFC 8439 **`6`-ROUND (`3.0` DOUBLE-ROUND!!)** `ChaCha` `DL` (`N = 2^30`) ===\\n");
    uint64_t N = 1ULL << 30;
    for(int ci=0; ci<{len(cases_c)}; ci++){{
        auto &tc = cs[ci];
        int64_t bias = 0; double t0 = omp_get_wtime();
        #pragma omp parallel reduction(+:bias)
        {{
            uint64_t seed=0x23a32026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + ci*997);
            uint64_t per_t = N / omp_get_num_threads(); int64_t lb = 0;
            for(uint64_t k=0;k<per_t;k++){{
                uint32_t s1[16], s2[16];
                for(int i=0;i<4;i++) s1[i]=C[i];
                for(int i=4;i<16;i+=2){{ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }}
                memcpy(s2,s1,64); s2[tc.iw]^=(1u<<tc.ib);
                chacha6(s1); chacha6(s2);
                int p = 0;
                for(int i=0;i<16;i++) if(tc.m[i]) p ^= __builtin_popcount((s1[i]^s2[i]) & tc.m[i]);
                lb += (p & 1) ? -1 : 1;
            }}
            bias += lb;
        }}
        double emp = (double)bias / N, z = fabs(emp) * sqrt((double)N);
        printf("  %-10s (r=6, Δin[%2d].b%02d, LAT_w=%2d, N=2^30, %4.2fs): emp=%+.7f (2^%6.2f, %7.1fσ!!) %s\\n",
               tc.lbl, tc.iw, tc.ib, tc.tw, omp_get_wtime()-t0, emp, log2(max(1e-12,fabs(emp))), z,
               z >= 6.0 ? "*** LIVE 6-ROUND ChaCha DL BREAKTHROUGH!! ***" : "");
    }}
    return 0;
}}
"""
        open("/home/devon/overnight_bt/wave23a_chacha_6r_live.cpp", "w").write(cpp_6r)
        subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave23a_chacha_6r_live.cpp", "-o", "/home/devon/overnight_bt/wave23a_chacha_6r_live"], check=True)
        subprocess.run(["/home/devon/overnight_bt/wave23a_chacha_6r_live"], check=True)
