import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave123b_SHA3_256_R6_EXACT_3R_TAIL_COLLISION_TRAIL_SEARCH import KCNF, RHO, W_DX, ROW0_W, DDT, rol64
from wave123c_SHA3_256_R6_KERNEL_3R_TRAIL_MIN_WEIGHT import force_kernel
from wave123d_SHA3_256_R6_BACKWARD_FROM_KER45_W16_AND_FAST_3R_CHAIN import L_inv, L_fwd
from wave123e_SHA3_256_R6_NONKERNEL_A4_3R_COLLISION_TRAILS import add_chi5_ddt_only
from wave123f_SHA3_256_R6_NONKERNEL_A5_3R_TRAIL_BREAK import solve_fixed_a3_to_r6_nonker_a5

def solve_free_B3_to_r6(args):
    # Solve ΔB_3 (NO kernel constraint on ΔA_3!!) -> chi_3 -> ΔA_4 (in ker(theta)!) -> ΔB_4 -> chi_4 -> ΔA_5 (in ker(theta), diag=0)!!
    # Look how clean this is:
    #   Since ΔA_4 in ker(theta), hw(ΔB_4) == hw(ΔA_4) (so W4 = 2*hw(A4))!
    #   AND ΔB_3 is ONLY constrained by chi_3(ΔB_3) -> ΔA_4 (NO L_3 constraint at all, so ΔB_3 ONLY has active bits on the active rows of ΔA_4!!)!
    #   Wait: that means EVERY active row of ΔA_4 can choose ANY valid DDT preimage ΔB_3 of weight 1 (hw(B3) = n_rows(A4), W3 = 2*n_rows(A4)!!)!
    #   HOLD EVERYTHING!! IF ΔA_4 HAS hw = 8 (`ker45_w16`!), THEN ΔB_3 AUTOMATICALLY HAS hw(ΔB_3) <= 8 (`W3 = 16`, `W4 = 16`, `W5 = 0` => TOTAL W3+W4+W5 = 32 BITS!!)!
    #   SO THE REAL QUESTION IS: CAN ΔA_3 = L_3^{-1}(ΔB_3) BE REACHED FROM A SPARSE ΔB_2 (i.e. ΔB_2 -> chi_2 -> ΔA_3 -> L_3 -> ΔB_3 -> chi_3 -> ΔA_4 -> ...)!
    #   CHECK *BOTH*:
    #     (1) Take our exact `ker45_w16` (hw(A4)=8, W4=16, W5=0) AND enumerate ALL `ker45` trails with hw(A4) in {6, 8, 10},
    #         and check min hw(ΔA_3 = L_3^{-1}(ΔB_3)) across all valid chi_3^{-1}(ΔA_4) preimages!
    #     (2) Check if ANY `ΔB_3` with `ΔA_3 = L_3^{-1}(ΔB_3)` having `hw(ΔA_3) <= 16` (EVEN NON-KERNEL!!) hits `ΔA_4 ∈ ker(θ)` (`hw(A4) <= 10`) -> `ΔA_5 ∈ ker(θ)` (`W5=0` or `L4`)!
    tag, ma3, ma4, allow_L4, tmax = args
    c = KCNF()
    A3 = c.state()
    c.add(*[A3[x][y][0] for x in range(5) for y in range(5)])
    c.at_most_k([A3[x][y][z] for x in range(5) for y in range(5) for z in range(64)], ma3)
    # FULL L_3 (NON-KERNEL ΔA_3 ALLOWED!!)
    B3 = c.apply_L(A3)
    A4 = c.state()
    add_chi5_ddt_only(c, B3, A4)
    c.at_most_k([A4[x][y][z] for x in range(5) for y in range(5) for z in range(64)], ma4)
    B4 = force_kernel(c, A4)
    A5 = c.state()
    add_chi5_ddt_only(c, B4, A5)
    force_kernel(c, A5)
    for d in range(4 if allow_L4 else 5):
        for z in range(64): c.add(-A5[d][d][z])
    if allow_L4:
        c.at_most_k([A5[4][4][z] for z in range(64)], 8)
    fn = f"/tmp/w123g_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        def rd(S): return [[sum(((1 if S[x][y][z] in vals else 0)<<z) for z in range(64)) for y in range(5)] for x in range(5)]
        a3, b3, a4, b4, a5 = rd(A3), rd(B3), rd(A4), rd(B4), rd(A5)
        w3 = sum(W_DX[sum((((b3[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
        w4 = sum(W_DX[sum((((b4[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
        w5 = 2 * a5[4][4].bit_count() if allow_L4 else 0
        ha3 = sum(a3[x][y].bit_count() for x in range(5) for y in range(5))
        hb3 = sum(b3[x][y].bit_count() for x in range(5) for y in range(5))
        ha4 = sum(a4[x][y].bit_count() for x in range(5) for y in range(5))
        return (tag, "SAT!!", dt, ha3, hb3, ha4, w3, w4, w5, a3, b3, a4, a5)
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None, None, None, None, None, None, None)

if __name__ == "__main__":
    print("=== [1] EXHAUSTIVE ALL 50/50 2-BIT ker(theta) ΔA_3 ORBITS AT W = INF (6-ROUND SHA3-256 FULL COLLISION) ===", flush=True)
    all50 = []
    for x in range(5):
        for y1 in range(5):
            for y2 in range(y1 + 1, 5):
                all50.append((f"k2_{x}_{y1}{y2}_Winf", ((x, y1, 0), (x, y2, 0)), None, 0, 10))
    n_unsat = 0; n_sat = 0; n_to = 0; sat_list = []
    with ProcessPoolExecutor(max_workers=50) as ex:
        for res in ex.map(solve_fixed_a3_to_r6_nonker_a5, all50):
            tag, st, dt, w3, w4, w5, hb4, ha5, a4, a5 = res
            if st == "UNSAT": n_unsat += 1
            elif st == "SAT!!":
                n_sat += 1; sat_list.append((tag, w3, w4, w5, hb4, ha5))
                print(f"  SAT: {tag} W={w3}+{w4}+{w5}={w3+w4+w5} (hwB4={hb4}, hwA5={ha5})", flush=True)
            else:
                n_to += 1; print(f"  TO: {tag}", flush=True)
    print(f"  ALL 50/50 2-BIT ker(theta) ΔA_3 RESULT: UNSAT={n_unsat}/50, SAT={n_sat}/50, TO={n_to}/50!!", flush=True)

    print("\n=== [2] NON-KERNEL ΔA_3 -> chi_3 -> ΔA_4 in ker(theta) -> ΔA_5 in ker(theta) (W5=0/L4) ===", flush=True)
    t2 = [
        ("nk3_a3_4_a4_8_L4",   4,  8, True,  20),
        ("nk3_a3_6_a4_8_L4",   6,  8, True,  20),
        ("nk3_a3_8_a4_8_L4",   8,  8, True,  20),
        ("nk3_a3_10_a4_8_L4", 10,  8, True,  20),
        ("nk3_a3_12_a4_8_L4", 12,  8, True,  20),
        ("nk3_a3_16_a4_8_L4", 16,  8, True,  20),
        ("nk3_a3_8_a4_10_L4",  8, 10, True,  20),
        ("nk3_a3_12_a4_10_L4",12, 10, True,  20),
    ]
    with ProcessPoolExecutor(max_workers=8) as ex:
        for res in ex.map(solve_free_B3_to_r6, t2):
            tag, st, dt, ha3, hb3, ha4, w3, w4, w5, a3, b3, a4, a5 = res
            print(f"  [{tag:20s}] {st:6s} ({dt:5.2f}s)" + (f" | hwA3={ha3} hwB3={hb3} hwA4={ha4} | W={w3}+{w4}+{w5}={w3+w4+w5}!!" if st=="SAT!!" else ""), flush=True)
