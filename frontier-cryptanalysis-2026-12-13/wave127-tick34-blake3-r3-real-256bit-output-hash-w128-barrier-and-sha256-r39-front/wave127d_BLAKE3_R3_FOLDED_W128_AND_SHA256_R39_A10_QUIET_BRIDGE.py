import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave125f_SHA256_R39_FROZEN_W_SFS_COLLISION_AND_TAIL_PRICE import add_sha256_steps_const_kw

def run_b3(args):
    aw, mw, tlim = args
    t0 = time.time()
    p = subprocess.run(["python3", "/tmp/w121e_b3sat.py", "--cipher", "blake3", "--half-rounds", "6",
                        "--iv", "fixed", "--target", "folded", "--active-words", aw, "--msb-only", "--free-r0",
                        "--max-w", str(mw), "--tlim", str(tlim)], capture_output=True, text=True)
    line = (p.stdout + p.stderr).strip().splitlines()[-1] if (p.stdout + p.stderr).strip() else f"rc={p.returncode}"
    return (aw, mw, time.time()-t0, line)

def test_r39_front_quiet(args):
    tag, t_end, zero_a_list, tmax = args
    r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
    m1_0, m2_0 = next((h["m1"], h["m2"]) for h in r39_fam if h["b"] == 31)
    w1, w2 = list(m1_0), list(m2_0)
    for i in range(16, 39):
        w1.append((s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32)
        w2.append((s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32)
    kw1 = {t: (K256[t] + w1[t]) & M32 for t in range(39)}
    kw2 = {t: (K256[t] + w2[t]) & M32 for t in range(39)}
    c = CNF()
    Ax, Ay, Ex, Ey = add_sha256_steps_const_kw(c, kw1, kw2, 8, t_end, zero_in=True, zero_out=(t_end==26))
    for i in zero_a_list: c.eqv(Ax[i], Ay[i])
    fn = f"/tmp/w127d_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        dA = [(i, naf_w((rd(Ay[i])-rd(Ax[i]))&M32)) for i in range(8, t_end+1) if rd(Ax[i])!=rd(Ay[i])]
        dE = [(i, naf_w((rd(Ey[i])-rd(Ex[i]))&M32)) for i in range(8, t_end+1) if rd(Ex[i])!=rd(Ey[i])]
        return (tag, st, dt, dA, dE)
    return (tag, st, dt, None, None)

if __name__ == "__main__":
    print("=== [1] BLAKE3-r3 REAL 256-BIT OUTPUT HASH (HR=6 --target folded --free-r0): W(R1+R2)<=120 & <=128!! ===", flush=True)
    b3_t = [(str(i), mw, 85) for i in (9, 11, 13, 15) for mw in (120, 128)] + \
           [(str(i), 96, 85) for i in (8, 10, 12, 14)] + \
           [("9,11,13,15", 96, 85)]
    r39_t = [
        ("a10_11",    11, [10, 11], 20),
        ("a10_12",    12, [10, 11, 12], 20),
        ("a10_13",    13, [10, 11, 12, 13], 20),
        ("a10_14",    14, [10, 11, 12, 13, 14], 20),
        ("a11_12",    12, [11, 12], 20),
        ("a11_13",    13, [11, 12, 13], 20),
        ("a11_14",    14, [11, 12, 13, 14], 20),
    ]
    # Run BOTH suites in parallel across 20 cores!
    b3_res = []; r39_res = []
    with ProcessPoolExecutor(max_workers=20) as ex:
        f_b3 = [ex.submit(run_b3, t) for t in b3_t]
        f_r39 = [ex.submit(test_r39_front_quiet, t) for t in r39_t]
        for f in f_r39:
            tag, st, dt, dA, dE = f.result()
            print(f"  [SHA256-r39 {tag:8s}] {st:6s} ({dt:5.2f}s)" + (f" dA={dA} dE={dE}" if dA else ""), flush=True)
            r39_res.append({"tag": tag, "status": st, "dt": round(dt,3), "dA": dA, "dE": dE})
        for f in f_b3:
            aw, mw, dt, line = f.result()
            print(f"  [BLAKE3-r3 aw={aw:10s} W<={mw:3d}] ({dt:5.2f}s) {line}", flush=True)
            b3_res.append({"aw": aw, "max_w": mw, "dt": round(dt,3), "line": line})
    json.dump({"blake3_r3": b3_res, "sha256_r39_front": r39_res}, open("/home/devon/overnight_bt/wave127d_RESULTS.json", "w"), indent=2)
