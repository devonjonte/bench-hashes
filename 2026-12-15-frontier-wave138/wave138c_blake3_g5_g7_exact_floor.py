import time, json, subprocess, tempfile, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v

def add_G(c, a, b, cc, d, mx, my):
    a = c.add32(c.add32(a, b), mx)
    d = ror_v([c.xor2(d[j], a[j]) for j in range(32)], 16)
    cc = c.add32(cc, d)
    b = ror_v([c.xor2(b[j], cc[j]) for j in range(32)], 12)
    a = c.add32(c.add32(a, b), my)
    d = ror_v([c.xor2(d[j], a[j]) for j in range(32)], 8)
    cc = c.add32(cc, d)
    b = ror_v([c.xor2(b[j], cc[j]) for j in range(32)], 7)
    return a, b, cc, d

def solve_joint_g5_g7(args):
    max_hw, tlim = args
    c = CNF()
    # G_5: input (a5, b5, c5, d5, mx5, my5) vs (a5, b5, c5 + 0x00100001, d5, mx5, my5 - 16)
    a5, b5, c5, d5, mx5, my5 = [c.vec(32) for _ in range(6)]
    c5B = add_const_vec(c, c5, 0x00100001)
    my5B = add_const_vec(c, my5, (-16) & M32)
    oa5A, ob5A, oc5A, od5A = add_G(c, a5, b5, c5, d5, mx5, my5)
    oa5B, ob5B, oc5B, od5B = add_G(c, a5, b5, c5B, d5, mx5, my5B)
    # G_7: input (a7, b7, c7, d7, mx7, my7) vs (a7 - 0x00100001, b7, c7, d7, mx7, my7)
    a7, b7, c7, d7, mx7, my7 = [c.vec(32) for _ in range(6)]
    a7B = add_const_vec(c, a7, (-0x00100001) & M32)
    oa7A, ob7A, oc7A, od7A = add_G(c, a7, b7, c7, d7, mx7, my7)
    oa7B, ob7B, oc7B, od7B = add_G(c, a7B, b7, c7, d7, mx7, my7)

    # Exact 2.0r folded output bits across {1=a5^c7, 3=a7^c5, 4=b7^d5, 6=b5^d7}!
    diffs = []
    for (pA, qA, pB, qB) in [
        (oa5A, oc7A, oa5B, oc7B),
        (oa7A, oc5A, oa7B, oc5B),
        (ob7A, od5A, ob7B, od5B),
        (ob5A, od7A, ob5B, od7B),
    ]:
        for j in range(32):
            fA = c.xor2(pA[j], qA[j]); fB = c.xor2(pB[j], qB[j])
            diffs.append(c.xor2(fA, fB))
    c.at_most(diffs, max_hw)
    fn = f"/tmp/w138c_g5g7_hw{max_hw}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "-q", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.remove(fn)
    st = "SAT!!" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    return (max_hw, st, round(dt, 2))

if __name__ == "__main__":
    print("=== WAVE 138C: EXACT JOINT G_5 x G_7 2.0r FOLDED FLOOR FOR 47v63B (Δc3=-0x00100001, Δc11=+0x00100001, Δm5=-16) ===", flush=True)
    jobs = [(hw, 45) for hw in [4, 6, 8, 10, 12, 14, 16, 17, 18]]
    res = []
    with ProcessPoolExecutor(max_workers=9) as ex:
        for fut in as_completed([ex.submit(solve_joint_g5_g7, j) for j in jobs]):
            r = fut.result(); res.append(r)
            print(" ", r, flush=True)
    res.sort()
    json.dump(res, open("/home/devon/overnight_bt/wave138c_RESULTS.json", "w"), indent=2)
