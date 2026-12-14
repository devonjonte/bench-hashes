import time, json
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import best_dB2, RHO, M64

def rol64(x, r): return ((x<<r)|(x>>(64-r))) & M64 if r else x
def theta_exact(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5]^rol64(C[(x+1)%5], 1) for x in range(5)]
    return [A[x+5*y]^D[x] for y in range(5) for x in range(5)]
def theta_mask(M):
    C = [M[x]|M[x+5]|M[x+10]|M[x+15]|M[x+20] for x in range(5)]
    D = [C[(x-1)%5]|rol64(C[(x+1)%5], 1) for x in range(5)]
    return [M[x+5*y]|D[x] for y in range(5) for x in range(5)]
def rhopi(A):
    B = [0]*25
    for x in range(5):
        for y in range(5): B[y + 5*((2*x+3*y)%5)] = rol64(A[x+5*y], RHO[x][y])
    return B
def chi_kv(K, V):
    K2, V2 = [0]*25, [0]*25
    for y in range(5):
        for x in range(5):
            q = (K[5*y+(x+1)%5] | V[5*y+(x+1)%5] | K[5*y+(x+2)%5] | V[5*y+(x+2)%5]) & M64
            V2[5*y+x] = (V[5*y+x] | q) & M64
            K2[5*y+x] = K[5*y+x] & (~V2[5*y+x] & M64)
    return K2, V2
def kv_step(K, V): return chi_kv(rhopi(theta_exact(K)), rhopi(theta_mask(V)))

print("=== COMPLETE GLOBAL 50-ORBIT (3,200-STATE) KECCAK-f[1600] hw(ΔA_4)==2 (K, V) CENSUS ===", flush=True)
t0 = time.time()
rows = []
for x in range(5):
    for y1 in range(5):
        for y2 in range(y1+1, 5):
            # Map ΔA_3 = {(x, y1, 0), (x, y2, 0)} (in ker(θ)!) through ρ_3 ∘ π_3 -> exact 2-bit ΔA_4!
            bx1, by1, bz1 = y1, (2*x+3*y1)%5, RHO[x][y1]
            bx2, by2, bz2 = y2, (2*x+3*y2)%5, RHO[x][y2]
            K4 = [0]*25; K4[bx1+5*by1] |= (1<<bz1); K4[bx2+5*by2] |= (1<<bz2)
            # Round 4 -> A_5 (K5, V5)
            K5, V5 = kv_step(K4, [0]*25)
            v5_bits = [(i, z) for i in range(25) for z in range(64) if (V5[i]>>z)&1]
            # Round 5 -> A_6 (unconditioned K6, V6 AND V5=0 K6_0, V6_0)
            K6, V6     = kv_step(K5, V5)
            K6_0, V6_0 = kv_step(K5, [0]*25)
            det6_z   = sum(((~V6[i]) & (~K6[i]) & M64).bit_count() for i in range(4))
            det6_o   = sum(((~V6[i]) & K6[i] & M64).bit_count() for i in range(4))
            det6_tot = det6_z + det6_o
            det6_0   = sum(((~V6_0[i]) & M64).bit_count() for i in range(4))
            # Check Round 6 -> A_7 deterministic bits at V5=0!
            K7_0, V7_0 = kv_step(K6_0, V6_0)
            det7_0   = sum(((~V7_0[i]) & M64).bit_count() for i in range(4))
            # Precompute single-bit V5 spoil maps on A_6!
            spoil6 = []
            for vi, vz in v5_bits:
                Vt = [0]*25; Vt[vi] = 1<<vz
                _, V6t = kv_step(K5, Vt)
                spoil6.append(V6t)
            # For every Row-0 B_6 bit (bx, 0, z), compute exact V5 cost to make it deterministic!
            b6_cache = {}
            for bx in range(5):
                for z in range(64):
                    az = (z - RHO[bx][bx]) % 64
                    deps = [(bx, bx, az)] + [((bx-1)%5, y, az) for y in range(5)] + [((bx+1)%5, y, (az-1)%64) for y in range(5)]
                    if any((V6_0[dx+5*dy]>>dz)&1 for dx, dy, dz in deps):
                        b6_cache[(bx, z)] = None
                    else:
                        kp = 0
                        for dx, dy, dz in deps: kp ^= (K6_0[dx+5*dy]>>dz)&1
                        req = 0
                        for idx_v, V6t in enumerate(spoil6):
                            if any((V6t[dx+5*dy]>>dz)&1 for dx, dy, dz in deps): req |= (1<<idx_v)
                        b6_cache[(bx, z)] = (kp, req)
            # Find best 7r ±1/4 (min V5 bits), best 7r ±1/2 (min V5 bits), AND best 7r ±1.0 (ALL 3 B6 det!)!
            min_q = (99, None); min_h = (99, None); min_det7 = (99, None); n_q0 = 0
            for w in range(4):
                for z in range(64):
                    d0 = b6_cache[(w, z)]
                    if d0 is None: continue
                    k0, r0 = d0
                    c0 = r0.bit_count()
                    if c0 == 0: n_q0 += 1
                    if c0 < min_q[0]: min_q = (c0, (w, z, k0))
                    d1 = b6_cache[((w+1)%5, z)]; d2 = b6_cache[((w+2)%5, z)]
                    if d1 is not None and d1[0] == 0:
                        ch = (r0 | d1[1]).bit_count()
                        if ch < min_h[0]: min_h = (ch, (w, z, k0, "B1=0"))
                    if d2 is not None and d2[0] == 0:
                        ch = (r0 | d2[1]).bit_count()
                        if ch < min_h[0]: min_h = (ch, (w, z, k0, "B2=0"))
                    if d1 is not None and d2 is not None and (d1[0] == 0 and d2[0] == 0):
                        cd = (r0 | d1[1] | d2[1]).bit_count()
                        if cd < min_det7[0]: min_det7 = (cd, (w, z, k0))
            # Check min 8r ΔB_6 bits needed!
            K_B6 = rhopi(theta_exact(K6)); V_B6 = rhopi(theta_mask(V6))
            min_8r = 99
            for w in range(4):
                for z in range(64):
                    az = (z - RHO[w][w]) % 64
                    deps7 = [(w, w, az)] + [((w-1)%5, y, az) for y in range(5)] + [((w+1)%5, y, (az-1)%64) for y in range(5)]
                    nl = set()
                    for dx, dy, dz in deps7:
                        nl.add(((dx+1)%5 + 5*dy, dz)); nl.add(((dx+2)%5 + 5*dy, dz))
                    rf = sum(1 for li, dz in nl if ((K_B6[li] | V_B6[li]) >> dz) & 1)
                    if rf < min_8r: min_8r = rf
            eq1, _, _, _, _, _ = best_dB2(x, y1, y2)
            rows.append({
                "pair": (x, y1, y2), "eq1": eq1, "n_v5": len(v5_bits),
                "det6_z": det6_z, "det6_o": det6_o, "det6_tot": det6_tot, "det6_v5zero": det6_0,
                "det7_v5zero": det7_0, "n_q0_uncond": n_q0,
                "min_q": min_q, "min_h": min_h, "min_det7": min_det7, "min_8r_dB6": min_8r
            })

