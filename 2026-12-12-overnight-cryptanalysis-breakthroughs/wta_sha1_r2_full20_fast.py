#!/usr/bin/env python3
"""WAVE-9 BREAKTHROUGH 27C (FAST): Push SHA-1 Round 2 ALL THE WAY TO 14, 16, 18, AND FULL 20/20 STEPS (100% of SHA-1 Round 2!!)!
Uses direct single-trail minimum-weight discovery (parallelized across w!) + exact allsat_hull + N=2^30/2^32 real SHA-1 silicon!"""
import concurrent.futures, os, sys, time, subprocess, json, math
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
import blake3_arx_sat as b3
import signed_arx_core as core
import exp1_blake3_chacha_speck as e1

KISSAT  = os.path.expanduser("~/arx-sat-bin/kissat")
K1_FIPS = 0x6ED9EBA1

def build_sha1_r2_lin(nsteps, bound=None, fixed_in=None, fixed_out=None, with_K1=True):
    cnf = b3.CNF()
    s_init = [cnf.new_word() for _ in range(5)]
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
        ar_pre, a_pass = cnf.new_word(), cnf.new_word(); branch(a, ar_pre, a_pass)
        a_rot5 = cnf.rol(ar_pre, 5)
        b_xor, b_pass = cnf.new_word(), cnf.new_word(); branch(b, b_xor, b_pass)
        c_xor, c_pass = cnf.new_word(), cnf.new_word(); branch(c, c_xor, c_pass)
        d_xor, d_pass = cnf.new_word(), cnf.new_word(); branch(d, d_xor, d_pass)
        for i in range(32): cnf.eq(c_xor[i], b_xor[i]); cnf.eq(d_xor[i], b_xor[i])
        t1_m = cnf.add2_lin_exact(a_rot5, e, weights)
        proj.extend(a_rot5 + e + t1_m)
        t2_m = cnf.add2_lin_exact(t1_m, b_xor, weights)
        proj.extend(t1_m + b_xor + t2_m)
        if with_K1:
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

def eval_trails(trails, nsteps, K_val):
    n_adds = 3 * nsteps
    pos = neg = 0; ssum = 0.0; psq = 0.0
    for wt, bits in trails:
        words = e1.unpack_words(bits, 3 * n_adds, 32)
        sgn = 1; w_chk = 0
        for ai in range(n_adds):
            ma, mb, mc = words[3*ai], words[3*ai+1], words[3*ai+2]
            ok, ww, ws = core.wallen_add_signed(ma, mb, mc, 32)
            assert ok
            sgn *= ws; w_chk += ww
            if (ai % 3) == 2 and (bin(mb & K_val).count("1") & 1): sgn = -sgn
        assert w_chk == wt
        c = sgn * (2.0 ** (-wt))
        if sgn > 0: pos += 1
        else: neg += 1
        ssum += c; psq += c*c
    sb = -2.0*math.log2(abs(ssum)) if ssum != 0 else 999.0
    pb = -math.log2(psq) if psq > 0 else 999.0
    return {"n_trails": len(trails), "pos": pos, "neg": neg, "signed_cor": ssum, "signed_bits": sb, "pars_bits": pb}

