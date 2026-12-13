#!/usr/bin/env python3
"""
WAVE 27B-2 — BREAKTHROUGH ATTEMPT: LIVE 6-ROUND & 7-ROUND REAL UNKNOWN-KEY BLACK-BOX SALSA20 KEYSTREAM DL!
Using ALL high-bias bits of s_3 (or s_4) under optimal public inputs (e.g. d_in[7].b31, d_in[8].b0, d_in[7].b7):
  - Instead of restricting input mask to 1 bit (which was UNSAT<=8 for 2r), allow ANY nonzero linear combination
    of the high-bias (|corr| >= 0.50 or >= 0.99) bits of s_3 or s_4!
  - Synthesize exact minimum-weight KEYSTREAM-INVARIANT (public words free, secret words LSB-only!)
    2-round (s_4 -> s_6), 3-round (s_3 -> s_6), and 3-round (s_4 -> s_7) masks via Kissat!
  - Verify LIVE on 64-core C++ on REAL UNKNOWN-KEY BLACK-BOX SALSA20 KEYSTREAM (full `+ st[i]` feed-forward!!)!
"""
import subprocess, tempfile, os, sys, time, math, random
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8
from wave27b_salsa20_sat_live import SALSA_COL, SALSA_ROW, SALSA_PUB, apply_salsa_qr_lin

M32 = 0xffffffff
def rol32(x, n): return ((x<<n)|(x>>(32-n)))&M32
def salsa_qr_py(x, a, b, c, d):
    x[b] ^= rol32((x[a]+x[d])&M32, 7); x[c] ^= rol32((x[b]+x[a])&M32, 9)
    x[d] ^= rol32((x[c]+x[b])&M32, 13); x[a] ^= rol32((x[d]+x[c])&M32, 18)

# 1. Measure exact single-bit |corr| of s_3 and s_4 for top public inputs: (7, 31), (7, 7), (8, 0), (8, 31), (6, 31)
def get_mid_bias(pw, ib, nr, N=2048):
    rng = random.Random(2720 + pw*32 + ib + nr*100)
    cnt = [[0]*32 for _ in range(16)]
    for _ in range(N):
        st1 = [0x61707865,0,0,0,0, 0x3320646e,0,0,0,0, 0x79622d32,0,0,0,0, 0x6b206574]
        for i in (1,2,3,4,6,7,8,9,11,12,13,14): st1[i] = rng.getrandbits(32)
        st2 = list(st1); st2[pw] ^= (1 << ib)
        x1, x2 = list(st1), list(st2)
        for r in range(nr):
            qrs = SALSA_COL if (r%2==0) else SALSA_ROW
            for ia,ib_,ic,id_ in qrs: salsa_qr_py(x1,ia,ib_,ic,id_); salsa_qr_py(x2,ia,ib_,ic,id_)
        for i in range(16):
            d = x1[i] ^ x2[i]
            while d:
                lsb = d & -d; b = lsb.bit_length()-1; d ^= lsb
                cnt[i][b] += 1
    return [[1.0 - 2.0*cnt[i][b]/N for b in range(32)] for i in range(16)]