print(f"Scanned all 50 orbits (= 3,200 states!) in {time.time()-t0:.2f}s!\n", flush=True)
print("--- TOP 10 BY UNCONDITIONED 6r DETERMINISTIC DIGEST BITS (det6_tot / 256) ---")
for r in sorted(rows, key=lambda r: (-r["det6_tot"], -r["det6_z"], r["eq1"]))[:10]:
    print(f"  {r['pair']} eq1={r['eq1']:3d} nV5={r['n_v5']:2d} | 6r_det={r['det6_tot']:3d} ({r['det6_z']}z+{r['det6_o']}o, V5=0:{r['det6_v5zero']}) | 7r_q={r['min_q']} | 7r_h={r['min_h']} | 7r_DET={r['min_det7']} | 8r_dB6={r['min_8r_dB6']}")

print("\n--- TOP 10 BY LOWEST V5 COST FOR 7/12-ROUND |corr|=1/4 (16 PAIRS) & |corr|=1/2 (4 PAIRS!) ---")
for r in sorted(rows, key=lambda r: (r["min_q"][0], r["min_h"][0], r["eq1"]))[:10]:
    print(f"  {r['pair']} eq1={r['eq1']:3d} nV5={r['n_v5']:2d} | 7r_q0_uncond={r['n_q0_uncond']} | 7r_q={r['min_q']} | 7r_h={r['min_h']} | 7r_DET={r['min_det7']} | 6r_det={r['det6_tot']} | 8r={r['min_8r_dB6']}")

print("\n--- TOP 10 BY LOWEST V5 COST FOR 7/12-ROUND |corr|=1/2 (4 PAIRS!!) OR DETERMINISTIC (±1.0!!) ---")
for r in sorted(rows, key=lambda r: (r["min_det7"][0], r["min_h"][0], r["eq1"]))[:10]:
    print(f"  {r['pair']} eq1={r['eq1']:3d} nV5={r['n_v5']:2d} | 7r_DET={r['min_det7']} (V5=0:{r['det7_v5zero']}) | 7r_h={r['min_h']} | 7r_q={r['min_q']} | 6r_det={r['det6_tot']}")

print("\n--- TOP 10 BY LOWEST eq1 (FOR SHA3-224 / SHA3-256!) ---")
for r in sorted(rows, key=lambda r: (r["eq1"], -r["det6_tot"]))[:10]:
    print(f"  {r['pair']} eq1={r['eq1']:3d} nV5={r['n_v5']:2d} | 6r_det={r['det6_tot']:3d} | 7r_q={r['min_q']} | 7r_h={r['min_h']} | 7r_DET={r['min_det7']}")

json.dump(rows, open("/home/devon/overnight_bt/wave113a_GLOBAL_50_ORBIT_KV_CENSUS.json", "w"), indent=2)
