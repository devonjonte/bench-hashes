import time, subprocess, json
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import RC, RHO, M64, rol64, k_round, apply_L, apply_L_inv, axor, DDT, fiber_affine_eqs, CNF

# Exact R_0 target internal diff for 100%-sym A_2:
# We need B_1 = L(A_1) to have B_1 ^ rol32(B_1) == dB1_tgt such that χ_1(B_1) ^ RC[1] is 100%-sym!
# Wait: since χ_1 preserves symmetry, we need A_2 = χ_1(B_1) ^ RC[1] to have A_2 ^ rol32(A_2) == 0,
# i.e. χ_1(B_1) ^ χ_1(rol32(B_1)) == [RC[1]^rol32(RC[1]), 0..0] — wait: χ_1 is NONLINEAR, so we CANNOT just set dB1 = [RC[1]^rol32(RC[1]), 0..0]!
# Wait: in Wave 81, how did we hit 100%-sym A_2?!
#   A_2 = 100%-sym <=> χ_1(B_1) has asym == RC[1]^rol32(RC[1]) = 0x8000000080008082 ^ rol32 = bits {1, 7, 15, 31}!
#   Specifically on Row 0 of B_1, ONLY lane 0 has output asym = 1 at z in {1, 7, 15, 31} (4 slices out of 320)!
#   AND on those 4 slices, setting dB1 = e_0 (lane 0 only!) -> χ_1(B_1) has dA2 = e_0 iff B_1[1]==0 and B_1[4]==1 (8 linear eqs on B_1!!),
#   and for ALL other 316 slices dB1 == 0 -> dA1 = L^{-1}(dB1) where dB1 = [RC[1]^rol32(RC[1]), 0..0]!!
#   AHA!! YES!! We ALSO need the 8 R_1 control eqs on B_1 (B_1[1,0,z]==0, B_1[4,0,z]==1 for z in {1,7,15,31}) AND RC[0] XORed into dA1_chi!!
rc1_asym = RC[1] ^ rol64(RC[1], 32)
rc0_asym = RC[0] ^ rol64(RC[0], 32)
dA1_want = apply_L_inv([rc1_asym] + [0]*24)
# Since A_1 = chi_0(B_0) ^ RC[0], we need d(chi_0(B_0)) = dA1_want ^ [rc0_asym, 0..0]!
dA1_chi = list(dA1_want); dA1_chi[0] ^= rc0_asym
rc1_zs = [z for z in range(32) if (rc1_asym >> z) & 1]
print(f"RC[1] asym bit positions (z in 0..31): {rc1_zs} (count={len(rc1_zs)})")

