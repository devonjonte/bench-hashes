import time, json, subprocess
from itertools import combinations, permutations
from concurrent.futures import ProcessPoolExecutor
from wave123b_SHA3_256_R6_EXACT_3R_TAIL_COLLISION_TRAIL_SEARCH import RHO, W_DX, ROW0_W, DDT
from wave123d_SHA3_256_R6_BACKWARD_FROM_KER45_W16_AND_FAST_3R_CHAIN import L_fwd
from wave123f_SHA3_256_R6_NONKERNEL_A5_3R_TRAIL_BREAK import solve_fixed_a3_to_r6_nonker_a5

# Enumerate ALL L-bit simple RHO-cycles in Keccak-f[1600] (L=6 -> 8, L=8 -> 139, L=10 -> 13? Verify exact counts!)
# An L-bit (k = L/2 columns!) simple RHO-cycle chooses k distinct input columns (c_0, ..., c_{k-1}) and k distinct
# output columns (y_0, ..., y_{k-1}) linked in a single cycle: col c_j gets (y_j, y_{j+1 mod k}) with shift closure sum == 0 mod 64!
def get_rhocycles(k):
    seen = set(); cycles = []
    for cols in combinations(range(5), k):
        c0 = cols[0]
        # Fix c_0 as start of directed cycle (eliminates k cyclic shifts; also break reversal by y_0 < y_{k-1}?)
        for c_perm in permutations(cols[1:]):
            cs = (c0,) + c_perm
            for yset in combinations(range(5), k):
                for ys in permutations(yset):
                    # Shift sum: sum_{j=0..k-1} (RHO[cs[j]][ys[(j+1)%k]] - RHO[cs[(j+1)%k]][ys[(j+1)%k]]) mod 64 == 0!
                    d = sum(RHO[cs[j]][ys[(j+1)%k]] - RHO[cs[(j+1)%k]][ys[(j+1)%k]] for j in range(k)) % 64
                    if d != 0: continue
                    zs = [0]*k
                    for j in range(k - 1):
                        zs[j+1] = (zs[j] + RHO[cs[j]][ys[j+1]] - RHO[cs[j+1]][ys[j+1]]) % 64
                    # Resulting ΔA_3 = pi(rho(A_2)) (also in ker(theta), hw = 2k!)
                    bits = []
                    for j in range(k):
                        for yy in (ys[j], ys[(j+1)%k]):
                            bits.append((yy, (2*cs[j]+3*yy)%5, (zs[j]+RHO[cs[j]][yy])%64))
                    bits = tuple(sorted(bits))
                    if len(set(bits)) != 2*k: continue
                    canon = min(tuple(sorted((x, y, (z - dz) % 64) for x, y, z in bits)) for dz in range(64))
                    if canon not in seen:
                        seen.add(canon); cycles.append(canon)
    return cycles

def kv_kill_count(a3_bits):
    K3 = [[0]*5 for _ in range(5)]
    for x, y, z in a3_bits: K3[x][y] ^= (1 << z)
    KB3 = L_fwd(K3)
    K4 = [[0]*5 for _ in range(5)]; V4 = [[0]*5 for _ in range(5)]
    for y in range(5):
        for z in range(64):
            dx = sum((((KB3[x][y]>>z)&1)<<x) for x in range(5))
            if not dx: continue
            for x in range(5):
                b0=(dx>>x)&1; b1=(dx>>((x+1)%5))&1; b2=(dx>>((x+2)%5))&1
                if b1 | b2: V4[x][y] |= (1 << z)
                elif b0: K4[x][y] |= (1 << z)
    KB4 = L_fwd(K4)
    VB4 = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5):
            m = V4[x][y]
            while m:
                z = (m & -m).bit_length() - 1; m &= m - 1
                E = [[0]*5 for _ in range(5)]; E[x][y] = 1 << z
                LE = L_fwd(E)
                for xx in range(5):
                    for yy in range(5): VB4[xx][yy] |= LE[xx][yy]
    K5 = [[0]*5 for _ in range(5)]; V5 = [[0]*5 for _ in range(5)]
    for y in range(5):
        for z in range(64):
            kdx = sum((((KB4[x][y]>>z)&1)<<x) for x in range(5))
            vdx = sum((((VB4[x][y]>>z)&1)<<x) for x in range(5))
            if kdx == 0 and vdx == 0: continue
            for x in range(5):
                k0=(kdx>>x)&1; k1=(kdx>>((x+1)%5))&1; k2=(kdx>>((x+2)%5))&1
                v0=(vdx>>x)&1; v1=(vdx>>((x+1)%5))&1; v2=(vdx>>((x+2)%5))&1
                if v0 | k1 | v1 | k2 | v2: V5[x][y] |= (1 << z)
                elif k0: K5[x][y] |= (1 << z)
    KB5 = L_fwd(K5)
    VB5 = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5):
            m = V5[x][y]
            while m:
                z = (m & -m).bit_length() - 1; m &= m - 1
                E = [[0]*5 for _ in range(5)]; E[x][y] = 1 << z
                LE = L_fwd(E)
                for xx in range(5):
                    for yy in range(5): VB5[xx][yy] |= LE[xx][yy]
    kills = 0
    for z in range(64):
        k0 = sum((((KB5[x][0]>>z)&1)<<x) for x in range(5))
        v0 = sum((((VB5[x][0]>>z)&1)<<x) for x in range(5))
        if not any((m & ~v0) == 0 and ((k0 ^ m) in ROW0_W) for m in range(32)): kills += 1
    return kills

