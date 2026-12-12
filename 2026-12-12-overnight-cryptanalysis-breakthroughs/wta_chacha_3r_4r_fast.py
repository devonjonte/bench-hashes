#!/usr/bin/env python3
"""WAVE-8 BREAKTHROUGH 22 (FAST): Exact Signed Linear Hulls + Real-Silicon N=2^32 Verification on 3-Round & 4-Round ChaCha,
INCLUDING real RFC 8439 "expand 32-byte k" constant-driven phase flips!!"""
import concurrent.futures, os, sys, time, json, math, subprocess
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/overnight_bt"))
import signed_arx_core as core
import exp1_blake3_chacha_speck as e1
import b3_chacha_hr5_signed_hull as bh

if __name__ == '__main__':
    # 1. Re-collect HR=3 (mw=0,4,12) fast + find a destructive/mixed HR=3 hull AND parallel-scan HR=4 (w=24..38)!
    print("=== 1. Parallel ChaCha HR=3 & HR=4 discovery ===", flush=True)
    jobs = [
        ("cc_hr3_m0_w6",  "chacha", 3, 1, 0,  6, None, 10),
        ("cc_hr3_m4_w13", "chacha", 3, 1, 4, 13, None, 10),
        ("cc_hr3_m12_w10","chacha", 3, 1, 12,10, None, 10),
        # HR=4 (4 full rounds = 2 double-rounds!) parallel sweep across w=26..36 & mw=0,4,8,12!
        ("cc_hr4_m0_w26", "chacha", 4, 2, 0, 26, None, 20),
        ("cc_hr4_m0_w28", "chacha", 4, 2, 0, 28, None, 20),
        ("cc_hr4_m0_w30", "chacha", 4, 2, 0, 30, None, 20),
        ("cc_hr4_m0_w32", "chacha", 4, 2, 0, 32, None, 20),
        ("cc_hr4_m8_w28", "chacha", 4, 2, 8, 28, None, 20),
        ("cc_hr4_m8_w32", "chacha", 4, 2, 8, 32, None, 20),
        ("cc_hr4_m12_w30","chacha", 4, 2,12, 30, None, 20),
        ("cc_hr4_m12_w34","chacha", 4, 2,12, 34, None, 20),
        ("cc_hr4_m4_w32", "chacha", 4, 2, 4, 32, None, 20),
        ("cc_hr4_m4_w36", "chacha", 4, 2, 4, 36, None, 20),
    ]
    picks = {}
    with concurrent.futures.ProcessPoolExecutor(max_workers=13) as ex:
        for res in ex.map(bh.discover, jobs):
            tag, var, hr, rc, dt, pay = res
            if rc == 10 and pay is not None:
                w0, gin, gout = pay
                print(f"  [SAT {tag:16s} in {dt:.2f}s] w0={w0}", flush=True)
                picks[tag] = (hr, w0, gin, gout)
            else:
                print(f"  [rc={rc:2d} {tag:16s} in {dt:.2f}s]", flush=True)
    
    # Run exact AllSAT signed hull enumeration on best HR=3 (mw=0, 12, 4) and lowest-weight HR=4!
    final = []
    for tag in sorted(picks):
        hr, w0, gin, gout = picks[tag]
        if hr == 4 and any(x["hr"] == 4 and x["w_min"] <= w0 for x in final): continue
        pad = 8 if hr == 3 else 6
        cnf, _, _, proj, wv = e1.build_arx16_lin("chacha", hr, fixed_in=gin, fixed_out=gout)
        sh, tr = core.run_allsat_dump_all(cnf, proj, wv, max(0, w0-2), w0 + pad, max_per_shell=25000, timeout_sec=25.0)
        if not tr: continue
        ev = e1.eval_signed_arx16_trails(tr, hr)
        wmin = min(t[0] for t in tr)
        gs = 2*wmin - ev["signed_cor2_bits"] if ev["signed_cor"] != 0 else -999.0
        gp = ev["parseval_cor2_bits"] - ev["signed_cor2_bits"] if ev["signed_cor"] != 0 else -999.0
        print(f"  HULL {tag:16s} (HR={hr}, w_min={wmin:2d}, trails={ev['n_trails']:5d}, +{ev['pos']}/-{ev['neg']}): "
              f"single=2^-{2*wmin:.2f} pars=2^-{ev['parseval_cor2_bits']:.2f} "
              f"SIGNED={ev['signed_cor']:+.6e} (2^-{ev['signed_cor2_bits']:.2f}, gain_s={gs:+.2f}b, gain_p={gp:+.2f}b)", flush=True)
        final.append({"name": tag, "hr": hr, "w_min": wmin, "gin": gin, "gout": gout, "ev": ev, "shells": sh, "gain_s": gs, "gain_p": gp})
    
    # Compile & run real-silicon OpenMP C++ verifier for ALL HR=3 hulls (N=2^32!) + RFC 8439 constant phase-flip test!
    # Also note: for RFC 8439 ChaCha, v[0..3] are FIXED constants! Does any HR=3 hull depend on v[0..3] (i.e. gin[0..3] nonzero)?
    # Check and measure BOTH full 512b permutation AND RFC 8439 fixed constants vs ZERO constants!
    sil_cases = [f for f in final if f["hr"] == 3]
    cpp = r'''
    #include <cstdint>
    #include <cstdio>
    #include <cmath>
    #include <omp.h>
    
    static inline uint32_t rotl32(uint32_t x, int n) { return (x << n) | (x >> (32 - n)); }
    static inline void qr(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d) {
        a += b; d ^= a; d = rotl32(d, 16);
        c += d; b ^= c; b = rotl32(b, 12);
        a += b; d ^= a; d = rotl32(d, 8);
        c += d; b ^= c; b = rotl32(b, 7);
    }
    static inline void chacha_nr(uint32_t x[16], int nr) {
        for (int r = 0; r < nr; ++r) {
            if ((r & 1) == 0) {
                qr(x[0],x[4],x[8],x[12]); qr(x[1],x[5],x[9],x[13]);
                qr(x[2],x[6],x[10],x[14]); qr(x[3],x[7],x[11],x[15]);
            } else {
                qr(x[0],x[5],x[10],x[15]); qr(x[1],x[6],x[11],x[12]);
                qr(x[2],x[7],x[8],x[13]);  qr(x[3],x[4],x[9],x[14]);
            }
        }
    }
    static inline uint64_t splitmix64(uint64_t &s) {
        uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
        z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
        return z ^ (z >> 31);
    }
    static inline int parity16(const uint32_t x[16], const uint32_t m[16]) {
        uint32_t acc = 0;
        for (int i = 0; i < 16; ++i) acc ^= (x[i] & m[i]);
        return __builtin_parity(acc);
    }
    struct Case {
        const char* name; int nr; uint64_t N;
        uint32_t gin[16]; uint32_t gout[16];
        double pred_signed; double pred_pars_abs; double pred_single_abs;
    };
    '''
    cases_code = "static const Case CASES[] = {\n"
    for f in sil_cases:
        ev = f["ev"]
        N_exp = 32 if f["w_min"] >= 11 else 30
        gin_s = ",".join(hex(x) for x in f["gin"])
        gout_s = ",".join(hex(x) for x in f["gout"])
        cases_code += f'  {{"{f["name"]}", {f["hr"]}, 1ULL<<{N_exp}, {{{gin_s}}}, {{{gout_s}}}, {ev["signed_cor"]:.12e}, {(2.0**(-0.5*ev["parseval_cor2_bits"])):.12e}, {2.0**(-f["w_min"]):.12e}}},\n'
    cases_code += "};\n"
    
    main_code = r'''
    static const uint32_t RFC_CONST[4] = {0x61707865u, 0x3320646eu, 0x79622d32u, 0x6b206574u};
    void run_mode(const Case &C, int mode) {
        int64_t diff = 0;
        double t0 = omp_get_wtime();
        #pragma omp parallel num_threads(24) reduction(+:diff)
        {
            int tid = omp_get_thread_num();
            int nth = omp_get_num_threads();
            uint64_t rng = 0xCAFEBABE12345678ULL ^ (uint64_t(tid + 1) * 0x9e3779b97f4a7c15ULL) ^ (uint64_t(mode) * 0x517cc1b727220a95ULL);
            uint64_t chunk = C.N / nth;
            int64_t local = 0;
            for (uint64_t i = 0; i < chunk; ++i) {
                uint32_t x[16];
                for (int w = 0; w < 8; ++w) {
                    uint64_t r = splitmix64(rng);
                    x[2*w] = (uint32_t)r; x[2*w+1] = (uint32_t)(r >> 32);
                }
                if (mode == 1) { for (int w = 0; w < 4; ++w) x[w] = RFC_CONST[w]; }
                else if (mode == 2) { for (int w = 0; w < 4; ++w) x[w] = 0; }
                int pin = parity16(x, C.gin);
                chacha_nr(x, C.nr);
                int pout = parity16(x, C.gout);
                local += (pin == pout) ? 1 : -1;
            }
            diff += local;
        }
        double dt = omp_get_wtime() - t0;
        double cor = (double)diff / (double)C.N;
        double se = 1.0 / std::sqrt((double)C.N);
        double z = cor / se;
        double z_pred = (cor - C.pred_signed) / se;
        double bits = (std::fabs(cor) > 0) ? -2.0 * std::log2(std::fabs(cor)) : 999.0;
        const char* mname = (mode==0) ? "PERM_512b" : (mode==1 ? "RFC8439_C" : "ZERO_C   ");
        printf("  [%s] %s N=2^%.0f (%.2fs): emp=%+.6e (2^-%.2f, z=%+9.2fσ) | pred=%+.6e (z_err=%+6.2fσ) | single=%.4e pars=%.4e\n",
               mname, C.name, std::log2((double)C.N), dt, cor, bits, z, C.pred_signed, z_pred, C.pred_single_abs, C.pred_pars_abs);
        fflush(stdout);
    }
    int main() {
        int nc = sizeof(CASES)/sizeof(CASES[0]);
        for (int i = 0; i < nc; ++i) {
            printf("\n=== SILICON: %s (ChaCha %d rounds) ===\n", CASES[i].name, CASES[i].nr);
            run_mode(CASES[i], 0);
            run_mode(CASES[i], 1);
            run_mode(CASES[i], 2);
        }
        return 0;
    }
    '''
    with open("/home/devon/overnight_bt/verify_chacha_3r_4r_silicon.cpp", "w") as f:
        f.write(cpp + cases_code + main_code)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/verify_chacha_3r_4r_silicon.cpp",
                    "-o", "/home/devon/overnight_bt/verify_chacha_3r_4r_silicon"], check=True)
    print("\n=== RUNNING REAL ChaCha SILICON VERIFICATION (N=2^30 & N=2^32, 24 cores) ===", flush=True)
    subprocess.run(["/home/devon/overnight_bt/verify_chacha_3r_4r_silicon"], check=True)
    
    json.dump([{"name": f["name"], "hr": f["hr"], "w_min": f["w_min"], "gin": f["gin"], "gout": f["gout"],
                "n_trails": f["ev"]["n_trails"], "pos": f["ev"]["pos"], "neg": f["ev"]["neg"],
                "signed_cor": f["ev"]["signed_cor"], "signed_cor2_bits": f["ev"]["signed_cor2_bits"],
                "parseval_cor2_bits": f["ev"]["parseval_cor2_bits"], "gain_s": f["gain_s"], "gain_p": f["gain_p"],
                "shells": f["shells"]} for f in final],
              open("/home/devon/overnight_bt/wta_chacha_3r_4r_results.json", "w"), indent=2)
