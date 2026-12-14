import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave123b_SHA3_256_R6_EXACT_3R_TAIL_COLLISION_TRAIL_SEARCH import KCNF, RHO, W_DX, ROW0_W, DDT, rol64
from wave123f_SHA3_256_R6_NONKERNEL_A5_3R_TRAIL_BREAK import solve_fixed_a3_to_r6_nonker_a5

# Check:
#   1. ALL 50 single-column 4-bit ker(theta) ΔA_3 orbits (`(x, y1, 0), (x, y2, 0), (x, y3, 0), (x, y4, 0)` — 5*5 = 25 orbits!!)!
#      W_3 = 8 bits! Can ANY 4-bit single-column ker(theta) ΔA_3 hit ΔA_6[0..3]==0 with W_4 + W_5 <= 98 (tot <= 106 < 107) or W = inf?!
#   2. ALL 25*25/2? Wait: sample 2-column 4-bit ker(theta) ΔA_3 orbits with Δz = 0 (same slice) AND Δz chosen so B_3 bits share a row!
#      HOLD EVERYTHING!! When TWO bits of ΔB_3 share a row (y, z), chi_3 has `hw(dx)=2` (`DDT=4`, 8 outputs, CAN COLLAPSE TO hw=1 in A_4!!)!
#      Check ALL 2-column 4-bit ker(theta) ΔA_3 states where AT LEAST TWO bits of ΔB_3 collide into the same row (y, z)!!
if __name__ == "__main__":
    print("=== [1] EXHAUSTIVE ALL 25/25 SINGLE-COLUMN 4-BIT ker(theta) ΔA_3 (W3=8) FOR 6-ROUND SHA3-256 FULL COLLISION ===", flush=True)
    tasks1 = []
    for x in range(5):
        for y_skip in range(5):
            bits = tuple((x, y, 0) for y in range(5) if y != y_skip)
            tasks1.append((f"k4c1_{x}_s{y_skip}_Winf", bits, None, 0, 10))
            tasks1.append((f"k4c1_{x}_s{y_skip}_W98",  bits, 98,   0, 15))
    u_inf = s_inf = u_98 = s_98 = to_98 = 0
    with ProcessPoolExecutor(max_workers=50) as ex:
        for res in ex.map(solve_fixed_a3_to_r6_nonker_a5, tasks1):
            tag, st, dt, w3, w4, w5, hb4, ha5, a4, a5 = res
            if tag.endswith("_Winf"):
                if st == "UNSAT": u_inf += 1
                elif st == "SAT!!": s_inf += 1; print(f"  [Winf SAT] {tag} W={w3}+{w4}+{w5}={w3+w4+w5} hb4={hb4}", flush=True)
            else:
                if st == "UNSAT": u_98 += 1
                elif st == "SAT!!": s_98 += 1; print(f"  [W98 SAT!!] {tag} W={w3}+{w4}+{w5}={w3+w4+w5} hb4={hb4}", flush=True)
                else: to_98 += 1
    print(f"  SINGLE-COL 4-BIT ker(theta): W=inf -> {u_inf}/25 UNSAT, {s_inf}/25 SAT | W<=106 -> {u_98}/25 UNSAT, {s_98}/25 SAT, {to_98}/25 TO!!", flush=True)

    print("\n=== [2] 2-COLUMN 4-BIT ker(theta) ΔA_3 WITH COLLIDING B_3 ROWS (SO chi_3 CAN COLLAPSE TO ker(theta) A_4!!) ===", flush=True)
    # Find pairs of 2-bit ker(theta) columns ((x1, y1a, y1b, 0), (x2, y2a, y2b, dz)) where at least ONE B3 row collides
    # (i.e. same ny=(2x+3y)%5 AND same nz=(z+RHO[x][y])%64) AND even BETTER where TWO B3 rows collide (a 4-bit RHO-cycle? proved 0, so max 1 row collision)!
    #Wait: also check if ANY pair of 2-bit ker(theta) columns can hit ΔA_4 in ker(theta) via chi_3!!
    # Check ALL (x1<x2, y1a<y1b, y2a<y2b, dz) that produce a shared (ny, nz) row in B_3 — how many? Only ~100!
    # Wait: even better, check WHICH 4-bit ker(theta) ΔA_3 states can map under chi_3 to a ΔA_4 IN ker(theta)!!
    ker_hits = []
    from itertools import combinations
    for x1 in range(5):
        for x2 in range(x1 + 1, 5):
            for y1a, y1b in combinations(range(5), 2):
                b1 = [(y1a, (2*x1+3*y1a)%5, RHO[x1][y1a]), (y1b, (2*x1+3*y1b)%5, RHO[x1][y1b])]
                for y2a, y2b in combinations(range(5), 2):
                    # Try every dz that makes one bit of col2 share row (ny, nz) with col1!
                    dzs = set()
                    for (nx1, ny1, nz1) in b1:
                        for y2 in (y2a, y2b):
                            if (2*x2+3*y2)%5 == ny1:
                                dzs.add((nz1 - RHO[x2][y2]) % 64)
                    for dz in dzs:
                        # Check if the 3 active rows of B3 can produce ΔA_4 in ker(theta)!
                        B3_rows = {}
                        for nx, ny, nz in b1 + [(y2a, (2*x2+3*y2a)%5, (dz+RHO[x2][y2a])%64), (y2b, (2*x2+3*y2b)%5, (dz+RHO[x2][y2b])%64)]:
                            B3_rows[(ny, nz)] = B3_rows.get((ny, nz), 0) ^ (1 << nx)
                        # Enumerate all DDT outputs on the 3 active rows (~4*4*8 = 128 combos!) and check if ANY lands in ker(theta)!
                        items = list(B3_rows.items())
                        opts_list = [[dy for dy in range(32) if DDT[dx][dy] > 0] for _, dx in items]
                        # Check if all columns have even parity!
                        from itertools import product
                        for dys in product(*opts_list):
                            par = {}
                            for ((ny, nz), _), dy in zip(items, dys):
                                for xx in range(5):
                                    if (dy >> xx) & 1: par[(xx, nz)] = par.get((xx, nz), 0) ^ 1
                            if all(v == 0 for v in par.values()):
                                bits = ((x1, y1a, 0), (x1, y1b, 0), (x2, y2a, dz), (x2, y2b, dz))
                                ker_hits.append((bits, sum(dy.bit_count() for dy in dys), items, dys))
    print(f"  Found {len(ker_hits)} 2-column 4-bit ker(theta) ΔA_3 -> chi_3 -> ker(theta) ΔA_4 chains!!", flush=True)
    for idx, (bits, ha4, items, dys) in enumerate(ker_hits[:10]):
        print(f"    #{idx}: A3={bits} -> hw(A4)={ha4}", flush=True)
    if ker_hits:
        # Test the unique A3 bit sets for full 6-round SHA3-256 collision!
        uniq = list({h[0] for h in ker_hits})[:40]
        t_kh = [(f"kh{i}_W98", b, 98, 0, 15) for i, b in enumerate(uniq)]
        with ProcessPoolExecutor(max_workers=40) as ex:
            for res in ex.map(solve_fixed_a3_to_r6_nonker_a5, t_kh):
                tag, st, dt, w3, w4, w5, hb4, ha5, a4, a5 = res
                if st == "SAT!!":
                    print(f"  [KH SAT!!] {tag} ({dt:.2f}s) W={w3}+{w4}+{w5}={w3+w4+w5} hb4={hb4} ha5={ha5}", flush=True)
                elif st == "TO":
                    print(f"  [KH TO] {tag}", flush=True)
        print(f"  Tested {len(uniq)} unique 4-bit ker(theta)->ker(theta) A3 seeds at W_4+W_5 <= 98 (tot <= 106)!", flush=True)
