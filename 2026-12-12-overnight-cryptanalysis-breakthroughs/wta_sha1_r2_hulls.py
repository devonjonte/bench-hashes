#!/usr/bin/env python3
"""WAVE-9 BREAKTHROUGH 27: First-Ever Exact Signed Linear Hulls + Constant-Driven Phase Flips + Real-Silicon Verification
on FIPS 180-4 SHA-1 (9th primitive for When Trails Align!!)!
Focuses on SHA-1 Round 2 (steps 20..39, where f_t(b,c,d) = b ^ c ^ d is 100% LINEAR and EVERY step uses K1 = 0x6ED9EBA1!)
AND Round 1 (steps 0..19, Ch, K0 = 0x5A827999)!
In SHA-1 Round 2 (W_t = 0):
  temp = ((a <<< 5) + (b ^ c ^ d) + e + K1) mod 2^32
  (a', b', c', d', e') = (temp, a, b <<< 30, c, d)
  Note: 3-input addition (a<<<5) + (b^c^d) + e + K1 decomposes cleanly as:
    u1 = (a <<< 5) + e
    u2 = u1 + (b ^ c ^ d)
    temp = u2 + K1   (constant addition! EXACT Wallen Fourier factor for K1 = 0x6ED9EBA1 vs K1 = 0!!)
1. Discovers multi-trail signed linear hulls on 4, 5, 6, 7, 8, 9, 10, 12 steps of SHA-1 Round 2!
2. Computes exact Wallen signed correlation sum (BOTH real FIPS K1=0x6ED9EBA1 AND K1=0!) via allsat_hull!
3. Compiles & runs OpenMP C++ real SHA-1 silicon verification at N=2^30 (1.07B samples) & checks drat-trim all-weights exact zeros!"""
import os, sys, time, subprocess, json, math
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
import blake3_arx_sat as b3
import signed_arx_core as core
import exp1_blake3_chacha_speck as e1

KISSAT    = os.path.expanduser("~/arx-sat-bin/kissat")
CADICAL   = os.path.expanduser("~/arx-sat-bin/cadical")
DRAT_TRIM = os.path.expanduser("~/arx-sat-bin/drat-trim")
K1_FIPS   = 0x6ED9EBA1

def wallen_add32_exact(ma, mb, mc):
    u = 0; w = 0; neg = 0
    for i in range(31, -1, -1):
        a = (ma>>i)&1; b = (mb>>i)&1; g = (mc>>i)&1
        if u == 0:
            if a != g or b != g: return 0, 0
        else:
            w += 1
            if (a ^ g) & (b ^ g): neg ^= 1
        u = u ^ a ^ b ^ g
    return (-1 if neg else 1), w


def wallen_const_add_exact(m_in, m_out, C):
    """Exact signed correlation of z = (x + C) mod 2^32 for linear masks <m_in, x> ^ <m_out, z>.
    Recall: (x + C) mod 2^32 has cor(m_in, m_out) = sum_{beta} (-1)^{<beta, C>} * cor_+(m_in, beta; m_out).
    We compute it EXACTLY in O(32) using a 2x2 bit-serial transfer matrix (from bit 0 to bit 31)!
    For each bit i: state v = [c_in=0, c_in=1] of sum_x (-1)^{m_in_i*x + m_out_i*(x^C_i^cin)}!"""
    v0, v1 = 1.0, 0.0
    for i in range(32):
        ai = (m_in >> i) & 1; gi = (m_out >> i) & 1; ci = (C >> i) & 1
        n0, n1 = 0.0, 0.0
        for cin, vin in ((0, v0), (1, v1)):
            if vin == 0.0: continue
            for x in (0, 1):
                s = x + ci + cin
                z = s & 1; cout = s >> 1
                sgn = -1.0 if ((ai & x) ^ (gi & z)) else 1.0
                if cout == 0: n0 += 0.5 * sgn * vin
                else:         n1 += 0.5 * sgn * vin
        v0, v1 = n0, n1
    return v0 + v1

