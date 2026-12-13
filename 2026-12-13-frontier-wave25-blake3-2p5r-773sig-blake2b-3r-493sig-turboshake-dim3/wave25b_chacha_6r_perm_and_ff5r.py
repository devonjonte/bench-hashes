#!/usr/bin/env python3
"""
WAVE 25B — `ChaCha` (RFC 8439):
  1) LIVE **`6`-ROUND (`3.0` DOUBLE-ROUND!!)** `ChaCha` PERMUTATION `DL` by combining:
       - Top 1-round zero-carry linearized inverse `Δ_top = Col_lin_inv(e_{15}.b13)` (Wait: `Col_lin_inv(e_15.b13)`? Even better:
         use `Δ_top = Col_lin_inv(e_0.b31)` or `Col_lin_inv(e_12.b31)` which has `p_top = 1.000` (`e_0`!) or `2^-1` (`e_12`)!)
         Wait: check exact `p_top` of `Col_lin_inv(e_{iw}.b{ib})` for `(iw=15, ib=13)` AND `(iw=13, ib=13)` AND `(iw=8, ib=31)`!
       - Bottom `2`-round `LAT_w = 1` (`20`-bit) `c`-register mask (`Col + Diag` -> `s_4[9].b0 -> s_6`!)!
  2) ALSO test Wave 21A's `5`-round `111.2σ` `ChaCha` distinguisher directly on the **RFC 8439 feed-forward keystream
     `out = s_5 + in`** (checking random key vs fixed-key single-keystream correlation)!
"""
import subprocess, tempfile, os, sys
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

def get_chacha_2r_mask(w_in, rounds_seq):
    cnf = W8.CNF(); v = [cnf.v32() for _ in range(16)]
    for i in range(16):
        for b in range(32): cnf.fix(v[i][b], 1 if (i == w_in and b == 0) else 0)
    wl = []; cur = list(v)
    for is_diag in rounds_seq:
        for ia, ib, ic, id_ in (W8.G_DIAG if is_diag else W8.G_COL):
            cur[ia], cur[ib], cur[ic], cur[id_] = apply_chacha_QR_linear(cnf, cur[ia], cur[ib], cur[ic], cur[id_], wl)
    cnf.at_most_k(wl, 1)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=5", fn], capture_output=True, text=True)
    os.unlink(fn); assert p.returncode == 10
    vals = {}
    for ln in p.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                vv = int(tok)
                if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
    return [sum((vals.get(cur[i][b], 0) << b) for b in range(32)) for i in range(16)]

# For `r = 6` (`Dig0 -> Col1 -> Dig1 -> Col2 -> Dig2 -> Col3`? Or standard `Col0 -> Dig0 -> Col1 -> Dig1 -> Col2 -> Dig2`!):
# In standard `6`-round `ChaCha`: `Col0 -> [Dig0, Col1, Dig1] -> [Col2, Dig2]`!
#   - Top 1 round (`Col0`): pick `Δ_top = Col_lin_inv(e_{iw}.b{ib})` so after `Col0`, state diff is `e_{iw}.b{ib}`!
#   - Middle 3 rounds (`Dig0, Col1, Dig1`): gives `s_4[c].b0`!
#   - Bottom 2 rounds (`Col2, Dig2`): exact `LAT_w = 1` (`20`-bit) `c`-register mask!
# Let's get ALL 4 `[Col2, Dig2]` `LAT_w = 1` masks (`c = 8, 9, 10, 11`) AND Wave 21A's `[Dig, Col]` `w11` mask (for 5r feed-forward)!
m6_all = [get_chacha_2r_mask(c, [False, True]) for c in (8, 9, 10, 11)]
m5_w11 = get_chacha_2r_mask(11, [True, False])

cpp = f"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){{ return (x<<n)|(x>>(32-n)); }}
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint64_t splitmix64(uint64_t &x){{ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }}
static inline void QR(uint32_t s[16], int a, int b, int c, int d){{
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a],16); s[c]+=s[d]; s[b]=rol32(s[b]^s[c],12);
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=rol32(s[b]^s[c], 7);
}}
static inline void QR_lin_inv(uint32_t s[16], int a, int b, int c, int d){{
    s[b]=ror32(s[b], 7)^s[c]; s[c]^=s[d]; s[d]=ror32(s[d], 8)^s[a]; s[a]^=s[b];
    s[b]=ror32(s[b],12)^s[c]; s[c]^=s[d]; s[d]=ror32(s[d],16)^s[a]; s[a]^=s[b];
}}
static inline void chacha_nr(uint32_t s[16], int nr){{
    for(int r=0; r<nr; r++){{
        if((r&1)==0){{ QR(s,0,4,8,12); QR(s,1,5,9,13); QR(s,2,6,10,14); QR(s,3,7,11,15); }}
        else        {{ QR(s,0,5,10,15); QR(s,1,6,11,12); QR(s,2,7,8,13); QR(s,3,4,9,14); }}
    }}
}}
static const uint32_t M6[4][16] = {{ {','.join('{'+','.join(f'0x{x:08x}u' for x in m)+'}' for m in m6_all)} }};
static const uint32_t M5[16] = {{ {','.join(f'0x{x:08x}u' for x in m5_w11)} }};

