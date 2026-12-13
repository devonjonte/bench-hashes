#!/usr/bin/env python3
"""
Wave 71F (TICK 6):
  1. Dissect WHY wave71d hit 2^{-13.688} (64x faster than Wave 61's 2^{-19.68}!) on 4-round FIPS 202 SHA3-256!
  2. Check which bits of B_1 (controlling chi_1 on the 6 active bits of cyc[0]) are CONSTANT or BIASED on M0 + span(BASIS)!
  3. Dissect the 241/256-bit 5-round FIPS 202 SHA3-256 near-collision (ΔA_2, ΔA_3, ΔA_4, ΔB_4, ΔA_5)!
  4. Check ALL 8 6-bit RHO cycles for the MINIMUM Row-0 weight at R_4 (5-round SHA3-256!)!
"""
import re, random, hashlib

# Parse wave71c_basis.h
txt = open("/home/devon/overnight_bt/wave71c_basis.h").read()
def parse_arr(name):
    m = re.search(rf"{name}\[17\]\s*=\s*\{{([^}}]+)\}}", txt)
    return [int(x.strip().rstrip("ULL"), 16) for x in m.group(1).split(",")]
M0 = parse_arr("M0_L"); DM = parse_arr("DM_L")
basis_m = re.search(r"BASIS\[\d+\]\[17\]\s*=\s*\{(.*?)\n\};", txt, re.S).group(1)
BASIS = [[int(x.strip().rstrip("ULL"), 16) for x in row.split(",")]
         for row in re.findall(r"\{([^}]+)\}", basis_m)]

