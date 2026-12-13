#!/usr/bin/env python3
"""
WAVE 70A (TOCK 5 — EXACT ANATOMY OF THE UNIQUE MAGIC LANE (3,1) IN Keccak-f[1600] & W2 REFINEMENT!):
1. Print the exact circulant conflict-edge offset set Δz (mod 64) for ALL 25 lanes (x,y) in Keccak-f[1600]
   (and all 25 lanes in Keccak-f[800]!), exposing WHY lane (3,1) is the UNIQUE α <= 16 lane!
2. Produce drat-trim s VERIFIED UNSAT proofs:
   - Lane (3,1) 58-bit (z=0..57): k = 17 UNSAT [drat-trim]!
   - Lane (3,1) FULL 64-bit (z=0..63): check exact α (is it 16 or 17 or 18?!)!
   - ALL 10/10 8-byte (58-bit) non-co-column 2-lane tweaks in MiniSHAKE128 (f[800]): k = 17 UNSAT [drat-trim]!
3. TEST THE ZERO-COST "DUPLICATED TWEAK" W2 COUNTERMEASURE (put the SAME 58-bit tweak into TWO lanes,
   e.g. A[0,0] ^= tweak AND A[1,0] ^= tweak, OR A[0,0] ^= tweak AND A[0,1] ^= tweak? Wait: SAME column (0,0)+(0,1)
   cancels θ! TWO DIFFERENT COLUMNS, e.g., A[0,0] ^= tweak AND A[1,0] ^= tweak — OR A[0,0] ^= tweak AND A[2,0] ^= rot(tweak, r)!):
   HOW LOW DOES α CRASH WHEN EACH TWEAK BIT SIMULTANEOUSLY ENTERS TWO NON-CO-COLUMN LANES?!
   If α crashes to <= 8 (or <= 4!!), then a single-block duplicated-tweak W2 wrapper kills deg(A_1)==1 cubes EVEN AT 4 ROUNDS (and seals 5r completely!!)!
4. Also check 58-bit tweak in lane (3,1) for ARBITRARY LINEAR COMBINATIONS (not just single basis bits —
   could a non-axis-aligned linear subspace V ⊂ F_2^{58} have deg(A_1|_V) == 1 with dim(V) >= 17?! Check exact!)!
"""
from wave55b_lib import CNF, run_kissat
from wave69a_SLINCS_SHA3_NON_COCOL_CHI0_INDEP_SET import pi_rho_theta_image, build_conflict_graph, RHO
from wave69b_EXACT_ALPHA_AND_LIVE_5R_6R_SHA3_BREAK import solve_mis_k

def solve_mis_drat(n, edges, k, tag, timeout=30):
    cnf = CNF()
    vs = [cnf.var() for _ in range(n)]
    for u, v in edges: cnf.add(-vs[u], -vs[v])
    s = [[cnf.var() for _ in range(k)] for _ in range(n)]
    cnf.add(-s[0][0], vs[0]); cnf.add(-vs[0], s[0][0])
    for j in range(1, k): cnf.add(-s[0][j])
    for i in range(1, n):
        cnf.add(-s[i][0], s[i-1][0], vs[i])
        cnf.add(-s[i-1][0], s[i][0]); cnf.add(-vs[i], s[i][0])
        for j in range(1, k):
            t = cnf.var()
            cnf.add(-t, s[i-1][j-1]); cnf.add(-t, vs[i]); cnf.add(t, -s[i-1][j-1], -vs[i])
            cnf.add(-s[i][j], s[i-1][j], t)
            cnf.add(-s[i-1][j], s[i][j]); cnf.add(-t, s[i][j])
    cnf.add(s[n-1][k-1])
    return run_kissat(cnf, f"w70a_{tag}_k{k}", timeout=timeout, check_drat=True)

