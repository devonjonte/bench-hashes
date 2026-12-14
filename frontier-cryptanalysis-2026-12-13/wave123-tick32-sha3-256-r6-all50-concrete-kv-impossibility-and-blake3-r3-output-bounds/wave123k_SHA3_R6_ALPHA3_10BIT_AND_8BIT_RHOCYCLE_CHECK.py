import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave123b_SHA3_256_R6_EXACT_3R_TAIL_COLLISION_TRAIL_SEARCH import RHO, W_DX, ROW0_W, DDT, rol64
from wave123f_SHA3_256_R6_NONKERNEL_A5_3R_TRAIL_BREAK import solve_fixed_a3_to_r6_nonker_a5

# Inspect GLL+20's 10-bit ALPHA3_BITS = (0,130,450,529,701,789,1021,1169,1280,1429) (bit idx = 64*(5*y + x) + z)!
A3_GLL = (0, 130, 450, 529, 701, 789, 1021, 1169, 1280, 1429)
bits_gll = tuple(((b//64)%5, (b//64)//5, b%64) for b in A3_GLL)
print("GLL+20 10-bit ALPHA3_BITS (x,y,z):", bits_gll)
# Verify column parities (is it in ker(theta)?!)
par = {}
for x, y, z in bits_gll: par[(x, z)] = par.get((x, z), 0) ^ 1
print("  Active column parities (0 => in ker(theta)):", {k: v for k, v in par.items() if v})

# Check GLL+20's 10-bit ALPHA3_BITS for 6-round SHA3-256 (R_3 -> R_4 -> R_5 -> ΔA_6[0..3]==0) at W=inf and W4+W5<=86 (tot<=106)!
for tag, mw in [("gll10_Winf", None), ("gll10_W86", 86), ("gll10_W106", 106)]:
    res = solve_fixed_a3_to_r6_nonker_a5((tag, bits_gll, mw, 0, 15))
    t, st, dt, w3, w4, w5, hb4, ha5, _, _ = res
    print(f"  [{t:12s}] {st:6s} ({dt:5.2f}s)" + (f" | W={w3}+{w4}+{w5}={w3+w4+w5} hb4={hb4} ha5={ha5}" if st=="SAT!!" else f" (w3={w3})"), flush=True)

# Also check ALL 10-bit (5-pair) ker(theta) RHO-cycles? Wait: let's check our 10-bit GLL+20 bits at 2-round (R_3 -> R_4 -> ΔA_5[0..3]==0, i.e. 5-round SHA3-256)
# as a CAUSAL SANITY CHECK on our solver (MUST be SAT at W3+W4 ~ 20-30 for 5r!!)!
# Wait: for 5r, ΔA_3 -> L_3 -> ΔB_3 -> chi_3 -> ΔA_4 -> L_4 -> ΔB_4[Row 0 valid]! Let's check exact B3 of GLL+20!
B3 = [[0]*5 for _ in range(5)]
for x, y, z in bits_gll:
    B3[y][(2*x+3*y)%5] ^= (1 << ((z + RHO[x][y]) % 64))
rows_b3 = [(y, z, sum((((B3[x][y]>>z)&1)<<x) for x in range(5))) for y in range(5) for z in range(64) if any((B3[x][y]>>z)&1 for x in range(5))]
print(f"  GLL+20 B3 active rows: {len(rows_b3)}, row weights: {[r[2].bit_count() for r in rows_b3]}")
