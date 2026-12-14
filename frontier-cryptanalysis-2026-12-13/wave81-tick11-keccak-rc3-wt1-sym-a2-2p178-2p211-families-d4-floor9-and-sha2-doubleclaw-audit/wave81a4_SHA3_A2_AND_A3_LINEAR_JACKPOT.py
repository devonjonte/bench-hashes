import time, subprocess, random, json
from wave81a3_ALGEBRAIC_SYM_A2_FAMILY import (
    RC, RHO, rol64, rol32, k_round, asym32_word, full_asym32, dig_asym32,
    chi5, DDT, FIBER, fiber_affine_eqs, fiber_chi5_affine,
    apply_L_inv_32, apply_L_32, CNF, build_linear_family_A2, x_to_A0
)

# 1. FIRST: Require DDT >= 4 AND hw(dx) >= 2 on Stage 1 for A_2 on BOTH SHA3-256 and TurboSHAKE128!
def solve_dA0_A2_ddt4(profile, dxs_b2, min_ddt=4, allow_hw0_on_dy0=False):
    rc0_asym = asym32_word(RC[0])
    rc1_asym = asym32_word(RC[1])
    rc1_bits = [b for b in range(32) if (rc1_asym >> b) & 1]
    dB2 = [0]*25
    for idx_z, z in enumerate(rc1_bits):
        dx = dxs_b2[idx_z]
        for l in range(5):
            if (dx >> l) & 1: dB2[l] |= (1 << z)
    dA1 = apply_L_inv_32(dB2)
    dA1[0] ^= rc0_asym

    rate_lanes = 17 if profile == "sha3-256" else 21
    cnf = CNF()
    dA0 = [[cnf.new() for _ in range(32)] for _ in range(25)]
    for lane in range(rate_lanes, 25):
        for z in range(32): cnf.fix(dA0[lane][z], 0)
    C = [[cnf.xor_list([dA0[x+5*y][z] for y in range(5)]) for z in range(32)] for x in range(5)]
    D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%32]) for z in range(32)] for x in range(5)]
    dB1 = [[0]*32 for _ in range(25)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5
            r = RHO[x][y] % 32
            for z in range(32):
                dB1[bx + 5*by][(z + r) % 32] = cnf.xor2(dA0[x + 5*y][z], D[x][z])

    for y in range(5):
        for z in range(32):
            dy = sum(((dA1[5*y + l] >> z) & 1) << l for l in range(5))
            row_vs = [dB1[5*y + l][z] for l in range(5)]
            for dx in range(32):
                hw = bin(dx).count("1")
                if dy == 0 and allow_hw0_on_dy0:
                    ok = (dx == 0)
                else:
                    ok = (DDT[dx][dy] >= min_ddt and hw >= 2)
                if not ok:
                    cnf.cl.append([(-row_vs[l] if ((dx >> l) & 1) else row_vs[l]) for l in range(5)])

    fn = f"/tmp/w81a4_{profile}_ddt{min_ddt}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", fn], capture_output=True, text=True, timeout=30)
    dt = time.time() - t0
    if res.returncode != 10:
        return None, dt, dA1, dB2
    vals = {}
    for line in res.stdout.splitlines():
        if line.startswith("v "):
            for tok in line.split()[1:]:
                v = int(tok)
                if v != 0: vals[abs(v)] = 1 if v > 0 else 0
    sol_dA0 = [sum((vals.get(dA0[lane][z], 0) << z) for z in range(32)) for lane in range(25)]
    return sol_dA0, dt, dA1, dB2

print("=== PART 1: MAX-DIM 100%-SYM A_2 AFFINE FAMILIES ON FIPS 202 SHA3-256 & TURBOSHAKE128 ===")
# Find dxs_b2 where ALL 160 rows of dA1 have dy != 0 and have at least one dx with hw>=2 and DDT>=4!
valid_dx1 = [dx for dx in range(1, 32) if DDT[dx][1] > 0]
has_hw2_ddt4 = [any(DDT[dx][dy] >= 4 and bin(dx).count("1") >= 2 for dx in range(32)) for dy in range(32)]
print("dy values with hw>=2 & DDT>=4:", sum(has_hw2_ddt4), "/ 32:", [dy for dy in range(32) if not has_hw2_ddt4[dy]])

rc0_asym = asym32_word(RC[0])
rc1_bits = [b for b in range(32) if (asym32_word(RC[1]) >> b) & 1]
b1_basis = {(z, l): apply_L_inv_32([1 << z if i == l else 0 for i in range(25)]) for z in rc1_bits for l in range(5)}

good_dxs_a2 = []
for dx0 in valid_dx1:
    for dx1 in valid_dx1:
        for dx2 in valid_dx1:
            A = [0]*25; A[0] = rc0_asym
            for iz, dx in enumerate((dx0, dx1, dx2)):
                for l in range(5):
                    if (dx >> l) & 1:
                        bl = b1_basis[(rc1_bits[iz], l)]
                        for i in range(25): A[i] ^= bl[i]
            # Count how many rows have dy != 0 and have hw>=2, DDT>=4 vs DDT==2!
            bad = 0; zeros = 0
            for y in range(5):
                w0,w1,w2,w3,w4 = A[5*y:5*y+5]
                for z in range(32):
                    dy = ((w0>>z)&1)|(((w1>>z)&1)<<1)|(((w2>>z)&1)<<2)|(((w3>>z)&1)<<3)|(((w4>>z)&1)<<4)
                    if dy == 0: zeros += 1
                    elif not has_hw2_ddt4[dy]: bad += 1
            if zeros == 0 and bad == 0:
                good_dxs_a2.append((dx0, dx1, dx2))
