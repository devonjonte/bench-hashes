#!/usr/bin/env python3
import sys, os, time, subprocess, json
sys.path.insert(0, "/home/devon/overnight_bt")
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import signed_arx_core as core
import blake3_arx_sat as b3
import wta_ascon_parallel as wa

blocked = []
results = []
for hi in range(5):
    nv, cl, A1, B1, proj, wv = wa.build_ascon_cnf(2, w_cap=12, twin=True)
    for gin_b, gout_b in blocked:
        cl.append([(-A1[0][i][z] if ((gin_b[i]>>z)&1) else A1[0][i][z]) for i in range(5) for z in range(64)])
    path = f"/tmp/asc2_h{hi}.cnf"
    with open(path, "w") as f:
        f.write(f"p cnf {nv} {len(cl)}\n")
        for c in cl: f.write(" ".join(map(str, c)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=15", path], capture_output=True, text=True)
    if p.returncode != 10: break
    vals = {}
    for line in p.stdout.splitlines():
        if line.startswith("v "):
            for tok in line.split()[1:]:
                v = int(tok)
                if v != 0: vals[abs(v)] = (v > 0)
    gin  = [sum((1<<z) for z in range(64) if vals[A1[0][i][z]]) for i in range(5)]
    gout = [sum((1<<z) for z in range(64) if vals[B1[1][i][z]]) for i in range(5)]
    blocked.append((gin, gout))
    nv2, cl2, _, _, proj2, wv2 = wa.build_ascon_cnf(2, w_cap=None, fixed_in=gin, fixed_out=gout, twin=False)
    cobj = b3.CNF(); cobj.nvars = nv2; cobj.clauses = cl2
    sh, raw = core.run_allsat_dump_all(cobj, proj2, wv2, 6, 16, max_per_shell=20000, timeout_sec=25.0)
    ev = wa.eval_ascon(raw, 2)
    # Also check ALL-WEIGHTS UNSAT via cadical + drat-trim if trails <= 8 and exact zero!!
    print(f"\n[NIST SP 800-232 Ascon 2r Hull #{hi}] w_min={ev['wmin']} trails={ev['n']} (+{ev['pos']}/-{ev['neg']}) | single=2^-{2*ev['wmin']:.2f} pars=2^-{ev['pars_b']:.2f} | REAL_RC={ev['s_rc']:+.4e} (2^-{ev['rc_b']:.2f}) | RC0={ev['s_0']:+.4e} (2^-{ev['k0_b']:.2f})", flush=True)
    gi_str = ",".join(hex(x)+"ULL" for x in gin)
    go_str = ",".join(hex(x)+"ULL" for x in gout)
    c_src = f"""
#include <stdio.h>
#include <stdint.h>
#include <math.h>
#include <omp.h>
static const uint64_t RC[2] = {{0xf0,0xe1}};
static inline uint64_t ror64(uint64_t x, int n){{ return (x>>n)|(x<<(64-n)); }}
static inline void ascon_2r(uint64_t s[5], int use_rc){{
    for(int r=0; r<2; r++){{
        if(use_rc) s[2] ^= RC[r];
        s[0]^=s[4]; s[4]^=s[3]; s[2]^=s[1];
        uint64_t t0=(~s[0])&s[1], t1=(~s[1])&s[2], t2=(~s[2])&s[3], t3=(~s[3])&s[4], t4=(~s[4])&s[0];
        s[0]^=t1; s[1]^=t2; s[2]^=t3; s[3]^=t4; s[4]^=t0;
        s[1]^=s[0]; s[0]^=s[4]; s[3]^=s[2]; s[2]=~s[2];
        if(r == 0){{
            s[0]^=ror64(s[0],19)^ror64(s[0],28);
            s[1]^=ror64(s[1],61)^ror64(s[1],39);
            s[2]^=ror64(s[2], 1)^ror64(s[2], 6);
            s[3]^=ror64(s[3],10)^ror64(s[3],17);
            s[4]^=ror64(s[4], 7)^ror64(s[4],41);
        }}
    }}
}}
int main(){{
    uint64_t gi[5]={{{gi_str}}};
    uint64_t go[5]={{{go_str}}};
    uint64_t N = 1ULL << 28;
    for(int ur=1; ur>=0; ur--){{
        long long eq=0;
        #pragma omp parallel for reduction(+:eq) schedule(static)
        for(uint64_t i=0;i<N;i++){{
            uint64_t z=0x20261212A5ULL + i*0x9e3779b97f4a7c15ULL;
            auto nx=[&](){{ z+=0x9e3779b97f4a7c15ULL; uint64_t t=z; t=(t^(t>>30))*0xbf58476d1ce4e5b9ULL; t=(t^(t>>27))*0x94d049bb133111ebULL; return t^(t>>31); }};
            uint64_t s[5]={{nx(),nx(),nx(),nx(),nx()}};
            uint64_t pi=0; for(int j=0;j<5;j++) pi^=(gi[j]&s[j]);
            ascon_2r(s, ur);
            uint64_t po=0; for(int j=0;j<5;j++) po^=(go[j]&s[j]);
            eq += (__builtin_parityll(pi^po)==0)?1:-1;
        }}
        double c=(double)eq/N, z=c*sqrt((double)N);
        printf("  [SILICON N=2^28 %s] cor=%+.6e (2^-%.2f) z=%+.2fσ\\n",
               ur?"REAL NIST RC":"RC = 0      ", c, c==0?99.0:-2*log2(fabs(c)), z);
    }}
    return 0;
}}
"""
    open(f"/tmp/sim_asc2_{hi}.cpp","w").write(c_src)
    subprocess.run(["g++","-O3","-march=native","-fopenmp",f"/tmp/sim_asc2_{hi}.cpp","-o",f"/tmp/sim_asc2_{hi}"], check=True)
    sim = subprocess.run([f"/tmp/sim_asc2_{hi}"], capture_output=True, text=True, check=True).stdout.strip()
    print(sim, flush=True)
    results.append({"id": hi, "gin": gin, "gout": gout, "ev": ev, "sim": sim})
json.dump(results, open("/home/devon/overnight_bt/wta_ascon_2r_results.json", "w"), indent=2)
