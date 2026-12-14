import time, json, subprocess, math
from itertools import combinations, product
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    best_dB2, apply_L, apply_L_inv, RC, RHO, M64, k_round, DDT, EQS, MIN_COST,
    fiber_affine_eqs, fiber_chi5_affine, axor, CNF
)

MIN_DIG = [min(bin(dy & 0xF).count("1") for dy in range(32) if DDT[dx][dy]>0) for dx in range(32)]

def min_hw5_of_dA3(dA3):
    B3 = apply_L(dA3)
    act = []
    for y in range(5):
        m = B3[5*y]|B3[5*y+1]|B3[5*y+2]|B3[5*y+3]|B3[5*y+4]
        while m:
            z = (m&-m).bit_length()-1; m &= m-1
            dx = sum(((B3[5*y+l]>>z)&1)<<l for l in range(5))
            dys = [dy for dy in range(1,32) if DDT[dx][dy]>0]
            act.append((y, z, dx, dys))
    best = (999, 999)
    for choice in product(*(a[3] for a in act)):
        A4 = [0]*25
        for (y, z, _, _), dy in zip(act, choice):
            for l in range(5):
                if (dy>>l)&1: A4[5*y+l] |= (1<<z)
        B4 = apply_L(A4)
        m0 = B4[0]|B4[1]|B4[2]|B4[3]|B4[4]
        hw = 0; w4 = 0
        while m0:
            z = (m0&-m0).bit_length()-1; m0 &= m0-1
            dx0 = sum(((B4[l]>>z)&1)<<l for l in range(5))
            hw += MIN_DIG[dx0]
            w4 += min(5-(DDT[dx0][dy].bit_length()-1) for dy in range(32) if DDT[dx0][dy]>0 and bin(dy&0xF).count("1")==MIN_DIG[dx0])
        if (hw, w4) < best: best = (hw, w4)
    return best

print("=== PART 1: ALL 25 SINGLE-COLUMN 4-BIT ker(θ) ΔA_3 STATES (4 BITS IN ONE COLUMN -> 5r min_hw!) ===", flush=True)
s4_res = []
for x in range(5):
    for drop_y in range(5):
        A3 = [0]*25
        for y in range(5):
            if y != drop_y: A3[x+5*y] = 1
        hw5, w4 = min_hw5_of_dA3(A3)
        s4_res.append((hw5, w4, x, drop_y))
s4_res.sort()
for hw5, w4, x, dy in s4_res[:8]:
    print(f"  col x={x} omit y={dy}: 5r min_hw={hw5} ({256-hw5}/256!), W_R4={w4}", flush=True)

print("\n=== PART 2: FAST SCAN OF ALL 2-COLUMN 4-BIT ker(θ) ΔA_3 BUILT FROM TOP 8 2-BIT COLS (FOR hw5 <= 1!!) ===", flush=True)
# Top 8 low-hw5 / low-eq1 2-bit ker(θ) columns!
top_cols = [(3,1,4),(1,0,1),(4,0,3),(1,0,3),(3,0,3),(4,0,2),(4,0,4),(3,0,4)]
# Fast bitmask check: each 2-bit col at z=0 has 4^2=16 valid A4 outputs -> B4_row0[0..4] (5x64-bit masks)!
# Precompute for each of the 8 cols all 16 B4_row0 5-tuples!
col_b4s = []
for x, y1, y2 in top_cols:
    A3 = [0]*25; A3[x+5*y1]=1; A3[x+5*y2]=1
    B3 = apply_L(A3)
    act = []
    for y in range(5):
        m = B3[5*y]|B3[5*y+1]|B3[5*y+2]|B3[5*y+3]|B3[5*y+4]
        while m:
            z = (m&-m).bit_length()-1; m &= m-1
            dx = sum(((B3[5*y+l]>>z)&1)<<l for l in range(5))
            act.append((y, z, [dy for dy in range(1,32) if DDT[dx][dy]>0]))
    b4s = []
    for ch in product(*(a[2] for a in act)):
        A4 = [0]*25
        for (y, z, _), dy in zip(act, ch):
            for l in range(5):
                if (dy>>l)&1: A4[5*y+l] |= (1<<z)
        B4 = apply_L(A4)
        b4s.append(tuple(B4[:5]))
    col_b4s.append(((x,y1,y2), b4s))

def rol5(t, dz):
    if dz == 0: return t
    return tuple((((v<<dz)|(v>>(64-dz)))&M64) for v in t)

best_4b = (999, None)
hits_le1 = []
for i in range(len(col_b4s)):
    c1, b1s = col_b4s[i]
    for j in range(i, len(col_b4s)):
        c2, b2s = col_b4s[j]
        for dz in range(64):
            if i == j and dz == 0: continue
            # Check if any b1 ^ rol(b2, dz) hits hw5 <= 1!
            for t1 in b1s:
                for t2 in b2s:
                    r2 = rol5(t2, dz)
                    x0,x1,x2,x3,x4 = t1[0]^r2[0], t1[1]^r2[1], t1[2]^r2[2], t1[3]^r2[3], t1[4]^r2[4]
                    m = x0|x1|x2|x3|x4
                    # Fast lower bound: any bit in (x0|x1|x2|x3) & ~x4 MUST contribute >= 1 to hw5!
                    # (Because L4=0 -> MIN_DIG[dx]>=1 for ALL nonzero dx with L4=0!!)
                    must = (x0|x1|x2|x3) & (~x4 & M64)
                    if must.bit_count() > 1: continue
                    hw = 0
                    mm = m
                    while mm:
                        z = (mm&-mm).bit_length()-1; mm &= mm-1
                        dx = ((x0>>z)&1)|(((x1>>z)&1)<<1)|(((x2>>z)&1)<<2)|(((x3>>z)&1)<<3)|(((x4>>z)&1)<<4)
                        hw += MIN_DIG[dx]
                        if hw > 1: break
                    if hw < best_4b[0]: best_4b = (hw, (c1, c2, dz))
                    if hw <= 1:
                        hits_le1.append((hw, c1, c2, dz))
                        if len(hits_le1) <= 10:
                            print(f"  *** 4-BIT ker(θ) HIT!! hw5 = {hw} ({256-hw}/256!!) on {c1} + {c2} (dz={dz})!! ***", flush=True)