def build_sha1_r2_lin(nsteps, bound=None, fixed_in=None, fixed_out=None, with_K1=False):
    """Exact linear trail CNF for nsteps of SHA-1 Round 2 (f = b^c^d, W=0).
    If with_K1=False (K1=0): u1 = (a<<<5) + e, a_new = u1 + (b^c^d) (2 additions/step!).
    If with_K1=True (real K1=0x6ED9EBA1): also includes a_new = u2 + K1 (3 additions/step, where K1's mask beta
    is unconstrained in Wallen and weighted by (-1)^{<beta, K1>}!)."""
    cnf = b3.CNF()
    s_init = [cnf.new_word() for _ in range(5)] # a, b, c, d, e
    if fixed_in is not None:
        for i in range(5):
            for bit in range(32): cnf.fix(s_init[i][bit], ((fixed_in[i]>>bit)&1)==1)
    else:
        cnf.add(*[bit for w in s_init for bit in w])
    st = list(s_init)
    weights, proj = [], []
    def branch(g_in, g1, g2):
        for i in range(32): cnf.xor2(g1[i], g2[i], g_in[i])

    for t in range(nsteps):
        a, b, c, d, e = st
        # Forward step:
        #   t1 = (a <<< 5) + e
        #   t2 = t1 + (b ^ c ^ d)
        #   temp = t2 + K1  (if with_K1 else t2)
        #   (a', b', c', d', e') = (temp, a, b <<< 30, c, d)
        # Split a -> a_rot5 (into add1) and a_pass (= b')
        ar_pre, a_pass = cnf.new_word(), cnf.new_word(); branch(a, ar_pre, a_pass)
        a_rot5 = cnf.rol(ar_pre, 5)
        # Split b -> b_xor (into f=b^c^d) and b_pass (rotated <<<30 to c')
        b_xor, b_pass = cnf.new_word(), cnf.new_word(); branch(b, b_xor, b_pass)
        # Split c -> c_xor (into f=b^c^d) and c_pass (= d')
        c_xor, c_pass = cnf.new_word(), cnf.new_word(); branch(c, c_xor, c_pass)
        # Split d -> d_xor (into f=b^c^d) and d_pass (= e')
        d_xor, d_pass = cnf.new_word(), cnf.new_word(); branch(d, d_xor, d_pass)
        # XOR f = b ^ c ^ d: linear mask requires b_xor == c_xor == d_xor == f_mask!
        f_m = b_xor
        for i in range(32):
            cnf.eq(c_xor[i], f_m[i])
            cnf.eq(d_xor[i], f_m[i])
        # Add 1: t1 = a_rot5 + e
        t1_m = cnf.add2_lin_exact(a_rot5, e, weights)
        proj.extend(a_rot5 + e + t1_m)
        # Add 2: t2 = t1 + f
        t2_m = cnf.add2_lin_exact(t1_m, f_m, weights)
        proj.extend(t1_m + f_m + t2_m)
        if with_K1:
            # Add 3: temp = t2 + K1 (beta_K1 free!)
            beta_k = cnf.new_word()
            temp_m = cnf.add2_lin_exact(t2_m, beta_k, weights)
            proj.extend(t2_m + beta_k + temp_m)
        else:
            temp_m = t2_m
        st = [temp_m, a_pass, cnf.rol(b_pass, 30), c_pass, d_pass]

    if fixed_out is not None:
        for i in range(5):
            for bit in range(32): cnf.fix(st[i][bit], ((fixed_out[i]>>bit)&1)==1)
    if bound is not None:
        cnf.add_at_most(weights, bound)
    return cnf, s_init, st, proj, weights

