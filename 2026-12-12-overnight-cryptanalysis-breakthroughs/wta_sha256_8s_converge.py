#!/usr/bin/env python3
"""1. Push SHA256_8s_hull (8-step FIPS 180-4 SHA-256 multi-trail constructive hull!) to w <= 22 exact AllSAT
   and verify on real silicon SHA-256 at N = 2^31 (expect ~21 sigma!!).
2. Find multi-step (3s, 4s, 5s) SHA-256 hulls with MASSIVE FIPS 180-4 K_r vs K_r=0 interference swings
   by requiring twin trails to differ specifically in m_kr (the round-constant addition mask)!"""
import json, math, os, subprocess, sys, time
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import signed_arx_core as core
import exp2_sha256_hulls as e2
import blake3_arx_sat as b3

# Part A: Load SHA256_8s_hull from wta_sha256_minishake_deep.json and push AllSAT to w <= 22 + verify at N = 2^31!
d = json.load(open("/home/devon/overnight_bt/wta_sha256_minishake_deep.json"))
s8 = d["results"]["sha256_8s"]
gin, gout = s8["gin"], s8["gout"]
print(f"=== PART A: SHA256_8s_hull DEEP SHELL CONVERGENCE (gin={[hex(x) for x in gin]}, gout={[hex(x) for x in gout]}) ===")
cnf, _, _, proj, wvars = e2.build_sha256_lin(8, fixed_in=gin, fixed_out=gout)
t0 = time.monotonic()
shells, trails = core.run_allsat_dump_all(cnf, proj, wvars, 14, 21, max_per_shell=25000, timeout_sec=120.0)
print(f"AllSAT w in [14..21] finished in {time.monotonic()-t0:.1f}s! Shells:")
# Show cumulative signed sum shell by shell (w = 14, 15, ..., 21)!!
for w_cut in range(14, 22):
    sub = [tr for tr in trails if tr[0] <= w_cut]
    if not sub: continue
    ev = e2.eval_signed_sha256_trails(sub, 8, gout)
    sh_cnt = sum(1 for tr in trails if tr[0] == w_cut)
    print(f"  w <= {w_cut:2d} (+{sh_cnt:5d}, cum={ev['n_trails']:6d} trails, FIPS +{ev['pos_fips']}/-{ev['neg_fips']}): "
          f"pars=2^-{ev['parseval_cor2_bits']:5.2f} | FIPS_SGN={ev['signed_fips']:+.6e} (2^-{ev['fips_cor2_bits']:5.2f}) | "
          f"K0_SGN={ev['signed_k0']:+.6e} (2^-{ev['k0_cor2_bits']:5.2f})")

# Verify SHA256_8s_hull LIVE on real FIPS 180-4 SHA-256 at N = 2^31 (64 threads, ~3s!!):
c_src = f"""
#include <stdio.h>
#include <stdint.h>
#include <math.h>
#include <omp.h>
static const uint32_t K[8] = {{0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u}};
static inline uint32_t ror(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline void sha256_8(uint32_t s[8], int use_k){{
    uint32_t a=s[0],b=s[1],c=s[2],d=s[3],e=s[4],f=s[5],g=s[6],h=s[7];
    for(int r=0;r<8;r++){{
        uint32_t S1=ror(e,6)^ror(e,11)^ror(e,25), ch=(e&f)^((~e)&g);
        uint32_t t1=h+S1+ch+(use_k?K[r]:0u);
        uint32_t S0=ror(a,2)^ror(a,13)^ror(a,22), mj=(a&b)^(a&c)^(b&c);
        uint32_t t2=S0+mj;
        h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
    }}
    s[0]=a;s[1]=b;s[2]=c;s[3]=d;s[4]=e;s[5]=f;s[6]=g;s[7]=h;
}}
int main(){{
    uint32_t gi[8] = {{{','.join(hex(x)+'u' for x in gin)}}};
    uint32_t go[8] = {{{','.join(hex(x)+'u' for x in gout)}}};
    uint64_t N = 1ULL << 31;
    for(int uk=1; uk>=0; uk--){{
        long long eq = 0;
        #pragma omp parallel for reduction(+:eq) schedule(static)
        for(uint64_t i=0;i<N;i++){{
            uint64_t z = 0x20261212ULL + i * 0x9e3779b97f4a7c15ULL;
            auto nx=[&](){{ z+=0x9e3779b97f4a7c15ULL; uint64_t t=z; t=(t^(t>>30))*0xbf58476d1ce4e5b9ULL; t=(t^(t>>27))*0x94d049bb133111ebULL; return t^(t>>31); }};
            uint32_t s[8]; uint64_t r0=nx(),r1=nx(),r2=nx(),r3=nx();
            s[0]=r0;s[1]=r0>>32;s[2]=r1;s[3]=r1>>32;s[4]=r2;s[5]=r2>>32;s[6]=r3;s[7]=r3>>32;
            uint32_t p=0; for(int j=0;j<8;j++) p ^= s[j]&gi[j];
            sha256_8(s, uk);
            for(int j=0;j<8;j++) p ^= s[j]&go[j];
            eq += (__builtin_parity(p)==0);
        }}
        double cor = 2.0*eq/N - 1.0;
        printf("  REAL SHA256_8s (N=2^31, FIPS_K=%d): cor=%+.6e (2^%.2f, z=%+.2f sigma!!)\\n",
               uk, cor, log2(cor*cor), cor*sqrt((double)N));
    }}
}}
"""
with open("/tmp/verify_sha256_8s_2p31.cpp", "w") as f: f.write(c_src)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/tmp/verify_sha256_8s_2p31.cpp", "-o", "/tmp/verify_sha256_8s_2p31"], check=True)
print("\n=== REAL SILICON N=2^31 VERIFICATION OF SHA256_8s_hull ===")
print(subprocess.run(["/tmp/verify_sha256_8s_2p31"], capture_output=True, text=True).stdout)