RHO = [[0]*5 for _ in range(5)]
x, y = 1, 0
for t in range(24):
    RHO[x][y] = ((t + 1) * (t + 2) // 2) % 64
    x, y = y, (2*x + 3*y) % 5

def gen_rc(nr=24):
    rc = []; r = 1
    for _ in range(nr):
        c = 0
        for j in range(7):
            if r & 1: c ^= 1 << ((1 << j) - 1)
            r = ((r << 1) ^ (0x71 if (r & 0x80) else 0)) & 0xFF
        rc.append(c)
    return rc
RC = gen_rc(24)
def rol64(v, s): s &= 63; return ((v << s) | (v >> (64 - s))) & ((1 << 64) - 1)

def lanes17_to_st(L):
    st = [[0]*5 for _ in range(5)]
    for i in range(17): st[i%5][i//5] = L[i]
    return st

def theta_rhopi(A):
    C = [A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    B = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): B[y][(2*x+3*y)%5] = rol64(A[x][y] ^ D[x], RHO[x][y])
    return B

def chi_iota(B, ir):
    A = [[B[x][y] ^ ((~B[(x+1)%5][y]) & B[(x+2)%5][y]) for y in range(5)] for x in range(5)]
    A[0][0] ^= RC[ir]
    return A

def hw_st(S): return sum(bin(S[x][y]).count("1") for x in range(5) for y in range(5))
def hw_dig(S): return sum(bin(S[x][0]).count("1") for x in range(4))

# 1. Inspect the 12 control bits of B_1 around CYC0_PTS = [(2,0,0),(2,4,0),(3,0,34),(3,3,34),(4,3,47),(4,4,47)]!
# For a single active bit at (bx, by, bz) in ΔB_1:
#   chi_1 identity (ΔA_2 = ΔB_1) holds iff:
#     B_1[(bx+1)%5, by, bz] == 0  AND  B_1[(bx-1)%5, by, bz] == 1!
#   Wait: check! chi(x)[i] = x[i] ^ ((1^x[i+1]) & x[i+2]):
#     - At i = bx-2: uses x[bx] via (1 ^ x[bx-1]) * dx[bx] -> ZERO iff x[bx-1] == 1!
#     - At i = bx-1: uses x[bx] via dx[bx] * x[bx+1] -> ZERO iff x[bx+1] == 0!
CYC0_PTS = [(2, 0, 0), (2, 4, 0), (3, 0, 34), (3, 3, 34), (4, 3, 47), (4, 4, 47)]
rng = random.Random(123)
N = 4096
ctrl_ones = [0] * 12
id_chi1 = 0
ker_A2 = 0
col_4r = 0
best5 = (0, None)
for _ in range(N):
    L = M0[:]
    for b in BASIS:
        if rng.getrandbits(1):
            for i in range(17): L[i] ^= b[i]
    Lp = [L[i] ^ DM[i] for i in range(17)]
    A = lanes17_to_st(L); Ap = lanes17_to_st(Lp)
    # Round 0
    A1 = chi_iota(theta_rhopi(A), 0); A1p = chi_iota(theta_rhopi(Ap), 0)
    # Round 1 pre-chi
    B1 = theta_rhopi(A1); B1p = theta_rhopi(A1p)
    for idx, (bx, by, bz) in enumerate(CYC0_PTS):
        ctrl_ones[2*idx]   += (B1[(bx-1)%5][by] >> bz) & 1 # want 1
        ctrl_ones[2*idx+1] += (B1[(bx+1)%5][by] >> bz) & 1 # want 0
    A2 = chi_iota(B1, 1); A2p = chi_iota(B1p, 1)
    dA2 = [[A2[x][y]^A2p[x][y] for y in range(5)] for x in range(5)]
    if hw_st(dA2) == 6: id_chi1 += 1
    par2 = sum(bin(dA2[x][0]^dA2[x][1]^dA2[x][2]^dA2[x][3]^dA2[x][4]).count("1") for x in range(5))
    if par2 == 0: ker_A2 += 1
    # Rounds 2, 3
    A3 = chi_iota(theta_rhopi(A2), 2); A3p = chi_iota(theta_rhopi(A2p), 2)
    A4 = chi_iota(theta_rhopi(A3), 3); A4p = chi_iota(theta_rhopi(A3p), 3)
    dA4 = [[A4[x][y]^A4p[x][y] for y in range(5)] for x in range(5)]
    if hw_dig(dA4) == 0: col_4r += 1

print(f"[1] Dissecting M0 + span(BASIS) over {N} samples:")
print(f"    chi_1 exact identity (hw(dA2)==6): {id_chi1}/{N} (expected random: {N/4096:.1f})")
print(f"    dA2 in ker(theta_2):               {ker_A2}/{N}")
print(f"    4r collisions:                     {col_4r}/{N}")
print(f"    12 control bits of B_1 (want [1,0] per point):")
for idx, (bx, by, bz) in enumerate(CYC0_PTS):
    p_m1 = ctrl_ones[2*idx] / N
    p_p1 = ctrl_ones[2*idx+1] / N
    print(f"      pt ({bx},{by},{bz:2d}): P(B1[bx-1]==1)={p_m1:.4f} (want 1!), P(B1[bx+1]==0)={1-p_p1:.4f} (want 1!)")

# 2. Check the concrete 4r collision from wave71d!
m1_hex = "bfbc5a671685a4dabe80eb117cd4550f725cd5edcf1bf72f37498759595a29f22c0e31b1be09cb6879466582e1bbcd18a8b81da6bc6a5741a722eaae05e359cf2f8e5f96e03f57923ae849f8456462e295ee0590f82bc1395b8b4fc0d7452c3faca6915f29c7c40f7dffd455ded8c79cc6ce2280e0fe88e5e4cf3d17be75083714e3f2a43452f5"
m2_hex = "ca96ed54497567369f14fb50c5145178182fa1326af1860467a444bbf995da1d2ead7f1011919aab4c27f1df1206dcdcbc3c4d630c9250b4d3770a3e039066c9aef65f127891ead63fc3fbc1f883519d29baa4a1bd911286d2fbc188e5b5ee4551039a751d86326b605ccf97582b48001f0ae29688288f66a1287ebca7f48eb59370c7cc29691d"
def msg_to_st(hx):
    b = bytes.fromhex(hx) + b"\x86"
    st = [[0]*5 for _ in range(5)]
    for i in range(17): st[i%5][i//5] = int.from_bytes(b[8*i:8*i+8], "little")
    return st
A = msg_to_st(m1_hex); Ap = msg_to_st(m2_hex)
print("\n[2] Round-by-round trace of concrete 4-round FIPS 202 SHA3-256 collision (M1, M2):")
for r in range(5):
    B = theta_rhopi(A); Bp = theta_rhopi(Ap)
    dB = [[B[x][y]^Bp[x][y] for y in range(5)] for x in range(5)]
    A = chi_iota(B, r); Ap = chi_iota(Bp, r)
    dA = [[A[x][y]^Ap[x][y] for y in range(5)] for x in range(5)]
    par = sum(bin(dA[x][0]^dA[x][1]^dA[x][2]^dA[x][3]^dA[x][4]).count("1") for x in range(5))
    print(f"  After Round {r}: hw(dB_{r})={hw_st(dB):4d}, hw(dA_{r+1})={hw_st(dA):4d}, col_par(dA_{r+1})={par:3d}, hw_digest(dA_{r+1}[0..3])={hw_dig(dA):3d}")