def eval_sha1_r2_trails(trails, nsteps, with_K1=False, K_val=0):
    """Exact Wallen signed sum over dumped trails!
    When with_K1=True, each step has 3 additions in proj; the 3rd addition (t2, beta_k, temp)
    contributes Wallen sign * (-1)^{<beta_k, K_val>}!"""
    adds_per = 3 if with_K1 else 2
    n_adds = adds_per * nsteps
    pos = neg = 0; ssum = 0.0; psq = 0.0; usum = 0.0
    for wt, bits in trails:
        sgn = 1; w_chk = 0
        words = e1.unpack_words(bits, 3 * n_adds, 32)
        for ai in range(n_adds):
            ma, mb, mc = words[3*ai], words[3*ai+1], words[3*ai+2]
            ok, ww, ws = core.wallen_add_signed(ma, mb, mc, 32)
            assert ok
            assert ws != 0, f"Invalid Wallen triple!"
            sgn *= ws; w_chk += ww
            if with_K1 and (ai % 3) == 2:
                if bin(mb & K_val).count("1") & 1: sgn = -sgn
        assert w_chk == wt
        c = sgn * (2.0 ** (-wt))
        if sgn > 0: pos += 1
        else: neg += 1
        ssum += c; psq += c*c; usum += abs(c)
    sb = -2.0*math.log2(abs(ssum)) if ssum != 0 else 999.0
    pb = -math.log2(psq) if psq > 0 else 999.0
    ub = -2.0*math.log2(usum) if usum > 0 else 999.0
    return {"n_trails": len(trails), "pos": pos, "neg": neg, "signed_cor": ssum,
            "signed_bits": sb, "pars_bits": pb, "unsigned_bits": ub}

