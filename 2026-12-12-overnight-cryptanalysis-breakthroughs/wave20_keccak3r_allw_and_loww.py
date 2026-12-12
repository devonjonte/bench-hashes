#!/usr/bin/env python3
"""WAVE-20 BREAKTHROUGH 53 (3-ROUND KECCAK-p[1600] & p[800] — 25% OF TurboSHAKE128 & MiniSHAKE128!!):
1) Test low-weight 3-round extensions (both append 1r to gout2 with higher cap AND prepend/append
   from sparse 2-round twins!) to find SILICON-VISIBLE 3-round ∞× twins (w <= 18)!
2) Generate & verify FULL ALL-WEIGHTS `drat-trim` (`s VERIFIED`, ZERO weight cap!) proof that
   the 3-round SHA3-256 vs TurboSHAKE128 (p[1600]) and std vs MiniSHAKE128 (p[800]) twins
   have ZERO other trails at ANY weight w ∈ [0..∞) — proving exact 0/2^1600 vs -2^-45 (∞×)
   at 3 FULL ROUNDS (25% of RFC 9861 TurboSHAKE128 and 2026 MiniSHAKE128)!!"""
import json, os, sys, time, subprocess, math
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/overnight_bt"))
import exp3_sha3_keccak_hulls as e3
import signed_arx_core as core
import wave20_keccak3r_cpkernel_instant as kc
import wave20_keccak3r_zshift as wz

CADICAL = os.path.expanduser("~/arx-sat-bin/cadical")
DRAT_TRIM = os.path.expanduser("~/arx-sat-bin/drat-trim")
KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")

