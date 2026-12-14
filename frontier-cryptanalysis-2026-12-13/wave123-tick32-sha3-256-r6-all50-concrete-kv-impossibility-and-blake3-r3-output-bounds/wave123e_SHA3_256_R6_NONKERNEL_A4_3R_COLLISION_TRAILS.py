import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave123b_SHA3_256_R6_EXACT_3R_TAIL_COLLISION_TRAIL_SEARCH import KCNF, RHO, W_DX, ROW0_W, DDT, rol64
from wave123c_SHA3_256_R6_KERNEL_3R_TRAIL_MIN_WEIGHT import force_kernel

def add_chi5_ddt_only(c, B, A):
    for y in range(5):
        for z in range(64):
            dxv = [B[x][y][z] for x in range(5)]; dyv = [A[x][y][z] for x in range(5)]
            xv = [c.new() for _ in range(5)]
            for i in range(5):
                d1, d2 = dxv[(i+1)%5], dxv[(i+2)%5]; x1, x2 = xv[(i+1)%5], xv[(i+2)%5]
                df = c.xor2(dyv[i], dxv[i])
                for mask in range(16):
                    vd1 = mask&1; vd2 = (mask>>1)&1; vx1 = (mask>>2)&1; vx2 = (mask>>3)&1
                    vdf = ((1^vx1)&vx2) ^ ((1^(vx1^vd1))&(vx2^vd2))
                    c.add((-d1 if vd1 else d1), (-d2 if vd2 else d2), (-x1 if vx1 else x1), (-x2 if vx2 else x2), (df if vdf else -df))

def solve_3r_nonker_a4(args):
    # ΔA_3 in ker(theta) (hw <= ma3) -> chi_3 -> ΔA_4 (NON-KERNEL ALLOWED! hw(C_4) <= mc4, hw(B_4) <= mb4)
    # -> chi_4 -> ΔA_5 in ker(theta) with main diagonal [0..3] (or [0..4]) ZERO -> ΔA_6[0..3] == 0!!
    tag, ma3, mc4, mb4, allow_L4, tmax = args
    c = KCNF()
    A3 = c.state()
    c.add(*[A3[x][y][0] for x in range(5) for y in range(5)])
    c.at_most_k([A3[x][y][z] for x in range(5) for y in range(5) for z in range(64)], ma3)
    B3 = force_kernel(c, A3)
    A4 = c.state()
    add_chi5_ddt_only(c, B3, A4)
    # Apply FULL L_4 (non-kernel allowed!), optionally bounding column parity weight hw(C_4) <= mc4!
    C4 = [[c.xor_list([A4[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    if mc4 is not None:
        c.at_most_k([C4[x][z] for x in range(5) for z in range(64)], mc4)
    D4 = [[c.xor2(C4[(x-1)%5][z], C4[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B4 = [[[0]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            nx, ny, sh = y, (2*x + 3*y) % 5, RHO[x][y]
            for z in range(64): B4[nx][ny][(z + sh) % 64] = c.xor2(A4[x][y][z], D4[x][z])
    c.at_most_k([B4[x][y][z] for x in range(5) for y in range(5) for z in range(64)], mb4)
    A5 = c.state()
    add_chi5_ddt_only(c, B4, A5)
    force_kernel(c, A5)
    for d in range(4 if allow_L4 else 5):
        for z in range(64): c.add(-A5[d][d][z])
    if allow_L4:
        c.at_most_k([A5[4][4][z] for z in range(64)], 8)
    fn = f"/tmp/w123e_{tag}.cnf"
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
        ha4 = sum(a4[x][y].bit_count() for x in range(5) for y in range(5))
        hb4 = sum(b4[x][y].bit_count() for x in range(5) for y in range(5))
        ha5 = sum(a5[x][y].bit_count() for x in range(5) for y in range(5))
        return (tag, "SAT!!", dt, ha3, ha4, hb4, ha5, w3, w4, w5, a3, a4, b4, a5)
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None, None, None, None, None, None, None, None)

if __name__ == "__main__":
    print("=== WAVE 123E: SHA3-256-r6 NON-KERNEL ΔA_4 3-ROUND COLLISION TRAILS (ΔA_3 -> R_3 -> R_4 -> R_5 -> ΔA_6[0..3]==0!!) ===", flush=True)
    # Also test fixing ΔA_3 to EXACT 2-bit ker(theta) or 4-bit ker(theta) or 6-bit ker(theta) with non-kernel A4 (hw(C4) <= 1, 2, 3)!
    tasks = [
        ("a3_2_c1_b24_L4",   2, 1, 24, True,  20),
        ("a3_2_c2_b32_L4",   2, 2, 32, True,  20),
        ("a3_4_c1_b24_L4",   4, 1, 24, True,  20),
        ("a3_4_c2_b28_L4",   4, 2, 28, True,  20),
        ("a3_4_c2_b36_L4",   4, 2, 36, True,  20),
        ("a3_6_c1_b24_L4",   6, 1, 24, True,  20),
        ("a3_6_c2_b32_L4",   6, 2, 32, True,  20),
        ("a3_6_c2_b40_L4",   6, 2, 40, True,  20),
        ("a3_8_c1_b24_L4",   8, 1, 24, True,  20),
        ("a3_8_c2_b32_L4",   8, 2, 32, True,  20),
        ("a3_8_c3_b40_L4",   8, 3, 40, True,  20),
        ("a3_10_c2_b32_L4", 10, 2, 32, True,  20),
        ("a3_12_c2_b36_L4", 12, 2, 36, True,  20),
        ("a3_4_c1_b24_w5z",  4, 1, 24, False, 20),
        ("a3_6_c2_b32_w5z",  6, 2, 32, False, 20),
        ("a3_8_c2_b32_w5z",  8, 2, 32, False, 20),
    ]
    hits = []
    with ProcessPoolExecutor(max_workers=16) as ex:
        for res in ex.map(solve_3r_nonker_a4, tasks):
            tag, st, dt, ha3, ha4, hb4, ha5, w3, w4, w5, a3, a4, b4, a5 = res
            print(f"  [{tag:18s}] {st:6s} ({dt:5.2f}s)" + (f" | hw(A3)={ha3:2d} hw(A4)={ha4:2d} hw(B4)={hb4:2d} hw(A5)={ha5:2d} | W3={w3}+W4={w4}+W5={w5} = {w3+w4+w5}!!" if st=="SAT!!" else ""), flush=True)
            if st == "SAT!!":
                hits.append({"tag": tag, "hw_A3": ha3, "hw_A4": ha4, "hw_B4": hb4, "hw_A5": ha5, "W3": w3, "W4": w4, "W5": w5, "A3": a3, "A4": a4, "B4": b4, "A5": a5})
    json.dump(hits, open("/home/devon/overnight_bt/wave123e_SHA3_256_R6_NONKER_A4_HITS.json", "w"), indent=2)
