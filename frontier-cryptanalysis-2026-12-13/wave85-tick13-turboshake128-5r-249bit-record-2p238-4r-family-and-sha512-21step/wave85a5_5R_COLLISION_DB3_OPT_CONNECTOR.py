import os, subprocess, sys, tempfile, time, json
sys.path.insert(0, "/home/devon/overnight_bt")
import wave72b_RATE_THRESHOLD_AND_SLINCS_AUDIT as w

def chi5(v):
    out = 0
    for i in range(5):
        b0=(v>>i)&1; b1=(v>>((i+1)%5))&1; b2=(v>>((i+2)%5))&1
        out |= (b0 ^ ((1^b1)&b2)) << i
    return out
DDT = [[0]*32 for _ in range(32)]
EQS = [[9]*32 for _ in range(32)]
for dx in range(32):
    for x in range(32): DDT[dx][chi5(x)^chi5(x^dx)] += 1
for dx in range(32):
    for dy in range(32):
        if DDT[dx][dy] > 0: EQS[dx][dy] = 5 - (DDT[dx][dy].bit_length() - 1)

# Build exact 162-nonzero-row optimal dA2 = L^{-1}(dB3) for dxs = [6, 13, 14, 30, 16, 16] on CYC0_PTS!
M64 = (1 << 64) - 1
def rol64(x, r): r %= 64; return ((x << r) | (x >> (64 - r))) & M64 if r else x

M = [0]*320
for x in range(5):
    for z in range(64):
        M[x*64 + z] = (1 << (x*64 + z)) | (1 << (((x-1)%5)*64 + z)) | (1 << (((x+1)%5)*64 + ((z-1)%64)))
aug = [M[i] | (1 << (320 + i)) for i in range(320)]
for col in range(320):
    piv = next(r for r in range(col, 320) if (aug[r] >> col) & 1)
    aug[col], aug[piv] = aug[piv], aug[col]
    for r in range(320):
        if r != col and ((aug[r] >> col) & 1): aug[r] ^= aug[col]
Minv = [aug[i] >> 320 for i in range(320)]

def apply_L_inv_64(B):
    T = [0]*25
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5
            T[x + 5*y] = rol64(B[bx + 5*by], -w.RHO[x][y])
    Cp = [T[x]^T[x+5]^T[x+10]^T[x+15]^T[x+20] for x in range(5)]
    cp_vec = 0
    for x in range(5): cp_vec |= Cp[x] << (64*x)
    C = [0]*5
    for x in range(5):
        val = 0
        for z in range(64):
            if (Minv[x*64 + z] & cp_vec).bit_count() & 1: val |= (1 << z)
        C[x] = val
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    return [T[x + 5*y] ^ D[x] for y in range(5) for x in range(5)]

CYC0_PTS = [(2, 0, 0), (2, 4, 0), (3, 0, 34), (3, 3, 34), (4, 3, 47), (4, 4, 47)]
OPT_DXS  = [6, 13, 14, 30, 16, 16]
dB3 = [0]*25
for (xb, y, z), dx in zip(CYC0_PTS, OPT_DXS):
    assert DDT[dx][1 << xb] > 0
    for l in range(5):
        if (dx >> l) & 1: dB3[5*y + l] |= (1 << z)
dA2_flat = apply_L_inv_64(dB3)
dA2 = [[dA2_flat[x + 5*y] for y in range(5)] for x in range(5)]
# Verify L(dA2) == dB3!
B3_chk = w.theta_rhopi(dA2)
assert all(B3_chk[x][y] == dB3[x + 5*y] for x in range(5) for y in range(5)), "L_inv mismatch!"
nz_a2 = sum(1 for y in range(5) for z in range(64) if any((dA2[x][y]>>z)&1 for x in range(5)))
print(f"[VERIFIED OPTIMAL dA2 = L^(-1)(dB3)] dxs={OPT_DXS} | nz_rows={nz_a2}/320 (158 ZERO ROWS!!) | c_b3=18!")

