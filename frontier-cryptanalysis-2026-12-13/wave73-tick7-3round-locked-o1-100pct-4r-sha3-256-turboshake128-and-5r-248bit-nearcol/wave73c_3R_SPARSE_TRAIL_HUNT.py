#!/usr/bin/env python3
"""
Wave 73B-2 (TICK 7): Search with Kissat for ANY low-weight 3-round collision trail
  ΔA_2 (sparse, hw <= K) -> R_2 -> ΔA_3 -> R_3 -> ΔA_4 -> R_4 -> ΔA_5[0..3] == 0
  minimizing W(χ_2) + W(χ_3) + W_dig(χ_4)!!
If ANY sparse ΔA_2 has W_3r <= 30, our 2^{325} (TurboSHAKE128) / 2^{112} (SHA3-256) connector
immediately turns it into a LIVE 5-ROUND FULL 256-BIT COLLISION!
"""
import os, subprocess, sys, tempfile, time
sys.path.insert(0, "/home/devon/overnight_bt")
import wave72b_RATE_THRESHOLD_AND_SLINCS_AUDIT as w

def chi5(v):
    out = 0
    for i in range(5):
        b0=(v>>i)&1; b1=(v>>((i+1)%5))&1; b2=(v>>((i+2)%5))&1
        out |= (b0 ^ ((1^b1)&b2)) << i
    return out

# Valid row-0 inputs dx that can yield dy[0..3] == 0 (i.e. dy in {0, 16} -> dx in {0, 16, 17, 24, 25, ...}!)
ROW0_DIG0_DX = {}
for dx in range(32):
    for x in range(32):
        dy = chi5(x) ^ chi5(x ^ dx)
        if (dy & 0x0F) == 0:
            ROW0_DIG0_DX[dx] = ROW0_DIG0_DX.get(dx, 0) + 1
print("[INFO] Valid Row-0 ΔB_4 patterns yielding ΔA_5[0..3]==0:",
      {f"{k:05b}": f"2^-{5-(v.bit_length()-1)}" for k, v in sorted(ROW0_DIG0_DX.items())})

