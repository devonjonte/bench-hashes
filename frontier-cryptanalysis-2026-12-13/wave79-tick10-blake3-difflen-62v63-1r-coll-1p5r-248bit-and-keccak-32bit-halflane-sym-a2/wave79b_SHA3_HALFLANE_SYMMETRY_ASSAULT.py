#!/usr/bin/env python3
"""
Wave 79B (TICK 10): 32-Bit Half-Lane Symmetric Internal-Differential Assault on FIPS 202 SHA3-256!
  In Keccak-f[1600], EVERY round step EXCEPT iota (A[0][0] ^= RC[ir]) commutes identically with
  32-bit lane rotation S(A)[x][y] = rol64(A[x][y], 32)!
  Therefore, if a state A is 32-bit symmetric (A == S(A), i.e. lo32 == hi32 on all 25 lanes):
    - Round 0 breaks symmetry ONLY at A_1[0][0] by RC[0] = 0x0000000000000001 (1 SINGLE BIT: bit 0 ^ bit 32!)
    - WAIT A SECOND!! WHAT IF WE ABSORB A *1-BLOCK* OR *2-BLOCK* MESSAGE WHOSE R_0 OUTPUT A_1 IS
      *EXACTLY* 32-BIT SYMMETRIC (i.e. χ_0(B_0)[0][0] HAS ASYMMETRY EQUAL TO RC[0] = 0x1, CANCELLING RC[0]!!)?!
      THEN A_1 IS 100.000% 32-BIT SYMMETRIC -> R_1 ONLY BREAKS SYMMETRY BY RC[1] (3 BITS!)!
    - EVEN CRAZIER: WHAT IF WE CANCEL *BOTH* RC[0] AND RC[1] (SO A_2 IS 100.000% 32-BIT SYMMETRIC!!)?!
      LET US TEST WITH KISSAT RIGHT NOW HOW MANY ROUNDS OF FIPS 202 SHA3-256 WE CAN LOCK TO
      EXACT 32-BIT HALF-LANE SYMMETRY (A_r == rol64(A_r, 32)) ON 1 BLOCK AND 2 BLOCKS!!
"""
import hashlib, os, random, subprocess, sys, tempfile, time
sys.path.insert(0, "/home/devon/overnight_bt")
# Import pure Keccak primitives from wave72b without running its top-level!
src = open("/home/devon/overnight_bt/wave72b_RATE_THRESHOLD_AND_SLINCS_AUDIT.py").read()
exec(src.split('print("=== WAVE 72B')[0], globals())

def sym_diff(st):
    """Total asymmetric bit count across all 25 lanes: hw(A[x][y] ^ rol64(A[x][y], 32)) // 2."""
    return sum(((st[x][y] ^ rol64(st[x][y], 32)) & 0xFFFFFFFF).bit_count() for x in range(5) for y in range(5))

def dig_sym_diff(st):
    """Asymmetric bit count in the 4 digest lanes A[0..3][0] (0..128; 0 means ALL 256 digest bits are 128-bit repeated!)."""
    return sum(((st[x][0] ^ rol64(st[x][0], 32)) & 0xFFFFFFFF).bit_count() for x in range(4))

print("=== 1. ASYMMETRY PROFILE OF KECCAK ROUND CONSTANTS RC[0..6] ===")
for ir in range(7):
    ad = (RC[ir] ^ rol64(RC[ir], 32)) & 0xFFFFFFFF
    print(f"  RC[{ir}] = 0x{RC[ir]:016x} -> {ad.bit_count():2d} asymmetric bit-pairs (mask32=0x{ad:08x})")

# 2. Check how far a 100% 32-bit-symmetric initial state propagates before digest symmetry dies!
print("\n=== 2. FREE-SYMMETRIC STATE A_0 (lo32==hi32) -> ASYMMETRY AFTER R=1..6 ROUNDS (1000 SAMPLES) ===")
rng = random.Random(79)
for nr in range(1, 7):
    min_d = 128; sum_d = 0
    for _ in range(1000):
        st = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                v = rng.getrandbits(32); st[x][y] = v | (v << 32)
        out = keccak_p(st, nr)
        d = dig_sym_diff(out)
        sum_d += d
        if d < min_d: min_d = d
    print(f"  R={nr}: avg digest-asymmetry = {sum_d/1000:5.2f}/128 | min = {min_d:3d}/128")

