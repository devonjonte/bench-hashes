#!/usr/bin/env python3
import os, sys, time, subprocess, json, math
sys.path.insert(0, os.path.expanduser("~/overnight_bt"))
import wta_sha1_r2_full20_fast as f20
import signed_arx_core as core

hulls = []
for ns, w in [(13, 12), (14, 15)]:
    _, _, rc, dt, pay = f20.probe_min((ns, w))
    assert rc == 10
    wt, gin, gout = pay
    print(f"Found SHA-1 R2 {ns}s wt={wt} in {dt:.2f}s: gin={[hex(x) for x in gin]} gout={[hex(x) for x in gout]}", flush=True)
    cnf, _, _, proj, wv = f20.build_sha1_r2_lin(ns, bound=None, fixed_in=gin, fixed_out=gout, with_K1=True)
    sh, tr = core.run_allsat_dump_all(cnf, proj, wv, wt, wt + 4, max_per_shell=20000, timeout_sec=20.0)
    print(f"  dumped {len(tr)} trails across w={wt}..{wt+4} (shells={sh})", flush=True)
    ef = f20.eval_trails(tr, ns, f20.K1_FIPS)
    ez = f20.eval_trails(tr, ns, 0)
    print(f"  [SHA-1 R2 {ns}s] single=2^-{2*wt:.2f} pars=2^-{ef['pars_bits']:.2f} | FIPS={ef['signed_cor']:+.4e} (2^-{ef['signed_bits']:.2f}, +{ef['pos']}/-{ef['neg']}) | ZERO={ez['signed_cor']:+.4e} (2^-{ez['signed_bits']:.2f})", flush=True)
    hulls.append({"nsteps": ns, "w_min": wt, "gin": gin, "gout": gout, "fips": ef, "zero": ez})

cpp = r"""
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
    return __builtin_parity((x[0]&m[0])^(x[1]&m[1])^(x[2]&m[2])^(x[3]&m[3])^(x[4]&m[4]));
}
struct Case { int ns; uint64_t N; uint32_t gin[5]; uint32_t gout[5]; double pfips; double pzero; double wmin; };
"""
cc = "static const Case CASES[] = {\n"
for h in hulls:
    N_e = 32 if h["nsteps"] == 14 else 31
    gi = ",".join(hex(x) for x in h["gin"])
    go = ",".join(hex(x) for x in h["gout"])
    cc += f"  {{{h['nsteps']}, 1ULL<<{N_e}, {{{gi}}}, {{{go}}}, {h['fips']['signed_cor']:.12e}, {h['zero']['signed_cor']:.12e}, {h['w_min']}}},\n"
cc += "};\n"
main_c = r"""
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
    double z = cor / se;
    double bits = (std::fabs(cor)>0) ? -2.0*std::log2(std::fabs(cor)) : 999.0;
    printf("  [SHA-1 R2 %2ds %s N=2^%.0f %.2fs] emp=%+.6e (2^-%.2f, z=%+9.2fσ) | pred=%+.6e | single=2^-%.0f (gain=%+.2fb / %.1fx!!)\n",
           C.ns, lbl, std::log2((double)C.N), omp_get_wtime()-t0, cor, bits, z, pred, 2*C.wmin, 2*C.wmin - bits, pow(2.0, 2*C.wmin - bits));
    fflush(stdout);
}
int main() {
    printf("\n=== REAL SHA-1 ROUND-2 SILICON AT 13 & 14 STEPS (N=2^31 & N=2^32!!) ===\n");
    for (int i=0; i<2; ++i) {
        run_one(CASES[i], 0x6ED9EBA1u, CASES[i].pfips, "FIPS_K1");
        run_one(CASES[i], 0x00000000u, CASES[i].pzero, "ZERO_K1");
    }
    return 0;
}
"""
open("/home/devon/overnight_bt/verify_sha1_r2_13_14.cpp", "w").write(cpp + cc + main_c)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/verify_sha1_r2_13_14.cpp",
                "-o", "/home/devon/overnight_bt/verify_sha1_r2_13_14"], check=True)
subprocess.run(["/home/devon/overnight_bt/verify_sha1_r2_13_14"], check=True)
json.dump(hulls, open("/home/devon/overnight_bt/wta_sha1_r2_13_14_results.json", "w"), indent=2)