def search_3r_trail(max_hw_a2, max_hw_b4, ker_a2=False, ker_a3=False, tlim=30):
    cnf = w.CNF()
    dA2 = [[[cnf.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    # Non-zero ΔA_2
    cnf.cl.append([dA2[x][y][z] for x in range(5) for y in range(5) for z in range(64)])

    def build_L(A):
        C = [[cnf.xor_list([A[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                bx, by = y, (2*x + 3*y) % 5; r = w.RHO[x][y]
                for z in range(64): B[bx][by][(z + r) % 64] = cnf.xor2(A[x][y][z], D[x][z])
        return B, C

    def add_card_le(lits, k):
        n = len(lits)
        if k >= n: return
        s = [[cnf.new() for _ in range(k)] for _ in range(n - 1)]
        cnf.cl.append([-lits[0], s[0][0]])
        for j in range(1, k): cnf.cl.append([-s[0][j]])
        for i in range(1, n - 1):
            cnf.cl.append([-lits[i], s[i][0]])
            cnf.cl.append([-s[i-1][0], s[i][0]])
            for j in range(1, k):
                cnf.cl.append([-lits[i], -s[i-1][j-1], s[i][j]])
                cnf.cl.append([-s[i-1][j], s[i][j]])
            cnf.cl.append([-lits[i], -s[i-1][k-1]])
        cnf.cl.append([-lits[n-1], -s[n-2][k-1]])

    dB2, C2 = build_L(dA2)
    if ker_a2:
        for x in range(5):
            for z in range(64): cnf.eq_const(C2[x][z], 0)
    add_card_le([dA2[x][y][z] for x in range(5) for y in range(5) for z in range(64)], max_hw_a2)

    def add_ddt(dB):
        dA = [[[cnf.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
        for by in range(5):
            for bz in range(64):
                xvs = [cnf.new() for _ in range(5)]
                dvs = [dB[bx][by][bz] for bx in range(5)]
                yvs = [dA[bx][by][bz] for bx in range(5)]
                for i in range(5):
                    d0, d1, d2 = dvs[i], dvs[(i+1)%5], dvs[(i+2)%5]
                    x1, x2 = xvs[(i+1)%5], xvs[(i+2)%5]
                    lhs = cnf.xor_list([d0, d2, cnf.and2(d1, d2), cnf.and2(d1, x2), cnf.and2(d2, x1)])
                    cnf.eq_const(cnf.xor2(lhs, yvs[i]), 0)
        return dA

    dA3 = add_ddt(dB2)
    dB3, C3 = build_L(dA3)
    if ker_a3:
        for x in range(5):
            for z in range(64): cnf.eq_const(C3[x][z], 0)
    dA4 = add_ddt(dB3)
    dB4, _ = build_L(dA4)

    # Row-0 of ΔB_4 must yield ΔA_5[0..3] == 0!
    for bz in range(64):
        dvs = [dB4[bx][0][bz] for bx in range(5)]
        for dx in range(32):
            if dx not in ROW0_DIG0_DX:
                cnf.cl.append([-dvs[bx] if ((dx>>bx)&1) else dvs[bx] for bx in range(5)])
    # Also bound hw(ΔB_4) to find low-weight trails!
    if max_hw_b4 is not None:
        add_card_le([dB4[x][y][z] for x in range(5) for y in range(5) for z in range(64)], max_hw_b4)

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--seed=73", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(fn)
    tag = f"hwA2<={max_hw_a2} hwB4<={max_hw_b4} k2={int(ker_a2)} k3={int(ker_a3)}"
    if res.returncode != 10:
        st = "UNSAT" if res.returncode == 20 else f"T/O({res.returncode})"
        print(f"  [{tag:36s}] {st} in {dt:.2f}s")
        return
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    def get_st(V):
        st = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                for z in range(64):
                    if V[x][y][z] in vals: st[x][y] |= 1 << z
        return st
    sA2 = get_st(dA2); sA3 = get_st(dA3); sA4 = get_st(dA4)
    sB2 = w.theta_rhopi(sA2); sB3 = w.theta_rhopi(sA3); sB4 = w.theta_rhopi(sA4)
    def hw(S): return sum(bin(S[x][y]).count('1') for x in range(5) for y in range(5))
    # Exact R2 + R3 + R4_dig weight!
    DDT = [[0]*32 for _ in range(32)]
    for dx in range(32):
        for x in range(32): DDT[dx][chi5(x)^chi5(x^dx)] += 1
    def wt(B, A):
        t = 0
        for by in range(5):
            for bz in range(64):
                dx = sum((((B[bx][by]>>bz)&1)<<bx) for bx in range(5))
                dy = sum((((A[bx][by]>>bz)&1)<<bx) for bx in range(5))
                t += 5 - (DDT[dx][dy].bit_length() - 1)
        return t
    w2 = wt(sB2, sA3); w3 = wt(sB3, sA4)
    w4 = sum(5 - (ROW0_DIG0_DX[sum((((sB4[bx][0]>>bz)&1)<<bx) for bx in range(5))].bit_length() - 1) for bz in range(64))
    print(f"  [{tag:36s}] SAT({dt:.2f}s) | hw(A2,B2,A3,B3,A4,B4)=({hw(sA2)},{hw(sB2)},{hw(sA3)},{hw(sB3)},{hw(sA4)},{hw(sB4)}) | W(R2+R3+R4)={w2}+{w3}+{w4}={w2+w3+w4}!!")

print("=== 73B-2: SPARSE ΔA_2 -> 3-ROUND SHA3-256 COLLISION TRAIL HUNT ===")
search_3r_trail(6, 16, ker_a2=True, ker_a3=True, tlim=20)
search_3r_trail(8, 24, ker_a2=True, ker_a3=True, tlim=20)
search_3r_trail(10, 32, ker_a2=True, ker_a3=True, tlim=20)
search_3r_trail(6, 32, ker_a2=True, ker_a3=False, tlim=25)
search_3r_trail(4, 32, ker_a2=True, ker_a3=False, tlim=25)
search_3r_trail(2, 32, ker_a2=True, ker_a3=False, tlim=25)
