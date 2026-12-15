import sys, os, json, time
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify
from sha3_w_inf_auditor import RHO, DDT, VALID_ROW0_DIG0, W_DX, ROW0_W, encode_linear_layer, encode_row0_weight

gateways = [
    ("G1_5row (NEW!)", "1,1,0;1,3,0;2,0,48;2,4,48;3,1,53;3,4,53"),
    ("G2_cyc0",        "2,0,0;2,4,0;3,0,34;3,3,34;4,3,47;4,4,47"),
    ("G3_6row (NEW!)", "2,0,0;2,4,0;3,1,12;3,3,12;4,1,47;4,4,47"),
]

results = []
for name, spec in gateways:
    pts = [tuple(map(int, p.split(","))) for p in spec.split(";")]
    A4 = [[0]*5 for _ in range(5)]
    for x, y, z in pts: A4[x][y] ^= (1 << z)
    # Verify A4 in ker(theta_4)!
    assert all((A4[x][0]^A4[x][1]^A4[x][2]^A4[x][3]^A4[x][4]) == 0 for x in range(5))
    rol64 = lambda v, r: ((v<<r)|(v>>(64-r))) & ((1<<64)-1) if r else v
    B4 = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): B4[y][(2*x+3*y)%5] = rol64(A4[x][y], RHO[x][y])
    w4 = sum(W_DX[sum((((B4[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
    n_rows_b4 = sum(1 for y in range(5) for z in range(64) if any((B4[x][y]>>z)&1 for x in range(5)))
    # 1. Exact minimum W_5 via binary search!
    def check_w5(cap):
        c = CNF(); A5 = [[[c.F]*64 for _ in range(5)] for _ in range(5)]
        for y in range(5):
            for z in range(64):
                dx = sum((((B4[x][y]>>z)&1)<<x) for x in range(5))
                if dx == 0: continue
                dyv = [c.new() for _ in range(5)]
                for x in range(5): A5[x][y][z] = dyv[x]
                for dy in range(32):
                    if DDT[dx][dy] == 0: c.add([(-dyv[x] if ((dy>>x)&1) else dyv[x]) for x in range(5)])
        B5 = encode_linear_layer(c, A5); wl = []
        for z in range(64):
            row = [B5[x][0][z] for x in range(5)]
            if all(v == c.F for v in row): continue
            wl.extend(encode_row0_weight(c, row))
        if cap >= 0: c.at_most_k(wl, cap)
        return solve_and_certify(c, "w5", tlim=10, quiet=True)
    lo, hi = 0, 128
    while lo < hi:
        mid = (lo + hi) // 2
        if check_w5(mid) == "SAT": hi = mid
        else: lo = mid + 1
    min_w5 = lo

    # 2. Exact chi_3^-1 pullback: what is the minimum hw(ΔA_3 = L_3^-1(chi_3^-1(ΔA_4)))?!
    def check_a3_hw(cap):
        c = CNF(); B3 = [[[c.F]*64 for _ in range(5)] for _ in range(5)]
        for y in range(5):
            for z in range(64):
                dy = sum((((A4[x][y]>>z)&1)<<x) for x in range(5))
                if dy == 0: continue
                dxv = [c.new() for _ in range(5)]
                for x in range(5): B3[x][y][z] = dxv[x]
                for dx in range(32):
                    if DDT[dx][dy] == 0: c.add([(-dxv[x] if ((dx>>x)&1) else dxv[x]) for x in range(5)])
        A3 = [[[c.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
        C3 = [[c.xor_list([A3[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D3 = [[c.xor2(C3[(x-1)%5][z], C3[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        for x in range(5):
            for y in range(5):
                bx, by, r = y, (2*x+3*y)%5, RHO[x][y]
                for z in range(64):
                    lhs = c.xor2(A3[x][y][z], D3[x][z]); rhs = B3[bx][by][(z+r)%64]
                    if rhs == c.F: c.eq_const(lhs, 0)
                    else: c.eq_vec([lhs], [rhs])
        flat = [A3[x][y][z] for x in range(5) for y in range(5) for z in range(64)]
        c.at_most_k(flat, cap)
        return solve_and_certify(c, f"pullback {name} hwA3<={cap}", tlim=15, quiet=True)
    pb_res = {}
    for cap in (64, 128, 256):
        pb_res[cap] = check_a3_hw(cap)
    rec = {"name": name, "spec": spec, "rows_B4": n_rows_b4, "W_4": w4, "min_W_5": min_w5,
           "min_W_45": w4 + min_w5, "pullback_hwA3": pb_res}
    results.append(rec)
    print(f"[{name:15s}] rows_B4={n_rows_b4} | W_4={w4:2d} + min_W_5={min_w5:2d} = {w4+min_w5:2d} | pullback hw(ΔA_3): {pb_res}", flush=True)

json.dump(results, open("wave147b3_3_UNIQUE_6BIT_KER_A4.json", "w"), indent=2)
print("WAVE147B3_DONE", flush=True)
