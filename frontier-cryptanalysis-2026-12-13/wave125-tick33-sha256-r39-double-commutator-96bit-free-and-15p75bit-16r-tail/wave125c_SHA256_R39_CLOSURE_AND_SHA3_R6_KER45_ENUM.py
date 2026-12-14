import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave125a_SHA256_R40_JOINT_TAIL_LC_AND_R39_32SHIFT_SWEEP import add_sha256_steps
from wave123b_SHA3_256_R6_EXACT_3R_TAIL_COLLISION_TRAIL_SEARCH import KCNF, RHO, W_DX, ROW0_W, DDT
from wave123c_SHA3_256_R6_KERNEL_3R_TRAIL_MIN_WEIGHT import force_kernel
from wave123d_SHA3_256_R6_BACKWARD_FROM_KER45_W16_AND_FAST_3R_CHAIN import L_inv, L_fwd

# === PART 1: TEST CONCRETE STEPS 18..26 CLOSURE ON OUR BRAND-NEW SHA256-r39 b=29,30,31 9-WORD SCHEDULES!! ===
# In P8 (38r), Steps 17..25 close ΔA[22..25]=ΔE[22..25]=0 from a sparse state entering Step 17 (only ΔE[16] & ΔA[16] nonzero,
# specifically ΔE[16] = +2^b, ΔA[16] = 0 -> wait: at Step 17 in 39r, W[17] = ±2^b, so at Step 18: ΔE[17] = ±2^b, ΔA[17] = 0!!
# Check: if ΔA[14..17] = 0, ΔE[14..16] = 0, ΔE[17] = +2^b (entering Step 18!!), with W[18..23]=0, W[24]=d24, W[25]=0, W[26]=d26:
#   Wait: at Step 21, E[17] enters T1_21 -> ΔE[21] = +2^b! At Step 25, E[21] enters T1_25, wait: E[17] enters T1_18,19,20,21!
#   In P8 (38r, shifted -1): Step 16 had ΔW[16]=-2^29, Step 23 had ΔW[23]=3-bit, Step 25 had ΔW[25]=+2^29!
#   Let's check directly with Kissat whether Steps 17..26 (or 18..26 with ΔE[17], ΔA[17] sparse!) CLOSE TO ZERO AT STEP 26 (ΔA[23..26]=ΔE[23..26]=0)
#   on our EXACT b=29, 30, 31 SHA256-r39 schedules!!
def test_r39_step17_26_closure(args):
    b, d17, d24, d26, a17_zero, tmax = args
    c = CNF()
    def const32(val):
        v = c.vec()
        for i in range(32): c.fix(v[i], (val>>i)&1)
        return v
    # Steps 17..26: zero diff entering Step 17 EXCEPT possibly ΔA[16], ΔE[16], or ZERO entering Step 17 (pure 10-step LC on 17..26?!)
    # Actually: in P8 (38r), Steps 15 & 16 BOTH had ΔW[15] (3b) and ΔW[16] (-2^29), so entering Step 17 (which is Step 18 in 39r!)
    # ΔA[14..17]=0, ΔE[14..15]=0, ΔE[16..17] nonzero (2 words!) — let's allow ΔE[16], ΔE[17] (or ΔA[16..17], ΔE[15..17]) to have small NAF!
    # Wait: test BOTH (a) pure ΔA[13..16]=0, ΔE[13..16]=0 entering Step 17 (10 steps 17..26 with d17, d24, d26!) AND
    #                 (b) ΔA[14..17]=0, ΔE[14..16]=0, ΔE[17] = free (NAF<=2) entering Step 18 (9 steps 18..26)!
    W1 = {}; W2 = {}
    for t in range(17, 27):
        W1[t] = c.vec()
        dv = d17 if t == 17 else (d24 if t == 24 else (d26 if t == 26 else 0))
        W2[t] = c.add32(W1[t], const32(dv)) if dv else W1[t]
    Ax, Ay, Ex, Ey = add_sha256_steps(c, W1, W2, 17, 26, zero_in=False, zero_out=True)
    # Zero entering Step 17 on A[13..16] and E[13..15], allow E[16] (or A[16]) small diff (representing Step 16's ΔW[16] = s0(2^b)!)
    for i in range(13, 16): c.eqv(Ax[i], Ay[i]); c.eqv(Ex[i], Ey[i])
    if a17_zero:
        c.eqv(Ax[16], Ay[16]); c.eqv(Ax[17], Ay[17]) # P8-style A-quiet closure!
        # Also force ΔA[18..22] == 0 so it's a super-clean low-cost characteristic!
        for i in range(18, 23): c.eqv(Ax[i], Ay[i])
    else:
        c.eqv(Ax[16], Ay[16])
    fn = f"/tmp/w125c_r39_b{b}_{'aq' if a17_zero else 'free'}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        rd = lambda V: sum(((1 if x in vals else 0)<<i) for i,x in enumerate(V))
        dE = [(i, naf_w((rd(Ey[i])-rd(Ex[i]))&M32), f"0x{(rd(Ey[i])-rd(Ex[i]))&M32:08x}") for i in range(16, 27) if rd(Ex[i])!=rd(Ey[i])]
        dA = [(i, naf_w((rd(Ay[i])-rd(Ax[i]))&M32), f"0x{(rd(Ay[i])-rd(Ax[i]))&M32:08x}") for i in range(16, 27) if rd(Ax[i])!=rd(Ay[i])]
        return (b, a17_zero, "SAT!!", dt, dA, dE)
    return (b, a17_zero, "UNSAT" if p.returncode==20 else "TO", dt, None, None)

