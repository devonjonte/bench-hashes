import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave123b_SHA3_256_R6_EXACT_3R_TAIL_COLLISION_TRAIL_SEARCH import KCNF, RHO, W_DX, ROW0_W, DDT, rol64, M64
from wave123c_SHA3_256_R6_KERNEL_3R_TRAIL_MIN_WEIGHT import force_kernel

# Exact inverse linear layer L^{-1} = theta^{-1} o rho^{-1} o pi^{-1}!
# Build theta^{-1} on 320-bit column parities (exact 5 x 64 matrix inverse over GF(2))!
def _build_theta_inv_cols():
    # For a single bit in column (x0, z0), theta maps C -> C ^ D where D[x][z] = C[x-1][z] ^ C[x+1][z-1]!
    # Since theta is linear on columns and acts identically on all 5 rows, theta^{-1}(A)[x][y][z] = A[x][y][z] ^ D_inv[x][z]
    # where D_inv = theta_col^{-1}(C) ^ C! Let's compute the exact 320x320 inverse of M: C -> C ^ D_theta(C) over GF(2)!
    # Wait: theta(A) has column parity C'(x,z) = C(x,z) ^ 5*D(x,z) = C(x,z) ^ D(x,z) = C(x,z) ^ C(x-1,z) ^ C(x+1,z-1)!
    # So C = M^{-1}(C'), and then D(x,z) = C(x-1,z) ^ C(x+1,z-1) = C'(x,z) ^ C(x,z)!
    # Invert 320x320 matrix M over GF(2) using Python big ints (0.01s!):
    rows = []
    for x in range(5):
        for z in range(64):
            r = 1 << (x*64 + z)
            r |= 1 << (((x-1)%5)*64 + z)
            r |= 1 << (((x+1)%5)*64 + ((z-1)%64))
            rows.append((r, 1 << (x*64 + z)))
    # Gauss-Jordan elimination
    mat = [list(x) for x in rows]
    for col in range(320):
        piv = next(i for i in range(col, 320) if (mat[i][0] >> col) & 1)
        mat[col], mat[piv] = mat[piv], mat[col]
        for i in range(320):
            if i != col and ((mat[i][0] >> col) & 1):
                mat[i][0] ^= mat[col][0]; mat[i][1] ^= mat[col][1]
    return [mat[i][1] for i in range(320)] # inv[i] gives mask of C' bits that XOR to C[i]!

THETA_INV = _build_theta_inv_cols()

def L_inv(B):
    # Undo pi and rho: B[y][(2x+3y)%5] = rol64(T[x][y], RHO[x][y])
    T = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5):
            T[x][y] = rol64(B[y][(2*x+3*y)%5], 64 - RHO[x][y])
    # C'[x][z] = XOR_y T[x][y][z]
    Cp = 0
    for x in range(5):
        c = T[x][0]^T[x][1]^T[x][2]^T[x][3]^T[x][4]
        Cp |= (c << (x*64))
    # D[x][z] = C'[x][z] ^ C[x][z]
    D = [0]*5
    for x in range(5):
        d = 0
        for z in range(64):
            ci = (THETA_INV[x*64 + z] & Cp).bit_count() & 1
            cpi = (Cp >> (x*64 + z)) & 1
            if ci ^ cpi: d |= (1 << z)
        D[x] = d
    return [[T[x][y] ^ D[x] for y in range(5)] for x in range(5)]

def L_fwd(A):
    C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    B = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): B[y][(2*x+3*y)%5] = rol64(A[x][y] ^ D[x], RHO[x][y])
    return B

# Sanity check L_inv(L_fwd(S)) == S!
_test = [[(0x123456789abcdef1 * (x*5+y+1)) & M64 for y in range(5)] for x in range(5)]
assert L_inv(L_fwd(_test)) == _test