print(f"2-column 4-bit ker(θ) scan across top 8 cols: best hw5 = {best_4b}, total hw<=1 hits = {len(hits_le1)}!", flush=True)

print("\n=== PART 3: 2-BLOCK REAL 135-BYTE FIPS 202 SHA3-256 (ΔA_3=(4,0)+(4,2), eq1=157) n_c_conds CHECK! ===", flush=True)
eq1, c2, dxs, B2, A2_4042, nz = best_dB2(4, 0, 2)
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import build_cnf
from wave101b_2BLK_QUADLIN_5R_FULL_TURBOSHAKE_COLLISION import B0_1600
# For 2-block SHA3-256 (17 rate lanes = 1,088 bits; last byte = pad -> 1,080 free Block-2 bits x, 520 Block-1 bits C_1+pad!)
# Build trail with rl=17, max_ddt2=42 (100% affine B_1, SAT in 1s!) and check HARD_INCONS and n_c_conds!
fn17, dm17, da17 = build_cnf(17, A2_4042, 42, "w101e_s3_2blk_4042")
X17_MASK = (1 << 1080) - 1
for sd in range(16):
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={101800+sd*17}", "--time=10", fn17], capture_output=True, text=True)
    if r.returncode != 10: continue
    vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    dm_fl = [0]*25
    for xx,yy,zz,v in dm17:
        if v in vals: dm_fl[xx+5*yy] |= (1<<zz)
    da1_fl = [0]*25
    for xx in range(5):
        for yy in range(5):
            for zz in range(64):
                if da17[xx][yy][zz] in vals: da1_fl[xx+5*yy] |= (1<<zz)
    db0 = apply_L(dm_fl); db1 = apply_L(da1_fl)
    eqs = []; A1 = [[None]*64 for _ in range(25)]
    for yy in range(5):
        for zz in range(64):
            dx = sum(((db0[5*yy+l]>>zz)&1)<<l for l in range(5))
            dy = sum(((da1_fl[5*yy+l]>>zz)&1)<<l for l in range(5))
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc=(0,fr)
                for l in range(5):
                    if (fm>>l)&1: acc=axor(acc, B0_1600[5*yy+l][zz])
                eqs.append(acc)
            aff = fiber_chi5_affine(dx, dy)
            rcb = ((RC[0]>>zz)&1) if (yy==0) else 0
            for j in range(5):
                am, ac = aff[j]; acc=(0, ac ^ (rcb if j==0 else 0))
                for l in range(5):
                    if (am>>l)&1: acc=axor(acc, B0_1600[5*yy+l][zz])
                A1[5*yy+j][zz] = acc
    C1 = [[(0,0)]*64 for _ in range(5)]
    for xx in range(5):
        for zz in range(64):
            acc=(0,0)
            for yy in range(5): acc=axor(acc, A1[xx+5*yy][zz])
            C1[xx][zz]=acc
    D1 = [[axor(C1[(xx-1)%5][zz], C1[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
    B1 = [[(0,0)]*64 for _ in range(25)]
    for xx in range(5):
        for yy in range(5):
            bx, by = yy, (2*xx+3*yy)%5; rr = RHO[xx][yy]
            for zz in range(64): B1[bx+5*by][(zz+rr)%64] = axor(A1[xx+5*yy][zz], D1[xx][zz])
    for yy in range(5):
        for zz in range(64):
            dy = sum(((A2_4042[5*yy+l]>>zz)&1)<<l for l in range(5))
            if dy == 0: continue
            dx = sum(((db1[5*yy+l]>>zz)&1)<<l for l in range(5))
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc=(0,fr)
                for l in range(5):
                    if (fm>>l)&1: acc=axor(acc, B1[5*yy+l][zz])
                eqs.append(acc)
    piv_x = {}; c_eqs = []
    for full_m, rhs in eqs:
        xm = full_m & X17_MASK; cm = full_m >> 1080
        while xm:
            hb = xm.bit_length()-1
            if hb in piv_x: px, pc, pr = piv_x[hb]; xm ^= px; cm ^= pc; rhs ^= pr
            else: piv_x[hb] = (xm, cm, rhs); break
        else: c_eqs.append((cm, rhs))
    piv_c = {}; hard = 0
    for cm, rhs in c_eqs:
        while cm:
            hb = cm.bit_length()-1
            if hb in piv_c: pc, pr = piv_c[hb]; cm ^= pc; rhs ^= pr
            else: piv_c[hb] = (cm, rhs); break
        else:
            if rhs: hard += 1
    print(f"  [2-blk SHA3-256 sd={sd:2d}] total_eqs={len(eqs)}, rank_x={len(piv_x)}, dim_x={1080-len(piv_x)}, n_c_conds={len(piv_c)}, HARD_INCONS={hard}!", flush=True)
    if hard == 0: break
