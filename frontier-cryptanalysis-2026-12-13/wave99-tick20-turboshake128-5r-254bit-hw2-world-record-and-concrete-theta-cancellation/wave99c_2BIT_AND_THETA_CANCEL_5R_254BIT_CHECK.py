import time, json
from itertools import combinations, product

RHO = [
    [0, 36, 3, 41, 18],
    [1, 44, 10, 45, 2],
    [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56],
    [27, 20, 39, 8, 14],
]
M64 = (1<<64)-1
def rol64(x, r): r %= 64; return ((x<<r)|(x>>(64-r)))&M64 if r else x
def chi5(x):
    o = 0
    for i in range(5): o |= (((x>>i)&1) ^ ((1^((x>>((i+1)%5))&1)) & ((x>>((i+2)%5))&1))) << i
    return o
DDT = [[0]*32 for _ in range(32)]
for dx in range(32):
    for x in range(32): DDT[dx][chi5(x)^chi5(x^dx)] += 1
MIN_DIG = [min(bin(dy & 0xF).count("1") for dy in range(32) if DDT[dx][dy]>0) for dx in range(32)]
MIN_COST = [0 if dy==0 else min(5-(DDT[dx][dy].bit_length()-1) for dx in range(1,32) if DDT[dx][dy]>0) for dy in range(32)]

def apply_L(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    B = [0]*25
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x+3*y)%5
            B[bx+5*by] = rol64(A[x+5*y]^D[x], RHO[x][y])
    return B

# Exact L^{-1}
M = [0]*320
for x in range(5):
    for z in range(64):
        M[x*64+z] = (1<<(x*64+z)) | (1<<(((x-1)%5)*64+z)) | (1<<(((x+1)%5)*64+((z-1)%64)))
aug = [M[i]|(1<<(320+i)) for i in range(320)]
for col in range(320):
    piv = next(r for r in range(col,320) if (aug[r]>>col)&1)
    aug[col], aug[piv] = aug[piv], aug[col]
    for r in range(320):
        if r != col and ((aug[r]>>col)&1): aug[r] ^= aug[col]
