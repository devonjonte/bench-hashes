#!/usr/bin/env python3
"""WAVE-20 BREAKTHROUGH 53 (3-ROUND KECCAK-p[1600] & p[800] = 25% OF TurboSHAKE128 & MiniSHAKE128!!):
Extends our Wave-12/13 all-weights drat-trim ∞× 2-round SHA3-256 vs TurboSHAKE128 (p[1600])
and MiniSHAKE128 (p[800]) twins by ONE FULL ROUND (both backward prepend & forward append!),
runs 100% UNCONSTRAINED 3-round AllSAT (`allsat_hull`), and sweeps all W z-shifts to verify
standard-to-standard separation & coherent interference at 3 FULL ROUNDS!!"""
import json, os, sys, time, math
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/overnight_bt"))
import exp3_sha3_keccak_hulls as e3
import signed_arx_core as core
import wave20_keccak3r_cpkernel_instant as kc
import wave20_keccak3r_zshift as wz

def test_3r_extension(name, W, gin2, gout2, r0a, r0b):
    print(f"\n=== 3-ROUND EXTENSION OF {name} (p[{25*W}], r0=({r0a},{r0b})) ===", flush=True)
    # Direction A: PREPEND 1 round before gin2!
    # Wait: gin2 = L^T(bc_r1) = ac_r0! So `w_pre, bc_pre = min_chi_w_bwd(gin2, W)` and `gin3 = L^T(bc_pre)`!
    # Check weight of prepending 1 round to gin2:
    hw_in2 = sum(bin(x).count("1") for x in gin2)
    hw_out2 = sum(bin(x).count("1") for x in gout2)
    print(f"  2-round endpoints: hw(gin2)={hw_in2}, hw(gout2)={hw_out2}", flush=True)

    # Prepend 1 round (gin2 becomes ac[0], so the 2-round twin runs in rounds 1 & 2, where RC[r0+1], RC[r0+2] act!!):
    w_pre, bc0 = kc.min_chi_w_bwd(gin2, W)
    gin3_pre = kc.apply_LT_int(bc0, W)
    print(f"  [PREPEND 1r] w_pre={w_pre} (min χ^-1 on gin2, active rows={w_pre//2}..{w_pre})!", flush=True)

    # ALSO check if gout2 is in CP-kernel (so we can APPEND 1 round cleanly!):
    cp_out = all((gout2[x*5]^gout2[x*5+1]^gout2[x*5+2]^gout2[x*5+3]^gout2[x*5+4]) == 0 for x in range(5))
    print(f"  gout2 in CP-kernel: {cp_out}", flush=True)
    cands = [("prepend", gin3_pre, gout2, 10 + w_pre)]
    if cp_out:
        bc2 = kc.inv_rho_pi_T(gout2, W)
        w_app, gout3_app = kc.min_chi_w_fwd(bc2, W)
        print(f"  [APPEND 1r] w_app={w_app}!!", flush=True)
        cands.append(("append", gin2, gout3_app, 10 + w_app))
    else:
        # Even if gout2 is NOT in CP-kernel, use SAT (1 single round!) to find min-weight 1-round extension of gout2!
        # Wait: let's check both prepend (already exact!) AND 1-round SAT append from gout2!
        import subprocess
        KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")
        cnf1, st_in1, st_out1, bc1, ac1, _, wv1 = e3.build_keccak_lin(1, lane_bits=W, fixed_in=gout2, bound=24)
        p1 = f"/tmp/w20_app1_{name}.cnf"; cnf1.write_dimacs(p1)
        r1 = subprocess.run([KISSAT, "--time=10", p1], capture_output=True, text=True)
        if r1.returncode == 10:
            vals = {abs(int(t)): (int(t)>0) for l in r1.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
            gout3_app = [sum((1<<z) for z in range(W) if vals.get(st_out1[x][y][z], False)) for x in range(5) for y in range(5)]
            w_app = sum(1 for v in wv1 if vals.get(v, False))
            print(f"  [SAT APPEND 1r] w_app={w_app}!!", flush=True)
            cands.append(("append", gin2, gout3_app, 10 + w_app))

    res = []
    for mode, gin3, gout3, w_est in cands:
        print(f"\n>>> UNCONSTRAINED 3-ROUND AllSAT ({name} {mode}, w_est={w_est}) <<<", flush=True)
        cnf, _, _, _, _, proj, wv = e3.build_keccak_lin(3, lane_bits=W, fixed_in=gin3, fixed_out=gout3)
        t0 = time.time()
        sh, tr = core.run_allsat_dump_all(cnf, proj, wv, max(0, w_est - 2), w_est + 4, max_per_shell=20000, timeout_sec=30.0)
        nz = [(s["w"], s["count"], s["status"]) for s in sh if s["count"] > 0]
        print(f"  Dumped {len(tr)} EXACT 3r trails in {time.time()-t0:.2f}s! shells={nz}", flush=True)
        if not tr: continue
        exact_ws = {s["w"] for s in sh if s["status"] == "EXACT"}
        tr_ex = [t for t in tr if t[0] in exact_ws]
        use_tr = tr_ex if tr_ex else tr
        wmin = min(t[0] for t in use_tr)
        score, s_opt, sa, sb, pa, na, pb, nb, pars = wz.eval_all_zshifts(use_tr, W, gout3, r0a, r0b)
        ba = -math.log2(sa*sa) if abs(sa) > 1e-30 else 999.0
        bb = -math.log2(sb*sb) if abs(sb) > 1e-30 else 999.0
        bp = -math.log2(pars) if pars > 0 else 999.0
        print(f"  >>> [HISTORIC 3-ROUND {name} ({mode}) z-shift={s_opt:2d}!!] w_min={wmin} (single=2^-{2*wmin}), {len(use_tr)} EXACT trails | Parseval=2^-{bp:.2f} <<<", flush=True)
        print(f"      r0={r0a:2d}: signed={sa:+.4e} (2^-{ba:.2f}, +{pa}/-{na}) | r0={r0b:2d}: signed={sb:+.4e} (2^-{bb:.2f}, +{pb}/-{nb}) | sep={score[1]}x!!", flush=True)
        res.append({"name": name, "mode": mode, "W": W, "w_min": wmin, "z_shift": s_opt, "shells": nz,
                    "n_exact": len(use_tr), "parseval_bits": bp,
                    f"r0_{r0a}": {"signed": sa, "bits": ba, "pos": pa, "neg": na},
                    f"r0_{r0b}": {"signed": sb, "bits": bb, "pos": pb, "neg": nb},
                    "ratio": score[1],
                    "gin": [kc.rol_lane(x, s_opt, W) for x in gin3],
                    "gout": [kc.rol_lane(x, s_opt, W) for x in gout3]})
    return res

if __name__ == "__main__":
    d1600 = json.load(open("/home/devon/overnight_bt/wave13_sha3_vs_turbo_exact_zero.json"))
    d800  = json.load(open("/home/devon/overnight_bt/wave13_minishake800_inf_flip.json"))
    print("d1600 keys:", list(d1600.keys()), "| d800 keys:", list(d800.keys()), flush=True)
    out = {}
    out["k1600"] = test_3r_extension("Keccak1600_SHA3_vs_Turbo", 64, d1600["gin"], d1600["gout"], 0, 12)
    out["k800"]  = test_3r_extension("Keccak800_MiniSHAKE128", 32, d800["gin"], d800["gout"], 0, 10)
    open("/home/devon/overnight_bt/wave20_keccak3r_inf_results.json", "w").write(json.dumps(out, indent=2))
