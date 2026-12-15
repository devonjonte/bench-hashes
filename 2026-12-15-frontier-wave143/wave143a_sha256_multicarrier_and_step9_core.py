import sys, os, math, json, time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify, read_vec
from sha2_tail_auditor import K256, M32, H, Y0, Z0, D19, S0, S1, ch, maj, rol, min_naf_pair

# 1. Exact joint Row-20 spectrum across BOTH Z0=0x06020000 (Pr21..25=2^-14) AND Z3=0x06060000 (Pr21..25=2^-15)!
#    Weighted joint Row-20 gain = mult(Z0) + 0.5 * mult(Z3) (since Z0 & Z3 are disjoint borrow fibers, Lean #96!)
Z3 = 0x06060000
def spec_for_Z(Y, Z, z_fval, y_fval=0x00100000):
    zr = (rol(S1(Z), 6) | rol(S1(Z), 11) | rol(S1(Z), 25) | Y) & ~Z & M32
    zr_bits = [b for b in range(32) if (zr >> b) & 1]
    z_pos   = [b for b in range(32) if (Z >> b) & 1]
    z_vals = []
    for mask in range(1 << len(zr_bits)):
        z = z_fval
        for j, b in enumerate(zr_bits):
            if (mask >> j) & 1: z |= (1 << b)
        z_vals.append((z, (S1(z) - S1(z ^ Z)) & M32))
    spec = Counter()
    for ix in range(1 << len(z_pos)):
        x = sum((1 << z_pos[j]) for j in range(len(z_pos)) if (ix >> j) & 1)
        for iy in range(1 << len(z_pos)):
            y = y_fval | sum((1 << z_pos[j]) for j in range(len(z_pos)) if (iy >> j) & 1)
            yp = y ^ Y
            for z, ds in z_vals:
                spec[(ds + ch(z, y, x) - ch(z ^ Z, yp, x)) & M32] += 1
    return spec

def run_step9_sat(task):
    mode, cancel_b31, seed, tlim = task
    DW = {
        9: 0x0f002000, 10: H,
        11: (0x4179c075 - 0x557d8add) & M32,
        12: (-0x00205000) & M32,
        13: 0, 14: 0, 15: 0, 16: 0x0f002000, 17: H,
    }
    c = CNF()
    Ax = {i: c.vec(32) for i in range(5, 18)}; Ex = {i: c.vec(32) for i in range(5, 18)}
    Ay = {i: (Ax[i] if i < 8 else c.vec(32)) for i in range(5, 18)}
    Ey = {i: (Ex[i] if i < 8 else c.vec(32)) for i in range(5, 18)}
    # Exact Step-8 state from ΔS[7] == 0 and ΔW[8] == H: A'[8] = A[8] ^ H, E'[8] = E[8] ^ H!
    c.eq_vec(Ay[8], c.xor_vec(Ax[8], c.const_vec(H, 32)))
    c.eq_vec(Ey[8], c.xor_vec(Ex[8], c.const_vec(H, 32)))
    if cancel_b31:
        # Zero-cost Step-9 simplification: zero out Δch[9].b31 & Δmaj[9].b31!
        c.eq_vec([Ex[7][31]], [Ex[6][31]])
        c.eq_vec([Ax[7][31]], [Ax[6][31]])
    Wx = {i: c.vec(32) for i in range(9, 18)}; Wy = {i: c.vec(32) for i in range(9, 18)}
    for t in range(9, 18):
        dw = DW[t]
        if dw == 0: c.eq_vec(Wx[t], Wy[t])
        else: c.eq_vec(Wy[t], c.add_const(Wx[t], dw))
        for Vx, Vy, Wt in [(Ax, Ex, Wx[t]), (Ay, Ey, Wy[t])]:
            S1e = c.xor3_vec(c.ror_vec(Vy[t-1],6), c.ror_vec(Vy[t-1],11), c.ror_vec(Vy[t-1],25))
            T1 = c.add_mod(c.add_mod(Vy[t-4], S1e), c.add_mod(c.ch_vec(Vy[t-1], Vy[t-2], Vy[t-3]), c.add_const(Wt, K256[t])))
            S0a = c.xor3_vec(c.ror_vec(Vx[t-1],2), c.ror_vec(Vx[t-1],13), c.ror_vec(Vx[t-1],22))
            T2 = c.add_mod(S0a, c.maj_vec(Vx[t-1], Vx[t-2], Vx[t-3]))
            c.eq_vec(Vx[t], c.add_mod(T1, T2)); c.eq_vec(Vy[t], c.add_mod(Vx[t-4], T1))
    # Target Step-17 K_31-NAF5 differences (ONLY A17, A16, E17, E16 constrained -> >210 free base bits!)
    c.eq_vec(Ax[17], Ay[17])
    for j in range(32):
        if (Z0 >> j) & 1: c.eq_const(Ax[16][j], 1); c.eq_const(Ay[16][j], 0)
        else: c.eq_vec([Ax[16][j]], [Ay[16][j]])
    for j in range(32):
        if (0x01084801 >> j) & 1:
            ev = (0x00084801 >> j) & 1; c.eq_const(Ex[17][j], ev); c.eq_const(Ey[17][j], 1 - ev)
        else: c.eq_vec([Ex[17][j]], [Ey[17][j]])
    for j in range(32):
        if (0x00002200 >> j) & 1:
            ev = (0x00002000 >> j) & 1; c.eq_const(Ex[16][j], ev); c.eq_const(Ey[16][j], 1 - ev)
        else: c.eq_vec([Ex[16][j]], [Ey[16][j]])
    if mode == "with_a14_row18":
        mA = c.maj_vec(Ax[17], Ax[16], Ax[15]); mB = c.maj_vec(Ay[17], Ay[16], Ay[15])
        c.eq_vec(c.add_mod(mB, Ax[14]), c.add_mod(c.add_mod(mA, Ay[14]), c.const_vec(H, 32)))
    elif mode == "only_16_17_sparse_e15":
        # Ultra-clean test: can Steps 9..17 hit ONLY (A17, A16, E17, E16) of K_31-NAF5 at all?!
        pass
    lbl = f"STEP9..17 {mode} cb31={cancel_b31} s={seed}"
    st, vals, dt = solve_and_certify(c, lbl, tlim=tlim, seed=seed, return_model=True, quiet=True)
    print(f"  [{lbl:44s}] {st:5s} in {dt:5.2f}s", flush=True)
    return {"mode": mode, "cb31": cancel_b31, "seed": seed, "status": st, "sec": round(dt, 2)}