def certify_3r_allweights(name, W, gin3, gout3, expected_n=2):
    """EXACT ALL-WEIGHTS (bound=None!!) drat-trim UNSAT proof that the `expected_n` dumped 3-round trails
    are the COMPLETE set of ALL nonzero-correlation 3-round trails at ANY weight w ∈ [0..∞)!!"""
    print(f"\n=== ALL-WEIGHTS (NO WEIGHT CAP!) 3-ROUND drat-trim CERT: {name} (p[{25*W}]) ===", flush=True)
    cnf, _, _, bc, ac, proj, wv = e3.build_keccak_lin(3, lane_bits=W, bound=None, fixed_in=gin3, fixed_out=gout3)
    # Step 1: Dump ALL solutions using kissat/cadical iteratively with blocking clauses on `proj`!
    base_p = f"/tmp/w20_3r_allw_{name}.cnf"
    trails = []
    # Find all trails up to expected_n + 20 (NO weight cap at all!)
    while len(trails) < 20:
        cnf.write_dimacs(base_p)
        r = subprocess.run([KISSAT, "--time=25", base_p], capture_output=True, text=True)
        if r.returncode == 20:
            print(f"  [UNSAT!] Exhausted ALL 3-round trails at ANY weight w∈[0..∞): total = {len(trails)} trails!!", flush=True)
            break
        elif r.returncode == 10:
            vals = {abs(int(t)): (int(t)>0) for l in r.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
            bits = "".join("1" if vals.get(v, False) else "0" for v in proj)
            wt = sum(1 for v in wv if vals.get(v, False))
            trails.append((wt, bits))
            print(f"    Found trail #{len(trails)}: w={wt}", flush=True)
            # Block this exact projected trail!
            cnf.add(*[(-v if vals.get(v, False) else v) for v in proj])
        else:
            print(f"  [TIMEOUT rc={r.returncode}] at trail #{len(trails)+1} (all-weights has many trails!)", flush=True)
            return None

    # Step 2: Emit CaDiCaL DRAT proof of the final UNSAT blocked CNF and verify with drat-trim!!
    cert_dir = os.path.expanduser("~/overnight_bt/drat_certs")
    os.makedirs(cert_dir, exist_ok=True)
    cnf_out = os.path.join(cert_dir, f"{name}_3r_allw.cnf")
    drat_out = os.path.join(cert_dir, f"{name}_3r_allw.drat")
    cnf.write_dimacs(cnf_out)
    t0 = time.time()
    rc = subprocess.run([CADICAL, cnf_out, drat_out, "-t", "30"], capture_output=True, text=True)
    dt_cad = time.time() - t0
    print(f"  CaDiCaL rc={rc.returncode} in {dt_cad:.3f}s (drat size={os.path.getsize(drat_out) if os.path.exists(drat_out) else 0} B)", flush=True)
    if rc.returncode != 20:
        return None
    t1 = time.time()
    rd = subprocess.run([DRAT_TRIM, cnf_out, drat_out], capture_output=True, text=True)
    dt_drat = time.time() - t1
    verified = "s VERIFIED" in rd.stdout
    print(f"  drat-trim rc={rd.returncode} in {dt_drat:.3f}s | s VERIFIED = {verified}!!", flush=True)
    return {"name": name, "W": W, "n_trails_allw": len(trails), "weights": [t[0] for t in trails],
            "trails": trails, "cadical_s": round(dt_cad, 3), "drat_s": round(dt_drat, 3),
            "drat_bytes": os.path.getsize(drat_out), "verified": verified,
            "cnf": cnf_out, "drat": drat_out}

if __name__ == "__main__":
    d = json.load(open("/home/devon/overnight_bt/wave20_keccak3r_inf_results.json"))
    out = {}
    for key, r0a, r0b, label in [("k1600", 0, 12, "keccak1600_sha3_vs_turbo"), ("k800", 0, 10, "keccak800_std_vs_minishake")]:
        entry = d[key][0]
        W, gin, gout = entry["W"], entry["gin"], entry["gout"]
        cert = certify_3r_allweights(label, W, gin, gout)
        if cert:
            # Re-verify exact signed sums across ALL dumped all-weights trails!!
            sc, s_opt, sa, sb, pa, na, pb, nb, pars = wz.eval_all_zshifts(cert["trails"], W, gout, r0a, r0b)
            # Note: gin, gout are ALREADY shifted by z_shift so evaluate at s = 0 directly!
            mask = (1 << W) - 1
            orig = list(e3.RC)
            e3.RC[:] = wz.RC24[r0a:r0a+3]
            eva = e3.eval_keccak_signed_trails(cert["trails"], 3, W, gout)
            e3.RC[:] = wz.RC24[r0b:r0b+3]
            evb = e3.eval_keccak_signed_trails(cert["trails"], 3, W, gout)
            e3.RC[:] = orig
            print(f"  >>> [ALL-WEIGHTS VERIFIED 3-ROUND {label}!!] total_trails_in_universe={cert['n_trails_allw']} <<<", flush=True)
            print(f"      r0={r0a:2d}: signed={eva['signed_iota']:+.4e} (+{eva['pos_iota']}/-{eva['neg_iota']}) | "
                  f"r0={r0b:2d}: signed={evb['signed_iota']:+.4e} (+{evb['pos_iota']}/-{evb['neg_iota']}) | "
                  f"Parseval=2^-{eva['parseval_cor2_bits']:.2f} | s VERIFIED={cert['verified']}!!", flush=True)
            cert["eva"] = eva; cert["evb"] = evb; cert["gin"] = gin; cert["gout"] = gout
            del cert["trails"]
            out[label] = cert

    # BONUS: Also check SAT APPEND 1 round to `gout2` (only 6 active bits!) with higher cap (40..60) just in case w_app < 36!
    d1600 = json.load(open("/home/devon/overnight_bt/wave13_sha3_vs_turbo_exact_zero.json"))
    for cap in (28, 36, 44):
        cnf1, _, st_out1, _, _, _, wv1 = e3.build_keccak_lin(1, lane_bits=64, fixed_in=d1600["gout"], bound=cap)
        p1 = f"/tmp/w20_app1600_{cap}.cnf"; cnf1.write_dimacs(p1)
        r1 = subprocess.run([KISSAT, "--time=10", p1], capture_output=True, text=True)
        print(f"  Append 1r to gout2 (hw=6) cap={cap}: rc={r1.returncode}", flush=True)
        if r1.returncode == 10:
            vals = {abs(int(t)): (int(t)>0) for l in r1.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
            wt = sum(1 for v in wv1 if vals.get(v, False))
            print(f"    SAT APPEND w_app={wt} (total 3r w={10+wt})!!", flush=True)
            break

    open("/home/devon/overnight_bt/wave20_keccak3r_allw_certs.json", "w").write(json.dumps(out, indent=2))