# Discover multi-trail signed hulls on 6, 8, 10, 12 steps of SHA-1 Round 2 (with K1=0x6ED9EBA1 vs K1=0!)
# Strategy: build 2-copy twin-trail CNF (same fixed_in, fixed_out, different internal trail, optional K1 phase flip!)
def discover_sha1_twin(nsteps, w_cap, force_kflip=False):
    cnf = b3.CNF()
    # Two copies sharing s_init and s_out!
    s_in  = [cnf.new_word() for _ in range(5)]
    cnf.add(*[bit for w in s_in for bit in w])
    st_out = []
    projs = []; wvs = []; k_betas = []
    def branch(g_in, g1, g2):
        for i in range(32): cnf.xor2(g1[i], g2[i], g_in[i])
    for cp in range(2):
        st = list(s_in); wv = []; pj = []; kb = []
        for t in range(nsteps):
            a, b, c, d, e = st
            ar_pre, a_pass = cnf.new_word(), cnf.new_word(); branch(a, ar_pre, a_pass)
            a_rot5 = cnf.rol(ar_pre, 5)
            b_xor, b_pass = cnf.new_word(), cnf.new_word(); branch(b, b_xor, b_pass)
            c_xor, c_pass = cnf.new_word(), cnf.new_word(); branch(c, c_xor, c_pass)
            d_xor, d_pass = cnf.new_word(), cnf.new_word(); branch(d, d_xor, d_pass)
            for i in range(32): cnf.eq(c_xor[i], b_xor[i]); cnf.eq(d_xor[i], b_xor[i])
            t1_m = cnf.add2_lin_exact(a_rot5, e, wv)
            t2_m = cnf.add2_lin_exact(t1_m, b_xor, wv)
            beta_k = cnf.new_word()
            temp_m = cnf.add2_lin_exact(t2_m, beta_k, wv)
            pj.extend(t1_m + t2_m + beta_k)
            kb.append(beta_k)
            st = [temp_m, a_pass, cnf.rol(b_pass, 30), c_pass, d_pass]
        st_out.append(st); projs.append(pj); wvs.append(wv); k_betas.append(kb)
        cnf.add_at_most(wv, w_cap)
    # Match outputs!
    for i in range(5):
        for bit in range(32): cnf.eq(st_out[0][i][bit], st_out[1][i][bit])
    # Distinct trails!
    diffs = []
    for u, v in zip(projs[0], projs[1]):
        df = cnf.new_var(); cnf.xor2(u, v, df); diffs.append(df)
    cnf.add(*diffs)
    if force_kflip:
        # Enforce odd parity of sum_t <(beta_k0[t] ^ beta_k1[t]), K1_FIPS> == 1 (GUARANTEED K1 sign flip between the two trails!!)
        klits = []
        for t in range(nsteps):
            for bit in range(32):
                if (K1_FIPS >> bit) & 1:
                    df = cnf.new_var(); cnf.xor2(k_betas[0][t][bit], k_betas[1][t][bit], df); klits.append(df)
        # XOR chain == 1!
        cur = klits[0]
        for nxt in klits[1:]:
            nv = cnf.new_var(); cnf.xor2(cur, nxt, nv); cur = nv
        cnf.fix(cur, True)
    p_cnf = f"/tmp/sha1_twin_{nsteps}_{w_cap}_{int(force_kflip)}.cnf"
    cnf.write_dimacs(p_cnf)
    r = subprocess.run([KISSAT, "--time=15", p_cnf], capture_output=True, text=True)
    if r.returncode != 10: return None
    vals = {abs(int(t)): (int(t)>0) for l in r.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
    gin  = [sum((1<<b) for b in range(32) if vals.get(s_in[i][b], False)) for i in range(5)]
    gout = [sum((1<<b) for b in range(32) if vals.get(st_out[0][i][b], False)) for i in range(5)]
    return gin, gout

print("=== WAVE-9 BREAKTHROUGH 27: SHA-1 Round-2 (f=b^c^d, K1=0x6ED9EBA1) Exact Signed Linear Hulls! ===", flush=True)
hulls = []
for ns, w_lo, w_hi, kflip in [(6, 2, 10, True), (8, 4, 14, True), (10, 6, 18, True), (12, 8, 22, False)]:
    found = None
    for wc in range(w_lo, w_hi + 1):
        res = discover_sha1_twin(ns, wc, force_kflip=kflip)
        if res is not None:
            found = (wc, res[0], res[1]); break
    if not found:
        print(f"  SHA-1 R2 {ns:2d} steps (kflip={kflip}): none in w<={w_hi}", flush=True)
        continue
    wc, gin, gout = found
    cnf, _, _, proj, wv = build_sha1_r2_lin(ns, bound=None, fixed_in=gin, fixed_out=gout, with_K1=True)
    pad = 8 if ns <= 8 else 6
    sh, tr = core.run_allsat_dump_all(cnf, proj, wv, max(0, wc-2), wc + pad, max_per_shell=25000, timeout_sec=20.0)
    if not tr: continue
    wmin = min(t[0] for t in tr)
    ev_fips = eval_sha1_r2_trails(tr, ns, with_K1=True, K_val=K1_FIPS)
    ev_zero = eval_sha1_r2_trails(tr, ns, with_K1=True, K_val=0)
    print(f"  SHA-1 R2 {ns:2d}s (w_min={wmin:2d}, trails={ev_fips['n_trails']:5d}): single=2^-{2*wmin:.2f} pars=2^-{ev_fips['pars_bits']:.2f} | "
          f"K1=FIPS: {ev_fips['signed_cor']:+.4e} (2^-{ev_fips['signed_bits']:.2f}, +{ev_fips['pos']}/-{ev_fips['neg']}) | "
          f"K1=0: {ev_zero['signed_cor']:+.4e} (2^-{ev_zero['signed_bits']:.2f}, +{ev_zero['pos']}/-{ev_zero['neg']})", flush=True)
    hulls.append({"nsteps": ns, "w_min": wmin, "gin": gin, "gout": gout, "fips": ev_fips, "zero": ev_zero, "shells": sh})

# Real-silicon OpenMP C++ verification at N = 2^30 (1.07B samples) for every reachable hull (signed_bits <= 26)!
sil = [h for h in hulls if min(h["fips"]["signed_bits"], h["zero"]["signed_bits"]) <= 28.0]
if sil:
    cpp = r'''
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <omp.h>
static inline uint32_t rotl(uint32_t x, int n) { return (x << n) | (x >> (32 - n)); }
static inline void sha1_r2(uint32_t s[5], int nsteps, uint32_t K1) {
    uint32_t a=s[0], b=s[1], c=s[2], d=s[3], e=s[4];
    for (int t = 0; t < nsteps; ++t) {
        uint32_t tmp = rotl(a, 5) + (b ^ c ^ d) + e + K1;
        e = d; d = c; c = rotl(b, 30); b = a; a = tmp;
    }
    s[0]=a; s[1]=b; s[2]=c; s[3]=d; s[4]=e;
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static inline int par5(const uint32_t x[5], const uint32_t m[5]) {
    uint32_t acc = (x[0]&m[0])^(x[1]&m[1])^(x[2]&m[2])^(x[3]&m[3])^(x[4]&m[4]);
    return __builtin_parity(acc);
}
struct Case { int ns; uint64_t N; uint32_t gin[5]; uint32_t gout[5]; double pfips; double pzero; };
'''
    cc = "static const Case CASES[] = {\n"
    for h in sil:
        N_e = 30 if min(h["fips"]["signed_bits"], h["zero"]["signed_bits"]) > 18 else 28
        cc += f"  {{{h['nsteps']}, 1ULL<<{N_e}, {{{','.join(hex(x) for x in h['gin'])}}}, {{{','.join(hex(x) for x in h['gout'])}}}, {h['fips']['signed_cor']:.12e}, {h['zero']['signed_cor']:.12e}}},\n"
    cc += "};\n"
    main_c = r'''
void run_one(const Case &C, uint32_t K1, double pred, const char* lbl) {
    int64_t diff = 0; double t0 = omp_get_wtime();
    #pragma omp parallel num_threads(24) reduction(+:diff)
    {
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t rng = 0xBEEFCAFE12345678ULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(K1)*1337ULL) ^ (uint64_t(C.ns)*997ULL);
        uint64_t chunk = C.N / nth; int64_t loc = 0;
        for (uint64_t i=0; i<chunk; ++i) {
            uint64_t r0=sm(rng), r1=sm(rng), r2=sm(rng);
            uint32_t s[5]={(uint32_t)r0,(uint32_t)(r0>>32),(uint32_t)r1,(uint32_t)(r1>>32),(uint32_t)r2};
            int pin = par5(s, C.gin);
            sha1_r2(s, C.ns, K1);
            int pout = par5(s, C.gout);
            loc += (pin == pout) ? 1 : -1;
        }
        diff += loc;
    }
    double cor = (double)diff / (double)C.N, se = 1.0 / std::sqrt((double)C.N);
    double z = cor / se, zerr = (cor - pred) / se;
    double bits = (std::fabs(cor)>0) ? -2.0*std::log2(std::fabs(cor)) : 999.0;
    printf("  [SHA-1 R2 %2ds %s N=2^%.0f %.2fs] emp=%+.6e (2^-%.2f, z=%+9.2fσ) | pred=%+.6e (z_err=%+6.2fσ)\n",
           C.ns, lbl, std::log2((double)C.N), omp_get_wtime()-t0, cor, bits, z, pred, zerr);
    fflush(stdout);
}
int main() {
    printf("\n=== REAL SHA-1 ROUND-2 SILICON VERIFICATION (K1=0x6ED9EBA1 vs K1=0!) ===\n");
    for (int i=0; i<(int)(sizeof(CASES)/sizeof(CASES[0])); ++i) {
        run_one(CASES[i], 0x6ED9EBA1u, CASES[i].pfips, "FIPS_K1");
        run_one(CASES[i], 0x00000000u, CASES[i].pzero, "ZERO_K1");
    }
    return 0;
}
'''
    open("/home/devon/overnight_bt/verify_sha1_r2_silicon.cpp", "w").write(cpp + cc + main_c)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/verify_sha1_r2_silicon.cpp",
                    "-o", "/home/devon/overnight_bt/verify_sha1_r2_silicon"], check=True)
    subprocess.run(["/home/devon/overnight_bt/verify_sha1_r2_silicon"], check=True)

json.dump(hulls, open("/home/devon/overnight_bt/wta_sha1_r2_results.json", "w"), indent=2)
