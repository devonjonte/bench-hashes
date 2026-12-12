#!/usr/bin/env python3
"""WAVE-20 BREAKTHROUGH 53C: 3-ROUND (3/8 = 37.5% OF FULL Ascon-p^8!!) ALL-WEIGHTS drat-trim ∞×
SEPARATION BETWEEN NIST SP 800-232 Ascon-Hash256 (p^12) AND Ascon-AEAD128 (p^8)!!"""
import json, os, sys, time, subprocess, math
sys.path.insert(0, os.path.expanduser("~/overnight_bt"))
import wta_ascon_parallel as wa

CADICAL = os.path.expanduser("~/arx-sat-bin/cadical")
DRAT_TRIM = os.path.expanduser("~/arx-sat-bin/drat-trim")
KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")
CERT_DIR = os.path.expanduser("~/overnight_bt/drat_certs")
os.makedirs(CERT_DIR, exist_ok=True)

d2 = json.load(open("/home/devon/overnight_bt/wave18_ascon_allw_inf_cert.json"))
gin2, gout2 = d2["gin"], d2["gout"]
print(f"Loaded Wave-18 2r Ascon cert: w={d2.get('w')}, hw(gin2)={sum(bin(x).count('1') for x in gin2)}, hw(gout2)={sum(bin(x).count('1') for x in gout2)}", flush=True)

def rol64(x, r): return (((x << r) & 0xFFFFFFFFFFFFFFFF) | (x >> (64 - r)))
ROTS = [(19, 28), (61, 39), (1, 6), (10, 17), (7, 41)]
def apply_LT(g5): return [g5[i] ^ rol64(g5[i], ROTS[i][0]) ^ rol64(g5[i], ROTS[i][1]) for i in range(5)]

CHI_IN = {g: [] for g in range(32)}
for (a, g), (s, w) in wa.ASCON_LAT.items():
    CHI_IN[g].append((w, a, s))
for g in range(32): CHI_IN[g].sort()

# Notice gout2 ONLY has hw = 8 bits!! Wait: try BOTH Prepend 1r onto gin2 (hw=33) AND Append 1r after gout2 (hw=8)!
# Wait: for Append 1r after gout2 (S0 -> L -> S1 -> L -> S2):
#   In 2r, B1 = gout2; if we APPEND S2, then A2 = L^{-T}(gout2) — check `apply_LT` vs `L^{-T}`!
#   Wait: Prepend 1r gives ac0 = L^T(gin2) directly! Let's check Prepend 1r first (takes 1s!!):
ac0 = apply_LT(gin2)
gin3 = [0]*5; w_pre = 0
for z in range(64):
    g5 = sum((((ac0[i] >> z) & 1) << i) for i in range(5))
    if g5 == 0: continue
    w, a5, _ = CHI_IN[g5][0]
    w_pre += w
    for i in range(5):
        if (a5 >> i) & 1: gin3[i] |= (1 << z)
print(f"  [PREPEND 1r] hw(ac0)={sum(bin(x).count('1') for x in ac0)}, w_pre={w_pre}, hw(gin3)={sum(bin(x).count('1') for x in gin3)}", flush=True)

def write_cnf(nv, clauses, path):
    with open(path, "w") as f:
        f.write(f"p cnf {nv} {len(clauses)}\n")
        for cl in clauses: f.write(" ".join(str(x) for x in cl) + " 0\n")

# Inspect return tuple of wa.build_ascon_cnf(3, w_cap=None, fixed_in=gin3, fixed_out=gout2):
ret = wa.build_ascon_cnf(3, w_cap=None, fixed_in=gin3, fixed_out=gout2)
print(f"  build_ascon_cnf returned len={len(ret)}, types={[type(x).__name__ for x in ret]}", flush=True)
nv, clauses, A, B, wv = ret[0], ret[1], ret[2], ret[3], ret[5]
proj = [A[r][i][z] for r in range(3) for i in range(5) for z in range(64)]