# Part B: Find a 3-step & 4-step SHA-256 FIPS-K_r INTERFERENCE SWING hull (requiring the twin trails to have DIFFERENT
#         parities on K_r so real FIPS K_r flips constructive <-> destructive!!)!
def find_kflip_hull(n_steps, b_target):
    cnf = b3.CNF()
    def build_copy(cnf):
        st_out = [cnf.new_word() for _ in range(8)]
        cur = list(st_out); w = []; m_krs = []
        def wb(mc):
            ma, mb = cnf.new_word(), cnf.new_word()
            ct = cnf.add2_lin_exact(ma, mb, w)
            for i in range(32): cnf.eq(ct[i], mc[i])
            return ma, mb
        for step in range(n_steps - 1, -1, -1):
            ma_o, mb_o, mc_o, md_o, me_o, mf_o, mg_o, mh_o = cur
            m_T1a, m_T2 = wb(ma_o); m_d, m_T1e = wb(me_o)
            m_T1 = cnf.xor2_word(m_T1a, m_T1e)
            m_s0, m_mj = wb(m_T2)
            ma_mj, mb_mj, mc_mj = e2.add_maj_lin(cnf, m_mj, w)
            ma_s0 = e2.sigma0_T(cnf, m_s0)
            m_u2, m_ch = wb(m_T1)
            me_ch, mf_ch, mg_ch = e2.add_ch_lin(cnf, m_ch, w)
            m_u1, m_s1 = wb(m_u2)
            me_s1 = e2.sigma1_T(cnf, m_s1)
            m_h, m_kr = wb(m_u1); m_krs.append((step, m_kr))
            cur = [e2.xor3_words(cnf, mb_o, ma_s0, ma_mj), cnf.xor2_word(mc_o, mb_mj), cnf.xor2_word(md_o, mc_mj),
                   m_d, e2.xor3_words(cnf, mf_o, me_s1, me_ch), cnf.xor2_word(mg_o, mf_ch), cnf.xor2_word(mh_o, mg_ch), m_h]
        return cur, st_out, w, m_krs
    in1, out1, w1, kr1 = build_copy(cnf)
    in2, out2, w2, kr2 = build_copy(cnf)
    cnf.add(*[v for word in out1 for v in word])
    for i in range(8):
        for b in range(32): cnf.eq(in1[i][b], in2[i][b]); cnf.eq(out1[i][b], out2[i][b])
    # Require XOR over all steps of <m_kr1 ^ m_kr2, SHA256_K[step]> == 1!!
    # That GUARANTEES trail 1 and trail 2 have OPPOSITE FIPS-K_r phase shifts!!
    k_diff_lits = []
    for (st1, mk1), (st2, mk2) in zip(kr1, kr2):
        Kval = e2.SHA256_K[st1]
        for b in range(32):
            if (Kval >> b) & 1:
                dv = cnf.new_var(); cnf.xor2(mk1[b], mk2[b], dv); k_diff_lits.append(dv)
    # Parity of k_diff_lits == 1:
    acc = k_diff_lits[0]
    for lit in k_diff_lits[1:]:
        nacc = cnf.new_var(); cnf.xor2(acc, lit, nacc); acc = nacc
    cnf.add(acc)
    cnf.add_at_most(w1, b_target); cnf.add_at_most(w2, b_target + 1)
    vals = core.solve_kissat(cnf, timeout=30)
    if vals is None: return None
    gi = [sum((1<<b) for b in range(32) if vals.get(in1[i][b], False)) for i in range(8)]
    go = [sum((1<<b) for b in range(32) if vals.get(out1[i][b], False)) for i in range(8)]
    return gi, go

print("=== PART B: SEARCHING 3-, 4-, 5-STEP SHA-256 FIPS-K_r PHASE-FLIPPING HULLS ===")
kflip_cases = []
for ns, blist in [(3, [4, 5, 6, 7]), (4, [4, 5, 6, 7, 8]), (5, [6, 7, 8, 9, 10])]:
    for bt in blist:
        res = find_kflip_hull(ns, bt)
        if res:
            gi, go = res
            cnf2, _, _, proj2, w2 = e2.build_sha256_lin(ns, fixed_in=gi, fixed_out=go)
            sh2, tr2 = core.run_allsat_dump_all(cnf2, proj2, w2, 2, bt + 6, max_per_shell=20000, timeout_sec=60.0)
            ev = e2.eval_signed_sha256_trails(tr2, ns, go)
            swing = abs(ev["fips_cor2_bits"] - ev["k0_cor2_bits"])
            print(f"  [HIT!!] SHA256_{ns}s_Kflip (w<={bt}): trails={ev['n_trails']} FIPS(+{ev['pos_fips']}/-{ev['neg_fips']}) K0(+{ev['pos_k0']}/-{ev['neg_k0']}) | "
                  f"FIPS=2^-{ev['fips_cor2_bits']:.2f} vs K0=2^-{ev['k0_cor2_bits']:.2f} (SWING = {swing:.2f} bits!!)")
            kflip_cases.append({"name": f"SHA256_{ns}s_Kflip", "steps": ns, "opt_w": bt, "gin": gi, "gout": go, "signed_eval": ev})
            break
if kflip_cases:
    print(e2.verify_sha256_in_c(kflip_cases))