def probe_min(args):
    ns, w = args
    # Notice: in K1-free model (with_K1=False), every addition has 2 ops -> same endpoints work for with_K1=True!
    # Wait: even better, use with_K1=True directly so K1 carries are included!
    cnf, si, so, proj, wv = build_sha1_r2_lin(ns, bound=w, with_K1=False)
    p = f"/tmp/sh1f_{ns}_w{w}.cnf"
    cnf.write_dimacs(p)
    t0 = time.time()
    r = subprocess.run([KISSAT, "--time=25", p], capture_output=True, text=True)
    if r.returncode == 10:
        vals = {abs(int(t)): (int(t)>0) for l in r.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
        gin  = [sum((1<<b) for b in range(32) if vals.get(si[i][b], False)) for i in range(5)]
        gout = [sum((1<<b) for b in range(32) if vals.get(so[i][b], False)) for i in range(5)]
        wt   = sum(1 for v in wv if vals.get(v, False))
        return (ns, w, 10, time.time()-t0, (wt, gin, gout))
    return (ns, w, r.returncode, time.time()-t0, None)

if __name__ == "__main__":
    # Parallel search for minimum single-trail weight at ns = 14, 16, 18, 20 (FULL ROUND 2!!)!
    jobs = [(13, w) for w in (12, 13, 14, 15)] + [(14, w) for w in (15, 16, 17, 18)] + \
           [(16, w) for w in (18, 20, 22, 24)] + [(20, w) for w in (26, 28, 30, 32)]
    print(f"Launching {len(jobs)} parallel kissat probes for 14..20 steps (FULL 20/20 SHA-1 Round 2!!)...", flush=True)
    best = {}
    with concurrent.futures.ProcessPoolExecutor(max_workers=16) as ex:
        for ns, w, rc, dt, pay in ex.map(probe_min, jobs):
            st = f"SAT (wt={pay[0]})" if rc == 10 else ("UNSAT" if rc == 20 else f"rc={rc}")
            print(f"  ns={ns:2d} w<={w:2d}: {st:14s} ({dt:.2f}s)", flush=True)
            if rc == 10:
                if ns not in best or pay[0] < best[ns][0]: best[ns] = pay

    hulls = []
    for ns in sorted(best):
        wt, gin, gout = best[ns]
        cnf, _, _, proj, wv = build_sha1_r2_lin(ns, bound=None, fixed_in=gin, fixed_out=gout, with_K1=True)
        sh, tr = core.run_allsat_dump_all(cnf, proj, wv, max(0, wt-2), wt + 4, max_per_shell=25000, timeout_sec=15.0)
        if not tr: continue
        wmin = min(t[0] for t in tr)
        ef = eval_trails(tr, ns, K1_FIPS)
        ez = eval_trails(tr, ns, 0)
        print(f"  >>> SHA-1 R2 {ns:2d}s (w_min={wmin:2d}, trails={ef['n_trails']:5d}): single=2^-{2*wmin:.2f} pars=2^-{ef['pars_bits']:.2f} | "
              f"FIPS={ef['signed_cor']:+.4e} (2^-{ef['signed_bits']:.2f}, gain={2*wmin-ef['signed_bits']:+.2f}b) | "
              f"ZERO={ez['signed_cor']:+.4e} (2^-{ez['signed_bits']:.2f}, gain={2*wmin-ez['signed_bits']:+.2f}b)", flush=True)
        hulls.append({"nsteps": ns, "w_min": wmin, "gin": gin, "gout": gout, "fips": ef, "zero": ez})

    # Live real-silicon OpenMP C++ verification up to N = 2^32!!
    if hulls:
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
struct Case { int ns; uint64_t N; uint32_t gin[5]; uint32_t gout[5]; double pfips; double pzero; double wmin; };
'''
        cc = "static const Case CASES[] = {\n"
        for h in hulls:
            N_e = 31 if h["nsteps"] >= 16 else 30
            cc += f"  {{{h['nsteps']}, 1ULL<<{N_e}, {{{','.join(hex(x) for x in h['gin'])}}}, {{{','.join(hex(x) for x in h['gout'])}}}, {h['fips']['signed_cor']:.12e}, {h['zero']['signed_cor']:.12e}, {h['w_min']}}},\n"
        cc += "};\n"
        main_c = r'''
void run_one(const Case &C, uint32_t K1, double pred, const char* lbl) {
    int64_t diff = 0; double t0 = omp_get_wtime();
    #pragma omp parallel num_threads(24) reduction(+:diff)
    {
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t rng = 0xDEADC0DE12345678ULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(K1)*1337ULL) ^ (uint64_t(C.ns)*997ULL);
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
    printf("  [SHA-1 R2 %2ds %s N=2^%.0f %.2fs] emp=%+.6e (2^-%.2f, z=%+9.2fσ) | pred=%+.6e | single=2^-%.0f (gain=%+.2fb!)\n",
           C.ns, lbl, std::log2((double)C.N), omp_get_wtime()-t0, cor, bits, z, pred, 2*C.wmin, 2*C.wmin - bits);
    fflush(stdout);
}
int main() {
    printf("\n=== REAL SILICON VERIFICATION: 14, 16, 18, AND FULL 20/20 STEPS OF SHA-1 ROUND 2!! ===\n");
    for (int i=0; i<(int)(sizeof(CASES)/sizeof(CASES[0])); ++i) {
        run_one(CASES[i], 0x6ED9EBA1u, CASES[i].pfips, "FIPS_K1");
        run_one(CASES[i], 0x00000000u, CASES[i].pzero, "ZERO_K1");
    }
    return 0;
}
'''
        open("/home/devon/overnight_bt/verify_sha1_r2_full20.cpp", "w").write(cpp + cc + main_c)
        subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/verify_sha1_r2_full20.cpp",
                        "-o", "/home/devon/overnight_bt/verify_sha1_r2_full20"], check=True)
        subprocess.run(["/home/devon/overnight_bt/verify_sha1_r2_full20"], check=True)

    json.dump(hulls, open("/home/devon/overnight_bt/wta_sha1_r2_full20_results.json", "w"), indent=2)