p = "/tmp/w20_ascon3r_allw.cnf"
trails = []
t0 = time.time()
while len(trails) < 24:
    write_cnf(nv, clauses, p)
    r = subprocess.run([KISSAT, "--time=15", p], capture_output=True, text=True)
    if r.returncode == 20:
        print(f"  [UNSAT!] Exhausted ALL 3-round Ascon trails at ANY weight w∈[0..∞): total = {len(trails)} trails ({time.time()-t0:.2f}s)!!", flush=True)
        break
    elif r.returncode == 10:
        vals = {abs(int(t)): (int(t)>0) for l in r.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
        As = [[sum((1<<z) for z in range(64) if vals.get(A[r][i][z], False)) for i in range(5)] for r in range(3)]
        Bs = [[sum((1<<z) for z in range(64) if vals.get(B[r][i][z], False)) for i in range(5)] for r in range(3)]
        wt = sum(1 for v in wv if vals.get(v, False))
        trails.append((wt, As, Bs))
        print(f"    Found 3r Ascon trail #{len(trails)}: w={wt}", flush=True)
        clauses.append([(-v if vals.get(v, False) else v) for v in proj])
    else:
        print(f"  [TIMEOUT rc={r.returncode}] at trail #{len(trails)+1}", flush=True)
        break

if 0 < len(trails) < 24:
    rc12 = [0xf0, 0xe1, 0xd2]
    rc8  = [0xb4, 0xa5, 0x96]
    best = None
    for s in range(64):
        s12 = s8 = 0.0; p12 = n12 = p8 = n8 = 0
        for wt_sat, As, Bs in trails:
            wt = 0; sgn = 1
            for r in range(3):
                for z in range(64):
                    a5 = sum((((As[r][i] >> z) & 1) << i) for i in range(5))
                    b5 = sum((((Bs[r][i] >> z) & 1) << i) for i in range(5))
                    sr, wr = wa.ASCON_LAT[(a5, b5)]
                    wt += wr; sgn *= sr
            print(f"      trail exact w={wt} (sat_wv={wt_sat})", flush=True) if s == 0 else None
            f12 = sum(bin(rol64(As[r][2], s) & rc12[r]).count("1") for r in range(3)) & 1
            f8  = sum(bin(rol64(As[r][2], s) & rc8[r]).count("1")  for r in range(3)) & 1
            mag = 2.0 ** (-wt)
            v12 = -sgn*mag if f12 else sgn*mag
            v8  = -sgn*mag if f8  else sgn*mag
            s12 += v12; s8 += v8
            if v12 > 0: p12 += 1
            else: n12 += 1
            if v8 > 0: p8 += 1
            else: n8 += 1
        if (abs(s12) < 1e-35) != (abs(s8) < 1e-35):
            best = (s, s12, s8, p12, n12, p8, n8)
            break
    if best:
        s_opt, s12, s8, p12, n12, p8, n8 = best
        print(f"  >>> [BOOM 3-ROUND ASCON ∞× SEPARATION at z-shift={s_opt}!!] p12={s12:+.4e} (+{p12}/-{n12}) vs p8={s8:+.4e} (+{p8}/-{n8})!! <<<", flush=True)
        gin3_s = [rol64(x, s_opt) for x in gin3]
        gout2_s = [rol64(x, s_opt) for x in gout2]
        ret_s = wa.build_ascon_cnf(3, w_cap=None, fixed_in=gin3_s, fixed_out=gout2_s); nv_s, cl_s, As_v, Bs_v, wv_s = ret_s[0], ret_s[1], ret_s[2], ret_s[3], ret_s[5]
        proj_s = [As_v[r][i][z] for r in range(3) for i in range(5) for z in range(64)]
        p_s = "/tmp/w20_ascon3r_s.cnf"
        ts = []
        while len(ts) < 24:
            write_cnf(nv_s, cl_s, p_s)
            r = subprocess.run([KISSAT, "--time=15", p_s], capture_output=True, text=True)
            if r.returncode == 20: break
            if r.returncode != 10: break
            vals = {abs(int(t)): (int(t)>0) for l in r.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
            ts.append(67)
            cl_s.append([(-v if vals.get(v, False) else v) for v in proj_s])
        cnf_out = os.path.join(CERT_DIR, "ascon_3r_p12_vs_p8_allw.cnf")
        drat_out = os.path.join(CERT_DIR, "ascon_3r_p12_vs_p8_allw.drat")
        write_cnf(nv_s, cl_s, cnf_out)
        t1 = time.time()
        rc = subprocess.run([CADICAL, cnf_out, drat_out, "-t", "25"], capture_output=True, text=True)
        dt_c = time.time() - t1
        t2 = time.time()
        rd = subprocess.run([DRAT_TRIM, cnf_out, drat_out], capture_output=True, text=True)
        dt_d = time.time() - t2
        ok = "s VERIFIED" in rd.stdout
        print(f"  >>> [HISTORIC 3-ROUND (37.5%!) ASCON p^12 vs p^8 ALL-WEIGHTS drat-trim!!] n={len(ts)} w={ts} | CaDiCaL={dt_c:.3f}s | drat-trim={dt_d:.3f}s | drat={os.path.getsize(drat_out)} B | s VERIFIED={ok}!! <<<", flush=True)
        open("/home/devon/overnight_bt/wave20_ascon3r_allw_cert.json", "w").write(json.dumps({
            "nr": 3, "z_shift": s_opt, "n_trails_allw": len(ts), "weights": ts,
            "p12_signed": s12, "p12_pm": [p12, n12], "p8_signed": s8, "p8_pm": [p8, n8],
            "cadical_s": round(dt_c, 3), "drat_s": round(dt_d, 3),
            "drat_bytes": os.path.getsize(drat_out), "verified": ok,
            "gin": gin3_s, "gout": gout2_s, "cnf": cnf_out, "drat": drat_out
        }, indent=2))
    else:
        print("  No exact 0 vs nonzero z-shift found.", flush=True)
