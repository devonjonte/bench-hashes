import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify
from sha3_w_inf_auditor import RHO, VALID_ROW0_DIG0, encode_chi5_ddt_witness, encode_linear_layer

def solve_hw5_a4_lane(task):
    l0, max_hw, tlim = task
    x0, y0 = l0 % 5, l0 // 5
    c = CNF()
    # ΔA_4 (1600 vars) with bit (x0, y0, 0) == 1 and all bits in lanes < l0 == 0 (exact canonical partition of C(1600, max_hw)!!)!
    A4 = [[[c.F if (y*5 + x < l0) else (c.T if (x == x0 and y == y0 and z == 0) else c.new())
            for z in range(64)] for y in range(5)] for x in range(5)]
    free_bits = [A4[x][y][z] for x in range(5) for y in range(5) for z in range(64) if A4[x][y][z] not in (c.T, c.F)]
    c.at_most_k(free_bits, max_hw - 1)
    B4 = encode_linear_layer(c, A4)
    A5 = [[[c.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    for y in range(5):
        for z in range(64):
            encode_chi5_ddt_witness(c, [B4[x][y][z] for x in range(5)], [A5[x][y][z] for x in range(5)])
    B5 = encode_linear_layer(c, A5)
    for z in range(64):
        row = [B5[x][0][z] for x in range(5)]
        for pat in range(32):
            if pat not in VALID_ROW0_DIG0:
                c.add([(-row[x] if ((pat >> x) & 1) else row[x]) for x in range(5)])
    st, vals, dt = solve_and_certify(c, f"2r W=inf hw(ΔA_4)<={max_hw} l0={l0:2d}", tlim=tlim, return_model=True, quiet=True)
    pts = None
    if st == "SAT" and vals is not None:
        pts = [(x, y, z) for x in range(5) for y in range(5) for z in range(64)
               if A4[x][y][z] == c.T or (A4[x][y][z] != c.F and A4[x][y][z] in vals)]
    print(f"  [hw(ΔA_4)<={max_hw} l0={l0:2d} ({x0},{y0})] {st:5s} in {dt:5.2f}s" + (f" pts={pts}" if pts else ""), flush=True)
    return {"kind": "hw_a4", "max_hw": max_hw, "l0": l0, "status": st, "sec": round(dt, 2), "pts": pts}

def solve_hw3_b4_seed(seed):
    c = CNF()
    B4 = [[[c.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    A4 = [[[c.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    # Break z-symmetry: require some bit at z=0 in B4 to be 1!
    c.add([B4[x][y][0] for x in range(5) for y in range(5)])
    flat = [B4[x][y][z] for x in range(5) for y in range(5) for z in range(64)]
    c.at_most_k(flat, 3)
    for y in range(5):
        for z in range(64):
            encode_chi5_ddt_witness(c, [B4[x][y][z] for x in range(5)], [A4[x][y][z] for x in range(5)])
    B5 = encode_linear_layer(c, A4)
    A5 = [[[c.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    for y in range(5):
        for z in range(64):
            encode_chi5_ddt_witness(c, [B5[x][y][z] for x in range(5)], [A5[x][y][z] for x in range(5)])
    B6 = encode_linear_layer(c, A5)
    for z in range(64):
        row = [B6[x][0][z] for x in range(5)]
        for pat in range(32):
            if pat not in VALID_ROW0_DIG0:
                c.add([(-row[x] if ((pat >> x) & 1) else row[x]) for x in range(5)])
    st, vals, dt = solve_and_certify(c, f"3r W=inf hw(ΔB_4)<=3 s={seed}", tlim=90, seed=seed, return_model=True, quiet=True)
    pts = None
    if st == "SAT" and vals is not None:
        pts = [(x, y, z) for x in range(5) for y in range(5) for z in range(64) if B4[x][y][z] in vals]
    print(f"  [3r W=inf hw(ΔB_4)<=3 seed={seed}] {st:5s} in {dt:5.2f}s" + (f" pts={pts}" if pts else ""), flush=True)
    return {"kind": "hw3_b4", "seed": seed, "status": st, "sec": round(dt, 2), "pts": pts}

if __name__ == "__main__":
    # 1. Causal sanity check: hw(ΔA_4) <= 6 at l0=2 (cyc[0] starts at (2,0,0) -> l0=2!) MUST return SAT!
    # 2. Full 25-lane partition of hw(ΔA_4) <= 5 (all 87 TRILLION states!) + 4 seeds of hw(ΔB_4) <= 3!
    with ProcessPoolExecutor(max_workers=30) as ex:
        f_ctrl = ex.submit(solve_hw5_a4_lane, (2, 6, 30))
        f_a4 = [ex.submit(solve_hw5_a4_lane, (l0, 5, 80)) for l0 in range(25)]
        f_b4 = [ex.submit(solve_hw3_b4_seed, s) for s in (1, 2, 3, 4)]
        r_ctrl = f_ctrl.result()
        r_a4 = [f.result() for f in f_a4]
        r_b4 = [f.result() for f in f_b4]
    print(f"\nSUMMARY: ctrl(hw<=6)={r_ctrl['status']} | hw(ΔA_4)<=5: SAT={sum(1 for r in r_a4 if r['status']=='SAT')}, UNSAT={sum(1 for r in r_a4 if r['status']=='UNSAT')}, TO={sum(1 for r in r_a4 if r['status'] not in ('SAT','UNSAT'))} | hw(ΔB_4)<=3: {[r['status'] for r in r_b4]}", flush=True)
    json.dump({"ctrl": r_ctrl, "hw5_a4": r_a4, "hw3_b4": r_b4}, open("wave145b_RESULTS.json", "w"), indent=2)
    print("WAVE145B_DONE", flush=True)
