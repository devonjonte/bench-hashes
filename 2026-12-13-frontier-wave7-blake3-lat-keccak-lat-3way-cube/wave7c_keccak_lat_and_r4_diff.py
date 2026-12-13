#!/usr/bin/env python3
"""
WAVE 7C — EXACT `chi`-`LAT` LINEAR CORRELATION WEIGHT SCALING (`R = 2, 3`) & `R = 4` DIFFERENTIAL WEIGHT FLOOR ON `Keccak-f`!!
1) Computes exact 32x32 LAT of 5-bit `chi` (verifying `lat_w = -log2(|corr|) in {0, 1, 2}`, so `corr^2 = 2^{-2*lat_w}`
   has weights `{0, 2, 4}` — Daemen-Van Assche exact linear weight = `2 * lat_w in {0, 2, 4}`!), encodes exact
   linear-dual Keccak rounds (`theta^T`, `rho^T`, `pi^T`, `chi-LAT`) into `kissat`, and measures exact minimum
   `2`-round and `3`-round linear correlation weight (`corr^2 = 2^{-W}`) across `Keccak-f[25..400]`!!
2) Also pushes Wave 6C's `chi`-DDT differential proof to `R = 4` on `Keccak-f[25]` (`w=1`) and `Keccak-f[50]` (`w=2`)!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave6c_keccak_chi_ddt_scaling as D

RHO64 = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]

# Precompute EXACT 32x32 LAT of 5-bit chi:
def chi5(x):
    y = 0
    for i in range(5):
        b0=(x>>i)&1; b1=(x>>((i+1)%5))&1; b2=(x>>((i+2)%5))&1
        y |= (b0 ^ ((b1^1)&b2)) << i
    return y
LAT = [[0]*32 for _ in range(32)]
for a in range(32):
    for b in range(32):
        sm = 0
        for x in range(32):
            par = ((a & x).bit_count() ^ (b & chi5(x)).bit_count()) & 1
            sm += -1 if par else 1
        LAT[a][b] = abs(sm) # in {0, 8, 16, 32} => |corr| = LAT/32 in {0, 2^-2, 2^-1, 1} => corr^2 = 2^{-W}, W in {0, 2, 4}!
LAT_W = {} # W = -log2(corr^2) in {0, 2, 4} (only depends on OUTPUT mask `b`!! Verify!)
for b in range(32):
    ws = {2 * (5 - (LAT[a][b].bit_length() - 1)) for a in range(32) if LAT[a][b] > 0}
    assert len(ws) == 1
    LAT_W[b] = next(iter(ws))
# Note: LAT[a][b] > 0 has EXACT `corr^2 = 2^{-LAT_W[b]}` (where LAT_W[b] in {0, 2, 4} ONLY depends on output mask `b`!!)!
BAD_LAT = [(a, b) for a in range(32) for b in range(32) if LAT[a][b] == 0]
# Rule A for LAT (dual of DDT): if b[i-1]=0 and b[i-2]=0 => a[i]==b[i]? Check!
REM_LAT = []
for a, b in BAD_LAT:
    caught = False
    for i in range(5):
        if ((b>>((i-1)%5))&1)==0 and ((b>>((i-2)%5))&1)==0 and ((a>>i)&1)!=((b>>i)&1):
            caught = True; break
    if not caught: REM_LAT.append((a, b))

def add_chi_lat(cnf, a5, b5, w_lits):
    # Input mask a5, output mask b5:
    for i in range(5):
        b_m1, b_m2, b0, a0 = b5[(i-1)%5], b5[(i-2)%5], b5[i], a5[i]
        cnf.add(b_m1, b_m2, -b0, a0); cnf.add(b_m1, b_m2, b0, -a0)
    for a, b in REM_LAT:
        cl = [(-a5[i] if (a>>i)&1 else a5[i]) for i in range(5)] + [(-b5[i] if (b>>i)&1 else b5[i]) for i in range(5)]
        cnf.cl.append(tuple(cl))
    # Exact linear weight W in {0, 2, 4} (depends ONLY on b5!):
    w0 = cnf.v(); w4 = cnf.v()
    for x in b5: cnf.add(-x, w0)
    cnf.cl.append(tuple([-w0] + list(b5)))
    w_lits.extend([w0, w0, w4, w4]) # w0 counts 2, w4 counts +2 => total in {0, 2, 4}!!
    for b in range(32):
        cl_pre = [-b5[i] if (b>>i)&1 else b5[i] for i in range(5)]
        if LAT_W[b] == 4: cnf.cl.append(tuple(cl_pre + [w4]))
        else:             cnf.cl.append(tuple(cl_pre + [-w4]))

def solve_keccak_lat(args):
    w, nrounds, cap_w, tmax = args
    t0 = time.time()
    cnf = D.CNF()
    # Start with input mask `A` (nonzero) at round 0 and propagate masks forward through linear-dual rounds!
    # Wait: for linear approximation `M_in · x == M_out · F(x)`:
    #   If `y = L(x)` (linear invertible), then `M_out · L(x) = (L^T M_out) · x => M_in = L^T(M_out)`!
    #   Equivalently going forward: `M_out = (L^T)^{-1}(M_in)`!
    #   Let's go BACKWARD from output mask `M_end` -> `M_0`:
    #     In round `r` (going backward `M_out -> M_in`):
    #       1) Through `chi`: `(M_before_chi, M_after_chi)` in `LAT` with weight `LAT_W[M_after_chi]`!
    #       2) Through `pi o rho`: `M_after_theta[x, y, z] = M_before_chi[y, (2x+3y)%5, (z + RHO[x][y])%w]`!
    #       3) Through `theta`: `theta^T` maps `M_after_theta` to `M_before_theta` by:
    #            `C_T[x, z] = XOR_y M_after_theta[x, y, z]`,
    #            `D_T[x, z] = C_T[(x+1)%5, z] ^ C_T[(x-1)%5, (z+1)%w]`,
    #            `M_before_theta[x, y, z] = M_after_theta[x, y, z] ^ D_T[x, z]`!
    #   Verify `theta^T` dot product: `theta` adds `C[x-1, z] ^ C[x+1, z-1]` to col `x`, so col `x` contributes to
    #   col `x+1` (shift 0) and col `x-1` (shift +1) in `theta^T` — 100% EXACT TRANSPOSE!!
    M_cur = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
    cnf.cl.append(tuple(M_cur[x][y][z] for x in range(5) for y in range(5) for z in range(w)))
    w_lits = []
    for r in range(nrounds):
        M_bchi = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
        for y in range(5):
            for z in range(w):
                add_chi_lat(cnf, [M_bchi[x][y][z] for x in range(5)], [M_cur[x][y][z] for x in range(5)], w_lits)
        # pi^T o rho^T:
        M_ath = [[[None]*w for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                nx, ny = y, (2*x + 3*y) % 5; sh = RHO64[x][y] % w
                for z in range(w): M_ath[x][y][z] = M_bchi[nx][ny][(z + sh) % w]
        # theta^T:
        Ct = [[cnf.v() for _ in range(w)] for _ in range(5)]
        for x in range(5):
            for z in range(w): cnf.xor_list([M_ath[x][y][z] for y in range(5)], Ct[x][z])
        Dt = [[cnf.v() for _ in range(w)] for _ in range(5)]
        for x in range(5):
            for z in range(w): cnf.xor2(Ct[(x+1)%5][z], Ct[(x+4)%5][(z+1)%w], Dt[x][z])
        M_nxt = [[[cnf.v() for _ in range(w)] for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                for z in range(w): cnf.xor2(M_ath[x][y][z], Dt[x][z], M_nxt[x][y][z])
        M_cur = M_nxt
    cnf.at_most_k(w_lits, cap_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    os.unlink(fn)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        tw = sum(vals.get(x, 0) for x in w_lits)
        return f"  [SAT   {dt:5.2f}s] LAT Keccak-f[{25*w:4d}] (w={w:2d}) R={nrounds} capW={cap_w:2d} => min_corr2_w <= {tw:2d}"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] LAT Keccak-f[{25*w:4d}] (w={w:2d}) R={nrounds} capW={cap_w:2d}"

if __name__ == "__main__":
    print(f"=== WAVE 7C: EXACT `chi`-LAT LINEAR CORRELATION SCALING (`REM_LAT={len(REM_LAT)}`) & `R=4` DDT FLOOR ===", flush=True)
    lat_jobs = [
        (1, 2, 7, 10), (1, 2, 8, 10), (1, 3, 15, 15), (1, 3, 16, 15),
        (2, 2, 7, 10), (2, 2, 8, 10), (2, 3, 17, 15), (2, 3, 18, 15),
        (4, 2, 7, 10), (4, 2, 8, 10), (4, 3, 19, 20), (4, 3, 20, 20),
        (8, 2, 7, 15), (8, 2, 8, 15), (8, 3, 19, 25), (8, 3, 20, 25),
    ]
    ddt_r4_jobs = [
        (1, 4, 23, 20), (1, 4, 24, 20), (1, 4, 28, 20),
        (2, 4, 27, 25), (2, 4, 30, 25), (2, 4, 32, 25),
    ]
    with ProcessPoolExecutor(max_workers=22) as ex:
        f1 = [ex.submit(solve_keccak_lat, j) for j in lat_jobs]
        f2 = [ex.submit(D.solve_keccak_diff, j) for j in ddt_r4_jobs]
        for f in f1: print(f.result(), flush=True)
        print("--- R=4 DDT DIFFERENTIAL WEIGHT LOWER BOUNDS ---", flush=True)
        for f in f2: print("  DDT " + f.result().strip(), flush=True)
