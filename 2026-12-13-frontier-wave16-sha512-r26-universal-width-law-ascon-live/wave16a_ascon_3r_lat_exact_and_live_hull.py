#!/usr/bin/env python3
"""
WAVE 16A — `H5` (NIST `Ascon-p`):
  1) Pinpoint exact `R = 3` `LAT` minimum (`cap = 24, 26, 28, 30`) on full 320-bit `Ascon-p`.
  2) Extract BOTH the exact `2r` (`w = 8`, single-trail `|corr| = 2^-4`) and exact `3r` optimal linear masks `(alpha_in, beta_out)`!
  3) Measure their LIVE empirical correlation on real 320-bit `Ascon-p` (`N = 2^28` for `2r`, `N = 2^32` for `3r`, C++ OpenMP!)
     to measure `Ascon-p`'s exact linear-hull amplification/cancellation ratio vs `BLAKE3`'s `1.3333x`!
"""
import subprocess, tempfile, os, time, math, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/devon/overnight_bt")
import wave15c_ascon_exact_ddt_vs_lat_sat as W15C

def solve_lat_with_masks(job):
    nr, cap, tlim = job
    cnf = W15C.CNF(); W = 64
    X = [[[cnf.v() for _ in range(W)] for _ in range(5)] for _ in range(nr)]
    Y = [[[cnf.v() for _ in range(W)] for _ in range(5)] for _ in range(nr)]
    cnf.cl.append(tuple(X[0][row][0] for row in range(5)))
    for r in range(nr - 1):
        for row in range(5):
            r1, r2 = W15C.SROT[row]
            for z in range(W):
                cnf.xor3(X[r+1][row][z], X[r+1][row][(z-r1)%W], X[r+1][row][(z-r2)%W], Y[r][row][z])
    w_lits = []
    for r in range(nr):
        for z in range(W):
            vs = [X[r][row][z] for row in range(5)] + [Y[r][row][z] for row in range(5)]
            act = cnf.v(); u4 = cnf.v()
            for lit in vs[:5]: cnf.cl.append((-lit, act))
            cnf.cl.append((-act,) + tuple(vs[:5]))
            for seed, mask in W15C.CL_LAT_VAL:
                cnf.cl.append(tuple((-vs[i] if (seed>>i)&1 else vs[i]) for i in range(10) if (mask>>i)&1))
            for seed, mask in W15C.CL_LAT_W4:
                cnf.cl.append(tuple((-vs[i] if (seed>>i)&1 else vs[i]) for i in range(10) if (mask>>i)&1) + (u4,))
            w_lits.extend([act, u4])
    cnf.at_most_k(w_lits, cap // 2)
    t0 = time.time()
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tlim}", fn], capture_output=True, text=True)
    os.unlink(fn)
    st = "SAT" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    if st != "SAT": return nr, cap, st, time.time() - t0, None, None, None
    vals = {}
    for ln in p.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                vv = int(tok)
                if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
    tw = 0
    for r in range(nr):
        for z in range(W):
            a = sum((vals.get(X[r][row][z],0)<<row) for row in range(5))
            b = sum((vals.get(Y[r][row][z],0)<<row) for row in range(5))
            tw += W15C.lat_w[a][b]
    # Note: in our model, round `r` is S-box `X[r] -> Y[r]` followed by linear layer `Σ` (for `r < nr-1`),
    # so `nr` S-box layers = `nr` rounds WITHOUT the final linear layer `Σ` on round `nr-1` (which is linear & trivial to fold!).
    ain = [sum((vals.get(X[0][row][z],0)<<z) for z in range(W)) for row in range(5)]
    bout = [sum((vals.get(Y[nr-1][row][z],0)<<z) for z in range(W)) for row in range(5)]
    return nr, cap, st, time.time() - t0, tw, ain, bout

if __name__ == "__main__":
    print("=== WAVE 16A-1: PINPOINTING EXACT FULL-320b `Ascon-p` `R=3` `LAT` MINIMUM ===", flush=True)
    jobs = [(2, 8, 10), (3, 24, 25), (3, 26, 25), (3, 28, 25), (3, 30, 15)]
    res = {}
    with ProcessPoolExecutor(max_workers=5) as ex:
        for nr, cap, st, dt, tw, ain, bout in ex.map(solve_lat_with_masks, jobs):
            print(f"  Ascon-p LAT R={nr} cap<={cap:2d}: {st:6s} ({dt:5.2f}s) tw={tw}", flush=True)
            if st == "SAT": res[(nr, cap)] = (tw, ain, bout)
    # Pick best 2r and best 3r masks and verify LIVE on real 320-bit `Ascon-p` in C++ OpenMP!
    best2 = res[(2, 8)]
    best3_key = min(k for k in res if k[0] == 3)
    best3 = res[best3_key]
    print(f"  Selected live targets: 2r tw={best2[0]} (single-trail |corr|=2^-{best2[0]/2:.1f}) | 3r tw={best3[0]} (single-trail |corr|=2^-{best3[0]/2:.1f})", flush=True)
    cpp = f"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint64_t RC[12] = {{0xf0,0xe1,0xd2,0xc3,0xb4,0xa5,0x96,0x87,0x78,0x69,0x5a,0x4b}};