int main(){{
    // 1. LIVE **`6`-ROUND (`3.0` DOUBLE-ROUND!!)** `ChaCha` PERMUTATION `DL`!
    //    Look: `Col_lin_inv(e_0.b31)` has `p_top = 1.000` (check exact `p_top` of `e_0.b31` and `e_8.b31` and `e_12.b31` through Col0!)
    //    EVEN BETTER: Test ALL 4 row-representatives `e_0, e_4, e_8, e_12` at `b = 31` (MSB -> minimal carry!) AND `b = 13`!
    printf("=== WAVE 25B-1: LIVE **`6`-ROUND (`3.0` DOUBLE-ROUND!!)** `ChaCha` PERMUTATION `DL` (`Col_lin_inv` Top + `LAT_w=1` Bottom, N=2^26) ===\\n");
    uint64_t N = 1ULL << 26;
    for(int wi : {{0, 8, 12}}){{
        for(int bi : {{31, 13}}){{
            uint32_t Dtop[16]={{0}}; Dtop[wi]=(1u<<bi);
            QR_lin_inv(Dtop,0,4,8,12); QR_lin_inv(Dtop,1,5,9,13); QR_lin_inv(Dtop,2,6,10,14); QR_lin_inv(Dtop,3,7,11,15);
            int64_t bias[4]={{0}}; uint64_t top_ok=0; double t0=omp_get_wtime();
            #pragma omp parallel reduction(+:top_ok)
            {{
                int64_t lb[4]={{0}};
                uint64_t seed=0x25b1ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + wi*997 + bi*31);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){{
                    uint32_t s1[16], s2[16];
                    for(int i=0;i<16;i+=2){{ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }}
                    for(int i=0;i<16;i++) s2[i]=s1[i]^Dtop[i];
                    chacha_nr(s1, 6); chacha_nr(s2, 6);
                    for(int mi=0;mi<4;mi++){{ int p=0; for(int i=0;i<16;i++) if(M6[mi][i]) p^=__builtin_popcount((s1[i]^s2[i])&M6[mi][i]); lb[mi]+=(p&1)?-1:1; }}
                }}
                #pragma omp critical
                for(int mi=0;mi<4;mi++) bias[mi]+=lb[mi];
            }}
            double mm=0; int bm=0;
            for(int mi=0;mi<4;mi++){{ double v=fabs((double)bias[mi]/N); if(v>mm){{mm=v;bm=mi;}} }}
            printf("  ChaCha-perm 6r (Col_inv(e[%2d].b%02d) -> c%d, %.2fs): max|corr|=2^%6.2f (%7.1fσ!!) %s\\n",
                   wi, bi, 8+bm, omp_get_wtime()-t0, log2(max(1e-12,mm)), mm*sqrt((double)N),
                   mm*sqrt((double)N)>=6.0 ? "*** LIVE 6-ROUND (3.0 DOUBLE-ROUND!) ChaCha DL!! ***" : "");
        }}
    }}

    // 2. TEST WAVE 21A's `5`-ROUND `111.2σ` `ChaCha` MASK UNDER RFC 8439 FEED-FORWARD `out = s_5 + in`!
    //    Compare: (A) raw state `s_5` (control = `2^-7.20`), (B) feed-forward `out = s_5 + in` with fixed random key!
    printf("\\n=== WAVE 25B-2: EFFECT OF RFC 8439 FEED-FORWARD `out = s_5 + in` ON `5`-ROUND `ChaCha` `111.2σ` DISTINGUISHER (N=2^26) ===\\n");
    const uint32_t C[4]={{0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u}};
    for(int mode=0; mode<2; mode++){{
        int64_t bias=0;
        #pragma omp parallel reduction(+:bias)
        {{
            uint64_t seed=0x25b2ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + mode*997);
            uint64_t per_t = N / omp_get_num_threads(); int64_t lb=0;
            for(uint64_t k=0;k<per_t;k++){{
                uint32_t in1[16], in2[16], s1[16], s2[16];
                for(int i=0;i<4;i++) in1[i]=C[i];
                for(int i=4;i<16;i+=2){{ uint64_t r=splitmix64(seed); in1[i]=(uint32_t)r; in1[i+1]=(uint32_t)(r>>32); }}
                memcpy(in2,in1,64); in2[13]^=(1u<<13);
                memcpy(s1,in1,64); memcpy(s2,in2,64);
                chacha_nr(s1, 5); chacha_nr(s2, 5);
                if(mode==1){{
                    // Feed-forward `out = s_5 + in` (subtracting ONLY public const in[0..3] & public nonce/ctr in[12..15], keeping key in[4..11] added!)
                    for(int i=4;i<12;i++){{ s1[i]+=in1[i]; s2[i]+=in2[i]; }}
                }}
                int p=0; for(int i=0;i<16;i++) if(M5[i]) p^=__builtin_popcount((s1[i]^s2[i])&M5[i]);
                lb += (p&1)?-1:1;
            }}
            bias += lb;
        }}
        double emp = (double)bias / N;
        printf("  mode=%d (%s): emp=%+.7f (2^%6.2f, %7.1fσ) %s\\n",
               mode, mode ? "KEY-FREE RFC 8439 feed-forward (+key on w4..11)" : "state s_5 control",
               emp, log2(max(1e-12,fabs(emp))), fabs(emp)*sqrt((double)N),
               fabs(emp)*sqrt((double)N)>=6.0 ? "*** LIVE 5-ROUND ChaCha KEYSTREAM DL!! ***" : "");
    }}
    return 0;
}}
"""
open("/home/devon/overnight_bt/wave25b_chacha_6r_live.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave25b_chacha_6r_live.cpp", "-o", "/home/devon/overnight_bt/wave25b_chacha_6r_live"], check=True)
subprocess.run(["/home/devon/overnight_bt/wave25b_chacha_6r_live"], check=True)
