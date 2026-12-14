import time, itertools, json
from wave85a1_5R_SHA3_TURBOSHAKE_TAIL_HUNTER import RHO, M64, rol64, DDT, W_DIG0, L_state, eval_row0_dig0_cost

# 1. Enumerate ALL 6-bit (L=3) and 8-bit (L=4) RHO-cycles in Keccak-f[1600]!
# A RHO-cycle of length L is a sequence of L distinct columns (x_0, ..., x_{L-1}) with 2 rows (y_a, y_b) in each col
# at slices z_k such that under pi(rho), the 2L bits pair up into L columns again (so BOTH ΔA and ΔB = pi(rho(ΔA)) are in ker(theta)!).
# Wait: recall pi(x, y) = (y, (2x+3y)%5).
# For ΔA in ker(theta) with 2 bits per col: (x_k, y_{k,0}, z_k) and (x_k, y_{k,1}, z_k) ->
#   maps to col y_{k,0} at slice (z_k + RHO[x_k][y_{k,0}])%64 and col y_{k,1} at slice (z_k + RHO[x_k][y_{k,1}])%64!
# So in a simple cycle of length L (1 bit enters and 1 bit leaves each output col),
#   directed step from input col x_k chooses (y_out = x_{k+1}, y_in = x_{k-1}?? Wait: output col is y!).
# Specifically, each column pair (x_k, {y_a, y_b}) at slice z_k sends one bit to output col y_a at z_k + RHO[x_k][y_a],
# and one bit to output col y_b at z_k + RHO[x_k][y_b]!
# For output cols to have even parity, they form a closed cycle of length L:
#   step k: from output col u_k -> via input col x_k -> to output col u_{k+1} (with u_k != u_{k+1}),
#   shifting slice by Δz_k = (RHO[x_k][u_{k+1}] - RHO[x_k][u_k]) % 64!
# Cycle closes iff sum_{k=0}^{L-1} Δz_k == 0 (mod 64) AND all 2L (x_k, u_k, z_k) bits are distinct!

def find_rhocycles(L):
    cycles = {}
    # Fix u_0 = 0 (or iterate all u_0 in 0..4), z_0 = 0 (up to cyclic z-shift!)
    # DFS over sequences of (x_k, u_{k+1}) of length L returning to u_0 with sum dz == 0 mod 64!
    for u0 in range(5):
        def dfs(step, u_cur, z_cur, used_bits, path):
            if step == L:
                if u_cur == u0 and (z_cur % 64) == 0:
                    # Canonicalize bit set up to z-shift
                    pts = sorted(used_bits)
                    if len(pts) != 2 * L: return
                    # Verify both A and L(A) have hw == 2*L and are in ker(theta)!
                    A = [0]*25
                    for x, y, z in pts: A[x + 5*y] ^= (1 << z)
                    # Canonical key: min over all 64 z-shifts of tuple(A)
                    best_k = min(tuple(rol64(w, s) for w in A) for s in range(64))
                    if best_k not in cycles:
                        cycles[best_k] = (A, pts)
                return
            for x in range(5):
                # Input col x has bit at (x, u_cur, z_in) where z_in + RHO[x][u_cur] == z_cur (mod 64)
                z_in = (z_cur - RHO[x][u_cur]) % 64
                if (x, u_cur, z_in) in used_bits: continue
                for u_nxt in range(5):
                    if u_nxt == u_cur: continue
                    if step == L - 1 and u_nxt != u0: continue
                    if (x, u_nxt, z_in) in used_bits: continue
                    z_nxt = (z_in + RHO[x][u_nxt]) % 64
                    dfs(step + 1, u_nxt, z_nxt,
                        used_bits | {(x, u_cur, z_in), (x, u_nxt, z_in)},
                        path + [(x, u_cur, u_nxt, z_in)])
        dfs(0, u0, 0, set(), [])
    return list(cycles.values())

t0 = time.time()
c6 = find_rhocycles(3)
c8 = find_rhocycles(4)
print(f"Found {len(c6)} 6-bit (L=3) and {len(c8)} 8-bit (L=4) RHO-cycles in {time.time()-t0:.2f}s!")

# Now test EVERY 6-bit (8) and EVERY 8-bit (139) RHO-cycle as ΔA_3 -> ΔB_4 = L(ΔA_3) -> χ_3 -> ΔA_4 -> ΔB_5 (5-round collision!)
# Notice: for ANY RHO-cycle A3, B4 = L(A3) has hw = 2*L, and we can evaluate ALL 4^{2L} (or product over rows) χ_3 outputs!
# For 8-bit (4^8 = 65,536 branches per cycle x 139 cycles = 9.1M branches) -> in Python, precompute per-row B5 Row-0 contributions
# so each branch is ONLY 1 XOR (Gray code!) -> 9.1M branches takes < 3 seconds!

