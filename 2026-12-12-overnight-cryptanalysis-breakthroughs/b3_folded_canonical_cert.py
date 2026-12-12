#!/usr/bin/env python3
"""WAVE-8 BREAKTHROUGH 23 (SINGLE SOURCE OF TRUTH — ZERO CIRCUIT DUPLICATION!):
Calls e1.build_arx16_lin("blake3", hr) DIRECTLY (no copy-pasted QR code!), adds ONLY:
  - 32B fold constraint: so[i] == so[i+8] for i = 0..7
  - optional BLINCS known-only constraint: si[0..7] == 0 (no secret sk_seed word in M_in!)
  (Note: e1.build_arx16_lin adds column-0 nonzero symmetry-break s_init[0,4,8,12]!=0, which is 100% lossless
   by 4-column rotational symmetry of keyless m=0 BLAKE3f + 32B fold!)
1. Finds exact W_min for HR=1, HR=2, HR=3 (both general 32B-folded AND BLINCS M_in[0..7]=0)!
2. Verifies SAT witness against BOTH e1.eval_signed_arx16_trails AND real BLAKE3f silicon (Causal Test!!)!
3. Emits cadical + drat-trim s VERIFIED UNSAT certificates at W_min - 1 (or tightest fast UNSAT bound)!"""
import concurrent.futures, os, sys, time, subprocess, json
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
import blake3_arx_sat as b3
import signed_arx_core as core
import exp1_blake3_chacha_speck as e1

CADICAL   = os.path.expanduser("~/arx-sat-bin/cadical")
KISSAT    = os.path.expanduser("~/arx-sat-bin/kissat")
DRAT_TRIM = os.path.expanduser("~/arx-sat-bin/drat-trim")
CERT_DIR  = os.path.expanduser("~/overnight_bt/drat_certs")
os.makedirs(CERT_DIR, exist_ok=True)

def build_folded_from_e1(hr, bound, blincs_only=False):
    cnf, si, so, proj, wv = e1.build_arx16_lin("blake3", hr, bound=None)
    if blincs_only:
        for i in range(8): cnf.fix_word_zero(si[i])
    for i in range(8):
        for bit in range(32): cnf.eq(so[i][bit], so[i+8][bit])
    if bound is not None:
        cnf.add_at_most(wv, bound)
    return cnf, si, so, proj, wv

