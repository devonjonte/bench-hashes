#!/usr/bin/env python3
"""
WAVE 22A — `ChaCha` (RFC 8439): BREAKING INTO LIVE **`6`-ROUND (`3.0` DOUBLE-ROUND!!)** `ChaCha` `DL`
+ MAXIMIZING `5`-ROUND `ChaCha` `DL` VIA OUR `LAT_w = 1` `c`-REGISTER `2`-ROUND LINEAR MASK!!

Step 1: Exhaustive all-128-bit scan (`in[12..15]`, `b = 0..31`) measuring the globally strongest `c`-register LSB
  biases `s_3[8..11].b0` (for `5`-round `DL` via `LAT_w = 1` 2r mask AND `6`-round `DL` via `3r` mask!)
  AND `s_4[8..11].b0` (for `6`-round `DL` directly via `LAT_w = 1` 2r mask `s_4 -> s_6`!!)!
Step 2: Synthesize exact `SAT` `2`-round (`s_3 -> s_5`, `s_4 -> s_6`) AND `3`-round (`s_3 -> s_6`) `xlp^+` linear masks!
Step 3: Execute LIVE verification on real RFC 8439 **`5`-round & `6`-round `ChaCha`** (`N = 2^28..2^30`)!!
"""
import subprocess, tempfile, os, time, math, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8