Minv = [aug[i]>>320 for i in range(320)]
def apply_L_inv(B):
    T = [0]*25
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x+3*y)%5
            T[x+5*y] = rol64(B[bx+5*by], -RHO[x][y])
    Cp = [T[x]^T[x+5]^T[x+10]^T[x+15]^T[x+20] for x in range(5)]
    cpv = sum(Cp[x]<<(64*x) for x in range(5))
    C = [sum((((Minv[x*64+z]&cpv).bit_count()&1)<<z) for z in range(64)) for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    return [T[x+5*y]^D[x] for y in range(5) for x in range(5)]

def min_hw_next_round(dA_r):
    """Given ΔA_r (in ker(θ)), check all valid χ_r outputs ΔA_{r+1} -> ΔB_{r+1} -> min digest weight of ΔA_{r+2}[0..3]!"""
    B = apply_L(dA_r)
    act = []
    for y in range(5):
        m = B[5*y]|B[5*y+1]|B[5*y+2]|B[5*y+3]|B[5*y+4]
        while m:
            z = (m & -m).bit_length()-1; m &= m-1
            dx = sum(((B[5*y+l]>>z)&1)<<l for l in range(5))
            dys = [dy for dy in range(1,32) if DDT[dx][dy]>0]
            act.append((y, z, dx, dys))
    best = (999, None, None)
    for choice in product(*(a[3] for a in act)):
        A_next = [0]*25
        for (y, z, _, _), dy in zip(act, choice):
            for l in range(5):
                if (dy>>l)&1: A_next[5*y+l] |= (1<<z)
        B_next = apply_L(A_next)
        # Digest is Row 0 (y=0) of A_{r+2} = chi(B_next[0..4])!
        m0 = B_next[0]|B_next[1]|B_next[2]|B_next[3]|B_next[4]
        hw = 0; w_r4 = 0
        while m0:
            z = (m0 & -m0).bit_length()-1; m0 &= m0-1
            dx0 = sum(((B_next[l]>>z)&1)<<l for l in range(5))
            hw += MIN_DIG[dx0]
            # cost to achieve MIN_DIG[dx0]:
            w_r4 += min(5-(DDT[dx0][dy].bit_length()-1) for dy in range(32) if DDT[dx0][dy]>0 and bin(dy&0xF).count("1")==MIN_DIG[dx0])
        if hw < best[0] or (hw == best[0] and w_r4 < best[1]):
            best = (hw, w_r4, choice)
    return best

print("=== PART 1: EXACT 2-ROUND TAIL (ΔA_3 -> ΔA_5[0..3]) & ΔB_2 PREIMAGE COST OF ALL 50 2-BIT ker(θ) STATES ===")
# WAIT A SECOND!! Remember:
#   - Putting ΔA_3 = 2-bit ker(θ) means ΔA_3 -> R_3 -> A_4 -> R_4 -> A_5[0..3]!
#   - Putting ΔA_2 = 2-bit ker(θ) means ΔA_2 -> R_2 -> A_3 -> R_3 -> A_4[0..3] (ONLY 4 ROUNDS!)
#   - For a 5-ROUND witness via our 3-round-locked connector (which locks R_0 + R_1 + R_2 -> FIXED ΔA_3!!):
#     OUR --mode 3r CONNECTOR LITERALLY LOCKS ΔA_3 DIRECTLY!!
#     Wait: in sha3_bilinear_connector.py --mode 3r, ΔB_1 is given (so ΔA_2 = ΔB_1 -> R_2 -> ΔA_3 = cyc[0]!!)!
#     SO IF WE PASS A 2-BIT ker(θ) STATE AS ΔA_3 = ΔB_2 -> WAIT: ΔB_2 = L(ΔA_2) MUST EQUAL ΔB_2 = pi(rho(ΔA_3))?!
#     NO!! In R_2: ΔA_2 -> L -> ΔB_2 -> χ_2 -> ΔA_3!!
#     In sha3_bilinear_connector.py --mode 3r, ΔB_1 = 6-bit cyc[0], χ_1 preserves ΔA_2 = ΔB_1 (6 bits),
#     L maps ΔA_2 = cyc[0] -> ΔB_2 = cyc[0] (6 bits!), χ_2 preserves ΔA_3 = ΔB_2 (6 bits!) -> R_3 -> A_4 (0 dig!) -> R_4 -> A_5 (6..7 dig!)
#     WHAT IF ΔA_2 IS A 2-BIT ker(θ) STATE -> ΔB_2 IS 2 BITS -> χ_2 MAPS ΔB_2 TO ΔA_3 -> R_3 -> A_4 -> R_4 -> A_5?!
#     Wait: let's check BOTH (A) ΔA_3 = 2-bit ker(θ) (gives 5r hw=2! Needs ΔA_2 = L^{-1}(ΔB_2) where ΔB_2 -> χ_2 -> ΔA_3!),
#     AND (B) ΔB_1 = 2-bit ker(θ) (gives 4r hw=2? Check!)
res_2b = []
for x in range(5):
    for y1, y2 in combinations(range(5), 2):
        A = [0]*25; A[x+5*y1] = 1; A[x+5*y2] = 1
        hw5, w4, ch = min_hw_next_round(A)
        # Also compute min eq1 over all 9^2 = 81 ΔB_2 preimages of this 2-bit ΔA_3!
        # Wait: ΔA_3 has 2 bits at (x, y1, 0) and (x, y2, 0) (2 distinct rows y1, y2 at z=0)!
        dy1, dy2 = 1<<x, 1<<x
        best_eq1 = 9999; best_nz = 999
        for dx1 in range(1,32):
            if DDT[dx1][dy1]==0: continue
            B1 = [0]*25
            for l in range(5):
                if (dx1>>l)&1: B1[5*y1+l] = 1
            for dx2 in range(1,32):
                if DDT[dx2][dy2]==0: continue
                B = list(B1)
                for l in range(5):
                    if (dx2>>l)&1: B[5*y2+l] |= 1
                A2 = apply_L_inv(B)
                eq1 = 0; nz = 0
                for yy in range(5):
                    m = A2[5*yy]|A2[5*yy+1]|A2[5*yy+2]|A2[5*yy+3]|A2[5*yy+4]
                    while m:
                        zz = (m&-m).bit_length()-1; m &= m-1; nz += 1
                        dyy = sum(((A2[5*yy+l]>>zz)&1)<<l for l in range(5))
                        eq1 += MIN_COST[dyy]
                if eq1 < best_eq1: best_eq1 = eq1; best_nz = nz
        res_2b.append((hw5, w4, best_eq1, best_nz, x, y1, y2))

res_2b.sort()
print("Top 10 2-bit ker(θ) ΔA_3 states (sorted by 5r digest hw, then W_R4, then min eq1 of ΔA_2 = L^{-1}(ΔB_2)):")
for hw5, w4, eq1, nz, x, y1, y2 in res_2b[:10]:
    print(f"  ΔA_3=({x},{y1})+({x},{y2}): 5r min_hw={hw5} ({256-hw5}/256!!), W_R4={w4:2d} | ΔA_2 min_eq1={eq1:3d} (nz_rows={nz:3d})")

# PART 2: Check our UNIQUE 4/8 θ_3-cancelling 4-bit ker(θ) trail: col1=(0,0,1,z=0) + col2=(1,0,2,z=26)!
A4c = [0]*25; A4c[0+0]=1; A4c[0+5]=1; A4c[1+0]=1<<26; A4c[1+10]=1<<26
hw5_4c, w4_4c, _ = min_hw_next_round(A4c)
print(f"\n=== PART 2: UNIQUE 4/8 θ_3-CANCELLING 4-BIT ker(θ) TRAIL (0,0,1,z=0)+(1,0,2,z=26) ===")
print(f"  5r min_hw = {hw5_4c} ({256-hw5_4c}/256!), W_R4 = {w4_4c}")
