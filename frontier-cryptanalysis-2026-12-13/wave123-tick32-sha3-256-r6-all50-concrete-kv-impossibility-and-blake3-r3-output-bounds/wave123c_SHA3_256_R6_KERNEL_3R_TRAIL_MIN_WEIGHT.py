import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave123b_SHA3_256_R6_EXACT_3R_TAIL_COLLISION_TRAIL_SEARCH import KCNF, RHO, W_DX, ROW0_W, rol64

def force_kernel(c, A):
    # Enforce A in ker(theta): C[x][z] = XOR_y A[x][y][z] == 0 for all x, z!
    # Then theta(A) == A, so B = pi(rho(A)) with ZERO XOR gates!!
    for x in range(5):
        for z in range(64):
            cx = c.xor_list([A[x][y][z] for y in range(5)])
            c.add(-cx)
    B = [[[0]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            nx, ny, sh = y, (2*x + 3*y) % 5, RHO[x][y]
            for z in range(64): B[nx][ny][(z + sh) % 64] = A[x][y][z]
    return B

def solve_2r_ker_a4(args):
    # Exact min W(chi_4) + W(chi_5) when ΔA_4 in ker(theta) (so hw(A4) == hw(B4)!!)!
    tag, ker_a5, max_w45, tmax = args
    c = KCNF()
    A4 = c.state()
    c.add(*[A4[x][y][0] for x in range(5) for y in range(5)])
    B4 = force_kernel(c, A4)
    A5 = c.state()
    wlits = []
    for y in range(5):
        for z in range(64):
            wlits.extend(c.chi5_ddt_and_weight([B4[x][y][z] for x in range(5)], [A5[x][y][z] for x in range(5)]))
    B5 = force_kernel(c, A5) if ker_a5 else c.apply_L(A5)
    for z in range(64):
        wlits.extend(c.row0_digest_zero_and_weight([B5[x][0][z] for x in range(5)]))
    c.at_most_k(wlits, max_w45)
    fn = f"/tmp/w123c_2r_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        def rd(S): return [[sum(((1 if S[x][y][z] in vals else 0)<<z) for z in range(64)) for y in range(5)] for x in range(5)]
        a4, b4, a5, b5 = rd(A4), rd(B4), rd(A5), rd(B5)
        w4 = sum(W_DX[sum((((b4[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
        w5 = sum(ROW0_W[sum((((b5[x][0]>>z)&1)<<x) for x in range(5))] for z in range(64))
        return (tag, "SAT!!", dt, sum(a4[x][y].bit_count() for x in range(5) for y in range(5)),
                sum(a5[x][y].bit_count() for x in range(5) for y in range(5)), w4, w5, a4, a5)
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None, None, None)

def solve_3r_ker_trail(args):
    # Full 3-round ending trail: ΔA_3 -> L_3 -> ΔB_3 -> chi_3 -> ΔA_4 -> L_4 -> ΔB_4 -> chi_4 -> ΔA_5 -> L_5 -> ΔB_5[Row 0 valid]!
    # Enforce ΔA_3 in ker(theta), ΔA_4 in ker(theta), and optionally ΔA_5 in ker(theta), minimizing W(chi_3)+W(chi_4)+W(chi_5)!
    tag, ker_a3, ker_a4, ker_a5, max_hw_a3, max_w345, tmax = args
    c = KCNF()
    A3 = c.state()
    c.add(*[A3[x][y][0] for x in range(5) for y in range(5)])
    if max_hw_a3 is not None:
        c.at_most_k([A3[x][y][z] for x in range(5) for y in range(5) for z in range(64)], max_hw_a3)
    B3 = force_kernel(c, A3) if ker_a3 else c.apply_L(A3)
    A4 = c.state()
    wlits = []
    for y in range(5):
        for z in range(64):
            wlits.extend(c.chi5_ddt_and_weight([B3[x][y][z] for x in range(5)], [A4[x][y][z] for x in range(5)]))
    B4 = force_kernel(c, A4) if ker_a4 else c.apply_L(A4)
    A5 = c.state()
    for y in range(5):
        for z in range(64):
            wlits.extend(c.chi5_ddt_and_weight([B4[x][y][z] for x in range(5)], [A5[x][y][z] for x in range(5)]))
    B5 = force_kernel(c, A5) if ker_a5 else c.apply_L(A5)
    for z in range(64):
        wlits.extend(c.row0_digest_zero_and_weight([B5[x][0][z] for x in range(5)]))
    c.at_most_k(wlits, max_w345)
    fn = f"/tmp/w123c_3r_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        def rd(S): return [[sum(((1 if S[x][y][z] in vals else 0)<<z) for z in range(64)) for y in range(5)] for x in range(5)]
        a3, b3, a4, b4, a5, b5 = rd(A3), rd(B3), rd(A4), rd(B4), rd(A5), rd(B5)
        w3 = sum(W_DX[sum((((b3[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
        w4 = sum(W_DX[sum((((b4[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
        w5 = sum(ROW0_W[sum((((b5[x][0]>>z)&1)<<x) for x in range(5))] for z in range(64))
        return (tag, "SAT!!", dt,
                sum(a3[x][y].bit_count() for x in range(5) for y in range(5)),
                sum(a4[x][y].bit_count() for x in range(5) for y in range(5)),
                sum(a5[x][y].bit_count() for x in range(5) for y in range(5)),
                w3, w4, w5, a3, a4, a5)
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None, None, None, None, None, None)

if __name__ == "__main__":
    print("=== [1] 2-ROUND ENDING TRAILS WITH ΔA_4 IN ker(theta) (SO hw(A4) == hw(B4)!!) ===", flush=True)
    t2 = [(f"ker45_w{w}", True, w, 15) for w in (6, 8, 10, 12, 16)] + \
         [(f"ker4_w{w}", False, w, 15) for w in (8, 12, 16)]
    with ProcessPoolExecutor(max_workers=8) as ex:
        for res in ex.map(solve_2r_ker_a4, t2):
            tag, st, dt, ha4, ha5, w4, w5, a4, a5 = res
            print(f"  [{tag:12s}] {st:6s} ({dt:5.2f}s)" + (f" | hw(A4)={ha4:2d} hw(A5)={ha5:2d} | W4={w4}+W5={w5}={w4+w5}" if st=="SAT!!" else ""), flush=True)

    print("\n=== [2] FULL 3-ROUND ENDING TRAILS ΔA_3 -> R_3 -> R_4 -> R_5 -> ΔA_6[0..3]==0 (KERNEL CHAIN!) ===", flush=True)
    t3 = [
        ("k345_w24",     True, True, True,  None, 24, 20),
        ("k345_w32",     True, True, True,  None, 32, 20),
        ("k345_w40",     True, True, True,  None, 40, 20),
        ("k345_w48",     True, True, True,  None, 48, 20),
        ("k345_w64",     True, True, True,  None, 64, 20),
        ("k345_w80",     True, True, True,  None, 80, 20),
        ("k345_a3_6_w80",True, True, True,  6,    80, 20),
        ("k345_a3_8_w80",True, True, True,  8,    80, 20),
        ("k34_w48",      True, True, False, None, 48, 20),
        ("k34_w64",      True, True, False, None, 64, 20),
        ("k34_w80",      True, True, False, None, 80, 20),
        ("k35_w64",      True, False, True, None, 64, 20),
        ("k35_w80",      True, False, True, None, 80, 20),
        ("k35_a3_8_w96", True, False, True, 8,    96, 20),
    ]
    hits3 = []
    with ProcessPoolExecutor(max_workers=14) as ex:
        for res in ex.map(solve_3r_ker_trail, t3):
            tag, st, dt, ha3, ha4, ha5, w3, w4, w5, a3, a4, a5 = res
            print(f"  [{tag:14s}] {st:6s} ({dt:5.2f}s)" + (f" | hw(A3)={ha3:2d} hw(A4)={ha4:2d} hw(A5)={ha5:2d} | W3={w3}+W4={w4}+W5={w5} = {w3+w4+w5}!!" if st=="SAT!!" else ""), flush=True)
            if st == "SAT!!":
                hits3.append({"tag": tag, "hw_A3": ha3, "hw_A4": ha4, "hw_A5": ha5, "W3": w3, "W4": w4, "W5": w5, "A3": a3, "A4": a4, "A5": a5})
    json.dump(hits3, open("/home/devon/overnight_bt/wave123c_SHA3_256_R6_3R_KERNEL_TRAILS.json", "w"), indent=2)
