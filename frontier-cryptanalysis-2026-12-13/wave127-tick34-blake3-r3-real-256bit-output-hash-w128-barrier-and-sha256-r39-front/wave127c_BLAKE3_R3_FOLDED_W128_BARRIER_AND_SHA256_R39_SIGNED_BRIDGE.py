import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor

# PART 1: Push BLAKE3-r3 REAL 256-BIT OUTPUT HASH (HR=6, --target folded, --free-r0, --msb-only)
#         all the way to W(R1 + R2) <= 96, <= 112, <= 128 on m[8..15] AND {8,11} AND {9,11,13,15}!!
#         NOTE: Why did m[9,11,13,15] solve W<=80 in ONLY 3.1-3.9s?! Because m[9,11,13,15] are the 4 R0_Diag `my` words!
#         In R0, they enter ONLY ONCE at the very end of R0_Diag (zero propagation into R0_Col!)!
def run_b3(args):
    aw, mw, tlim = args
    t0 = time.time()
    p = subprocess.run(["python3", "/tmp/w121e_b3sat.py", "--cipher", "blake3", "--half-rounds", "6",
                        "--iv", "fixed", "--target", "folded", "--active-words", aw, "--msb-only", "--free-r0",
                        "--max-w", str(mw), "--tlim", str(tlim)], capture_output=True, text=True)
    line = (p.stdout + p.stderr).strip().splitlines()[-1] if (p.stdout + p.stderr).strip() else f"rc={p.returncode}"
    return (aw, mw, time.time()-t0, line)

# PART 2: Check EXACTLY how hard SHA256-r39 b=31 Steps 8..18 is when we use an explicit
#         signed-bit / generalized-condition guide (or check t_end = 14, 15, 16, 17 with ΔA[t_end] = 0)!
#         Wait: even smarter — on SHA256-r39 b=31, check WHICH step t in {11..18} is the FIRST step where ΔA[t] can be ZERO
#         starting from ΔA[4..7]=ΔE[4..7]=0 at Step 8 (`W[8]=0x80000000, W[9]=0xf0ffe000, W[10]=0x80000000, W[11]=0xebfc3958, W[12]=0x00205000`)!
#         Notice: in our b=31 NAF=6 tail, ΔA[17]=0x80000000 (1 bit!), ΔA[18]=0x80000000 (1 bit!), ΔA[19..38]=0!
#         What if ΔA[14..16] are NOT zero — what is the EXACT minimum number of steps before ΔA[t] can vanish?!
def check_r39_a_zero_at(args):
    from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
    from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
    from wave125f_SHA256_R39_FROZEN_W_SFS_COLLISION_AND_TAIL_PRICE import add_sha256_steps_const_kw
    t_zero, free_w13_15, tmax = args
    r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
    m1_0, m2_0 = next((h["m1"], h["m2"]) for h in r39_fam if h["b"] == 31)
    w1, w2 = list(m1_0), list(m2_0)
    for i in range(16, 39):
        w1.append((s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32)
        w2.append((s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32)
    kw1 = {t: (K256[t] + w1[t]) & M32 for t in range(39)}
    kw2 = {t: (K256[t] + w2[t]) & M32 for t in range(39)}
    c = CNF()
    Ax, Ay, Ex, Ey = add_sha256_steps_const_kw(c, kw1, kw2, 8, t_zero, zero_in=True, zero_out=False)
    c.eqv(Ax[t_zero], Ay[t_zero])
    fn = f"/tmp/w127c_az_{t_zero}.cnf"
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
        dA = [(i, naf_w((rd(Ay[i])-rd(Ax[i]))&M32)) for i in range(8, t_zero+1) if rd(Ax[i])!=rd(Ay[i])]
        return (t_zero, st, dt, dA)
    return (t_zero, st, dt, None)

if __name__ == "__main__":
    print("=== [1] BLAKE3-r3 REAL 256-BIT OUTPUT HASH (HR=6, --target folded, --free-r0): PUSHING PAST W(R1+R2)<=128!! ===", flush=True)
    b3_tasks = [(str(i), mw, 40) for i in (9, 11, 13, 15) for mw in (96, 112, 128)] + \
               [(str(i), 80, 40) for i in (8, 10, 12, 14)] + \
               [("9,11,13,15", mw, 40) for mw in (64, 80, 96)]
    b3_out = []
    with ProcessPoolExecutor(max_workers=19) as ex:
        for aw, mw, dt, line in ex.map(run_b3, b3_tasks):
            print(f"  [aw={aw:10s} W(R1+R2)<={mw:3d}] ({dt:5.2f}s) {line}", flush=True)
            b3_out.append({"aw": aw, "max_w": mw, "dt": round(dt,3), "line": line})

    print("\n=== [2] SHA256-r39 b=31 FIRST-STEP ΔA[t]==0 FEASIBILITY FROM STEP 8 (t = 9..15) ===", flush=True)
    with ProcessPoolExecutor(max_workers=7) as ex:
        for tz, st, dt, dA in ex.map(check_r39_a_zero_at, [(t, False, 12) for t in range(9, 16)]):
            print(f"  [ΔA[{tz:2d}]==0 from Step 8] {st:6s} ({dt:5.2f}s)" + (f" dA_nafs={dA}" if dA else ""), flush=True)

    json.dump({"blake3_r3_folded": b3_out}, open("/home/devon/overnight_bt/wave127c_RESULTS.json", "w"), indent=2)
