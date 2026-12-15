import time, json, subprocess, tempfile, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from tools_sha3_w_inf_auditor import CNF, RHO, DDT
from wave137c_sha3_ker45_w16_min_a3 import get_8bit_ker45_w16_cycles

def run_drat(args):
    idx, pts, A4, max_hw_a3, tlim = args
    cnf = CNF()
    zero = cnf.new(); cnf.add([-zero])
    B3 = [[[zero]*64 for _ in range(5)] for _ in range(5)]
    for y in range(5):
        for z in range(64):
            dy = sum((((A4[x][y]>>z)&1)<<x) for x in range(5))
            if dy == 0: continue
            dxv = [cnf.new() for _ in range(5)]
            for x in range(5): B3[x][y][z] = dxv[x]
            for dx in range(32):
                if DDT[dx][dy] == 0:
                    cnf.add([(-dxv[x] if ((dx>>x)&1) else dxv[x]) for x in range(5)])
    A3 = [[[cnf.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    C3 = [[cnf.xor_list([A3[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D3 = [[cnf.xor2(C3[(x-1)%5][z], C3[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    for x in range(5):
        for y in range(5):
            bx, by, r = y, (2*x + 3*y) % 5, RHO[x][y]
            for z in range(64):
                lhs = cnf.xor2(A3[x][y][z], D3[x][z])
                rhs = B3[bx][by][(z + r) % 64]
                if rhs == zero: cnf.add([-lhs])
                else: cnf.add([-lhs, rhs]); cnf.add([lhs, -rhs])
    flat_a3 = [A3[x][y][z] for x in range(5) for y in range(5) for z in range(64)]
    cnf.at_most_k(flat_a3, max_hw_a3)
    drat = f"/home/devon/overnight_bt/wave138b_cyc8_{idx}_hw{max_hw_a3}.drat"
    fn = drat + ".cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "-q", f"--time={tlim}", fn, drat], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    ver = "N/A"
    if st == "UNSAT":
        pv = subprocess.run(["drat-trim", fn, drat], capture_output=True, text=True, timeout=180)
        ver = "s VERIFIED" if "s VERIFIED" in pv.stdout else f"FAIL:{pv.returncode}"
    os.remove(fn)
    return (idx, max_hw_a3, st, round(dt, 2), ver)

if __name__ == "__main__":
    cycs = get_8bit_ker45_w16_cycles()
    jobs = [(idx, pts, A4, 128, 60) for idx, pts, A4 in cycs] + [(idx, pts, A4, 256, 60) for idx, pts, A4 in cycs if idx == 26]
    res = []
    with ProcessPoolExecutor(max_workers=9) as ex:
        for fut in as_completed([ex.submit(run_drat, j) for j in jobs]):
            r = fut.result(); res.append(r)
            print(" ", r, flush=True)
    res.sort()
    json.dump(res, open("/home/devon/overnight_bt/wave138b_RESULTS.json", "w"), indent=2)