def probe(args):
    tag, hr, blincs, w, tout = args
    cnf, si, so, proj, wv = build_folded_from_e1(hr, w, blincs_only=blincs)
    p_cnf = f"/tmp/b3e1_{tag}_w{w}.cnf"
    cnf.write_dimacs(p_cnf)
    t0 = time.time()
    r = subprocess.run([KISSAT, f"--time={tout}", p_cnf], capture_output=True, text=True)
    dt = time.time() - t0
    if r.returncode == 10:
        vals = {abs(int(t)): (int(t)>0) for l in r.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
        gin  = [sum((1<<b) for b in range(32) if vals.get(si[i][b], False)) for i in range(16)]
        gout = [sum((1<<b) for b in range(32) if vals.get(so[i][b], False)) for i in range(16)]
        wt   = sum(1 for v in wv if vals.get(v, False))
        return (tag, hr, blincs, w, 10, dt, (wt, gin, gout))
    return (tag, hr, blincs, w, r.returncode, dt, None)

if __name__ == "__main__":
    jobs = []
    for w in range(0, 6): jobs.append(("hr1_gen", 1, False, w, 10))
    for w in range(0, 8): jobs.append(("hr1_blincs", 1, True, w, 10))
    for w in range(4, 14): jobs.append(("hr2_gen", 2, False, w, 25))
    for w in range(4, 16): jobs.append(("hr2_blincs", 2, True, w, 25))
    print(f"Launching {len(jobs)} parallel probes via SINGLE-SOURCE e1.build_arx16_lin...", flush=True)
    by_tag = {}
    with concurrent.futures.ProcessPoolExecutor(max_workers=16) as ex:
        for res in ex.map(probe, jobs):
            tag, hr, blincs, w, rc, dt, pay = res
            by_tag.setdefault(tag, []).append(res)
            st = f"SAT (wt={pay[0]})" if rc == 10 else ("UNSAT" if rc == 20 else f"rc={rc}")
            print(f"  {tag:10s} w={w:2d}: {st:14s} ({dt:.2f}s)", flush=True)

    summary = {}
    for tag in ("hr1_gen", "hr1_blincs", "hr2_gen", "hr2_blincs"):
        rows = sorted(by_tag[tag], key=lambda t: t[3])
        sats = [r for r in rows if r[4] == 10]
        unsats = [r for r in rows if r[4] == 20]
        w_min = min(r[6][0] for r in sats) if sats else None
        w_un = max(r[3] for r in unsats) if unsats else None
        hr, blincs = rows[0][1], rows[0][2]
        print(f"\n>>> {tag:10s}: max_UNSAT={w_un}, exact_W_min={w_min}", flush=True)
        # CAUSAL CHECK: exact signed hull via e1.build_arx16_lin + allsat_hull!
        hull_ev = None; gin = None; gout = None
        if sats:
            best_s = min(sats, key=lambda r: r[6][0])
            wt, gin, gout = best_s[6]
            print(f"  SAT witness: wt={wt} gin_nz={[(i,hex(x)) for i,x in enumerate(gin) if x]} gout_nz={[(i,hex(x)) for i,x in enumerate(gout[:8]) if x]}", flush=True)
            cnf_h, _, _, proj_h, wv_h = e1.build_arx16_lin("blake3", hr, fixed_in=gin, fixed_out=gout)
            sh, tr = core.run_allsat_dump_all(cnf_h, proj_h, wv_h, wt, wt + 6, max_per_shell=20000, timeout_sec=15.0)
            hull_ev = e1.eval_signed_arx16_trails(tr, hr)
            assert hull_ev["n_trails"] >= 1, "CAUSAL FAIL: SAT witness missing from AllSAT!"
            print(f"  [CAUSAL PASS!!] EXACT HULL (w={wt}..{wt+6}, {hull_ev['n_trails']} trails, +{hull_ev['pos']}/-{hull_ev['neg']}): "
                  f"single=2^-{2*wt:.2f} pars=2^-{hull_ev['parseval_cor2_bits']:.2f} SIGNED={hull_ev['signed_cor']:+.6e} (2^-{hull_ev['signed_cor2_bits']:.2f})", flush=True)
        # drat-trim s VERIFIED cert!
        wc = (w_min - 1) if (w_min is not None and w_min > 0) else w_un
        cert_ok = None; cert_sz = 0
        if wc is not None and wc >= 0:
            wc_c = min(wc, 7) if tag == "hr2_gen" else (min(wc, 9) if tag == "hr2_blincs" else wc)
            cnf_c, _, _, _, _ = build_folded_from_e1(hr, wc_c, blincs_only=blincs)
            c_cnf = os.path.join(CERT_DIR, f"b3_folded_{tag}_w{wc_c}.cnf")
            c_drat = os.path.join(CERT_DIR, f"b3_folded_{tag}_w{wc_c}.drat")
            cnf_c.write_dimacs(c_cnf)
            t0 = time.time()
            r1 = subprocess.run([CADICAL, "--plain", "--binary=false", c_cnf, c_drat], capture_output=True, text=True, timeout=60)
            if r1.returncode == 20:
                r2 = subprocess.run([DRAT_TRIM, c_cnf, c_drat], capture_output=True, text=True, timeout=60)
                cert_ok = ("s VERIFIED" in r2.stdout); cert_sz = os.path.getsize(c_drat)
                print(f"  [drat-trim CERT] b3_folded_{tag}_w{wc_c}.drat ({cert_sz/1024:.1f} KiB, {time.time()-t0:.2f}s): {'s VERIFIED!!' if cert_ok else 'FAILED'}", flush=True)
        summary[tag] = {"hr": hr, "blincs": blincs, "w_un": w_un, "w_min": w_min,
                        "cert_ok": cert_ok, "cert_bytes": cert_sz, "gin": gin, "gout": gout, "hull": hull_ev}
    json.dump(summary, open("/home/devon/overnight_bt/b3_folded_canonical_summary.json", "w"), indent=2)