results = {}
for prof, rl, pad_b, n_r in [("turboshake128", 21, 0x9F, 5), ("sha3-256", 17, 0x86, 6)]:
    # Arbitrary Block 1 (run n_r rounds) -> real nonzero asymmetric C_1!
    B1_in = [0x0102030405060708 + i*0x1111111111111111 if i < rl else 0 for i in range(25)]
    S1 = list(B1_in)
    for r in range(n_r): S1 = k_round(S1, RC[r])
    C1 = S1[rl:25]
    c1_as = sum(((v^rol64(v,32))&0xFFFFFFFF).bit_count() for v in C1)
    # Encode concrete Block-2 A_0[:rl] (64b/lane, pad_byte fixed to pad_b ^ (S1[rl-1]>>56)) + fixed C1 directly in Kissat!
    # Requiring A_2 = kRound(kRound(A_0, RC[0]), RC[1]) to be 100% half-lane symmetric via:
    #   (1) dA1(B_0) == dA1_chi (R_0 internal diff!)
    #   (2) hw(dB_0) >= 2 on all 160 half-rows (so B_1 is 100% AFFINE in A_0 -> exact huge affine family!)
    #   (3) R_1 8 control bits on B_1 (B_1[1,0,z]==0, B_1[4,0,z]==1 for z in rc1_zs AND z+32? Since dB1[0,0,z]==1 and dB1 is symmetric, B_1[1,0,z]==B_1[1,0,z+32]==0? Wait: B_1[1,0,z] is symmetric so B_1[1,0,z]==0 automatically sets z+32 too!)
    #   Wait: let's encode concrete A_0 directly in Kissat (takes < 1s!) AND extract the EXACT affine family dim!!
    cnf = CNF()
    a0 = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    a0_vars = []
    pad_tgt = pad_b ^ (S1[rl-1] >> 56)
    for l in range(25):
        x, y = l%5, l//5
        if l < rl:
            for z in range(64):
                if l == rl - 1 and z >= 56:
                    a0[x][y][z] = cnf.T if ((pad_tgt >> (z-56)) & 1) else cnf.F
                else:
                    v = cnf.new(); a0[x][y][z] = v; a0_vars.append((l, z, v))
        else:
            cv = C1[l-rl]
            for z in range(64): a0[x][y][z] = cnf.T if ((cv >> z) & 1) else cnf.F
    # L(A_0) = B_0
    Ck = [[cnf.xor_l([a0[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    Dk = [[cnf.xor2(Ck[(x-1)%5][z], Ck[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B0 = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x+3*y)%5; r = RHO[x][y]
            for z in range(64): B0[bx][by][(z+r)%64] = cnf.xor2(a0[x][y][z], Dk[x][z])
    # A_1 = chi(B_0) ^ RC[0], enforce A_1 ^ rol32(A_1) == dA1_want!
    A1 = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    for y in range(5):
        for z in range(64):
            for x in range(5):
                v = cnf.xor2(B0[x][y][z], cnf.and2(-B0[(x+1)%5][y][z], B0[(x+2)%5][y][z]))
                if x == 0 and y == 0 and ((RC[0] >> z) & 1): v = -v
                A1[x][y][z] = v
    for y in range(5):
        for x in range(5):
            for z in range(32):
                tgt = (dA1_want[5*y+x] >> z) & 1
                cnf.eq_c(cnf.xor2(A1[x][y][z], A1[x][y][z+32]), tgt)
    # Also enforce B_1[1,0,z]==0 and B_1[4,0,z]==1 for z in rc1_zs (and z+32 automatically matches since dB1[1..4]==0!)
    C1k = [[cnf.xor_l([A1[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D1k = [[cnf.xor2(C1k[(x-1)%5][z], C1k[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    for bx, want_v in [(1, 0), (4, 1)]:
        # Find (ax, ay) mapping to (bx, 0) under pi: y=bx, (2x+3y)%5=0 => x=(bx)%5! Check: (2*bx+3*bx)%5=0!
        ax, ay = bx % 5, bx % 5
        assert ay == bx and (2*ax+3*ay)%5 == 0
        r = RHO[ax][ay]
        for z in rc1_zs:
            az = (z - r) % 64
            cnf.eq_c(cnf.xor2(A1[ax][ay][az], D1k[ax][az]), want_v)
    fn = f"/tmp/w87l_2blk_{prof}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=871", "--time=15", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if res.returncode != 10:
        print(f"  [{prof:14s} (Block1={n_r}r, capAsym(C_1)={c1_as})] rc={res.returncode} in {dt:.2f}s"); continue
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    A0_s = [0]*25
    for l, z, v in a0_vars:
        if v in vals: A0_s[l] |= (1<<z)
    A0_s[rl-1] |= (pad_tgt << 56)
    for l in range(rl, 25): A0_s[l] = C1[l-rl]
    M2 = [A0_s[l] ^ S1[l] for l in range(rl)]
    assert (M2[rl-1] >> 56) == pad_b
    # Verify FULL 2-block sponge from IV=0!
    st = list(B1_in)
    for r in range(n_r): st = k_round(st, RC[r])
    for l in range(rl): st[l] ^= M2[l]
    assert st == A0_s
    A1_s = k_round(st, RC[0]); A2_s = k_round(A1_s, RC[1])
    A3_s = k_round(A2_s, RC[2]); A4_s = k_round(A3_s, RC[3])
    a2_as = sum(((A2_s[i]^rol64(A2_s[i],32))&0xFFFFFFFF).bit_count() for i in range(25))
    d3_as = sum(((A3_s[i]^rol64(A3_s[i],32))&0xFFFFFFFF).bit_count() for i in range(4))
    d4_as = sum(((A4_s[i]^rol64(A4_s[i],32))&0xFFFFFFFF).bit_count() for i in range(4))
    # Count exact R_0 affine subspace dimension around this 2-block solution (keeping dA0 fixed)!
    dB0_s = apply_L([A0_s[i] ^ rol64(A0_s[i], 32) for i in range(25)])
    n_hw2 = sum(1 for y in range(5) for z in range(32) if bin(sum(((dB0_s[5*y+l]>>z)&1)<<l for l in range(5))).count("1") >= 2)
    eq_cnt = sum(5 - (DDT[sum(((dB0_s[5*y+l]>>z)&1)<<l for l in range(5))][sum(((dA1_chi[5*y+l]>>z)&1)<<l for l in range(5))].bit_length()-1)
                 for y in range(5) for z in range(32))
    dim_est = rl*32 - 8 - eq_cnt - 8 # 32-bit symmetric half-vars minus R_0 eqs minus R_1 8 eqs!
    print(f"  *** [2-BLOCK {prof:14s} (Block1={n_r}r, capAsym(C_1)={c1_as})] SAT in {dt:.2f}s!! a2_asym={a2_as}/800 (100% SYM!!), d3_asym={d3_as}, d4_asym={d4_as}/128 | hw>=2 rows={n_hw2}/160, R0_eqs={eq_cnt}, est_dim~{dim_est} ***", flush=True)
    assert a2_as == 0 and d3_as == 5
    results[prof] = {"block1_rounds": n_r, "capAsym_C1": c1_as, "sat_s": round(dt, 2),
                     "a2_asym": a2_as, "d3_asym": d3_as, "d4_asym": d4_as,
                     "M1": B1_in[:rl], "M2": M2, "A0_blk2": A0_s, "A2_blk2": A2_s}
json.dump(results, open("/home/devon/overnight_bt/wave87l_2BLK_ARBITRARY_C1_SYM_A2_WITNESSES.json", "w"), indent=2)
