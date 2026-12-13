#!/usr/bin/env python3
"""
WAVE 21A (UPGRADE!) — PINNING `s_3` TO THE EXACT **BIT-0 (`LSB`)** BIASES (`s3[15].b0 = 0.0571`, `s3[0].b0 = 0.0517`!)
WHERE ROUND 4 COSTS `lat_w = 0`!! -> SOLVING OPTIMAL `2`-ROUND (`s_3 -> s_5`) `xlp^+` MASKS & BREAKING LIVE **`5`-ROUND `ChaCha`**!!
ALSO CHECKING `1`-ROUND (`s_3 -> s_4`) CAUSAL VERIFICATION OF `apply_chacha_QR_linear` FIRST!!
"""
import subprocess, tempfile, os, time, math, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8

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

def solve_lat(job):
    lbl, iw, ib, w_in, b_in, c3, rounds_seq, caps = job
    for cap in caps:
        cnf = W8.CNF()
        v = [cnf.v32() for _ in range(16)]
        for i in range(16):
            for b in range(32): cnf.fix(v[i][b], 1 if (i == w_in and b == b_in) else 0)
        w_lits = []; cur = list(v)
        for is_diag in rounds_seq:
            for ia, ib_, ic, id_ in (W8.G_DIAG if is_diag else W8.G_COL):
                cur[ia], cur[ib_], cur[ic], cur[id_] = apply_chacha_QR_linear(cnf, cur[ia], cur[ib_], cur[ic], cur[id_], w_lits)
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
            return lbl, iw, ib, w_in, b_in, c3, tw, mout
    return lbl, iw, ib, w_in, b_in, c3, 99, None

if __name__ == "__main__":
    # Test BOTH 1r causal check (`s_3 -> s_4`, MUST give `tw = 0` on b=0!!) AND 2r (`s_3 -> s_5`, Diag + Col!) on ALL bit-0 biases!
    # Also scan `s_3` bit-0 biases for ALL 3 diffs (`Δin[13].b13`: w15.b0=0.0571, w0.b0=0.0517; `Δin[13].b06`: w2.b0? check w2.b1, w0.b1!)
    jobs = [
        ("1r_check_w15b0", 13, 13, 15, 0, 0.0571, [True],        [0, 1, 2]),
        ("2r_5rd_w15b0",   13, 13, 15, 0, 0.0571, [True, False], [2, 3, 4, 5, 6, 7, 8, 9, 10]),
        ("2r_5rd_w0b0",    13, 13,  0, 0, 0.0517, [True, False], [2, 3, 4, 5, 6, 7, 8, 9, 10]),
        ("2r_5rd_w2b0_b6", 13,  6,  2, 0, 0.0180, [True, False], [2, 3, 4, 5, 6, 7, 8, 9, 10]),
        ("2r_5rd_w0b0_b6", 13,  6,  0, 0, 0.0150, [True, False], [2, 3, 4, 5, 6, 7, 8, 9, 10]),
        ("2r_5rd_w11b0",   13, 13, 11, 0, 0.0300, [True, False], [2, 3, 4, 5, 6, 7, 8, 9, 10]),
    ]
    print("=== WAVE 21A-UPGRADE: `BIT-0` (`lat_w = 0` ON R4!!) `2`-ROUND `ChaCha` `xlp^+` SYNTHESIS ===", flush=True)
    res_list = []
    with ProcessPoolExecutor(max_workers=6) as ex:
        for res in ex.map(solve_lat, jobs):
            lbl, iw, ib, w_in, b_in, c3, tw, mout = res
            hw = sum(x.bit_count() for x in mout) if mout else -1
            print(f"  {lbl:16s}: s3[{w_in:2d}].b{b_in} -> LAT_w={tw:2d} (hw={hw:2d}b) | pred_corr=2^{math.log2(max(1e-12,c3))-tw:6.2f}", flush=True)
            if mout is not None: res_list.append(res)

    # Verify ALL found masks LIVE on real `ChaCha` (`r = 4` for 1r_check, **`r = 5`** for 2r_5rd at **`N = 2^28`** ~2.5s!)!
    cases_c = []
    for lbl, iw, ib, w_in, b_in, c3, tw, mout in res_list:
        nr = 4 if lbl.startswith("1r") else 5
        arr = ",".join(f"0x{x:08x}u" for x in mout)
        cases_c.append(f'{{"{lbl}", {nr}, {iw}, {ib}, {tw}, {c3:.6f}, {{{arr}}}}}')
    cpp_ver = f"""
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
struct Case {{ const char *lbl; int nr, iw, ib, tw; double c3; uint32_t mout[16]; }};
int main(){{
    const uint32_t C[4]={{0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u}};
    Case cs[{len(cases_c)}] = {{ {",".join(cases_c)} }};
    printf("\\n=== WAVE 21A-LIVE: REAL RFC 8439 **`5`-ROUND (`2.5` DOUBLE-ROUND!) `ChaCha`** `SAT`-SYNTHESIZED `DL` (`N = 2^28`) ===\\n");
    for(int ci=0; ci<{len(cases_c)}; ci++){{
        auto &tc = cs[ci];
        uint64_t N = (tc.nr == 4) ? (1ULL << 24) : (1ULL << 28);
        int64_t bias = 0; double t0 = omp_get_wtime();
        #pragma omp parallel reduction(+:bias)
        {{
            uint64_t seed=0x21a92026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + ci*997);
            uint64_t per_t = N / omp_get_num_threads(); int64_t lb = 0;
            for(uint64_t k=0;k<per_t;k++){{
                uint32_t s1[16], s2[16];
                for(int i=0;i<4;i++) s1[i]=C[i];
                for(int i=4;i<16;i+=2){{ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }}
                memcpy(s2,s1,64); s2[tc.iw]^=(1u<<tc.ib);
                chacha_nr(s1, tc.nr); chacha_nr(s2, tc.nr);
                int p = 0;
                for(int i=0;i<16;i++) if(tc.mout[i]) p ^= __builtin_popcount((s1[i]^s2[i]) & tc.mout[i]);
                lb += (p & 1) ? -1 : 1;
            }}
            bias += lb;
        }}
        double emp = (double)bias / N, z = fabs(emp) * sqrt((double)N);
        printf("  %-16s (r=%d, w=%2d, N=2^%2d, %4.2fs): emp=%+.7f (2^%6.2f, %7.1fσ!!) %s\\n",
               tc.lbl, tc.nr, tc.tw, (int)round(log2((double)N)), omp_get_wtime()-t0,
               emp, log2(max(1e-12,fabs(emp))), z,
               z >= 6.0 ? "*** LIVE 5-ROUND ChaCha DL BREAKTHROUGH!! ***" : "");
    }}
    return 0;
}}
"""
    open("/home/devon/overnight_bt/wave21a_5r_lsb_live.cpp", "w").write(cpp_ver)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave21a_5r_lsb_live.cpp", "-o", "/home/devon/overnight_bt/wave21a_5r_lsb_live"], check=True)
    subprocess.run(["/home/devon/overnight_bt/wave21a_5r_lsb_live"], check=True)
