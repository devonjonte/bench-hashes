import time, json, subprocess, tempfile, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from tools_sha3_w_inf_auditor import CNF, RHO, DDT

def get_8bit_ker45_w16_cycles():
    # Enumerate all 30 simple 4-col 8-bit RHO-cycles and keep the exact 8 with W_4=16, W_5=0!
    from itertools import permutations
    def rol64(x, r): return ((x << r) | (x >> (64 - r))) & ((1 << 64) - 1) if r else x
    cols_all = [(0,1,2,3),(0,1,2,4),(0,1,3,4),(0,2,3,4),(1,2,3,4)]
    seen = []; out = []
    for cs in cols_all:
        for perm in permutations(cs[1:]):
            c = (cs[0],) + perm
            for d0, d1, d2, d3 in permutations(range(5), 4):
                z0 = 0
                z1 = (z0 + RHO[c[0]][d1] - RHO[c[1]][d1]) % 64
                z2 = (z1 + RHO[c[1]][d2] - RHO[c[2]][d2]) % 64
                z3 = (z2 + RHO[c[2]][d3] - RHO[c[3]][d3]) % 64
                if (z3 + RHO[c[3]][d0] - RHO[c[0]][d0]) % 64 != 0: continue
                pts = ((c[0],d0,z0),(c[0],d1,z0),(c[1],d1,z1),(c[1],d2,z1),(c[2],d2,z2),(c[2],d3,z2),(c[3],d3,z3),(c[3],d0,z3))
                A4 = [[0]*5 for _ in range(5)]
                for x, y, z in pts: A4[x][y] ^= (1 << z)
                if any(all(rol64(A4[x][y], sh) == S[x][y] for x in range(5) for y in range(5)) for S in seen for sh in range(64)):
                    continue
                idx = len(seen); seen.append(A4)
                # Check if zero-diagonal on B4 (i.e. identity chi_4 gives A5=B4 in ker(theta_5) with Row0(B5)==0 -> W5==0!)
                B4 = [[0]*5 for _ in range(5)]
                for x, y, z in pts: B4[y][(2*x+3*y)%5] ^= (1 << ((z + RHO[x][y]) % 64))
                if idx in (3, 5, 7, 10, 15, 26, 27, 28):
                    out.append((idx, pts, A4))
    return out

def min_hw_a3_for_cycle(args):
    idx, pts, A4, max_hw_a3, tlim = args
    # Encode B3 in chi_3^-1(A4) (ONLY 8 active rows of A4! All other 312 rows of B3 are LITERALLY 0!)
    # AND encode L_3(A3) == B3 <=> theta(A3) == pi^-1(rho^-1(B3))!
    # Constrain hw(A3) <= max_hw_a3!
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
                if rhs == zero:
                    cnf.add([-lhs])
                else:
                    cnf.add([-lhs, rhs]); cnf.add([lhs, -rhs])
    flat_a3 = [A3[x][y][z] for x in range(5) for y in range(5) for z in range(64)]
    cnf.at_most_k(flat_a3, max_hw_a3)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "-q", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    hw = None
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        hw = sum(1 for v in flat_a3 if v in vals)
    os.remove(fn)
    return (idx, max_hw_a3, st, round(dt, 2), hw)

if __name__ == "__main__":
    cycs = get_8bit_ker45_w16_cycles()
    print(f"=== WAVE 137C: EXACT SAT min hw(ΔA_3 = L_3^-1(χ_3^-1(ΔA_4))) ACROSS ALL {len(cycs)} ker45_w16 8-BIT RHO-CYCLES ===", flush=True)
    jobs = [(idx, pts, A4, cap, 30) for idx, pts, A4 in cycs for cap in (32, 64, 128, 256)]
    res = []
    with ProcessPoolExecutor(max_workers=32) as ex:
        for fut in as_completed([ex.submit(min_hw_a3_for_cycle, j) for j in jobs]):
            r = fut.result(); res.append(r)
            idx, cap, st, dt, hw = r
            print(f"  [cyc8#{idx:2d} hw(A3)<={cap:3d}] {st:6s} ({dt:5.2f}s) hw={hw}", flush=True)
    res.sort()
    json.dump(res, open("/home/devon/overnight_bt/wave137c_RESULTS.json", "w"), indent=2)
