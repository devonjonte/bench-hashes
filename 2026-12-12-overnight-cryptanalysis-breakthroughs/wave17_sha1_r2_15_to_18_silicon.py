#!/usr/bin/env python3
"""WAVE-17 BREAKTHROUGH 48: PUSHING REAL FIPS 180-4 SHA-1 ROUND-2 (K1 = 0x6ED9EBA1)
SIGNED LINEAR HULLS PAST 14 STEPS TO 15, 16, 17, 18 STEPS + LIVE N = 2^34 (17.2B) SILICON!!"""
import concurrent.futures, json, os, sys, time, subprocess, math
sys.path.insert(0, os.path.expanduser("~/overnight_bt"))
import wta_sha1_r2_full20_fast as f20
import signed_arx_core as core

if __name__ == "__main__":
    print("=== WAVE-17 BREAKTHROUGH 48: Scanning min-weight SHA-1 Round-2 trails for 15, 16, 17, 18 steps!! ===", flush=True)
    jobs = []
    for ns, lo, hi in [(15, 14, 19), (16, 15, 21), (17, 17, 23), (18, 19, 25)]:
        for w in range(lo, hi + 1):
            jobs.append((ns, w))
    best = {}
    with concurrent.futures.ProcessPoolExecutor(max_workers=24) as ex:
        for ns, w, rc, dt, pay in ex.map(f20.probe_min, jobs):
            if rc == 10 and pay is not None:
                wt, gin, gout = pay
                print(f"  [SAT!! SHA-1 R2 {ns:2d}s] w_cap={w:2d} -> wt={wt:2d} (single=2^-{2*wt:.0f}) in {dt:.2f}s!", flush=True)
                if ns not in best or wt < best[ns][0]:
                    best[ns] = (wt, gin, gout)

    hulls = []
    for ns in sorted(best.keys()):
        wt, gin, gout = best[ns]
        print(f"\n>>> Found {ns}-step SHA-1 R2 (w_min={wt}, single=2^-{2*wt}): gin={[hex(x) for x in gin]} gout={[hex(x) for x in gout]} <<<", flush=True)
        hulls.append({"nsteps": ns, "w_min": wt, "gin": gin, "gout": gout})

    if not hulls:
        print("No hits found!"); sys.exit(0)

    # Compile & run LIVE N=2^33 / 2^34 REAL SHA-1 SILICON across all discovered 15..18-step hulls (both FIPS K1 and K1=0!)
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
struct Case { int ns; uint64_t N; uint32_t gin[5]; uint32_t gout[5]; int wmin; };
"""
    cc = "static const Case CASES[] = {\n"
    for h in hulls:
        N_e = 33 if h["nsteps"] <= 16 else 34
        gi = ",".join(hex(x) for x in h["gin"])
        go = ",".join(hex(x) for x in h["gout"])
        cc += f"  {{{h['nsteps']}, 1ULL<<{N_e}, {{{gi}}}, {{{go}}}, {h['w_min']}}},\n"
    cc += "};\n"
    main_c = f"""
void run_one(const Case &C, uint32_t K1, const char* lbl) {{
    int64_t diff = 0; double t0 = omp_get_wtime();
    #pragma omp parallel num_threads(24) reduction(+:diff)
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t rng = 0x54A11518CAFEULL ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL) ^ (uint64_t(K1)*1337ULL) ^ (uint64_t(C.ns)*997ULL);
        uint64_t chunk = C.N / nth; int64_t loc = 0;
        for (uint64_t i=0; i<chunk; ++i) {{
            uint64_t r0=sm(rng), r1=sm(rng), r2=sm(rng);
            uint32_t s[5]={{(uint32_t)r0,(uint32_t)(r0>>32),(uint32_t)r1,(uint32_t)(r1>>32),(uint32_t)r2}};
            int pin = par5(s, C.gin);
            sha1_r2(s, C.ns, K1);
            int pout = par5(s, C.gout);
            loc += (pin == pout) ? 1 : -1;
        }}
        diff += loc;
    }}
    double cor = (double)diff / (double)C.N, se = 1.0 / std::sqrt((double)C.N);
    double z = cor / se;
    double bits = (std::fabs(cor)>0) ? -2.0*std::log2(std::fabs(cor)) : 999.0;
    printf("  [SHA-1 R2 %2ds %s N=2^%.0f %.2fs] emp=%+.6e (2^-%.2f, z=%+8.2fσ) | single=2^-%d (gain=%+.2fb / %.1fx!!)\\n",
           C.ns, lbl, std::log2((double)C.N), omp_get_wtime()-t0, cor, bits, z, 2*C.wmin, 2*C.wmin - bits, std::pow(2.0, 2*C.wmin - bits));
    fflush(stdout);
}}
int main() {{
    printf("\\n=== WAVE-17 LIVE REAL-SHA-1 ROUND-2 SILICON (15..18 STEPS, UP TO N=2^34 = 17.18 BILLION!!) ===\\n");
    for (int i=0; i<{len(hulls)}; ++i) {{
        run_one(CASES[i], 0x6ED9EBA1u, "FIPS_K1");
        run_one(CASES[i], 0x00000000u, "ZERO_K1");
    }}
    return 0;
}}
"""
    open("/home/devon/overnight_bt/wave17_sha1_r2_15_18_silicon.cpp", "w").write(cpp + cc + main_c)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave17_sha1_r2_15_18_silicon.cpp",
                    "-o", "/home/devon/overnight_bt/wave17_sha1_r2_15_18_silicon"], check=True)
    subprocess.run(["/home/devon/overnight_bt/wave17_sha1_r2_15_18_silicon"], check=True)
    json.dump(hulls, open("/home/devon/overnight_bt/wave17_sha1_r2_15_18_hulls.json", "w"), indent=2)