def lane_offsets(x, y, w=64):
    """Circulant conflict offsets Δz ∈ [1..w//2] for single lane (x,y)."""
    im0 = pi_rho_theta_image(x, y, 0, w)
    offs = set()
    for dz in range(1, w // 2 + 1):
        imd = pi_rho_theta_image(x, y, dz, w)
        # Check if any point in im0 is horizontally adjacent to any point in imd!
        hit = False
        for (px, py, pz) in im0:
            if ((px + 1) % 5, py, pz) in imd or ((px + 4) % 5, py, pz) in imd:
                hit = True; break
        if hit: offs.add(dz)
    return sorted(offs)

def build_dup_conflict_graph(lanes_and_rots, nbits=58, w=64):
    """Each variable i in 0..nbits-1 simultaneously flips (x, y, (i + r) % w) for every (x, y, r) in lanes_and_rots!"""
    imgs = []
    for i in range(nbits):
        # Symmetric difference (XOR!) of pi_rho_theta_image across all copies of variable i!
        im = set()
        for (x, y, r) in lanes_and_rots:
            im ^= pi_rho_theta_image(x, y, (i + r) % w, w)
        imgs.append(im)
    pos_map = {}
    for i, im in enumerate(imgs):
        for p in im: pos_map.setdefault(p, []).append(i)
    es = set()
    for i, im in enumerate(imgs):
        for (px, py, pz) in im:
            for dx in (1, 4):
                for j in pos_map.get(((px + dx) % 5, py, pz), ()):
                    if i < j: es.add((i, j))
    return sorted(es)

if __name__ == "__main__":
    print("=== 1. CIRCULANT CONFLICT OFFSET SPECTRUM Δz FOR ALL 25 LANES IN Keccak-f[1600] (w=64) ===", flush=True)
    for y in range(5):
        for x in range(5):
            offs = lane_offsets(x, y, 64)
            # Check if offs contains an ODD-cycle / K_3 / K_4!
            odd_all = all((d & 1) == 1 for d in offs)
            k3 = any(((a + b) % 64 in offs or (64 - (a + b) % 64) in offs) for a in offs for b in offs if a <= b)
            print(f"  lane ({x},{y}) RHO={RHO[x][y]:2d}: |offs|={len(offs)} offs={offs} | bipartite={str(odd_all):5s} | has_triangle={k3}", flush=True)

    print("\n=== 2. EXACT drat-trim PROOF ON MAGIC LANE (3,1) (58-BIT & FULL 64-BIT!) ===", flush=True)
    for nb in (58, 64):
        cs = [(3, 1, z) for z in range(nb)]
        es = build_conflict_graph(cs, 64)
        for k in (16, 17, 18, 19):
            st, dt, dv = solve_mis_drat(nb, es, k, f"lane31_nb{nb}", timeout=20)
            print(f"  [lane (3,1) {nb}-bit] |E|={len(es):3d} k={k:2d}: {st:7s} ({dt:5.3f}s) {dv}", flush=True)
            if st == "UNSAT": break

    print("\n=== 3. EXACT drat-trim PROOF ON ALL 10/10 8-BYTE (58-BIT) MiniSHAKE128 (f[800]) 2-LANE TWEAKS (k=17 UNSAT!) ===", flush=True)
    unsat10 = 0
    for x1 in range(5):
        for x2 in range(x1+1, 5):
            cs = [(x1,0,z) for z in range(32)] + [(x2,0,z) for z in range(32)]
            es = build_conflict_graph(cs, 32)
            st, dt, dv = solve_mis_drat(64, es, 17, f"f800_2l_{x1}_{x2}", timeout=20)
            if st == "UNSAT" and "VERIFIED" in dv: unsat10 += 1
            print(f"  [f800 8B ({x1},0),({x2},0)] |E|={len(es):3d} k=17: {st:7s} ({dt:5.3f}s) {dv}", flush=True)
    print(f"  >>> MiniSHAKE128 8B 2-LANE NON-CO-COLUMN: {unsat10} / 10 drat-trim VERIFIED α <= 16 (< 17)!! <<<", flush=True)

    print("\n=== 4. ZERO-COST 'DUPLICATED TWEAK' W2 COUNTERMEASURE ON Keccak-f[1600] (58-BIT TWEAK COPIED INTO 2 LANES!) ===", flush=True)
    # Test copying the SAME 58-bit tweak into 2 non-co-column lanes (e.g. (0,0)+(1,0), (0,0)+(2,0), (3,1)+(0,0), AND (0,0)+(1,0)+(2,0)!)
    configs = [
        ("dup2_(0,0)+(1,0) r=0",          [(0,0,0), (1,0,0)]),
        ("dup2_(0,0)+(2,0) r=0",          [(0,0,0), (2,0,0)]),
        ("dup2_(0,0)+(3,1) r=0",          [(0,0,0), (3,1,0)]),
        ("dup2_(3,1)+(4,1) r=0",          [(3,1,0), (4,1,0)]),
        ("dup2_(0,0)+(1,0) r=1",          [(0,0,0), (1,0,1)]),
        ("dup3_(0,0)+(1,0)+(2,0) r=0",    [(0,0,0), (1,0,0), (2,0,0)]),
        ("dup3_(0,0)+(1,0)+(3,1) r=0",    [(0,0,0), (1,0,0), (3,1,0)]),
    ]
    for name, cfg in configs:
        es = build_dup_conflict_graph(cfg, 58, 64)
        # Find exact α with drat-trim on α+1!
        for k in range(1, 25):
            st, dt, dv = solve_mis_drat(58, es, k, name.replace("(","").replace(")","").replace(",","").replace("+","_").replace(" ","_").replace("=",""), timeout=15)
            if st == "UNSAT":
                print(f"  [{name:28s}] |E|={len(es):4d} -> EXACT α = {k-1:2d} (k={k:2d} UNSAT {dt:.3f}s {dv})", flush=True)
                break