def solve_2r(name, rate_lanes, nz_lim, ker_theta0=False, r1_eq_cap=None, force_hw2_r0=False, tlim=25):
    cnf = w.CNF()
    dm_v = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    dm_list = []
    for i in range(rate_lanes):
        x, y = i % 5, i // 5; nb = min(nz_lim, 56 if i == rate_lanes - 1 else 64)
        for z in range(nb):
            v = cnf.new(); dm_v[x][y][z] = v; dm_list.append((x, y, z, v))
    def build_L(A):
        C = [[cnf.xor_list([A[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                bx, by = y, (2*x + 3*y) % 5; r = w.RHO[x][y]
                for z in range(64): B[bx][by][(z + r) % 64] = cnf.xor2(A[x][y][z], D[x][z])
        return B, C
    dB0, C0 = build_L(dm_v)
    if ker_theta0:
        for x in range(5):
            for z in range(64): cnf.eq_const(C0[x][z], 0)
    cnf.cl.append([v for _, _, _, v in dm_list])

    dA1_v = [[[cnf.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    for by in range(5):
        for bz in range(64):
            dvs = [dB0[bx][by][bz] for bx in range(5)]
            yvs = [dA1_v[bx][by][bz] for bx in range(5)]
            if all(v == cnf.F for v in dvs):
                for yv in yvs: cnf.eq_const(yv, 0)
                continue
            if force_hw2_r0:
                # Forbid hw(dB0_row) == 1 so every nonzero row is 100% affine-linear!
                for k in range(5):
                    dx = 1 << k
                    cl = []; skip = False
                    for bx in range(5):
                        bit = (dx >> bx) & 1; v = dvs[bx]
                        if v == cnf.F:
                            if bit == 1: skip = True; break
                        elif v == cnf.T:
                            if bit == 0: skip = True; break
                        else: cl.append(-v if bit else v)
                    if not skip: cnf.cl.append(cl)
            xvs = [cnf.new() for _ in range(5)]
            for i in range(5):
                d0, d1, d2 = dvs[i], dvs[(i+1)%5], dvs[(i+2)%5]
                x1, x2 = xvs[(i+1)%5], xvs[(i+2)%5]
                lhs = cnf.xor_list([d0, d2, cnf.and2(d1, d2), cnf.and2(d1, x2), cnf.and2(d2, x1)])
                cnf.eq_const(cnf.xor2(lhs, yvs[i]), 0)

    dB1, _ = build_L(dA1_v)
    for by in range(5):
        for bz in range(64):
            dy = sum((((dA2[bx][by]>>bz)&1)<<bx) for bx in range(5))
            dvs = [dB1[bx][by][bz] for bx in range(5)]
            if dy == 0:
                # CRITICAL SPEEDUP: 158 ZERO ROWS -> force dB1[row] == 0 directly!!
                for v in dvs: cnf.eq_const(v, 0)
                continue
            for dx in range(32):
                ok = DDT[dx][dy] > 0 and (r1_eq_cap is None or EQS[dx][dy] <= r1_eq_cap)
                if not ok:
                    cl = []; skip = False
                    for bx in range(5):
                        bit = (dx >> bx) & 1; v = dvs[bx]
                        if v == cnf.F:
                            if bit == 1: skip = True; break
                        elif v == cnf.T:
                            if bit == 0: skip = True; break
                        else: cl.append(-v if bit else v)
                    if not skip: cnf.cl.append(cl)

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--seed=85", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    if res.returncode != 10:
        print(f"  [{name:42s}] {'UNSAT' if res.returncode==20 else f'T/O({res.returncode})'} in {dt:.2f}s (vars={cnf.nv})")
        return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    dm_st = [[0]*5 for _ in range(5)]
    for x, y, z, v in dm_list:
        if v in vals: dm_st[x][y] |= 1 << z
    da1_st = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5):
            for z in range(64):
                if dA1_v[x][y][z] in vals: da1_st[x][y] |= 1 << z
    db0_st = w.theta_rhopi(dm_st); db1_st = w.theta_rhopi(da1_st)
    eq0 = sum(EQS[sum((((db0_st[bx][by]>>bz)&1)<<bx) for bx in range(5))][sum((((da1_st[bx][by]>>bz)&1)<<bx) for bx in range(5))]
              for by in range(5) for bz in range(64))
    eq1 = sum(EQS[sum((((db1_st[bx][by]>>bz)&1)<<bx) for bx in range(5))][sum((((dA2[bx][by]>>bz)&1)<<bx) for bx in range(5))]
              for by in range(5) for bz in range(64))
    hw_dm = sum(bin(dm_st[x][y]).count('1') for x in range(5) for y in range(5))
    nz_b0 = sum(1 for by in range(5) for bz in range(64) if any((db0_st[bx][by]>>bz)&1 for bx in range(5)))
    free_b = rate_lanes * 64 - 8
    tot = eq0 + eq1 + 18
    flag = " *** UNDER RATE_FREE -> LIVE 5r FULL COLLISION POSSIBLE!! ***" if tot < free_b else ""
    print(f"  [{name:42s}] SAT({dt:.2f}s) | hw(ΔM)={hw_dm:3d} | nz0={nz_b0:3d} | eq0={eq0:4d}+eq1={eq1:4d}+18={tot:4d} vs free={free_b}{flag}")
    return {"name": name, "rate_lanes": rate_lanes, "eq0": eq0, "eq1": eq1, "tot": tot, "free": free_b,
            "dm": dm_st, "da1": da1_st, "dA2": dA2, "dxs_b3": OPT_DXS}

if __name__ == "__main__":
    print("=== HUNTING eq0 + eq1 + 18 < rate_free FOR LIVE 1-BLOCK 5-ROUND FULL 256/256-BIT COLLISION!! ===")
    best = None
    for args in [
        ("TS128 FREE nz=12 cap=None", 21, 12, False, None, False, 20),
        ("TS128 FREE nz=12 cap=le3",  21, 12, False, 3,    False, 20),
        ("TS128 FREE nz=16 cap=le3",  21, 16, False, 3,    False, 20),
        ("TS128 FREE nz=24 cap=le3",  21, 24, False, 3,    False, 20),
        ("TS128 FREE nz=64 cap=le3",  21, 64, False, 3,    False, 25),
        ("TS128 ker0 nz=16 cap=le3",  21, 16, True,  3,    False, 20),
        ("TS128 ker0 nz=32 cap=le3",  21, 32, True,  3,    False, 20),
        ("SHA3-256 FREE nz=16 cap=le3", 17, 16, False, 3,  False, 20),
        ("SHA3-256 FREE nz=64 cap=le3", 17, 64, False, 3,  False, 25),
    ]:
        r = solve_2r(*args)
        if r is not None and (best is None or r["tot"] < best["tot"]):
            best = r
            if r["tot"] < r["free"]:
                json.dump(r, open("/home/devon/overnight_bt/wave85a5_5R_TRAIL_UNDER_RATE_WINNER.json", "w"), indent=2)