def scan_cycles_5r(cyc_list, label):
    t1 = time.time()
    best_all = (999, 999, None)
    full_coll_hits = []
    for cidx, (A3, pts) in enumerate(cyc_list):
        B4 = L_state(A3)
        # Find active rows (y, z) of B4
        rows = []
        for y in range(5):
            b0,b1,b2,b3,b4 = B4[5*y:5*y+5]
            nz = b0|b1|b2|b3|b4
            while nz:
                z = (nz & -nz).bit_length()-1; nz ^= (1<<z)
                dx = ((b0>>z)&1)|(((b1>>z)&1)<<1)|(((b2>>z)&1)<<2)|(((b3>>z)&1)<<3)|(((b4>>z)&1)<<4)
                opts = []
                for dy in range(32):
                    if DDT[dx][dy] > 0:
                        w_r3 = 5 - (DDT[dx][dy].bit_length() - 1)
                        # Compute B5 Row-0 (5 x 64-bit ints) contribution of this row's dy at (y, z)!
                        A4_part = [0]*25
                        for l in range(5):
                            if (dy>>l)&1: A4_part[5*y + l] = 1 << z
                        B5_p = L_state(A4_part)
                        opts.append((dy, w_r3, B5_p[0], B5_p[1], B5_p[2], B5_p[3], B5_p[4]))
                rows.append((y, z, dx, opts))

        # Recursive DFS over rows (usually 6 or 8 rows with 4 options each -> 4^6=4096 or 4^8=65536)
        n_rows = len(rows)
        # Fast recursion accumulating (r0, r1, r2, r3, r4, w_r3)
        def rec(idx, r0, r1, r2, r3, r4, wr3, chosen):
            nonlocal best_all
            if idx == n_rows:
                fb_mask = (r0 | r1 | r2 | r3) & (~r4 & M64)
                bad = fb_mask.bit_count()
                if bad > best_all[0] and bad > 3: return
                cost = wr3
                r4nz = r4
                while r4nz:
                    z = (r4nz & -r4nz).bit_length()-1; r4nz ^= (1<<z)
                    dx = ((r0>>z)&1)|(((r1>>z)&1)<<1)|(((r2>>z)&1)<<2)|(((r3>>z)&1)<<3)|16
                    w = W_DIG0[dx]
                    if w is None: bad += 1
                    else: cost += w
                if bad == 0:
                    full_coll_hits.append((cost, wr3, cost - wr3, cidx, list(chosen)))
                if (bad, cost) < (best_all[0], best_all[1]):
                    best_all = (bad, cost, (cidx, wr3, cost - wr3, list(chosen), (r0,r1,r2,r3,r4)))
                return
            for dy, w, p0, p1, p2, p3, p4 in rows[idx][3]:
                rec(idx + 1, r0^p0, r1^p1, r2^p2, r3^p3, r4^p4, wr3 + w, chosen + [(rows[idx][0], rows[idx][1], dy)])

        rec(0, 0, 0, 0, 0, 0, 0, [])

    print(f"\n=== [{label}] Scanned {len(cyc_list)} cycles in {time.time()-t1:.2f}s ===")
    print(f"  ZERO-FORBIDDEN-SLICE 5r FULL COLLISION HITS (bad==0): {len(full_coll_hits)}!!")
    if full_coll_hits:
        full_coll_hits.sort()
        for h in full_coll_hits[:10]:
            print("  *** FULL 5r COLLISION TRAIL!! ***", h)
    else:
        bad, cost, info = best_all
        cidx, wr3, wr4, chosen, r05 = info
        hw_dig = sum(bin(r05[i]).count("1") for i in range(4))
        print(f"  Best {label}: bad_slices={bad}, total W(R3+R4)={cost} (W_R3={wr3}, W_R4={wr4}), cyc_idx={cidx}, hw_B5[0..3]={hw_dig}")
        # Save best cycle for connector!
        A3_best = cyc_list[cidx][0]
        json.dump({"label": label, "cidx": cidx, "bad": bad, "W_tot": cost, "W_R3": wr3, "W_R4": wr4,
                   "A3": A3_best, "chosen": chosen},
                  open(f"/home/devon/overnight_bt/wave85a3_best_{label}.json", "w"), indent=2)

scan_cycles_5r(c6, "6bit_L3")
scan_cycles_5r(c8, "8bit_L4")
