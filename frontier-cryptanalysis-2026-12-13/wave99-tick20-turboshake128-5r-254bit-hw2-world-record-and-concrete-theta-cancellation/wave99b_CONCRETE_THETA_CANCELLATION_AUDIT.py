import time, json
from collections import defaultdict
from itertools import combinations

RHO = [
    [0, 36, 3, 41, 18],
    [1, 44, 10, 45, 2],
    [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56],
    [27, 20, 39, 8, 14],
]
def pi_rho_bit(ax, ay, az): return ay, (2*ax + 3*ay) % 5, (az + RHO[ax][ay]) % 64
def pi_rho_inv_bit(bx, by, bz):
    ax, ay = (bx + 3*by) % 5, bx % 5
    return ax, ay, (bz - RHO[ax][ay]) % 64

def audit_theta_cancel_on_dB(name, active_B_bits):
    rows = defaultdict(int)
    for bx, by, bz in active_B_bits: rows[(by, bz)] |= (1 << bx)
    col_map = defaultdict(list); eq_bits = []
    for (by, bz), dx in rows.items():
        if bin(dx).count("1") == 1:
            bx = dx.bit_length() - 1
            for off in (1, 2):
                bx2 = (bx + off) % 5
                ax, ay, az = pi_rho_inv_bit(bx2, by, bz)
                col_map[(ax, az)].append((ay, bx2, by, bz))
                eq_bits.append((ax, ay, az))
    shared_cols = {k: v for k, v in col_map.items() if len(v) >= 2}
    cancel_pairs = sum(len(v) - 1 for v in shared_cols.values())
    raw_terms = len(eq_bits) * 11
    red_terms = (len(eq_bits) - cancel_pairs) * 11 + cancel_pairs * 2
    print(f"  [{name:28s}] active_B={len(active_B_bits):2d} | R_r eqs={len(eq_bits):2d} | "
          f"same-col (x,z) hits={cancel_pairs:2d} (cols={len(shared_cols)}) | A_r terms: {raw_terms:3d} -> {red_terms:3d}")
    return cancel_pairs, len(eq_bits), shared_cols

print("=== PART 1: EXACT SAME-COLUMN θ_3-CANCELLATION AUDIT ON ALL 8 6-BIT RHO-CYCLES ===")
# Exact 600-template 6-bit RHO-cycle enumerator (same as proofs/Keccak.lean!)
c6_list = []
for y0 in range(5):
    for y1 in range(5):
        if y1 == y0: continue
        for y2 in range(5):
            if y2 in (y0, y1): continue
            # 3 columns (y0, y1, y2) linked via pi(x, y) = (y, ...) -> (y0, y1) -> col y1, (y1, y2) -> col y2, (y2, y0) -> col y0!
            # Wait: exact 6-bit RHO-cycle pairs (x0,y0,z0),(x0,y1,z0) -> pi_rho -> cols y0, y1; etc.
            for x0 in range(5):
                for x1 in range(5):
                    if x1 == x0: continue
                    for x2 in range(5):
                        if x2 in (x0, x1): continue
                        # Pair in x0 has rows (x1, x2), pair in x1 has rows (x2, x0), pair in x2 has rows (x0, x1)?
                        # Wait: pi(x, y) has new x' = y! So if col x0 has rows y0a, y0b, they map to cols y0a, y0b!
                        pass
# Canonical clean 6-bit RHO-cycle enumeration: 3 distinct cols {a, b, c}; each col has 2 bits at rows in {a,b,c}\{col} -> wait:
# Each bit (x, y, z) maps to col x' = y, row y' = (2x+3y)%5, slice z' = (z+RHO[x][y])%64.
# For 3 cols (x0, x1, x2) to map into 3 cols (c0, c1, c2) with 2 bits per output col:
# Output cols are the rows! Pick 3 input cols (x0<x1<x2) and 3 output cols (c0<c1<c2), assign 2 rows to each input col forming a 6-cycle!
seen = set()
for x0, x1, x2 in combinations(range(5), 3):
    for c0, c1, c2 in combinations(range(5), 3):
        # 2-regular bipartite graph on {x0,x1,x2} x {c0,c1,c2}: up to labeling, x0->(c0,c1), x1->(c1,c2), x2->(c2,c0) (and the 5 perms of c)
        for p0, p1, p2 in [(c0,c1,c2),(c0,c2,c1),(c1,c0,c2),(c1,c2,c0),(c2,c0,c1),(c2,c1,c0)]:
            # Edges: (x0,p0),(x0,p1), (x1,p1),(x1,p2), (x2,p2),(x2,p0)
            # z0=0; col p1 receives (x0,p1,0) & (x1,p1,z1) -> z1 = (RHO[x0][p1] - RHO[x1][p1])%64
            # col p2 receives (x1,p2,z1) & (x2,p2,z2) -> z2 = (z1 + RHO[x1][p2] - RHO[x2][p2])%64
            # col p0 receives (x2,p0,z2) & (x0,p0,0)  -> check (z2 + RHO[x2][p0] - RHO[x0][p0])%64 == 0!
            z0 = 0
            z1 = (RHO[x0][p1] - RHO[x1][p1]) % 64
            z2 = (z1 + RHO[x1][p2] - RHO[x2][p2]) % 64
            if (z2 + RHO[x2][p0] - RHO[x0][p0]) % 64 == 0:
                pts = frozenset([(x0,p0,z0),(x0,p1,z0),(x1,p1,z1),(x1,p2,z1),(x2,p2,z2),(x2,p0,z2)])
                # Canonicalize up to z-shift
                canon = min(frozenset((x,y,(z-s)%64) for x,y,z in pts) for s in range(64))
                if canon not in seen:
                    seen.add(canon); c6_list.append(sorted(canon))

