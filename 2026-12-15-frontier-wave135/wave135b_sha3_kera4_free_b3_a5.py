import time, json, subprocess, tempfile, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from tools_sha3_w_inf_auditor import (
    CNF, RHO, DDT, VALID_ROW0_DIG0, W_DX, ROW0_W,
    encode_chi5_weight, encode_row0_weight
)

# Exact L_3^-1 (inverse of pi o rho o theta) in Python to inspect ΔA_3 = L_3^-1(ΔB_3)!
def rol64(x, r): return ((x << r) | (x >> (64 - r))) & ((1 << 64) - 1) if r else x
def ror64(x, r): return rol64(x, (64 - r) % 64)
def theta_fwd(A):
    C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    return [[A[x][y] ^ D[x] for y in range(5)] for x in range(5)]
# Build exact 320x320 inverse of theta on column parities (only depends on C[0..4]!)
def inv_lin(B):
    # First undo pi o rho: T[x][y] = ror(B[y][(2x+3y)%5], RHO[x][y])
    T = [[ror64(B[y][(2*x+3*y)%5], RHO[x][y]) for y in range(5)] for x in range(5)]
    # In T = theta(A), C_T[x] = C_A[x] ^ (C_A[x-1] ^ rol1(C_A[x+1])) (since 5 is odd!)
    # Solve 320-bit linear system for C_A from C_T once!
    CT = [T[x][0]^T[x][1]^T[x][2]^T[x][3]^T[x][4] for x in range(5)]
    # Build 320x320 matrix M: bit (x,z) of CT = CA[x,z] ^ CA[x-1,z] ^ CA[x+1,z-1]
    rows = []
    for x in range(5):
        for z in range(64):
            m = (1 << (x*64+z)) | (1 << (((x-1)%5)*64+z)) | (1 << (((x+1)%5)*64+((z-1)%64)))
            rhs = (CT[x] >> z) & 1
            rows.append([m, rhs])
    for col in range(320):
        piv = next(r for r in range(col, 320) if (rows[r][0] >> col) & 1)
        rows[col], rows[piv] = rows[piv], rows[col]
        for r in range(320):
            if r != col and ((rows[r][0] >> col) & 1):
                rows[r][0] ^= rows[col][0]; rows[r][1] ^= rows[col][1]
    CA = [sum((rows[x*64+z][1] << z) for z in range(64)) for x in range(5)]
    DA = [CA[(x-1)%5] ^ rol64(CA[(x+1)%5], 1) for x in range(5)]
    A = [[T[x][y] ^ DA[x] for y in range(5)] for x in range(5)]
    # Verify exact inverse!
    Th = theta_fwd(A)
    for x in range(5):
        for y in range(5):
            assert rol64(Th[x][y], RHO[x][y]) == B[y][(2*x+3*y)%5]
    return A