if __name__ == "__main__":
    print("=== WAVE 129A: EXHAUSTIVE SHA3-256-r6 AUDIT ACROSS ALL 6-BIT, 8-BIT, & 10-BIT SIMPLE RHO-CYCLES ===", flush=True)
    c6 = get_rhocycles(3); c8 = get_rhocycles(4); c10 = get_rhocycles(5)
    print(f"  Enumerated simple RHO-cycles: 6-bit={len(c6)}, 8-bit={len(c8)}, 10-bit={len(c10)} (total={len(c6)+len(c8)+len(c10)})!", flush=True)

    summary = {}
    for label, clist, w3_nom in [("6bit", c6, 12), ("8bit", c8, 16), ("10bit", c10, 20)]:
        # 1. Exact (K, V) concrete-pair kill count!
        kv_killed = [i for i, cyc in enumerate(clist) if kv_kill_count(cyc) > 0]
        # 2. Exact Kissat W_3 + W_4 + W_5 <= 106 (i.e. W_4 + W_5 <= 106 - w3_nom!) AND W = inf on ALL cycles!
        tasks_106 = [(f"{label}_{i}_le106", cyc, 106 - w3_nom, 0, 15) for i, cyc in enumerate(clist)]
        tasks_inf = [(f"{label}_{i}_Winf",  cyc, None,         0, 10) for i, cyc in enumerate(clist)]
        u106 = s106 = to106 = 0; uinf = sinf = toinf = 0; min_tot_inf = 999999; sat106 = []
        with ProcessPoolExecutor(max_workers=64) as ex:
            for res in ex.map(solve_fixed_a3_to_r6_nonker_a5, tasks_106):
                tag, st, dt, w3, w4, w5, hb4, ha5, _, _ = res
                if st == "UNSAT": u106 += 1
                elif st == "SAT!!":
                    s106 += 1; sat106.append((tag, w3, w4, w5, w3+w4+w5))
                    print(f"  [!! <107 HIT !!] {tag}: W3={w3}+W4={w4}+W5={w5}={w3+w4+w5}!!", flush=True)
                else: to106 += 1
            for res in ex.map(solve_fixed_a3_to_r6_nonker_a5, tasks_inf):
                tag, st, dt, w3, w4, w5, hb4, ha5, _, _ = res
                if st == "UNSAT": uinf += 1
                elif st == "SAT!!":
                    sinf += 1
                    if w3+w4+w5 < min_tot_inf: min_tot_inf = w3+w4+w5
                else: toinf += 1
        print(f"  [{label:5s} n={len(clist):3d}] (K,V) concrete-pair killed={len(kv_killed):3d}/{len(clist)} | W=inf: UNSAT={uinf}, SAT={sinf} (min_tot_seen={min_tot_inf}), TO={toinf} | W<=106: UNSAT={u106}, SAT={s106}, TO={to106}!!", flush=True)
        summary[label] = {"n": len(clist), "kv_killed": len(kv_killed), "kv_idx": kv_killed,
                          "Winf": {"UNSAT": uinf, "SAT": sinf, "TO": toinf, "min_tot_seen": min_tot_inf},
                          "W106": {"UNSAT": u106, "SAT": s106, "TO": to106, "hits": sat106}}
    json.dump(summary, open("/home/devon/overnight_bt/wave129a_SHA3_R6_ALL_RHOCYCLES_RESULTS.json", "w"), indent=2)