print(f"Found {len(c6_list)} distinct 6-bit RHO-cycles of Keccak-f[1600]:")
for idx, a3_bits in enumerate(c6_list):
    b3_bits = [pi_rho_bit(x, y, z) for x, y, z in a3_bits]
    audit_theta_cancel_on_dB(f"c6[{idx}] (ΔA_3 -> ΔB_3)", b3_bits)

print("\n=== PART 2: ALL 50 2-BIT ker(θ) ΔA_3 STATES -> EXACT θ_3-CANCELLATION CENSUS ===")
k2_hits = 0
for x in range(5):
    for y1, y2 in combinations(range(5), 2):
        b3 = [pi_rho_bit(x, y1, 0), pi_rho_bit(x, y2, 0)]
        cols = defaultdict(list)
        for bx, by, bz in b3:
            for off in (1, 2):
                ax, ay, az = pi_rho_inv_bit((bx+off)%5, by, bz)
                cols[(ax, az)].append(ay)
        cp = sum(len(v)-1 for v in cols.values() if len(v) >= 2)
        if cp > 0:
            k2_hits += 1
            print(f"  *** 2-bit ker(θ) HIT!! col x={x} rows=({y1},{y2}): cancel_pairs={cp}, shared={dict((k,v) for k,v in cols.items() if len(v)>=2)} ***")
print(f"2-bit ker(θ) ΔA_3 same-column θ_3-cancellation hits: {k2_hits} / 50!")

print("\n=== PART 3: MAXIMUM θ_3-CANCELLATIONS OVER ALL 4-BIT (2-COLUMN) ker(θ) ΔA_3 TRAILS ===")
col_sigs = []
for x in range(5):
    for y1, y2 in combinations(range(5), 2):
        b3 = [pi_rho_bit(x, y1, 0), pi_rho_bit(x, y2, 0)]
        hits = [pi_rho_inv_bit((bx+off)%5, by, bz) for bx, by, bz in b3 for off in (1, 2)]
        col_sigs.append(((x, y1, y2), hits))

best_4b = []
for i in range(len(col_sigs)):
    (x1, y1a, y1b), h1 = col_sigs[i]
    for j in range(i, len(col_sigs)):
        (x2, y2a, y2b), h2 = col_sigs[j]
        dz_counts = defaultdict(int)
        for ax1, ay1, az1 in h1:
            for ax2, ay2, az2 in h2:
                if ax1 == ax2:
                    dz = (az1 - az2) % 64
                    if i == j and dz == 0: continue
                    dz_counts[dz] += 1
        for dz, cnt in dz_counts.items():
            if cnt >= 2:
                best_4b.append((cnt, (x1,y1a,y1b), (x2,y2a,y2b,dz)))
best_4b.sort(reverse=True)
print(f"4-bit ker(θ) ΔA_3 trails with >= 2 same-column θ_3-cancellations: {len(best_4b)} found! Top 10:")
for item in best_4b[:10]:
    print(f"  cancel_pairs={item[0]} (of 8 R_3 eqs!!): col1={item[1]}, col2={item[2]}")

print("\n=== PART 4: EXACT SAME-COLUMN θ_3-CANCELLATION ON HALF-LANE SYMMETRIC A_3 (5r/6r VOW!) ===")
# In 32-bit half-lane symmetric internal differential (A_2 sym + RC[1] = 3 asym bits {1, 7, 15} at lane (0,0)):
# Look at B_2 = pi(rho(theta(A_2))): the 3 asym bits at (0, 0, {1, 7, 15}) map via theta to 11*3 = 33 active B_2 bits
# across 11 lanes! How many of those 33 chi_2 asymmetry equations share the same (ax, az) column of A_2?!
sym_a2_asym = [(0, 0, 1), (0, 0, 7), (0, 0, 15)] # exact RC[1] 3 half-lane asym bits (mod 32)!
# Under theta, (0,0,z) activates (0,0,z), (1,y,z) for y=0..4, (4,y,(z+1)%32) for y=0..4!
b2_asym = []
for _, _, z in sym_a2_asym:
    b2_asym.append(pi_rho_bit(0, 0, z))
    for y in range(5):
        b2_asym.append(pi_rho_bit(1, y, z))
        b2_asym.append(pi_rho_bit(4, y, (z+1)%64))
b2_asym = sorted(set((bx, by, bz % 32) for bx, by, bz in b2_asym))
# Count same-column (ax, az mod 32) hits among ALL 2 * len(b2_asym) chi_2 control bits!
col32 = defaultdict(list)
for bx, by, bz in b2_asym:
    for off in (1, 2):
        ax, ay, az = pi_rho_inv_bit((bx+off)%5, by, bz)
        col32[(ax, az % 32)].append((ay, bx, by, bz))
sh32 = {k: v for k, v in col32.items() if len(v) >= 2}
cp32 = sum(len(v)-1 for v in sh32.values())
print(f"  [100%-sym A_3 (RC[1] -> B_2)] active B_2 half-bits={len(b2_asym)} | chi_2 ctrl bits={2*len(b2_asym)} | "
      f"same-col (x, z mod 32) θ_2-cancellations = {cp32} (across {len(sh32)} shared cols!!)")
print(f"  -> Pullback A_2 terms cut from {2*len(b2_asym)*11} down to {(2*len(b2_asym)-cp32)*11 + cp32*2} (-{9*cp32} terms!!)")