def solve_kera4(args):
    max_w_tot, require_a5_ker, max_hw_a4, tlim = args
    # ΔB_3 (FREE!) -> chi_3(W_3) -> ΔA_4 IN ker(theta_4)! -> B_4 = pi(rho(A_4)) -> chi_4(W_4) -> ΔA_5 (FREE or ker!) -> L_5 -> B_5[Row0](W_5)!
    cnf = CNF()
    B3 = [[[cnf.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    A4 = [[[cnf.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    # Nonzero A4, symmetry-broken at slice z == 0!
    cnf.add([A4[x][y][0] for x in range(5) for y in range(5)])
    # Enforce ΔA_4 IN ker(theta_4): XOR_{y=0..4} A4[x][y][z] == 0 for ALL x, z!
    for x in range(5):
        for z in range(64):
            p = cnf.xor_list([A4[x][y][z] for y in range(5)])
            cnf.add([-p])
    if max_hw_a4 is not None:
        cnf.at_most_k([A4[x][y][z] for x in range(5) for y in range(5) for z in range(64)], max_hw_a4)
    # B4 = pi(rho(A4)) directly (zero XORs!)
    B4 = [[[0]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            bx, by, r = y, (2*x + 3*y) % 5, RHO[x][y]
            for z in range(64): B4[bx][by][(z + r) % 64] = A4[x][y][z]
    wlits = []
    for y in range(5):
        for z in range(64):
            wlits.extend(encode_chi5_weight(cnf, [B3[x][y][z] for x in range(5)], [A4[x][y][z] for x in range(5)]))
    A5 = [[[cnf.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    for y in range(5):
        for z in range(64):
            wlits.extend(encode_chi5_weight(cnf, [B4[x][y][z] for x in range(5)], [A5[x][y][z] for x in range(5)]))
    if require_a5_ker:
        for x in range(5):
            for z in range(64):
                p = cnf.xor_list([A5[x][y][z] for y in range(5)])
                cnf.add([-p])
        B5_r0 = [[0]*64 for _ in range(5)]
        for x in range(5):
            r = RHO[x][x]
            for z in range(64): B5_r0[x][(z + r) % 64] = A5[x][x][z]
    else:
        C5 = [[cnf.xor_list([A5[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D5 = [[cnf.xor2(C5[(x-1)%5][z], C5[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B5_r0 = [[0]*64 for _ in range(5)]
        for x in range(5):
            r = RHO[x][x]
            for z in range(64): B5_r0[x][(z + r) % 64] = cnf.xor2(A5[x][x][z], D5[x][z])
    for z in range(64):
        wlits.extend(encode_row0_weight(cnf, [B5_r0[x][z] for x in range(5)]))
    cnf.at_most_k(wlits, max_w_tot)

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "-q", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    info = None
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        def rd(S): return [[sum(((1 if S[x][y][z] in vals else 0) << z) for z in range(64)) for y in range(5)] for x in range(5)]
        b3, a4, b4, a5 = rd(B3), rd(A4), rd(B4), rd(A5)
        b5r0 = [sum(((1 if B5_r0[x][z] in vals else 0) << z) for z in range(64)) for x in range(5)]
        w3 = sum(W_DX[sum((((b3[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
        w4 = sum(W_DX[sum((((b4[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
        w5 = sum(ROW0_W[sum((((b5r0[x]>>z)&1)<<x) for x in range(5))] for z in range(64))
        a3 = inv_lin(b3)
        c3_nz = sum((a3[x][0]^a3[x][1]^a3[x][2]^a3[x][3]^a3[x][4]).bit_count() for x in range(5))
        c5_nz = sum((a5[x][0]^a5[x][1]^a5[x][2]^a5[x][3]^a5[x][4]).bit_count() for x in range(5))
        info = {
            "W3": w3, "W4": w4, "W5": w5, "W345": w3 + w4 + w5,
            "hw_A3": sum(a3[x][y].bit_count() for x in range(5) for y in range(5)), "c3_nz": c3_nz,
            "hw_B3": sum(b3[x][y].bit_count() for x in range(5) for y in range(5)),
            "hw_A4": sum(a4[x][y].bit_count() for x in range(5) for y in range(5)),
            "hw_A5": sum(a5[x][y].bit_count() for x in range(5) for y in range(5)), "c5_nz": c5_nz,
            "b3_pts": [(x,y,z) for x in range(5) for y in range(5) for z in range(64) if (b3[x][y]>>z)&1][:24],
            "a4_pts": [(x,y,z) for x in range(5) for y in range(5) for z in range(64) if (a4[x][y]>>z)&1][:24],
        }
    os.remove(fn)
    return (max_w_tot, require_a5_ker, max_hw_a4, st, round(dt, 2), info)

if __name__ == "__main__":
    print("=== WAVE 135B-KERA4: 3-ROUND SHA3-256 (FREE B3 -> A4 in ker(theta_4) -> B4 -> A5 -> B5[Row0]==0) ===", flush=True)
    jobs = [
        # First with A5 in ker(theta_5) too (super fast exact anchor!)
        (8, True, None, 30), (10, True, None, 30), (12, True, None, 30), (16, True, None, 30), (24, True, None, 30),
        # Now with A5 COMPLETELY FREE (non-kernel allowed!)
        (8, False, None, 45), (10, False, None, 45), (12, False, None, 45), (16, False, None, 45), (24, False, None, 45), (40, False, None, 45),
    ]
    res = []
    with ProcessPoolExecutor(max_workers=11) as ex:
        for fut in as_completed([ex.submit(solve_kera4, j) for j in jobs]):
            r = fut.result(); res.append(r)
            mw, ka5, ha4, st, dt, info = r
            print(f"  [W345<={mw:2d} kerA5={str(ka5):5s}] {st:6s} ({dt:5.2f}s) {info if info else ''}", flush=True)
    res.sort()
    json.dump(res, open("/home/devon/overnight_bt/wave135b_kera4_RESULTS.json", "w"), indent=2)
