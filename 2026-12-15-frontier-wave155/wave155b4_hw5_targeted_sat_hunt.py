import sys, os, time, json, subprocess
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF
from sha3_w_inf_auditor import RHO, VALID_ROW0_DIG0

def search_hw5_in_window(z_win, c4_exact=None, tlim=30):
    """Search ALL hw(ΔA_4) == 5 states restricted to slices z in [0..z_win-1] (with >=1 bit at z=0)!"""
    c = CNF()
    A4 = [[[c.new() if z < z_win else c.F for z in range(64)] for _ in range(5)] for _ in range(5)]
    A5 = [[[c.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    active_vars = [A4[x][y][z] for x in range(5) for y in range(5) for z in range(z_win)]
    c.add([A4[x][y][0] for x in range(5) for y in range(5)])
    c.at_most_k(active_vars, 5)
    C4 = [[c.xor_list([A4[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    if c4_exact is not None:
        # Force at least c4_exact nonzero C4 bits? Simpler: if c4_exact == 5 and z_win == 1, force ALL 5 C4[x][0] = 1!
        if c4_exact == 5 and z_win == 1:
            for x in range(5): c.add([C4[x][0]])
    D4 = [[c.xor2(C4[(x-1)%5][z], C4[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B5 = [[[0]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            bx, by, r = y, (2*x + 3*y) % 5, RHO[x][y]
            for z in range(64):
                B5[bx][by][(z + r) % 64] = c.xor2(A4[x][y][z], D4[x][z])
    for y in range(5):
        for z in range(64):
            X = [c.new() for _ in range(5)]
            for x in range(5):
                x1, x2 = X[(x+1)%5], X[(x+2)%5]
                dx0, dx1, dx2 = B5[x][y][z], B5[(x+1)%5][y][z], B5[(x+2)%5][y][z]
                rhs = c.xor_list([dx0, c.and2(-x1, dx2), c.and2(dx1, x2), c.and2(dx1, dx2)])
                c.add([-A5[x][y][z], rhs]); c.add([A5[x][y][z], -rhs])
    C5 = [[c.xor_list([A5[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D5 = [[c.xor2(C5[(x-1)%5][z], C5[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    forb = [p for p in range(32) if p not in VALID_ROW0_DIG0]
    for z in range(64):
        r0 = [c.xor2(A5[x][x][(z - RHO[x][x]) % 64], D5[x][(z - RHO[x][x]) % 64]) for x in range(5)]
        for p in forb:
            c.add([(-r0[x] if ((p >> x) & 1) else r0[x]) for x in range(5)])
    cnf_path = f"/tmp/w155b4_zw{z_win}.cnf"
    c.write_dimacs(cnf_path)
    t0 = time.time()
    p = subprocess.run([os.path.expanduser("~/arx-sat-bin/kissat"), f"--time={tlim}", cnf_path], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else f"RC={p.returncode}")
    pts = []
    if st == "SAT":
        vals = {int(t) for l in p.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if int(t) > 0}
        pts = [(x, y, z) for x in range(5) for y in range(5) for z in range(z_win) if A4[x][y][z] in vals]
    os.remove(cnf_path)
    print(f"[hw<=5 z_win={z_win} c4={c4_exact}] {st} in {dt:.2f}s (vars={c.nv}, cls={len(c.cl)}) hw={len(pts)} pts={pts}", flush=True)
    return {"z_win": z_win, "status": st, "sec": round(dt, 2), "pts": pts}

if __name__ == "__main__":
    res = []
    for zw in (1, 2, 3, 4, 8):
        r = search_hw5_in_window(zw, tlim=20)
        res.append(r)
        if r["status"] == "SAT": break
    json.dump(res, open("wave155b4_RESULTS.json", "w"), indent=2)
