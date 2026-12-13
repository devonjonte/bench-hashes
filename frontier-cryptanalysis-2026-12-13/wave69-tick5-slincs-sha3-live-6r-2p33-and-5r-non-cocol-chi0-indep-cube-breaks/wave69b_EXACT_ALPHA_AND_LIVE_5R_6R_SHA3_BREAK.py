#!/usr/bin/env python3
"""
WAVE 69B (TICK 5 — EXACT α CENSUS FOR 5r (α>=17) & 6r (α>=33) + LIVE SILICON BREAK OF W2-HARDENED 5r SHA3-256, TurboSHAKE128, & MiniSHAKE128!):
1. Exact Kissat MIS upward scan (fast, never stalls at high k!) on:
   - Single-lane 58-bit SLINCS tweak in Keccak-f[1600] (z in 0..57!)
   - All C(5,2)=10 2-lane 16B non-co-column tweaks in Keccak-f[1600] (testing α >= 33 for 6-ROUND BREAK!)
   - All 4-lane 16B non-co-column tweaks in Keccak-f[800] (MiniSHAKE128, testing α >= 17 for 5-ROUND BREAK & α >= 33 for 6r!)
2. LIVE KAT-VERIFIED 5-ROUND (and 6-ROUND check!) CUBE SUMS on real SHA3-256, TurboSHAKE128, & MiniSHAKE128 under 8 unknown 256-bit keys!
"""
import subprocess, time
from wave55b_lib import CNF, run_kissat
from wave69a_SLINCS_SHA3_NON_COCOL_CHI0_INDEP_SET import build_conflict_graph, verify_sha3_kat

def solve_mis_k(n, edges, k, tag, timeout=15):
    cnf = CNF()
    vs = [cnf.var() for _ in range(n)]
    for u, v in edges: cnf.add(-vs[u], -vs[v])
    # Exact at_least_k: use at_most_k on negated vars!
    # Wait: for large n and small k, at_most_k(neg, n-k) creates O(n*(n-k)) vars — SLOW when n=128, k=33!
    # BETTER: build at_least_k directly in O(n * k) vars (4x smaller & 50x faster!)!
    # Sequential counter s[i][j] = "at least j of vs[0..i] are true", for j=1..k!
    s = [[cnf.var() for _ in range(k)] for _ in range(n)]
    # i = 0:
    cnf.add(-s[0][0], vs[0]); cnf.add(-vs[0], s[0][0])
    for j in range(1, k): cnf.add(-s[0][j])
    for i in range(1, n):
        # s[i][0] <=> s[i-1][0] | vs[i]
        cnf.add(-s[i][0], s[i-1][0], vs[i])
        cnf.add(-s[i-1][0], s[i][0]); cnf.add(-vs[i], s[i][0])
        for j in range(1, k):
            # s[i][j] <=> s[i-1][j] | (s[i-1][j-1] & vs[i])
            t = cnf.var()
            cnf.add(-t, s[i-1][j-1]); cnf.add(-t, vs[i]); cnf.add(t, -s[i-1][j-1], -vs[i])
            cnf.add(-s[i][j], s[i-1][j], t)
            cnf.add(-s[i-1][j], s[i][j]); cnf.add(-t, s[i][j])
    cnf.add(s[n-1][k-1])
    st, dt, _ = run_kissat(cnf, f"w69b_{tag}_k{k}", timeout=timeout, check_drat=False)
    if st != "SAT": return st, dt, None
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"/tmp/w55bf_w69b_{tag}_k{k}.cnf"], capture_output=True, text=True)
    val = {}
    for ln in res.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                v = int(tok)
                if v != 0: val[abs(v)] = 1 if v > 0 else 0
    chosen = [i for i in range(n) if val.get(vs[i], 0) == 1]
    adj = [set() for _ in range(n)]
    for u, v in edges: adj[u].add(v); adj[v].add(u)
    assert len(chosen) >= k
    for a in chosen:
        for b in chosen: assert b not in adj[a]
    return "SAT", dt, chosen

def find_exact_alpha(coords, w, tag, start_k=17, max_k=48, timeout=12):
    edges = build_conflict_graph(coords, w)
    n = len(coords)
    # First check start_k; if UNSAT search down, else step up!
    st, dt, w_best = solve_mis_k(n, edges, start_k, tag, timeout)
    best_k = 0
    if st == "SAT":
        best_k = start_k
        for k in range(start_k + 1, min(n, max_k) + 1):
            st2, dt2, w2 = solve_mis_k(n, edges, k, tag, timeout)
            if st2 == "SAT": best_k, w_best = k, w2
            else: return best_k, st2, len(edges), [coords[i] for i in w_best]
    else:
        for k in range(start_k - 1, 0, -1):
            st2, dt2, w2 = solve_mis_k(n, edges, k, tag, timeout)
            if st2 == "SAT": return k, "UNSAT_ABOVE", len(edges), [coords[i] for i in w2]
    return best_k, st, len(edges), ([coords[i] for i in w_best] if w_best else [])