def solve_ks_from_allowed(rounds_seq, allowed_in, cap_w, tmax=10):
    cnf = W8.CNF(); v = [cnf.v32() for _ in range(16)]
    in_lits = []
    for i in range(16):
        for b in range(32):
            if (allowed_in[i] >> b) & 1: in_lits.append(v[i][b])
            else: cnf.fix(v[i][b], 0)
    if not in_lits: return "UNSAT", 0.0, None
    cnf.cl.append(in_lits)
    wl = []; cur = list(v)
    for is_row in rounds_seq:
        for ia, ib, ic, id_ in (SALSA_ROW if is_row else SALSA_COL):
            cur[ia], cur[ib], cur[ic], cur[id_] = apply_salsa_qr_lin(cnf, cur[ia], cur[ib], cur[ic], cur[id_], wl)
    for i in range(16):
        if i not in SALSA_PUB:
            for b in range(1, 32): cnf.fix(cur[i][b], 0)
    cnf.at_most_k(wl, cap_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    if p.returncode != 10:
        return ("UNSAT" if p.returncode == 20 else "TO"), dt, None
    vals = {}
    for ln in p.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                iv = int(tok)
                if iv != 0: vals[abs(iv)] = 1 if iv > 0 else 0
    mi = [sum((vals.get(v[i][b], 0) << b) for b in range(32)) for i in range(16)]
    mo = [sum((vals.get(cur[i][b], 0) << b) for b in range(32)) for i in range(16)]
    wr = sum(vals.get(x, 0) for x in wl)
    return "SAT", dt, (mi, mo, wr)

def eval_mid_parity(pw, ib, nr, mi, N=4096):
    rng = random.Random(9991)
    ones = 0
    for _ in range(N):
        st1 = [0x61707865,0,0,0,0, 0x3320646e,0,0,0,0, 0x79622d32,0,0,0,0, 0x6b206574]
        for i in (1,2,3,4,6,7,8,9,11,12,13,14): st1[i] = rng.getrandbits(32)
        st2 = list(st1); st2[pw] ^= (1 << ib)
        x1, x2 = list(st1), list(st2)
        for r in range(nr):
            qrs = SALSA_COL if (r%2==0) else SALSA_ROW
            for ia,ib_,ic,id_ in qrs: salsa_qr_py(x1,ia,ib_,ic,id_); salsa_qr_py(x2,ia,ib_,ic,id_)
        par = sum(((x1[i]^x2[i]) & mi[i]).bit_count() for i in range(16)) & 1
        ones += par
    return 1.0 - 2.0*ones/N

live_jobs = []
print("=== WAVE 27B-2: SALSA20 KEYSTREAM-INVARIANT 6-ROUND & 7-ROUND SAT MASK SYNTHESIS ===", flush=True)
for (pw, ib) in [(7, 31), (7, 7), (8, 0), (8, 31), (6, 31), (9, 31)]:
    c3 = get_mid_bias(pw, ib, 3)
    c4 = get_mid_bias(pw, ib, 4)
    n3_99 = sum(1 for i in range(16) for b in range(32) if abs(c3[i][b]) >= 0.99)
    n3_50 = sum(1 for i in range(16) for b in range(32) if abs(c3[i][b]) >= 0.50)
    n4_10 = sum(1 for i in range(16) for b in range(32) if abs(c4[i][b]) >= 0.10)
    print(f"\nInput d_in[{pw}].b{ib}: s_3(|c|>=0.99:{n3_99}, >=0.50:{n3_50}), s_4(|c|>=0.10:{n4_10})", flush=True)
    # Test 6r from s_3 (3 rounds: Row, Col, Row) using |c3|>=0.99 AND |c3|>=0.50!
    for thr, cname, mid_nr, rseq, tot_r, max_w in [
        (0.99, "s3->s6(3r)", 3, [True, False, True],  6, 6),
        (0.50, "s3->s6(3r)", 3, [True, False, True],  6, 4),
        (0.10, "s4->s6(2r)", 4, [False, True],        6, 4),
        (0.99, "s3->s7(4r)", 3, [True, False, True, False], 7, 8),
        (0.10, "s4->s7(3r)", 4, [False, True, False], 7, 6),
    ]:
        cm = c3 if mid_nr == 3 else c4
        allowed = [sum((1<<b) for b in range(32) if abs(cm[i][b]) >= thr) for i in range(16)]
        if sum(x.bit_count() for x in allowed) == 0: continue
        for cap in range(0, max_w+1):
            st, dt, sol = solve_ks_from_allowed(rseq, allowed, cap, tmax=6)
            if sol:
                mi, mo, wr = sol
                cmid = eval_mid_parity(pw, ib, mid_nr, mi)
                pred = abs(cmid) * (2.0 ** (-2*wr))
                in_hw = sum(x.bit_count() for x in mi); out_hw = sum(x.bit_count() for x in mo)
                print(f"  *** FOUND {cname} thr={thr} W_ks={wr} ({dt:.2f}s): in_hw={in_hw}, out_hw={out_hw}, c_mid={cmid:+.4f}, pred_r{tot_r}={pred:.6f} (2^{math.log2(max(pred,1e-18)):.2f})! ***", flush=True)
                if pred >= 1e-4:
                    live_jobs.append((f"r{tot_r}_{cname}_in{pw}b{ib}_w{wr}", pw, ib, tot_r, mo, wr, cmid, pred))
                break
            elif st == "TO": break

print(f"\nTotal strong LIVE keystream jobs queued: {len(live_jobs)}", flush=True)
if live_jobs:
    # Deduplicate & take top 12 by pred!
    live_jobs.sort(key=lambda t: t[7], reverse=True)
    top = live_jobs[:12]
    m_arr = ",\n  ".join("{" + ",".join(f"0x{w:08x}u" for w in j[4]) + "}" for j in top)
    p_arr = ",".join(str(j[1]) for j in top)
    b_arr = ",".join(str(j[2]) for j in top)
    r_arr = ",".join(str(j[3]) for j in top)
    t_arr = ",".join(f'"{j[0]}"' for j in top)
    pr_arr = ",".join(f"{j[7]:.8f}" for j in top)
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){{ return (x<<n)|(x>>(32-n)); }}
static inline uint64_t splitmix64(uint64_t &x){{
    uint64_t z=(x+=0x9e3779b97f4a7c15ULL);
    z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL;
    return z^(z>>31);
}}
static inline void salsa_qr(uint32_t s[16], int a, int b, int c, int d){{
    s[b] ^= rol32(s[a] + s[d], 7); s[c] ^= rol32(s[b] + s[a], 9);
    s[d] ^= rol32(s[c] + s[b], 13); s[a] ^= rol32(s[d] + s[c], 18);
}}
static inline void salsa_keystream(uint32_t Z[16], const uint32_t st[16], int nr){{
    uint32_t x[16]; memcpy(x, st, 64);
    for(int r=0; r<nr; ++r){{
        if((r&1)==0){{ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }}
        else        {{ salsa_qr(x,0,1,2,3); salsa_qr(x,5,6,7,4); salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }}
    }}
    for(int i=0; i<16; ++i) Z[i] = x[i] + st[i];
}}
static const int PUB_MASK = (1<<0)|(1<<5)|(1<<6)|(1<<7)|(1<<8)|(1<<9)|(1<<10)|(1<<15);
static const int NJ = {len(top)};
static const uint32_t MASKS[{len(top)}][16] = {{\n  {m_arr}\n}};
static const int PWS[{len(top)}] = {{{p_arr}}};
static const int IBS[{len(top)}] = {{{b_arr}}};
static const int NRS[{len(top)}] = {{{r_arr}}};
static const char* TAGS[{len(top)}] = {{{t_arr}}};
static const double PREDS[{len(top)}] = {{{pr_arr}}};

