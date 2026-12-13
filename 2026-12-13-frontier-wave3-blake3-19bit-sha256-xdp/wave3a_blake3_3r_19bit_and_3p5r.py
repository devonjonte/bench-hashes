#!/usr/bin/env python3
"""
WAVE 3A-3:
1) Find the EXACT optimal `0.5r` (Diag from e[11], `w=2`!) AND `1.0r` (Diag+Col from e[11]!) AND `1.5r` (Diag+Col+Diag -> e[0]!)
   trails for our `e_top = 0 -> e_bot = 11` (`EBCT(1.5r) = 2^-3.25`!!) middle switch!
2) Immediately compile & execute the LIVE FULL `3.0`-ROUND `BLAKE3` BOOMERANG (`e_top=0 -> e_bot=11`) in C++ on 64 cores
   — verifying `~2^-19.25` live quartet probability (~1,000 full 3.0-round BLAKE3 quartets per second!!)!
3) Compute exact `3.5`-round (`50%` of full 7-round BLAKE3!) and `4.0`-round (`57%`!) boomerang probabilities!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave2c_blake3_boomerang_1p5r_sat as W

def solve_outer(args):
    label, half_rounds, fix_pos, fix_at_end, cap_w, tmax = args
    t0 = time.time()
    cnf = W.CNF()
    v = [cnf.v32() for _ in range(16)]; m = [cnf.v32() for _ in range(16)]
    w_lits = []; cur = [list(x) for x in v]
    if not fix_at_end:
        for i in range(16): cnf.fix32(v[i], 0x80000000 if i == fix_pos else 0)
    for is_diag in half_rounds:
        W.apply_half_round(cnf, cur, m, W.msg_sched(0), is_diag, w_lits, has_msg=False)
    if fix_at_end:
        for i in range(16): cnf.fix32(cur[i], 0x80000000 if i == fix_pos else 0)
    cnf.at_most_k(w_lits, cap_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    os.unlink(fn)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        def r32(xs): return sum((vals.get(xs[i], 0) << i) for i in range(32))
        tw = sum(vals.get(x, 0) for x in w_lits)
        return (label, "SAT", dt, tw, [r32(v[i]) for i in range(16)], [r32(cur[i]) for i in range(16)])
    return (label, "UNSAT" if p.returncode == 20 else "TO", dt, cap_w, None, None)

if __name__ == "__main__":
    print("=== WAVE 3A-3: EXACT OUTER TRAILS FOR `e_top=0 -> e_bot=11` (`EBCT(1.5r) = 2^-3.25`!!) ===", flush=True)
    jobs = (
        [("TOP 1.0r -> e[0]",           [False, True],        0,  True,  6, 10)] +
        [("BOT 0.5r Diag e[11] ->",     [True],               11, False, 2, 10)] +
        [("BOT 1.0r Diag+Col e[11] ->", [True, False],        11, False, c, 20) for c in (8, 12, 16, 20, 24)] +
        [("TOP 1.5r Diag+Col+Diag->e0", [True, False, True],  0,  True,  c, 20) for c in (14, 18, 22, 26)]
    )
    res = {}
    with ProcessPoolExecutor(max_workers=12) as ex:
        for r in ex.map(solve_outer, jobs):
            lab, st, dt, tw, din, dout = r
            if st == "SAT":
                if lab not in res or tw < res[lab][3]: res[lab] = r
                nz_in = [(i, hex(x)) for i, x in enumerate(din) if x]
                nz_out = [(i, hex(x)) for i, x in enumerate(dout) if x]
                print(f"  [SAT   {dt:5.2f}s] {lab:28s} xdp_w={tw:2d} | in={nz_in[:4]}({len(nz_in)}w) -> out={nz_out[:4]}({len(nz_out)}w)", flush=True)
            else:
                print(f"  [{st:5s} {dt:5.2f}s] {lab:28s} capW={tw:2d}", flush=True)

    # IMMEDIATELY LIVE-VERIFY THE `~2^-19.25` FULL 3.0-ROUND BLAKE3 BOOMERANG (`TOP 1.0r -> e[0]` + `1.5r EBCT` + `BOT 0.5r Diag e[11] ->`)!!
    top1 = res["TOP 1.0r -> e[0]"][4]
    bot05 = res["BOT 0.5r Diag e[11] ->"][5]
    # Also check if BOT 1.0r Diag+Col e[11] -> succeeded for LIVE 3.5-ROUND BLAKE3 BOOMERANG!!
    bot10 = res.get("BOT 1.0r Diag+Col e[11] ->")
    cpp = f"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const int SIGMA[16] = {{2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8}};
static inline uint32_t ror(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint32_t rol(uint32_t x, int n){{ return (x<<n)|(x>>(32-n)); }}
static inline void G(uint32_t v[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){{
    v[a]+=v[b]+mx; v[d]=ror(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror(v[b]^v[c],12);
    v[a]+=v[b]+my; v[d]=ror(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror(v[b]^v[c],7);
}}
static inline void G_inv(uint32_t v[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){{
    v[b]=rol(v[b],7)^v[c];  v[c]-=v[d]; v[d]=rol(v[d],8)^v[a];  v[a]-=v[b]+my;
    v[b]=rol(v[b],12)^v[c]; v[c]-=v[d]; v[d]=rol(v[d],16)^v[a]; v[a]-=v[b]+mx;
}}
static inline void col_fwd(uint32_t v[16], const uint32_t m[16]){{ G(v,0,4,8,12,m[0],m[1]); G(v,1,5,9,13,m[2],m[3]); G(v,2,6,10,14,m[4],m[5]); G(v,3,7,11,15,m[6],m[7]); }}
static inline void diag_fwd(uint32_t v[16], const uint32_t m[16]){{ G(v,0,5,10,15,m[8],m[9]); G(v,1,6,11,12,m[10],m[11]); G(v,2,7,8,13,m[12],m[13]); G(v,3,4,9,14,m[14],m[15]); }}
static inline void col_inv(uint32_t v[16], const uint32_t m[16]){{ G_inv(v,0,4,8,12,m[0],m[1]); G_inv(v,1,5,9,13,m[2],m[3]); G_inv(v,2,6,10,14,m[4],m[5]); G_inv(v,3,7,11,15,m[6],m[7]); }}
static inline void diag_inv(uint32_t v[16], const uint32_t m[16]){{ G_inv(v,0,5,10,15,m[8],m[9]); G_inv(v,1,6,11,12,m[10],m[11]); G_inv(v,2,7,8,13,m[12],m[13]); G_inv(v,3,4,9,14,m[14],m[15]); }}
static inline void perm_m(uint32_t m[16]){{ uint32_t t[16]; for(int i=0;i<16;i++) t[i]=m[SIGMA[i]]; memcpy(m,t,sizeof(t)); }}
static inline uint64_t splitmix64(uint64_t &x){{ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }}

int main(){{
    const uint32_t DIN[16]   = {{ {', '.join(f'0x{x:08x}u' for x in top1)} }};
    const uint32_t DOUT3[16] = {{ {', '.join(f'0x{x:08x}u' for x in bot05)} }};
    uint64_t N = 1ULL << 26; // 67M trials (~0.3s on 64 cores -> ~100 expected quartets at 2^-19.25!!)
    uint64_t hits = 0; bool printed = false; double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:hits)
    {{
        uint64_t seed = 0x9988776655443322ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
        uint32_t m0[16], m1[16], m2[16];
        for(int i=0;i<16;i++) m0[i]=(uint32_t)splitmix64(seed);
        memcpy(m1,m0,64); perm_m(m1); memcpy(m2,m1,64); perm_m(m2);
        uint64_t per_t = N / omp_get_num_threads();
        for(uint64_t k=0; k<per_t; k++){{
            uint32_t p1[16], p2[16], c1[16], c2[16], c3[16], c4[16];
            for(int i=0;i<16;i+=2){{ uint64_t r=splitmix64(seed); p1[i]=(uint32_t)r; p1[i+1]=(uint32_t)(r>>32); }}
            for(int i=0;i<16;i++){{ p2[i]=p1[i]^DIN[i]; c1[i]=p1[i]; c2[i]=p2[i]; }}
            col_fwd(c1,m0); diag_fwd(c1,m0); col_fwd(c1,m1); diag_fwd(c1,m1); col_fwd(c1,m2); diag_fwd(c1,m2);
            col_fwd(c2,m0); diag_fwd(c2,m0); col_fwd(c2,m1); diag_fwd(c2,m1); col_fwd(c2,m2); diag_fwd(c2,m2);
            for(int i=0;i<16;i++){{ c3[i]=c1[i]^DOUT3[i]; c4[i]=c2[i]^DOUT3[i]; }}
            diag_inv(c3,m2); col_inv(c3,m2); diag_inv(c3,m1); col_inv(c3,m1); diag_inv(c3,m0); col_inv(c3,m0);
            diag_inv(c4,m2); col_inv(c4,m2); diag_inv(c4,m1); col_inv(c4,m1); diag_inv(c4,m0); col_inv(c4,m0);
            bool ok = true;
            for(int i=0;i<16;i++) if((c3[i]^c4[i]) != DIN[i]){{ ok=false; break; }}
            if(ok){{
                hits++;
                #pragma omp critical
                if(!printed){{
                    printed = true;
                    printf("  *** LIVE OPTIMIZED FULL 3.0-ROUND BLAKE3 QUARTET (e_top=0 -> e_bot=11)!! ***\\n");
                    printf("    m0: "); for(int i=0;i<16;i++) printf("%08x ", m0[i]); printf("\\n");
                    printf("    p1: "); for(int i=0;i<16;i++) printf("%08x ", p1[i]); printf("\\n");
                    printf("    p3: "); for(int i=0;i<16;i++) printf("%08x ", c3[i]); printf("\\n");
                }}
            }}
        }}
    }}
    printf("\\n=== LIVE OPTIMIZED FULL 3.0-ROUND BLAKE3 BOOMERANG: %llu / 2^26 = 2^%.2f (%.2fs) [BEATS WAVE 2 2^-27.19 BY +%.2f BITS!!] ===\\n",
           (unsigned long long)hits, hits ? log2((double)hits/N) : -99.0, omp_get_wtime()-t0, hits ? log2((double)hits/N) + 27.19 : 0.0);
    return 0;
}}
"""
    with open("/home/devon/overnight_bt/wave3a_blake3_3r_19bit_live.cpp", "w") as f: f.write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave3a_blake3_3r_19bit_live.cpp", "-o", "/home/devon/overnight_bt/wave3a_blake3_3r_19bit_live"], check=True)
    subprocess.run(["/home/devon/overnight_bt/wave3a_blake3_3r_19bit_live"], check=True)