# STEP 1: Fast ker45 solver — remember W4 = 2*hw(A4) when all rows of B4 have hw <= 1!
# So instead of 3,840-var sequential counter, JUST bound hw(A4) (ONLY 1,600 bits, <= 12!!)!
# Even better: check hw(A4) = 4, 6, 8, 10, 12 with ΔA_4 in ker(theta), ΔA_5 in ker(theta), AND ΔB_5[Row 0] VALID!
# Wait: for ΔA_5 in ker(theta), ΔB_5[x][0] = rol64(ΔA_5[x][x], RHO[x][x])!
#   SO FOR ΔB_5[Row 0] == 0 (`W5 == 0`): JUST SET ΔA_5[0][0] = ΔA_5[1][1] = ΔA_5[2][2] = ΔA_5[3][3] = ΔA_5[4][4] = 0 (UNIT CLAUSES!!)
#   AND FOR ΔB_5[Row 0] == L4 ONLY (`W5 = 2*hw(A5[4][4])`): JUST SET ΔA_5[0][0] = ΔA_5[1][1] = ΔA_5[2][2] = ΔA_5[3][3] = 0 (UNIT CLAUSES!!)
# OH!! SETTING THOSE 4 OR 5 MAIN-DIAGONAL LANES TO ZERO AS UNIT CLAUSES MAKES KISSAT 100x FASTER!!
def solve_fast_3r_ker_chain(args):
    # Solve ΔA_3 -> L_3 -> ΔB_3 -> chi_3 -> ΔA_4 -> L_4 -> ΔB_4 -> chi_4 -> ΔA_5 -> L_5 -> ΔB_5[Row 0 valid]!
    # With ΔA_3 in ker(theta), ΔA_4 in ker(theta), ΔA_5 in ker(theta), AND ΔA_5[0..3][0..3] main diagonal == 0!
    # Bound hw(A3) <= ma3 AND hw(A4) <= ma4 (tiny sequential counters — 100x smaller than weight counters!!)!
    tag, ma3, ma4, allow_a5_44, tmax = args
    c = KCNF()
    A3 = c.state()
    c.add(*[A3[x][y][0] for x in range(5) for y in range(5)])
    c.at_most_k([A3[x][y][z] for x in range(5) for y in range(5) for z in range(64)], ma3)
    B3 = force_kernel(c, A3)
    A4 = c.state()
    for y in range(5):
        for z in range(64):
            # Lightweight exact DDT[dx][dy] > 0 ONLY (NO weight vars at all — 5x fewer clauses!!)
            dxv = [B3[x][y][z] for x in range(5)]; dyv = [A4[x][y][z] for x in range(5)]
            xv = [c.new() for _ in range(5)]
            for i in range(5):
                d1, d2 = dxv[(i+1)%5], dxv[(i+2)%5]; x1, x2 = xv[(i+1)%5], xv[(i+2)%5]
                df = c.xor2(dyv[i], dxv[i])
                for mask in range(16):
                    vd1 = mask&1; vd2 = (mask>>1)&1; vx1 = (mask>>2)&1; vx2 = (mask>>3)&1
                    vdf = ((1^vx1)&vx2) ^ ((1^(vx1^vd1))&(vx2^vd2))
                    c.add((-d1 if vd1 else d1), (-d2 if vd2 else d2), (-x1 if vx1 else x1), (-x2 if vx2 else x2), (df if vdf else -df))
    c.at_most_k([A4[x][y][z] for x in range(5) for y in range(5) for z in range(64)], ma4)
    B4 = force_kernel(c, A4)
    A5 = c.state()
    for y in range(5):
        for z in range(64):
            dxv = [B4[x][y][z] for x in range(5)]; dyv = [A5[x][y][z] for x in range(5)]
            xv = [c.new() for _ in range(5)]
            for i in range(5):
                d1, d2 = dxv[(i+1)%5], dxv[(i+2)%5]; x1, x2 = xv[(i+1)%5], xv[(i+2)%5]
                df = c.xor2(dyv[i], dxv[i])
                for mask in range(16):
                    vd1 = mask&1; vd2 = (mask>>1)&1; vx1 = (mask>>2)&1; vx2 = (mask>>3)&1
                    vdf = ((1^vx1)&vx2) ^ ((1^(vx1^vd1))&(vx2^vd2))
                    c.add((-d1 if vd1 else d1), (-d2 if vd2 else d2), (-x1 if vx1 else x1), (-x2 if vx2 else x2), (df if vdf else -df))
    force_kernel(c, A5)
    # Zero the main diagonal of A5 (giving ΔB_5[0..3][0] == 0 identically! If not allow_a5_44, ΔB_5[4][0] == 0 too!)
    for d in range(4 if allow_a5_44 else 5):
        for z in range(64): c.add(-A5[d][d][z])
    fn = f"/tmp/w123d_{tag}.cnf"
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
        b5 = L_fwd(a5)
        w3 = sum(W_DX[sum((((b3[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
        w4 = sum(W_DX[sum((((b4[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
        w5 = sum(ROW0_W[sum((((b5[x][0]>>z)&1)<<x) for x in range(5))] for z in range(64))
        ha3 = sum(a3[x][y].bit_count() for x in range(5) for y in range(5))
        ha4 = sum(a4[x][y].bit_count() for x in range(5) for y in range(5))
        ha5 = sum(a5[x][y].bit_count() for x in range(5) for y in range(5))
        return (tag, "SAT!!", dt, ha3, ha4, ha5, w3, w4, w5, a3, a4, a5)
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, None, None, None, None, None, None, None, None, None)

if __name__ == "__main__":
    print("=== WAVE 123D: ULTRA-FAST 3-ROUND KERNEL-CHAIN FULL-COLLISION SEARCH (ΔA_3 -> R_3 -> R_4 -> R_5 -> ΔA_6[0..3]==0!!) ===", flush=True)
    tasks = [
        # (tag, max_hw_A3, max_hw_A4, allow_A5_44, tmax)
        ("a3_6_a4_8_w5z",   6,  8, False, 20),
        ("a3_6_a4_10_w5z",  6, 10, False, 20),
        ("a3_8_a4_8_w5z",   8,  8, False, 20),
        ("a3_8_a4_10_w5z",  8, 10, False, 20),
        ("a3_8_a4_12_w5z",  8, 12, False, 20),
        ("a3_10_a4_10_w5z",10, 10, False, 20),
        ("a3_10_a4_12_w5z",10, 12, False, 20),
        ("a3_12_a4_12_w5z",12, 12, False, 20),
        ("a3_6_a4_8_L4",    6,  8, True,  20),
        ("a3_8_a4_8_L4",    8,  8, True,  20),
        ("a3_8_a4_10_L4",   8, 10, True,  20),
        ("a3_8_a4_12_L4",   8, 12, True,  20),
        ("a3_10_a4_10_L4", 10, 10, True,  20),
        ("a3_10_a4_12_L4", 10, 12, True,  20),
        ("a3_12_a4_12_L4", 12, 12, True,  20),
        ("a3_16_a4_16_L4", 16, 16, True,  20),
    ]
    hits = []
    with ProcessPoolExecutor(max_workers=16) as ex:
        for res in ex.map(solve_fast_3r_ker_chain, tasks):
            tag, st, dt, ha3, ha4, ha5, w3, w4, w5, a3, a4, a5 = res
            print(f"  [{tag:16s}] {st:6s} ({dt:5.2f}s)" + (f" | hw(A3)={ha3:2d} hw(A4)={ha4:2d} hw(A5)={ha5:2d} | W3={w3:2d}+W4={w4:2d}+W5={w5:2d} = {w3+w4+w5:2d}!!" if st=="SAT!!" else ""), flush=True)
            if st == "SAT!!":
                hits.append({"tag": tag, "hw_A3": ha3, "hw_A4": ha4, "hw_A5": ha5, "W3": w3, "W4": w4, "W5": w5, "A3": a3, "A4": a4, "A5": a5})
    json.dump(hits, open("/home/devon/overnight_bt/wave123d_SHA3_256_R6_FAST_3R_CHAIN.json", "w"), indent=2)