static inline uint64_t ror64(uint64_t x, int n){{ return (x>>n)|(x<<(64-n)); }}
static inline void ascon_sbox(uint64_t s[5]){{
    s[0]^=s[4]; s[4]^=s[3]; s[2]^=s[1];
    uint64_t t0=(~s[0])&s[1], t1=(~s[1])&s[2], t2=(~s[2])&s[3], t3=(~s[3])&s[4], t4=(~s[4])&s[0];
    s[0]^=t1; s[1]^=t2; s[2]^=t3; s[3]^=t4; s[4]^=t0;
    s[1]^=s[0]; s[0]^=s[4]; s[3]^=s[2]; s[2]=~s[2];
}}
static inline void ascon_lin(uint64_t s[5]){{
    s[0]^=ror64(s[0],19)^ror64(s[0],28); s[1]^=ror64(s[1],61)^ror64(s[1],39);
    s[2]^=ror64(s[2], 1)^ror64(s[2], 6); s[3]^=ror64(s[3],10)^ror64(s[3],17);
    s[4]^=ror64(s[4], 7)^ror64(s[4],41);
}}
static inline uint64_t splitmix64(uint64_t &x){{ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }}
static void test_trail(const char *lbl, int nr, const uint64_t ain[5], const uint64_t bout[5], int tw, uint64_t N){{
    int64_t bias = 0; double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:bias)
    {{
        uint64_t seed = 0x16a02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nr*97);
        uint64_t per_t = N / omp_get_num_threads(); int64_t lb = 0;
        for(uint64_t k=0; k<per_t; k++){{
            uint64_t s[5]; for(int i=0;i<5;i++) s[i]=splitmix64(seed);
            int p = 0;
            for(int i=0;i<5;i++) if(ain[i]) p ^= __builtin_popcountll(s[i] & ain[i]);
            for(int r=0; r<nr; r++){{
                s[2] ^= RC[12-nr+r]; ascon_sbox(s);
                if(r < nr-1) ascon_lin(s);
            }}
            for(int i=0;i<5;i++) if(bout[i]) p ^= __builtin_popcountll(s[i] & bout[i]);
            lb += (p & 1) ? -1 : 1;
        }}
        bias += lb;
    }}
    double c = (double)bias / (double)N, pred = pow(2.0, -tw/2.0);
    printf("  %s (N=2^%2d, %.2fs): emp_corr=%+.7f (2^%6.2f, %6.1fσ) | single_trail=2^-%4.1f | HULL_RATIO = %.4fx!!\\n",
           lbl, (int)round(log2((double)N)), omp_get_wtime()-t0, c, log2(max(1e-12,fabs(c))),
           fabs(c)*sqrt((double)N), tw/2.0, fabs(c)/pred);
}}
int main(){{
    const uint64_t a2[5] = {{ {','.join(f'0x{x:016x}ULL' for x in best2[1])} }};
    const uint64_t b2[5] = {{ {','.join(f'0x{x:016x}ULL' for x in best2[2])} }};
    const uint64_t a3[5] = {{ {','.join(f'0x{x:016x}ULL' for x in best3[1])} }};
    const uint64_t b3[5] = {{ {','.join(f'0x{x:016x}ULL' for x in best3[2])} }};
    printf("=== WAVE 16A-2: LIVE REAL 320-BIT `Ascon-p` LINEAR-HULL VERIFICATION ===\\n");
    test_trail("Ascon-p 2r LAT=8", 2, a2, b2, {best2[0]}, 1ULL << 27);
    test_trail("Ascon-p 3r LAT_opt", 3, a3, b3, {best3[0]}, 1ULL << 31);
    return 0;
}}
"""
    open("/home/devon/overnight_bt/wave16a_ascon_live_hull.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave16a_ascon_live_hull.cpp", "-o", "/home/devon/overnight_bt/wave16a_ascon_live_hull"], check=True)
    subprocess.run(["/home/devon/overnight_bt/wave16a_ascon_live_hull"], check=True)