# 3. NOW TEST OUR KILLER IDEA: CAN A VALID 1-BLOCK FIPS 202 SHA3-256 MESSAGE (byte 135 == 0x86!)
#    CANCEL RC[0] (making A_1 100% 32-BIT SYMMETRIC!!), OR EVEN CANCEL RC[0]+RC[1] (making A_2 100% SYMMETRIC!!)?!
#    WAIT A SECOND!!
#    In a 1-block FIPS 202 SHA3-256 message, byte 135 = 0x86 breaks symmetry ONLY at lane 16 = (1, 3), bits 56..63!
#    All 8 capacity lanes (lanes 17..24) are 0 == 0 (100% 32-BIT SYMMETRIC!!)!
#    SO WE JUST SET byte 131 (bits 24..31 of lane 16) = 0x86 TOO -> THEN THE *ENTIRE* 1,600-BIT INPUT STATE A_0
#    OF REAL FIPS 202 SHA3-256 IS *100.000% 32-BIT SYMMETRIC* FOR FREE (WITH 540 FREE SYMMETRIC BITS = 2^{540} MESSAGES!!)!!
print("\n=== 3. FREE REAL FIPS 202 SHA3-256 (byte 135 = 0x86, byte 131 = 0x86!) 100%-SYMMETRIC INPUTS! ===")
print("  (WAIT: Setting byte 131 = 0x86 makes ALL 25 LANES of real 135-byte FIPS 202 SHA3-256 100% 32-bit symmetric!!)")
# Test Kissat: can a real 135-byte FIPS 202 SHA3-256 message (byte 135 = 0x86) achieve EXACT 32-bit symmetry
# AFTER Round 1 (A_1 == S(A_1), cancelling RC[0]!), AFTER Round 2 (A_2 == S(A_2)!), OR AFTER Round 3 (A_3 == S(A_3)!)??
def solve_sym_after(nr_lock, rate_lanes=17, pad_byte=0x86, tlim=25, seed=79):
    """Find a valid 1-block FIPS 202 SHA3-256 message M such that state A_{nr_lock} is 100% 32-bit symmetric!
    Notice: A_r == S(A_r) is IDENTICAL to internal differential R_r(M) ^ S(R_r(M)) == 0 ->
    IF A_2 is 100% symmetric, then R_2+R_3+R_4 (5 ROUNDS TOTAL!) ONLY sees 3 rounds of RC asymmetry!!"""
    cnf = CNF()
    A = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
    m_list = []
    for i in range(rate_lanes):
        x, y = i % 5, i // 5; nb = 56 if i == rate_lanes - 1 else 64
        for z in range(nb):
            v = cnf.new(); A[x][y][z] = v; m_list.append((x, y, z, v))
    px, py = (rate_lanes - 1) % 5, (rate_lanes - 1) // 5
    for b in range(8): A[px][py][56 + b] = cnf.T if ((pad_byte >> b) & 1) else cnf.F

    for ir in range(nr_lock):
        C = [[cnf.xor_list([A[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
        D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
        B = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                bx, by = y, (2*x + 3*y) % 5; r = RHO[x][y]
                for z in range(64): B[bx][by][(z + r) % 64] = cnf.xor2(A[x][y][z], D[x][z])
        An = [[[cnf.F]*64 for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for y in range(5):
                for z in range(64):
                    v = cnf.xor2(B[x][y][z], cnf.and2(-B[(x+1)%5][y][z], B[(x+2)%5][y][z]))
                    if x == 0 and y == 0 and ((RC[ir] >> z) & 1): v = -v
                    An[x][y][z] = v
        A = An

    # Enforce 100% 32-bit half-lane symmetry on ALL 25 lanes (800 equations): A[x][y][z] == A[x][y][z+32]!
    for x in range(5):
        for y in range(5):
            for z in range(32):
                cnf.eq_const(cnf.xor2(A[x][y][z], A[x][y][z + 32]), 0)

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    if res.returncode != 10:
        st_s = "UNSAT" if res.returncode == 20 else f"T/O({res.returncode})"
        print(f"  [SHA3-256 1-blk 100%-SYM after R={nr_lock}] {st_s} in {dt:.2f}s (vars={cnf.nv})", flush=True)
        return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    st = [[0]*5 for _ in range(5)]
    for x, y, z, v in m_list:
        if v in vals: st[x][y] |= 1 << z
    st[px][py] |= pad_byte << 56
    out = keccak_p(st, nr_lock)
    assert sym_diff(out) == 0
    # Check digest asymmetry at nr_lock + 1, +2, +3!
    d_next = [dig_sym_diff(keccak_p(st, nr_lock + k)) for k in [1, 2, 3, 4]]
    print(f"  [SHA3-256 1-blk 100%-SYM after R={nr_lock}] *** SAT in {dt:.2f}s!! *** sym_diff(A_{nr_lock})=0 | dig_asym at R+{1,2,3,4} = {d_next}!", flush=True)
    return st

solve_sym_after(1, tlim=20)
solve_sym_after(2, tlim=30)
# Also check 1-block 100%-SYM after R=1 on TurboSHAKE128 (r=1344, 1336 free bits vs 800 sym eqs -> +536 free bits!!)!
solve_sym_after(1, rate_lanes=21, pad_byte=0x9F, tlim=20)
solve_sym_after(2, rate_lanes=21, pad_byte=0x9F, tlim=30)
