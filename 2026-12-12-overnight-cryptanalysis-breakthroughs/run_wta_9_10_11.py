#!/usr/bin/env python3
import concurrent.futures, json, math, os, subprocess, sys, time
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/overnight_bt"))
import signed_arx_core as core
import exp2_sha256_hulls as e2
import exp5_sha2_sha3_fast as e5

K11 = [0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be]

def safe(fn, *args):
    try: return fn(*args)
    except Exception as ex: return {"error": str(ex)}

def run_hull_and_silicon(n_steps, w_min, w_max, gin, gout, log2N=31):
    cnf, _, _, proj, wvars = e2.build_sha256_lin(n_steps, fixed_in=gin, fixed_out=gout)
    t0 = time.monotonic()
    shells, trails = core.run_allsat_dump_all(cnf, proj, wvars, w_min, w_max, max_per_shell=25000, timeout_sec=60.0)
    print(f"  AllSAT {n_steps}s w in [{w_min}..{w_max}] finished in {time.monotonic()-t0:.1f}s! ({len(trails)} trails total)", flush=True)
    last_ev = None
    for wc in range(w_min, w_max + 1):
        sub = [tr for tr in trails if tr[0] <= wc]
        if not sub: continue
        ev = e2.eval_signed_sha256_trails(sub, n_steps, gout)
        sh = sum(1 for tr in trails if tr[0] == wc)
        print(f"    w<={wc:2d} (+{sh:5d}, cum={ev['n_trails']:6d}, FIPS +{ev['pos_fips']}/-{ev['neg_fips']}): "
              f"single=2^-{2*w_min:5.2f} | pars=2^-{ev['parseval_cor2_bits']:5.2f} | "
              f"FIPS_SGN={ev['signed_fips']:+.4e} (2^-{ev['fips_cor2_bits']:5.2f}, gain={2*w_min-ev['fips_cor2_bits']:+.2f}b) | "
              f"K0_SGN={ev['signed_k0']:+.4e} (2^-{ev['k0_cor2_bits']:5.2f})", flush=True)
        last_ev = ev
    if last_ev and (last_ev["fips_cor2_bits"] < 31.0 or last_ev["k0_cor2_bits"] < 31.0):
        c_src = f"""
#include <stdio.h>
#include <stdint.h>
#include <math.h>
#include <omp.h>
static const uint32_t K[11] = {{{','.join(hex(x)+'u' for x in K11)}}};
static inline uint32_t ror(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline void sha256_n(uint32_t s[8], int use_k){{
    uint32_t a=s[0],b=s[1],c=s[2],d=s[3],e=s[4],f=s[5],g=s[6],h=s[7];
    for(int r=0;r<{n_steps};r++){{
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
    uint64_t N = 1ULL << {log2N};
    for(int uk=1; uk>=0; uk--){{
        long long eq = 0;
        #pragma omp parallel for reduction(+:eq) schedule(static)
        for(uint64_t i=0;i<N;i++){{
            uint64_t z = 0x2026121299ULL + i * 0x9e3779b97f4a7c15ULL;
            auto nx=[&](){{ z+=0x9e3779b97f4a7c15ULL; uint64_t t=z; t=(t^(t>>30))*0xbf58476d1ce4e5b9ULL; t=(t^(t>>27))*0x94d049bb133111ebULL; return t^(t>>31); }};
            uint32_t s[8];
            for(int j=0;j<4;j++){{ uint64_t r=nx(); s[2*j]=(uint32_t)r; s[2*j+1]=(uint32_t)(r>>32); }}
            uint32_t pi=0; for(int j=0;j<8;j++) pi ^= (gi[j]&s[j]);
            sha256_n(s, uk);
            uint32_t po=0; for(int j=0;j<8;j++) po ^= (go[j]&s[j]);
            eq += (__builtin_parity(pi^po) == 0) ? 1 : -1;
        }}
        double cor = (double)eq / (double)N;
        double z = cor * sqrt((double)N);
        printf("  [SILICON {n_steps}s N=2^{log2N} %s] cor=%+.6e (cor^2=2^-%.2f) z=%+.2fσ\\n",
               uk ? "REAL FIPS K_r" : "K_r = 0      ", cor, cor==0?99.0:-2.0*log2(fabs(cor)), z);
    }}
    return 0;
}}
"""
        cp = f"/tmp/sim_s256_{n_steps}s.cpp"; bp = f"/tmp/sim_s256_{n_steps}s"
        open(cp, "w").write(c_src)
        subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", cp, "-o", bp], check=True)
        print(subprocess.run([bp], capture_output=True, text=True, check=True).stdout.strip(), flush=True)

if __name__ == "__main__":
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as ex:
        f9  = ex.submit(safe, e5.run_sha256_twin, 9,  24, 5)
        f10 = ex.submit(safe, e5.run_sha256_twin, 10, 28, 4)
        f11 = ex.submit(safe, e5.run_sha256_twin, 11, 32, 4)
        fm3 = ex.submit(safe, e5.run_keccak_twin, 3, 32, 24, 4)
        res = {"sha256_9s": f9.result(), "sha256_10s": f10.result(), "sha256_11s": f11.result(), "mini800_3r": fm3.result()}
    with open("/home/devon/overnight_bt/wta_sha256_9_10_11_mini3r.json", "w") as f:
        json.dump(res, f, indent=2)
    for k, v in res.items():
        if "error" in v: print(f"[{k}] ERROR: {v['error']}", flush=True)
        else:
            print(f"[{k}] keys={list(v.keys())[:10]} w_min={v.get('w_min')} n_trails={v.get('n_trails')} "
                  f"pars=2^-{v.get('parseval_cor2_bits',0):.2f} fips=2^-{v.get('fips_cor2_bits',0):.2f} "
                  f"k0=2^-{v.get('k0_cor2_bits',0):.2f} keccak_signed={v.get('signed_cor',0)}", flush=True)
    for steps, key in [(9, "sha256_9s"), (10, "sha256_10s"), (11, "sha256_11s")]:
        v = res[key]
        if "error" not in v and "gin" in v:
            print(f"\n>>> DEEP SHELLS + REAL FIPS 180-4 SILICON FOR {steps}-STEP SHA-256 <<<", flush=True)
            run_hull_and_silicon(steps, v["w_min"], v["w_min"] + 6, v["gin"], v["gout"], log2N=31)