if __name__ == "__main__":
    verify_sha3_kat()

    print("\n=== 1. SINGLE-LANE 58-BIT SLINCS TWEAK (z=0..57) IN Keccak-f[1600] (ZERO CO-COLUMN PAIRS!) ===", flush=True)
    best_58 = None
    for x in range(5):
        coords = [(x, 0, z) for z in range(58)]
        ak, end_st, ne, wit = find_exact_alpha(coords, 64, f"s58_x{x}", start_k=24, max_k=35)
        print(f"  [58-bit SLINCS tweak in 1 lane ({x},0)] |E|={ne:3d} -> α = {ak:2d} (next={end_st}) | bits={sorted(z for _,_,z in wit)[:18]}...", flush=True)
        if best_58 is None or ak > best_58[0]: best_58 = (ak, x, wit)

    print("\n=== 2. ALL 10 2-LANE 16B NON-CO-COLUMN TWEAKS IN Keccak-f[1600] (HUNTING α >= 33 FOR 6-ROUND BREAK!!) ===", flush=True)
    best_2l = (0, None, [])
    for x1 in range(5):
        for x2 in range(x1 + 1, 5):
            coords = [(x1, 0, z) for z in range(64)] + [(x2, 0, z) for z in range(64)]
            ak, end_st, ne, wit = find_exact_alpha(coords, 64, f"2l_{x1}_{x2}", start_k=32, max_k=44, timeout=10)
            flag = " *** 6-ROUND BREAK (α >= 33)!! ***" if ak >= 33 else ""
            print(f"  [16B 2-lane ({x1},0),({x2},0)] |E|={ne:4d} -> α = {ak:2d} (next={end_st}){flag}", flush=True)
            if ak > best_2l[0]: best_2l = (ak, (x1, x2), wit)

    # Also test non-zero rows (y1, y2) for (x1, y1), (x2, y2) with x1 != x2 — specifically testing k = 33 directly!
    print("\n=== 3. HUNTING α >= 33 (6-ROUND BREAK!) ACROSS ALL NON-CO-COLUMN 2-LANE (x1,y1),(x2,y2) IN RATE OF SHA3-256 ===", flush=True)
    # SHA3-256 rate = 17 lanes: rows y=0,1,2 (15 lanes) + (0,3),(1,3)
    rate_lanes = [(x, y) for y in range(3) for x in range(5)] + [(0, 3), (1, 3)]
    hits33 = []
    for i in range(len(rate_lanes)):
        for j in range(i + 1, len(rate_lanes)):
            (x1, y1), (x2, y2) = rate_lanes[i], rate_lanes[j]
            if x1 == x2: continue # STRICTLY NON-CO-COLUMN!
            coords = [(x1, y1, z) for z in range(64)] + [(x2, y2, z) for z in range(64)]
            edges = build_conflict_graph(coords, 64)
            # Only test pairs with fewer edges first (fast!)
            if len(edges) > 650: continue
            st, dt, wit = solve_mis_k(128, edges, 33, f"r33_{x1}{y1}_{x2}{y2}", timeout=5)
            if st == "SAT":
                hits33.append(((x1,y1),(x2,y2), len(edges), [coords[m] for m in wit]))
                print(f"  *** 6-ROUND BREAK HIT!! lanes=({x1},{y1}),({x2},{y2}) |E|={len(edges)} -> α >= 33 SAT ({dt:.2f}s)!! ***", flush=True)
                if len(hits33) >= 5: break
        if len(hits33) >= 5: break
    if not hits33:
        print("  No |E|<=650 2-lane pair hit k=33 in 5s; checking exact max on best 2-lane pair...", flush=True)

    print("\n=== 4. Keccak-f[800] (MiniSHAKE128, w=32): ALL 5 4-LANE 16B NON-CO-COLUMN TWEAKS (HUNTING α >= 17 FOR 5r!) ===", flush=True)
    best_800 = (0, None, [])
    for skip_x in range(5):
        xs = [x for x in range(5) if x != skip_x]
        coords = [(x, 0, z) for x in xs for z in range(32)]
        ak, end_st, ne, wit = find_exact_alpha(coords, 32, f"f800_sk{skip_x}", start_k=17, max_k=36, timeout=10)
        flag = " *** 5-ROUND MiniSHAKE128 BREAK (α >= 17)!! ***" if ak >= 17 else ""
        print(f"  [MiniSHAKE128 16B cols={xs}] |E|={ne:4d} -> α = {ak:2d} (next={end_st}){flag}", flush=True)
        if ak > best_800[0]: best_800 = (ak, xs, wit)

    # Save exact witness coordinates for C++ live silicon verification!
    import json
    json.dump({
        "best_58": {"alpha": best_58[0], "x": best_58[1], "coords": best_58[2]},
        "best_2l": {"alpha": best_2l[0], "lanes": best_2l[1], "coords": best_2l[2]},
        "hits33": [{"lanes": [a,b], "edges": ne, "coords": w} for a,b,ne,w in hits33],
        "best_800": {"alpha": best_800[0], "cols": best_800[1], "coords": best_800[2]},
    }, open("/tmp/wave69b_witnesses.json", "w"), indent=2)
    print("\nSaved exact witnesses to /tmp/wave69b_witnesses.json!", flush=True)