# === PART 2: INSPECT & ENUMERATE SHA3-256-r6 ker45 2-ROUND ENDING TRAILS (W4+W5 <= 16) + BACKWARD L_3^{-1}(chi_3^{-1}(A4))! ===
def enum_ker45_w16():
    # Find multiple distinct hw(A4) <= 8 ker45 trails (ΔA_4 in ker(theta), ΔA_5 in ker(theta), main diag = 0 -> W5=0!)
    # AND for each one, inspect hw(A4), active rows of A4, and whether ANY chi_3^{-1}(A4) preimage has low hw(L_3^{-1}(B3))!
    c = KCNF()
    A4 = c.state()
    c.add(*[A4[x][y][0] for x in range(5) for y in range(5)])
    c.at_most_k([A4[x][y][z] for x in range(5) for y in range(5) for z in range(64)], 8)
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
                    vd1=mask&1; vd2=(mask>>1)&1; vx1=(mask>>2)&1; vx2=(mask>>3)&1
                    vdf = ((1^vx1)&vx2) ^ ((1^(vx1^vd1))&(vx2^vd2))
                    c.add((-d1 if vd1 else d1), (-d2 if vd2 else d2), (-x1 if vx1 else x1), (-x2 if vx2 else x2), (df if vdf else -df))
    force_kernel(c, A5)
    for d in range(5):
        for z in range(64): c.add(-A5[d][d][z])
    fn = "/tmp/w125c_ker45.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=15", fn], capture_output=True, text=True)
    if p.returncode != 10:
        print(f"  ker45_hw8: {p.returncode} ({time.time()-t0:.2f}s)"); return
    vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
    def rd(S): return [[sum(((1 if S[x][y][z] in vals else 0)<<z) for z in range(64)) for y in range(5)] for x in range(5)]
    a4, b4, a5 = rd(A4), rd(B4), rd(A5)
    a4_bits = [(x, y, z) for x in range(5) for y in range(5) for z in range(64) if (a4[x][y]>>z)&1]
    a5_bits = [(x, y, z) for x in range(5) for y in range(5) for z in range(64) if (a5[x][y]>>z)&1]
    print(f"  ker45_hw8 SAT ({time.time()-t0:.2f}s) | hw(A4)={len(a4_bits)} hw(A5)={len(a5_bits)} | W4={2*len(a4_bits)}, W5=0!", flush=True)
    print(f"    A4 bits: {a4_bits}", flush=True)
    print(f"    A5 bits: {a5_bits}", flush=True)
    # Check active rows of A4 and minimum-weight backward chi_3^{-1}(A4) -> B3 -> L_3^{-1}(B3) = A3!
    rows_a4 = [(y, z, sum((((a4[x][y]>>z)&1)<<x) for x in range(5))) for y in range(5) for z in range(64) if any((a4[x][y]>>z)&1 for x in range(5))]
    print(f"    A4 active rows ({len(rows_a4)}): {[(y, z, bin(dy)) for y, z, dy in rows_a4]}", flush=True)
    # Check all single-bit DDT preimages dx of each active row of A4 (3^(len(rows_a4)) combos — ~6,561!) for min hw(L_3^{-1}(B3))!
    from itertools import product
    pre_opts = [[dx for dx in range(32) if dx.bit_count() == 1 and DDT[dx][dy] > 0] for _, _, dy in rows_a4]
    print(f"    1-bit chi_3 preimage counts per A4 row: {[len(o) for o in pre_opts]} (total={eval('*'.join(map(str,[len(o) for o in pre_opts])) )})", flush=True)
    best_a3_hw = 9999; best_c3_hw = 9999; best_b3 = None
    for dxs in product(*pre_opts):
        B3 = [[0]*5 for _ in range(5)]
        for (y, z, _), dx in zip(rows_a4, dxs):
            for x in range(5):
                if (dx >> x) & 1: B3[x][y] |= (1 << z)
        # Check column parities of pi^{-1}(rho^{-1}(B3)) BEFORE full L_inv (super fast!)
        T = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                v = B3[y][(2*x+3*y)%5]
                if v:
                    s = (64 - RHO[x][y]) & 63
                    T[x][y] = ((v << s) | (v >> (64 - s))) & ((1<<64)-1) if s else v
        c_hw = sum((T[x][0]^T[x][1]^T[x][2]^T[x][3]^T[x][4]).bit_count() for x in range(5))
        if c_hw < best_c3_hw:
            best_c3_hw = c_hw; best_b3 = B3
            A3 = L_inv(B3)
            best_a3_hw = sum(A3[x][y].bit_count() for x in range(5) for y in range(5))
    print(f"    Across ALL {eval('*'.join(map(str,[len(o) for o in pre_opts])))} 1-bit chi_3 preimages of ker45_hw8: min col-parity hw(C'_3) = {best_c3_hw}, hw(A3) = {best_a3_hw}!!", flush=True)

if __name__ == "__main__":
    print("=== [1] SHA256-r39 (L=8, s=27, q=12) CONCRETE STEPS 17..26 CLOSURE ON b=29, 30, 31 ===", flush=True)
    r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
    tasks = []
    for h in r39_fam:
        dm = {i: int(hx, 16) for i, _, hx in h["nz"]}
        tasks.append((h["b"], dm[17], dm[24], dm[26], True,  15))
        tasks.append((h["b"], dm[17], dm[24], dm[26], False, 15))
    with ProcessPoolExecutor(max_workers=6) as ex:
        for res in ex.map(test_r39_step17_26_closure, tasks):
            b, aq, st, dt, dA, dE = res
            print(f"  [r39 b={b} {'A-quiet' if aq else 'A-free '}] {st:6s} ({dt:5.2f}s)" + (f"\n    dA={dA}\n    dE={dE}" if st=="SAT!!" else ""), flush=True)

    print("\n=== [2] SHA3-256-r6 ker45_hw8 (W4=16, W5=0) STRUCTURE & 1-BIT BACKWARD chi_3^{-1} AUDIT ===", flush=True)
    enum_ker45_w16()
