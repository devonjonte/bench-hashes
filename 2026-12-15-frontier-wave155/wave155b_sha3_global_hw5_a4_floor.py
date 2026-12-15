import sys, os, time, json, subprocess
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF
from sha3_w_inf_auditor import RHO, VALID_ROW0_DIG0

def test_a4_global_hw(max_hw, require_nonker=False, require_ker=False, tlim=90, drat_out=None):
    c = CNF()
    A4 = [[[c.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    A5 = [[[c.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    all_a4 = [A4[x][y][z] for x in range(5) for y in range(5) for z in range(64)]
    # WLOG z-rotation symmetry: at least one active bit at z=0!
    c.add([A4[x][y][0] for x in range(5) for y in range(5)])
    c.at_most_k(all_a4, max_hw)
    # Linear L_4: B_5 = pi(rho(theta(A_4)))
    C4 = [[c.xor_list([A4[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    if require_ker:
        for x in range(5):
            for z in range(64): c.add([-C4[x][z]])
    elif require_nonker:
        c.add([C4[x][z] for x in range(5) for z in range(64)])
    D4 = [[c.xor2(C4[(x-1)%5][z], C4[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B5 = [[[0]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            bx, by, r = y, (2*x + 3*y) % 5, RHO[x][y]
            for z in range(64):
                B5[bx][by][(z + r) % 64] = c.xor2(A4[x][y][z], D4[x][z])
    # Exact chi_4 DDT via 5 concrete witness bits X[0..4] per row (100% exact, zero approx!):
    for y in range(5):
        for z in range(64):
            X = [c.new() for _ in range(5)]
            for x in range(5):
                x1, x2 = X[(x+1)%5], X[(x+2)%5]
                dx0, dx1, dx2 = B5[x][y][z], B5[(x+1)%5][y][z], B5[(x+2)%5][y][z]
                t1 = c.and2(-x1, dx2)
                t2 = c.and2(dx1, x2)
                t3 = c.and2(dx1, dx2)
                rhs = c.xor_list([dx0, t1, t2, t3])
                c.add([-A5[x][y][z], rhs]); c.add([A5[x][y][z], -rhs])
    # Linear L_5 Row 0 -> VALID_ROW0_DIG0:
    C5 = [[c.xor_list([A5[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D5 = [[c.xor2(C5[(x-1)%5][z], C5[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    forb = [p for p in range(32) if p not in VALID_ROW0_DIG0]
    for z in range(64):
        r0 = [c.xor2(A5[x][x][(z - RHO[x][x]) % 64], D5[x][(z - RHO[x][x]) % 64]) for x in range(5)]
        for p in forb:
            c.add([(-r0[x] if ((p >> x) & 1) else r0[x]) for x in range(5)])
    t0 = time.time()
    cnf_path = f"/tmp/w155b_hw{max_hw}_{'nk' if require_nonker else ('k' if require_ker else 'all')}.cnf"
    c.write_dimacs(cnf_path)
    cmd = [os.path.expanduser("~/arx-sat-bin/kissat"), f"--time={tlim}", cnf_path]
    if drat_out: cmd.append(drat_out)
    p = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else f"RC={p.returncode}")
    pts = []
    if st == "SAT":
        vals = set()
        for line in p.stdout.splitlines():
            if line.startswith("v "):
                for tok in line.split()[1:]:
                    v = int(tok)
                    if v > 0: vals.add(v)
        for x in range(5):
            for y in range(5):
                for z in range(64):
                    if A4[x][y][z] in vals: pts.append((x, y, z))
    ver = False
    if drat_out and st == "UNSAT":
        vt = subprocess.run([os.path.expanduser("~/arx-sat-bin/drat-trim"), cnf_path, drat_out], capture_output=True, text=True)
        ver = "s VERIFIED" in (vt.stdout + vt.stderr)
        print(f"  [drat-trim] verified={ver}", flush=True)
        os.remove(drat_out)
    elif drat_out and os.path.exists(drat_out):
        os.remove(drat_out)
    os.remove(cnf_path)
    print(f"[GLOBAL 2r W=∞ hw(ΔA_4)<={max_hw} nonker={require_nonker} ker={require_ker}] {st} in {dt:.2f}s (vars={c.nv}, cls={len(c.cl)}) hw={len(pts)} pts={pts}", flush=True)
    return {"max_hw": max_hw, "nonker": require_nonker, "ker": require_ker, "status": st, "sec": round(dt, 2), "drat": ver, "pts": pts}

if __name__ == "__main__":
    res = []
    # 1. Causal control: hw <= 6 in ker(theta_4) MUST be SAT (G1..G5 exist!)
    res.append(test_a4_global_hw(6, require_ker=True, tlim=30))
    # 2. THE BIG QUESTION: Is hw(ΔA_4) <= 5 SAT or UNSAT globally across ALL 8.7 TRILLION states?!
    res.append(test_a4_global_hw(5, require_nonker=True, tlim=120, drat_out="/tmp/w155b_hw5.drat"))
    # 3. Also test hw(ΔA_4) <= 4 directly in SAT with drat-trim!
    res.append(test_a4_global_hw(4, tlim=45, drat_out="/tmp/w155b_hw4.drat"))
    json.dump(res, open("wave155b_RESULTS.json", "w"), indent=2)
    print("WAVE155B_DONE", flush=True)
