import time, subprocess, os
from wave123b_SHA3_256_R6_EXACT_3R_TAIL_COLLISION_TRAIL_SEARCH import KCNF, RHO, W_DX, ROW0_W, DDT

def run_orbit_drat(a3_bits, max_w45, drat_path):
    c = KCNF()
    B3_val = [[0]*5 for _ in range(5)]
    for x, y, z in a3_bits:
        nx, ny, nz = y, (2*x + 3*y) % 5, (z + RHO[x][y]) % 64
        B3_val[nx][ny] ^= (1 << nz)
    w3 = sum(W_DX[sum((((B3_val[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
    A4 = [[[0]*64 for _ in range(5)] for _ in range(5)]
    zero_var = c.new(); c.add(-zero_var)
    for y in range(5):
        for z in range(64):
            dx = sum((((B3_val[x][y]>>z)&1)<<x) for x in range(5))
            if dx == 0:
                for x in range(5): A4[x][y][z] = zero_var
            else:
                dyv = [c.new() for _ in range(5)]
                for x in range(5): A4[x][y][z] = dyv[x]
                for dy in range(32):
                    if DDT[dx][dy] == 0:
                        c.add(*[(-dyv[x] if ((dy>>x)&1) else dyv[x]) for x in range(5)])
    def xor_const(xs):
        nz = [v for v in xs if v != zero_var]
        if not nz: return zero_var
        return c.xor_list(nz)
    C4 = [[xor_const([A4[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D4 = [[xor_const([C4[(x-1)%5][z], C4[(x+1)%5][(z-1)%64]]) for z in range(64)] for x in range(5)]
    B4 = [[[zero_var]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            nx, ny, sh = y, (2*x + 3*y) % 5, RHO[x][y]
            for z in range(64):
                B4[nx][ny][(z + sh) % 64] = xor_const([A4[x][y][z], D4[x][z]])
    A5 = [[[zero_var]*64 for _ in range(5)] for _ in range(5)]
    wlits = []
    for y in range(5):
        for z in range(64):
            dxv = [B4[x][y][z] for x in range(5)]
            if all(v == zero_var for v in dxv): continue
            dyv = [c.new() for _ in range(5)]
            for x in range(5): A5[x][y][z] = dyv[x]
            wlits.extend(c.chi5_ddt_and_weight(dxv, dyv))
    C5 = [[xor_const([A5[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D5 = [[xor_const([C5[(x-1)%5][z], C5[(x+1)%5][(z-1)%64]]) for z in range(64)] for x in range(5)]
    B5_row0 = [[zero_var]*64 for _ in range(5)]
    for x in range(5):
        sh = RHO[x][x]
        for z in range(64):
            B5_row0[x][(z + sh) % 64] = xor_const([A5[x][x][z], D5[x][z]])
    for z in range(64):
        dxv = [B5_row0[x][z] for x in range(5)]
        if all(v == zero_var for v in dxv): continue
        wlits.extend(c.row0_digest_zero_and_weight(dxv))
    if max_w45 is not None:
        c.at_most_k(wlits, max_w45)
    cnf_path = drat_path + ".cnf"
    with open(cnf_path, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "-q", "--time=120", cnf_path, drat_path], capture_output=True, text=True)
    dt = time.time() - t0
    ver = "N/A"
    if p.returncode == 20:
        pv = subprocess.run(["drat-trim", cnf_path, drat_path], capture_output=True, text=True, timeout=120)
        ver = "s VERIFIED" if "s VERIFIED" in pv.stdout else f"FAIL:{pv.returncode}"
    os.remove(cnf_path)
    return (w3, c.nv, len(c.cl), p.returncode, round(dt, 2), ver)

if __name__ == "__main__":
    bits = ((2,3,0),(2,4,0),(3,2,49),(3,3,49))
    print("[CAUSAL CTRL o_2633 W=inf (MUST be RC=10 SAT!)]:", run_orbit_drat(bits, None, "/home/devon/overnight_bt/wave134a_o2633_ctrl.drat"), flush=True)
    print("[o_2633 W<=106 (max_w45=98)]:", run_orbit_drat(bits, 98, "/home/devon/overnight_bt/wave134a_o2633_w106.drat"), flush=True)
    print("[o_2633 W<=128 (max_w45=120)]:", run_orbit_drat(bits, 120, "/home/devon/overnight_bt/wave134a_o2633_w128.drat"), flush=True)
    print("[o_2633 W<=224 (max_w45=216)]:", run_orbit_drat(bits, 216, "/home/devon/overnight_bt/wave134a_o2633_w224.drat"), flush=True)