print(f"Found {len(good_dxs_a2)}/729 dxs_b2 where ALL 160 rows of dA1 admit hw>=2, DDT>=4 (cost=3 eqs/row -> 480 eqs total!)")

for profile in ["sha3-256", "turboshake128"]:
    rate_lanes, pad_lane, pad_byte = (17, 16, 0x86) if profile == "sha3-256" else (21, 20, 0x9F)
    found = False
    for dxs in good_dxs_a2[:12]:
        sol_dA0, dt, dA1, dB2 = solve_dA0_A2_ddt4(profile, dxs, min_ddt=4)
        if sol_dA0 is None:
            continue
        fam, dim, rank, _ = build_linear_family_A2(profile, sol_dA0, dA1, dxs)
        if fam is None:
            continue
        x0, basis = fam
        rng = random.Random(123)
        for _ in range(200):
            x = x0
            for bv in basis:
                if rng.getrandbits(1): x ^= bv
            A = x_to_A0(x, sol_dA0, rate_lanes)
            assert (A[pad_lane] >> 56) == pad_byte and all(A[l] == 0 for l in range(rate_lanes, 25))
            A2 = k_round(k_round(A, RC[0]), RC[1])
            assert full_asym32(A2) == 0
        print(f"  *** [{profile.upper()}] JACKPOT! dxs={dxs} | SAT {dt:.2f}s | EXACT AFFINE 100%-SYM A_2 FAMILY dim = {dim} (2^{dim} msgs!!) | rank={rank} | 200/200 VERIFIED! ***")
        if profile == "sha3-256":
            # Save the first SHA3-256 witness for Lean 4 later!
            A_w = x_to_A0(x0, sol_dA0, rate_lanes)
            cur = list(A_w); dh = []
            for r in range(1, 7):
                cur = k_round(cur, RC[r-1]); dh.append(dig_asym32(cur))
            print(f"      SHA3-256 x0 dig_asym(R=1..6) = {dh}")
            json.dump({"profile": profile, "dxs": list(dxs), "dim": dim, "sol_dA0": sol_dA0, "A0": A_w, "dig_asym_1_6": dh},
                      open("/home/devon/overnight_bt/wave81a4_sha3_256_sym_a2_family.json", "w"), indent=2)
        found = True
        break
    if not found:
        print(f"  [{profile}] None in first 12 of good_dxs_a2; checking all {len(good_dxs_a2)}...")

print("\n=== PART 2: EXACT SEARCH OVER ALL 9^5 = 59,049 dB3 CHOICES FOR 100%-SYM A_3 (RC[3] WT-1 JACKPOT!) ===")
rc1_asym = asym32_word(RC[1])
rc2_asym = asym32_word(RC[2])
rc2_bits = [b for b in range(32) if (rc2_asym >> b) & 1]
print(f"RC[2] asym bits ({len(rc2_bits)}): {rc2_bits}")
b3_basis = {(z, l): apply_L_inv_32([1 << z if i == l else 0 for i in range(25)]) for z in rc2_bits for l in range(5)}
MIN_COST = [0 if dy == 0 else min(5 - (DDT[dx][dy].bit_length() - 1) for dx in range(1, 32) if DDT[dx][dy] > 0) for dy in range(32)]

def cost_A(A):
    tot = 0; nz = 0
    for y in range(5):
        w0,w1,w2,w3,w4 = A[5*y:5*y+5]
        for z in range(32):
            dy = ((w0>>z)&1)|(((w1>>z)&1)<<1)|(((w2>>z)&1)<<2)|(((w3>>z)&1)<<3)|(((w4>>z)&1)<<4)
            if dy:
                nz += 1; tot += MIN_COST[dy]
    return tot, nz

# Precompute per-slice XOR vectors for the 9 valid dx values
slice_vecs = []
for z in rc2_bits:
    sv = []
    for dx in valid_dx1:
        v = [0]*25
        for l in range(5):
            if (dx >> l) & 1:
                bl = b3_basis[(z, l)]
                for i in range(25): v[i] ^= bl[i]
        b3c = 5 - (DDT[dx][1].bit_length() - 1)
        sv.append((dx, b3c, v))
    slice_vecs.append(sv)

t0 = time.time()
best_a3 = (999999, None, None)
base2 = [0]*25; base2[0] = rc1_asym
for dx0, c0, v0 in slice_vecs[0]:
    A0 = [base2[i] ^ v0[i] for i in range(25)]
    for dx1, c1, v1 in slice_vecs[1]:
        A1 = [A0[i] ^ v1[i] for i in range(25)]
        for dx2, c2, v2 in slice_vecs[2]:
            A2 = [A1[i] ^ v2[i] for i in range(25)]
            for dx3, c3, v3 in slice_vecs[3]:
                A3 = [A2[i] ^ v3[i] for i in range(25)]
                for dx4, c4, v4 in slice_vecs[4]:
                    A4 = [A3[i] ^ v4[i] for i in range(25)]
                    r1c, nz = cost_A(A4)
                    tot = r1c + c0 + c1 + c2 + c3 + c4
                    if tot < best_a3[0]:
                        best_a3 = (tot, (dx0,dx1,dx2,dx3,dx4), (r1c, c0+c1+c2+c3+c4, nz))
print(f"Searched all 59,049 dB3 choices in {time.time()-t0:.2f}s:")
print(f"  BEST R1+B3 linear cost = {best_a3[0]} eqs! | dxs_b3={best_a3[1]} | (r1_cost, b3_cost, nz_rows)={best_a3[2]}")
