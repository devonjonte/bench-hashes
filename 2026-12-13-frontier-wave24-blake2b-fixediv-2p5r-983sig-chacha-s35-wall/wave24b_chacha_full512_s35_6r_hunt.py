#!/usr/bin/env python3
"""
WAVE 24B — `ChaCha` (RFC 8439): FULL-`512`-BIT `s_3.5` SCAN (ALL 32 BITS x 16 WORDS!) + `2.5`-ROUND `SAT` `xlp^+`
HUNTING LIVE **`6`-ROUND (`3.0` DOUBLE-ROUND!!) `ChaCha` `DL`**!!
"""
import subprocess, tempfile, os, time, math, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8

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
    int tests[4][2] = {{13,6},{13,13},{15,13},{12,31}};
    uint64_t N = 1ULL << 23;
    vector<tuple<double,int,int,int,int>> top;
    for(int ti=0; ti<4; ti++){
        int iw=tests[ti][0], ib=tests[ti][1];
        uint64_t cnt[512]={0};
        #pragma omp parallel
        {
            uint64_t lc[512]={0};
            uint64_t seed=0x24b1ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + ti*997);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint32_t s1[16], s2[16];
                for(int i=0;i<4;i++) s1[i]=C[i];
                for(int i=4;i<16;i+=2){ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }
                memcpy(s2,s1,64); s2[iw]^=(1u<<ib);
                r_col(s1); r_dig(s1); r_col(s1); r_dig_h1(s1);
                r_col(s2); r_dig(s2); r_col(s2); r_dig_h1(s2);
                for(int w=0;w<16;w++){ uint32_t d=s1[w]^s2[w]; while(d){ lc[32*w+__builtin_ctz(d)]++; d&=d-1; } }
            }
            #pragma omp critical
            for(int i=0;i<512;i++) cnt[i]+=lc[i];
        }
        for(int i=0;i<512;i++){
            double v = fabs(1.0 - 2.0*(double)cnt[i]/N);
            if(v*sqrt((double)N) >= 6.0) top.push_back({v, iw, ib, i/32, i%32});
        }
    }
    sort(top.rbegin(), top.rend());
    printf("FOUND %zu >=6σ bits in s_3.5!\n", top.size());
    for(int i=0; i<min(8, (int)top.size()); i++){
        auto [v, iw, ib, w, b] = top[i];
        printf("PEAK %d %d %d %d %.6f (%.1fσ)\n", iw, ib, w, b, v, v*sqrt((double)N));
    }
    return 0;
}
"""
open("/home/devon/overnight_bt/wave24b_s35_512.cpp", "w").write(cpp_s35)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave24b_s35_512.cpp", "-o", "/home/devon/overnight_bt/wave24b_s35_512"], check=True)
out_s35 = subprocess.run(["/home/devon/overnight_bt/wave24b_s35_512"], capture_output=True, text=True, check=True).stdout
print("=== WAVE 24B-1: FULL-512-BIT `s_3.5` PEAK SCAN ON `ChaCha` ===")
print(out_s35.strip(), flush=True)

def rol32_vars(w, r): return [w[(i - r) & 31] for i in range(32)]
def apply_QR_h2_linear(cnf, ma1, mb1, mc1, md1, w_lits):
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
    iw, ib, w_in, b_in, c35 = job
    for cap in (4, 6, 8, 10):
        cnf = W8.CNF(); v = [cnf.v32() for _ in range(16)]
        for i in range(16):
            for b in range(32): cnf.fix(v[i][b], 1 if (i == w_in and b == b_in) else 0)
        w_lits = []; cur = list(v)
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
            return iw, ib, w_in, b_in, c35, tw, mout
    return iw, ib, w_in, b_in, c35, 99, None

if __name__ == "__main__":
    peaks = []
    for ln in out_s35.splitlines():
        if ln.startswith("PEAK "):
            t = ln.split()
            peaks.append((int(t[1]), int(t[2]), int(t[3]), int(t[4]), float(t[5])))
    if peaks:
        print("\n=== WAVE 24B-2: `SAT` `2.5`-ROUND (`s_3.5 -> s_6`) LINEAR MASKS FROM TOP `s_3.5` PEAKS ===", flush=True)
        with ProcessPoolExecutor(max_workers=len(peaks)) as ex:
            for iw, ib, wi, bi, c35, tw, mout in ex.map(solve_2p5r, peaks[:6]):
                hw = sum(x.bit_count() for x in mout) if mout else -1
                print(f"  Δin[{iw}].b{ib:02d} -> s3.5[{wi:2d}].b{bi:02d} (c={c35:.4f}): 2.5r LAT_w={tw:2d} (hw={hw:3d}b) -> pred 6r DL=2^{math.log2(max(1e-12,c35))-2*tw:6.2f}", flush=True)