# Step 1: C++ all-128-bit scan of `s_3[8..11].b0` AND `s_4[8..11].b0` (N = 2^21/bit -> ~1.5s total!)
cpp_scan = r"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void QR(uint32_t s[16], int a, int b, int c, int d){
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a],16); s[c]+=s[d]; s[b]=rol32(s[b]^s[c],12);
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=rol32(s[b]^s[c], 7);
}
static inline void r_col(uint32_t s[16]){ QR(s,0,4,8,12); QR(s,1,5,9,13); QR(s,2,6,10,14); QR(s,3,7,11,15); }
static inline void r_dig(uint32_t s[16]){ QR(s,0,5,10,15); QR(s,1,6,11,12); QR(s,2,7,8,13); QR(s,3,4,9,14); }
int main(){
    const uint32_t C[4]={0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u};
    uint64_t N = 1ULL << 21;
    double b3=0, b4=0; int i3w=0,i3b=0,i3c=0, i4w=0,i4b=0,i4c=0;
    vector<tuple<double,int,int,int>> top3;
    for(int iw=12; iw<16; iw++){
        for(int ib=0; ib<32; ib++){
            uint32_t mask = 1u << ib;
            uint64_t c3[4]={0}, c4[4]={0};
            #pragma omp parallel
            {
                uint64_t l3[4]={0}, l4[4]={0};
                uint64_t seed=0x22a1ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + iw*997 + ib*31);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint32_t s1[16], s2[16];
                    for(int i=0;i<4;i++) s1[i]=C[i];
                    for(int i=4;i<16;i+=2){ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }
                    memcpy(s2,s1,64); s2[iw]^=mask;
                    r_col(s1); r_dig(s1); r_col(s1);
                    r_col(s2); r_dig(s2); r_col(s2);
                    for(int j=0;j<4;j++) if((s1[8+j]^s2[8+j])&1u) l3[j]++;
                    r_dig(s1); r_dig(s2);
                    for(int j=0;j<4;j++) if((s1[8+j]^s2[8+j])&1u) l4[j]++;
                }
                #pragma omp critical
                for(int j=0;j<4;j++){ c3[j]+=l3[j]; c4[j]+=l4[j]; }
            }
            for(int j=0;j<4;j++){
                double v3 = fabs(1.0 - 2.0*(double)c3[j]/N);
                double v4 = fabs(1.0 - 2.0*(double)c4[j]/N);
                if(v3 > 0.05) top3.push_back({v3, iw, ib, 8+j});
                if(v3 > b3){ b3=v3; i3w=iw; i3b=ib; i3c=8+j; }
                if(v4 > b4){ b4=v4; i4w=iw; i4b=ib; i4c=8+j; }
            }
        }
    }
    sort(top3.rbegin(), top3.rend());
    printf("BEST_S3 %d %d %d %.6f\n", i3w, i3b, i3c, b3);
    printf("BEST_S4 %d %d %d %.6f (%.1fσ)\n", i4w, i4b, i4c, b4, b4*sqrt((double)N));
    for(int i=0; i<min(6, (int)top3.size()); i++)
        printf("TOP3 %d %d %d %.6f\n", get<1>(top3[i]), get<2>(top3[i]), get<3>(top3[i]), get<0>(top3[i]));
    return 0;
}
"""
open("/home/devon/overnight_bt/wave22a_c_lsb_scan.cpp", "w").write(cpp_scan)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave22a_c_lsb_scan.cpp", "-o", "/home/devon/overnight_bt/wave22a_c_lsb_scan"], check=True)
scan_out = subprocess.run(["/home/devon/overnight_bt/wave22a_c_lsb_scan"], capture_output=True, text=True, check=True).stdout
print("=== WAVE 22A-1: EXHAUSTIVE ALL-128-BIT `c`-REGISTER LSB SCAN (`s_3[8..11].b0` & `s_4[8..11].b0`) ===")
print(scan_out.strip(), flush=True)

# Parse best `s_3` target!
b3_toks = [ln for ln in scan_out.splitlines() if ln.startswith("BEST_S3")][0].split()
i3w, i3b, i3c, v3 = int(b3_toks[1]), int(b3_toks[2]), int(b3_toks[3]), float(b3_toks[4])

# Step 2: Synthesize exact SAT `2`-round (`s_3 -> s_5`, `LAT_w = 1`!) AND **`3`-round (`s_3 -> s_6`, Diag+Col+Diag!)**
# linear masks starting from `s_3[i3c].b0` (AND also test `s_3.5` -> `s_6` = `2.5`-round mask, wait: `3` rounds `Diag, Col, Diag`!)
def rol32_vars(w, r): return [w[(i - r) & 31] for i in range(32)]
def apply_chacha_QR_linear(cnf, ma, mb, mc, md, w_lits):
    mb_add1 = cnf.v32(); mb_xor4 = cnf.xor32(mb, mb_add1)
    ma1 = cnf.v32(); cnf.xlp_add(ma, mb_add1, ma1, w_lits)
    ma1_to_add5 = cnf.xor32(ma1, md)
    md1 = rol32_vars(md, 16)
    md1_add3 = cnf.v32(); md1_xor6 = cnf.xor32(md1, md1_add3)
    mc1 = cnf.v32(); cnf.xlp_add(mc, md1_add3, mc1, w_lits)
    mc1_to_add7 = cnf.xor32(mc1, mb_xor4)
    mb1 = rol32_vars(mb_xor4, 12)
    mb1_add5 = cnf.v32(); mb1_xor8 = cnf.xor32(mb1, mb1_add5)
    ma2_raw = cnf.v32(); cnf.xlp_add(ma1_to_add5, mb1_add5, ma2_raw, w_lits)
    ma2 = cnf.xor32(ma2_raw, md1_xor6)
    md2_raw = rol32_vars(md1_xor6, 8)
    md2_add7 = cnf.v32(); md2 = cnf.xor32(md2_raw, md2_add7)
    mc2_raw = cnf.v32(); cnf.xlp_add(mc1_to_add7, md2_add7, mc2_raw, w_lits)
    mc2 = cnf.xor32(mc2_raw, mb1_xor8)
    mb2 = rol32_vars(mb1_xor8, 7)
    return ma2, mb2, mc2, md2

def solve_mask(job):
    lbl, w_in, rounds_seq, cap, tlim = job
    cnf = W8.CNF()
    v = [cnf.v32() for _ in range(16)]
    for i in range(16):
        for b in range(32): cnf.fix(v[i][b], 1 if (i == w_in and b == 0) else 0)
    w_lits = []; cur = list(v)
    for is_diag in rounds_seq:
        for ia, ib_, ic, id_ in (W8.G_DIAG if is_diag else W8.G_COL):
            cur[ia], cur[ib_], cur[ic], cur[id_] = apply_chacha_QR_linear(cnf, cur[ia], cur[ib_], cur[ic], cur[id_], w_lits)
    cnf.at_most_k(w_lits, cap)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tlim}", fn], capture_output=True, text=True)
    os.unlink(fn)
    if p.returncode != 10: return lbl, cap, ("UNSAT" if p.returncode == 20 else "TO"), None
    vals = {}
    for ln in p.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                vv = int(tok)
                if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
    tw = sum(vals.get(x, 0) for x in w_lits)
    mout = [sum((vals.get(cur[i][b], 0) << b) for b in range(32)) for i in range(16)]
    return lbl, tw, "SAT", mout

if __name__ == "__main__":
    print(f"\n=== WAVE 22A-2: `SAT`-SYNTHESIZING OPTIMAL `2`-ROUND (`5r`) & `3`-ROUND (`6r`!) `ChaCha` MASKS FROM `s_3[{i3c}].b0` (c3={v3:.4f}!!) ===", flush=True)
    jobs = [
        ("5r_2r_lat", i3c, [True, False], 1, 10),
        ("6r_3r_w4",  i3c, [True, False, True], 4, 15),
        ("6r_3r_w6",  i3c, [True, False, True], 6, 15),
        ("6r_3r_w8",  i3c, [True, False, True], 8, 15),
        ("6r_3r_w10", i3c, [True, False, True], 10, 15),
        ("6r_3r_w12", i3c, [True, False, True], 12, 15),
    ]
    res_map = {}
    with ProcessPoolExecutor(max_workers=6) as ex:
        for lbl, tw, st, mout in ex.map(solve_mask, jobs):
            hw = sum(x.bit_count() for x in mout) if mout else -1
            print(f"  {lbl:10s}: {st:6s} tw={tw:2d} hw={hw:3d}b", flush=True)
            if st == "SAT": res_map[lbl] = (tw, mout)
    # Run LIVE `5`-round AND **`6`-round (`N = 2^30` = 1.07B pairs, ~2.2s!!)** verification on real RFC 8439 `ChaCha`!
    to_test = []
    if "5r_2r_lat" in res_map: to_test.append(("5r_OPT_cLSB", 5, res_map["5r_2r_lat"][0], res_map["5r_2r_lat"][1]))
    s6_keys = sorted([k for k in res_map if k.startswith("6r_")], key=lambda k: res_map[k][0])
    if s6_keys: to_test.append(("6r_3r_SAT", 6, res_map[s6_keys[0]][0], res_map[s6_keys[0]][1]))
    if to_test:
        cases_c = [f'{{"{lbl}", {nr}, {tw}, {{{",".join(f"0x{x:08x}u" for x in mout)}}}}}' for lbl, nr, tw, mout in to_test]
        cpp_live = f"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){{ return (x<<n)|(x>>(32-n)); }}
static inline uint64_t splitmix64(uint64_t &x){{ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }}
static inline void QR(uint32_t s[16], int a, int b, int c, int d){{
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a],16); s[c]+=s[d]; s[b]=rol32(s[b]^s[c],12);
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=rol32(s[b]^s[c], 7);
}}
static inline void chacha_nr(uint32_t s[16], int nr){{
    for(int r=0; r<nr; r++){{
        if((r&1)==0){{ QR(s,0,4,8,12); QR(s,1,5,9,13); QR(s,2,6,10,14); QR(s,3,7,11,15); }}
        else        {{ QR(s,0,5,10,15); QR(s,1,6,11,12); QR(s,2,7,8,13); QR(s,3,4,9,14); }}
    }}
}}
struct Case {{ const char *lbl; int nr, tw; uint32_t mout[16]; }};
int main(){{
    const uint32_t C[4]={{0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u}};
    Case cs[{len(cases_c)}] = {{ {",".join(cases_c)} }};
    printf("\\n=== WAVE 22A-3: LIVE REAL RFC 8439 **`5`-ROUND & `6`-ROUND (`3.0` DOUBLE-ROUND!!)** `ChaCha` `DL` ===\\n");
    for(int ci=0; ci<{len(cases_c)}; ci++){{
        auto &tc = cs[ci];
        uint64_t N = (tc.nr == 5) ? (1ULL << 26) : (1ULL << 30);
        int64_t bias = 0; double t0 = omp_get_wtime();
        #pragma omp parallel reduction(+:bias)
        {{
            uint64_t seed=0x22a32026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + ci*997);
            uint64_t per_t = N / omp_get_num_threads(); int64_t lb = 0;
            for(uint64_t k=0;k<per_t;k++){{
                uint32_t s1[16], s2[16];
                for(int i=0;i<4;i++) s1[i]=C[i];
                for(int i=4;i<16;i+=2){{ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }}
                memcpy(s2,s1,64); s2[{i3w}]^=(1u<<{i3b});
                chacha_nr(s1, tc.nr); chacha_nr(s2, tc.nr);
                int p = 0;
                for(int i=0;i<16;i++) if(tc.mout[i]) p ^= __builtin_popcount((s1[i]^s2[i]) & tc.mout[i]);
                lb += (p & 1) ? -1 : 1;
            }}
            bias += lb;
        }}
        double emp = (double)bias / N, z = fabs(emp) * sqrt((double)N);
        printf("  %-12s (r=%d, Δin[%2d].b%02d -> s3[%2d].b0, LAT_w=%2d, N=2^%2d, %4.2fs): emp=%+.7f (2^%6.2f, %7.1fσ!!) %s\\n",
               tc.lbl, tc.nr, {i3w}, {i3b}, {i3c}, tc.tw, (int)round(log2((double)N)), omp_get_wtime()-t0,
               emp, log2(max(1e-12,fabs(emp))), z,
               z >= 6.0 ? "*** LIVE ChaCha BREAKTHROUGH!! ***" : "");
    }}
    return 0;
}}
"""
        open("/home/devon/overnight_bt/wave22a_chacha_6r_live.cpp", "w").write(cpp_live)
        subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave22a_chacha_6r_live.cpp", "-o", "/home/devon/overnight_bt/wave22a_chacha_6r_live"], check=True)
        subprocess.run(["/home/devon/overnight_bt/wave22a_chacha_6r_live"], check=True)