int main(){{
    for(int j=0; j<NJ; ++j){{
        uint64_t N = (NRS[j] <= 6) ? (1ULL<<26) : (1ULL<<28);
        int64_t ones = 0; double t0 = omp_get_wtime();
        #pragma omp parallel reduction(+:ones)
        {{
            int tid = omp_get_thread_num(), nt = omp_get_num_threads();
            uint64_t rng = 0x27b227b2ULL ^ (uint64_t)(tid+1)*0x9e3779b97f4a7c15ULL ^ (uint64_t)j*1337ULL;
            uint64_t chunk = N / nt;
            for(uint64_t it=0; it<chunk; ++it){{
                uint32_t st1[16], st2[16], z1[16], z2[16];
                st1[0]=0x61707865u; st1[5]=0x3320646eu; st1[10]=0x79622d32u; st1[15]=0x6b206574u;
                uint64_t r1=splitmix64(rng), r2=splitmix64(rng), r3=splitmix64(rng), r4=splitmix64(rng), r5=splitmix64(rng), r6=splitmix64(rng);
                st1[1]=r1; st1[2]=r1>>32; st1[3]=r2; st1[4]=r2>>32;
                st1[6]=r3; st1[7]=r3>>32; st1[8]=r4; st1[9]=r4>>32;
                st1[11]=r5; st1[12]=r5>>32; st1[13]=r6; st1[14]=r6>>32;
                memcpy(st2, st1, 64); st2[PWS[j]] ^= (1u << IBS[j]);
                salsa_keystream(z1, st1, NRS[j]);
                salsa_keystream(z2, st2, NRS[j]);
                int par = 0;
                for(int i=0; i<16; ++i) if(MASKS[j][i]){{
                    uint32_t di = ((PUB_MASK >> i) & 1) ? ((z1[i] - st1[i]) ^ (z2[i] - st2[i])) : ((z1[i] ^ z2[i]) & 1u);
                    par ^= __builtin_parity(di & MASKS[j][i]);
                }}
                ones += par;
            }}
        }}
        double dt = omp_get_wtime() - t0;
        double c = 1.0 - 2.0*(double)ones/(double)N;
        double z = fabs(c)*sqrt((double)N);
        printf("  *** LIVE BLACK-BOX UNKNOWN-KEY SALSA20 %s (r=%d, N=2^%d, %.2fs): emp=%+.6f (2^%.2f, %7.1f SIGMA!!) vs pred=%.6f ***\\n",
               TAGS[j], NRS[j], (int)round(log2((double)N)), dt, c, log2(max(fabs(c),1e-18)), z, PREDS[j]);
        fflush(stdout);
    }}
    return 0;
}}
'''
    fn = "/home/devon/overnight_bt/wave27b_salsa_6r_7r_live.cpp"
    exe = "/home/devon/overnight_bt/wave27b_salsa_6r_7r_live"
    open(fn, "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", fn, "-o", exe], check=True)
    print("\n=== RUNNING 64-CORE LIVE BLACK-BOX UNKNOWN-KEY SALSA20 KEYSTREAM (6r & 7r!!) ===", flush=True)
    print(subprocess.run([exe], capture_output=True, text=True, check=True).stdout, flush=True)