if __name__ == "__main__":
    t0 = time.time()
    s0 = spec_for_Z(Y0, Z0, Z0)
    s3 = spec_for_Z(Y0, Z3, 0x06040000) # Z3: bit 17=0, bit 18=1, bits 25,26=1 -> e20+d20 = e20 - 0x06020000 -> XOR = 0x06060000!
    # Normalize weights: Z0 has Pr(z on Z0)=2^-3, Pr(R21..25)=2^-14 -> each unit in s0 contributes 2^-17 / 2^|zr0|
    #                    Z3 has Pr(z on Z3)=2^-4, Pr(R21..25)=2^-15 -> wait: s0 sums over 2^11 * 64 = 2^17; s3 sums over 2^12 * 256 = 2^20!
    # So normalized R20*R21..25 score = (s0[D] / 2^17) * 2^-3 * 2^-14 + (s3[D] / 2^20) * 2^-4 * 2^-15 = (s0[D] + s3[D] / 32.0) * 2^-34!
    print(f"[JOINT Z0+Z3 SPECTRUM ({time.time()-t0:.2f}s)] |s0|={len(s0)}, |s3|={len(s3)}, |s0 & s3|={len(set(s0)&set(s3))}", flush=True)
    print(f"  K_31-NAF5 D=0x00f7b7ff: mult(Z0)={s0[0x00f7b7ff]}, mult(Z3)={s3[0x00f7b7ff]} -> Z3 adds +{100*(s3[0x00f7b7ff]/32.0)/max(1,s0[0x00f7b7ff]):.2f}% FREE probability!!", flush=True)
    best = []
    for D in set(s0) | set(s3):
        e17, f17, nw = min_naf_pair(D, forbidden=Y0)
        if ((f17 - e17) & M32) != D: continue
        eff = s0[D] + s3[D] / 32.0
        sc = math.log2(eff) - 2.0 * nw
        best.append((sc, eff, s0[D], s3[D], nw, D, e17, f17))
    best.sort(reverse=True)
    for i, (sc, eff, m0, m3, nw, D, e17, f17) in enumerate(best[:8]):
        print(f"  #{i}: score={sc:+.4f} eff={eff:6.2f} (Z0={m0:3d}, Z3={m3:4d}) NAF={nw} D=0x{D:08x} (xor=0x{e17^f17:08x})", flush=True)

    tasks = [
        ("only_16_17_sparse_e15", True,  1, 45),
        ("only_16_17_sparse_e15", True,  2, 45),
        ("only_16_17_sparse_e15", False, 1, 45),
        ("with_a14_row18",        True,  1, 45),
        ("with_a14_row18",        True,  2, 45),
        ("with_a14_row18",        False, 1, 45),
    ]
    with ProcessPoolExecutor(max_workers=6) as ex:
        out = list(ex.map(run_step9_sat, tasks))
    json.dump({"k31_naf5_Z0": s0[0x00f7b7ff], "k31_naf5_Z3": s3[0x00f7b7ff],
               "top_joint": best[:8], "step9_sat": out}, open("wave143a_RESULTS.json", "w"), indent=2)
    print("WAVE143A_DONE", flush=True)
