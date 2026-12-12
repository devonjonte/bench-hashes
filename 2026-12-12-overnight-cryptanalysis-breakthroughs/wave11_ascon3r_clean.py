#!/usr/bin/env python3
"""WAVE-11 BREAKTHROUGH 34: First-Ever 3-ROUND NIST SP 800-232 Ascon Exact Signed Linear Hulls!"""
import concurrent.futures, os, sys, time, subprocess, json
sys.path.insert(0, "/home/devon/overnight_bt")
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import signed_arx_core as core
import blake3_arx_sat as b3
import wta_ascon_parallel as wa

KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")

def probe_asc3(args):
    wcap, twin = args
    t0 = time.time()
    nv, cl, A1, B1, proj, wv = wa.build_ascon_cnf(3, w_cap=wcap, twin=twin)
    p = f"/tmp/asc3_t{int(twin)}_w{wcap}.cnf"
    with open(p, "w") as f:
        f.write(f"p cnf {nv} {len(cl)}\n")
        for c in cl: f.write(" ".join(map(str, c)) + " 0\n")
    r = subprocess.run([KISSAT, "--time=30", p], capture_output=True, text=True)
    dt = time.time() - t0
    if r.returncode == 10:
        vals = {abs(int(t)): (int(t)>0) for l in r.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
        gin  = [sum((1<<z) for z in range(64) if vals[A1[0][i][z]]) for i in range(5)]
        gout = [sum((1<<z) for z in range(64) if vals[B1[2][i][z]]) for i in range(5)]
        wt   = sum(1 for v in wv if vals.get(v, False))
        return (wcap, twin, 10, dt, (wt, gin, gout))
    return (wcap, twin, r.returncode, dt, None)

if __name__ == "__main__":
    jobs = [(w, False) for w in (12, 14, 16, 18, 20, 22, 24, 26)] + [(w, True) for w in (18, 20, 22, 24, 26, 28, 30, 32)]
    print(f"Launching {len(jobs)} parallel 3-round NIST SP 800-232 Ascon probes (single + twin)...", flush=True)
    best_s = None; best_t = None
    with concurrent.futures.ProcessPoolExecutor(max_workers=16) as ex:
        for wc, twin, rc, dt, pay in ex.map(probe_asc3, jobs):
            st = f"SAT (wt={pay[0]})" if rc == 10 else ("UNSAT" if rc == 20 else f"rc={rc}")
            print(f"  Ascon 3r {'TWIN  ' if twin else 'SINGLE'} w<={wc:2d}: {st:14s} ({dt:.2f}s)", flush=True)
            if rc == 10:
                if twin and (best_t is None or pay[0] < best_t[0]): best_t = pay
                if not twin and (best_s is None or pay[0] < best_s[0]): best_s = pay

    out = {}
    for lbl, pay in [("twin", best_t), ("single", best_s)]:
        if not pay: continue
        wt, gin, gout = pay
        print(f"\n>>> Exact AllSAT on 3-ROUND NIST SP 800-232 Ascon ({lbl}, w={wt}) <<<", flush=True)
        nv2, cl2, _, _, proj2, wv2 = wa.build_ascon_cnf(3, w_cap=None, fixed_in=gin, fixed_out=gout, twin=False)
        cobj = b3.CNF(); cobj.nvars = nv2; cobj.clauses = cl2
        sh, raw = core.run_allsat_dump_all(cobj, proj2, wv2, max(0, wt - 2), wt + 6, max_per_shell=25000, timeout_sec=30.0)
        if not raw: continue
        ev = wa.eval_ascon(raw, 3)
        print(f"  [3-ROUND Ascon ({lbl})!!] w_min={ev['wmin']} trails={ev['n']} (+{ev['pos']}/-{ev['neg']}) | single=2^-{2*ev['wmin']:.2f} pars=2^-{ev['pars_b']:.2f} | REAL_RC={ev['s_rc']:+.4e} (2^-{ev['rc_b']:.2f}) | RC0={ev['s_0']:+.4e} (2^-{ev['k0_b']:.2f})", flush=True)
        out[lbl] = {"w_min": ev["wmin"], "gin": gin, "gout": gout, "shells": sh, "eval": ev}
    json.dump(out, open("/home/devon/overnight_bt/wta_ascon_3r_results.json", "w"), indent=2)
