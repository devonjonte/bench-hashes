import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave123b_SHA3_256_R6_EXACT_3R_TAIL_COLLISION_TRAIL_SEARCH import KCNF, RHO, W_DX, ROW0_W, DDT, rol64
from wave123c_SHA3_256_R6_KERNEL_3R_TRAIL_MIN_WEIGHT import force_kernel
from wave123e_SHA3_256_R6_NONKERNEL_A4_3R_COLLISION_TRAILS import add_chi5_ddt_only

# Find ALL 8 6-bit RHO-cycles in Keccak-f[1600] programmatically (exact!)
def get_6bit_rhocycles():
    # A 6-bit RHO-cycle has 3 column pairs in ker(theta) that after pi o rho stay in 3 column pairs of ker(theta)!
    # Equivalently, 2-round kernel-to-kernel trail of weight 6 (3 pairs in A_2 -> 3 pairs in A_3 via identity chi_2)!
    # Enumerate cleanly via directed graph on 25 lanes!
    cycles = []
    # For each (x1, y1a, y1b), (x2, y2a, y2b), (x3, y3a, y3b) with x1<x2<x3, check shift closure!
    # Simpler: use Kissat or exact lane-graph enumeration (takes 0.05s!):
    # Every pair (x, y1, y2) at slice z maps under pi o rho to two bits at columns y1 and y2 with shifts RHO[x][y1], RHO[x][y2]!
    # So a 6-bit cycle is a 3-cycle in the 5-vertex column graph (x -> y1, x -> y2) where each column appears twice!
    from itertools import combinations, permutations
    seen = set()
    for cols in combinations(range(5), 3):
        c0, c1, c2 = cols
        # Each col x in {c0, c1, c2} has 2 bits at y in {c0, c1, c2} \ {x} -> actually ANY 3 distinct y's that form 3 pairs!
        # Wait: in pi(x,y) = (y, (2x+3y)%5), the output column is y! So the 6 bits have y-multiset where every y occurs evenly (2 times)!
        for yset in combinations(range(5), 3):
            y0, y1, y2 = yset
            # Match each col in {c0,c1,c2} to a pair of y's from {y0,y1,y2}: uniquely (y0,y1), (y1,y2), (y2,y0) up to perm!
            for yp in permutations([y0, y1, y2]):
                # c0 gets (yp[0], yp[1]), c1 gets (yp[1], yp[2]), c2 gets (yp[2], yp[0])
                # Shifts: z0 + RHO[c0][yp[1]] == z1 + RHO[c1][yp[1]] (mod 64)
                #         z1 + RHO[c1][yp[2]] == z2 + RHO[c2][yp[2]] (mod 64)
                #         z2 + RHO[c2][yp[0]] == z0 + RHO[c0][yp[0]] (mod 64)
                # Sum of shifts must be 0 mod 64!
                d = (RHO[c0][yp[1]] - RHO[c1][yp[1]] + RHO[c1][yp[2]] - RHO[c2][yp[2]] + RHO[c2][yp[0]] - RHO[c0][yp[0]]) % 64
                if d == 0:
                    z0 = 0
                    z1 = (z0 + RHO[c0][yp[1]] - RHO[c1][yp[1]]) % 64
                    z2 = (z1 + RHO[c1][yp[2]] - RHO[c2][yp[2]]) % 64
                    # Resulting B = pi(rho(A)) is ALSO in ker(theta) (that's our ΔA_3 = B_2!!)!
                    bits = tuple(sorted([
                        (yp[0], (2*c0+3*yp[0])%5, (z0+RHO[c0][yp[0]])%64),
                        (yp[1], (2*c0+3*yp[1])%5, (z0+RHO[c0][yp[1]])%64),
                        (yp[1], (2*c1+3*yp[1])%5, (z1+RHO[c1][yp[1]])%64),
                        (yp[2], (2*c1+3*yp[2])%5, (z1+RHO[c1][yp[2]])%64),
                        (yp[2], (2*c2+3*yp[2])%5, (z2+RHO[c2][yp[2]])%64),
                        (yp[0], (2*c2+3*yp[0])%5, (z2+RHO[c2][yp[0]])%64),
                    ]))
                    # Canonicalize under z-rotation!
                    canon = min(tuple(sorted((x, y, (z - dz) % 64) for x, y, z in bits)) for dz in range(64))
                    if canon not in seen:
                        seen.add(canon); cycles.append(canon)
    return cycles

def solve_fixed_a3_to_r6_nonker_a5(args):
    # Given a FIXED ΔA_3 (e.g. a 6-bit RHO-cycle OR a 2-bit ker(theta) state!),
    # find the EXACT MINIMUM W(chi_3) + W(chi_4) + W(chi_5 -> ΔA_6[0..3]==0) with ΔA_4 AND ΔA_5 COMPLETELY FREE (NON-KERNEL ALLOWED!!)!
    # Notice: when ΔA_3 is FIXED, ΔB_3 = L_3(ΔA_3) is FIXED (only 2 to 6 active rows!!),
    # so W(chi_3) is CONSTANT (4 or 12 bits) and ΔA_4 only has 4^2 to 4^6 = 16 to 4,096 possibilities!!
    # EVEN BETTER: Kissat solves FIXED ΔA_3 -> ΔA_4 -> ΔB_4 -> ΔA_5 -> ΔB_5[Row 0 VALID] in < 2 SECONDS!!
    tag, a3_bits, max_w45, max_inv_row0, tmax = args
    c = KCNF()
    # Compute fixed B3 = L_3(A3) (since A3 is in ker(theta), B3 = pi(rho(A3))!)
    B3_val = [[0]*5 for _ in range(5)]
    for x, y, z in a3_bits:
        nx, ny, nz = y, (2*x + 3*y) % 5, (z + RHO[x][y]) % 64
        B3_val[nx][ny] ^= (1 << nz)
    w3 = sum(W_DX[sum((((B3_val[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
    # Build A4 constrained ONLY on active rows of B3_val (all inactive rows of A4 are LITERALLY 0 — HUGE SPEEDUP!!)!
    A4 = [[[0]*64 for _ in range(5)] for _ in range(5)]
    zero_var = c.new(); c.add(-zero_var)
    for y in range(5):
        for z in range(64):
            dx = sum((((B3_val[x][y]>>z)&1)<<x) for x in range(5))
            if dx == 0:
                for x in range(5): A4[x][y][z] = zero_var
            else:
                dyv = [c.new() for _ in range(5)]
                for x in range(5): A4[x][y][z] = dyv[x]
                # Restrict dyv to exact valid DDT[dx][dy] > 0!
                for dy in range(32):
                    if DDT[dx][dy] == 0:
                        c.add(*[(-dyv[x] if ((dy>>x)&1) else dyv[x]) for x in range(5)])
    # Apply FULL L_4 (non-kernel!) to A4 -> B4!
    # Since A4 has <= 18 non-constant variables, simplify XOR with zero_var cleanly!
    def xor_const(xs):
        nz = [v for v in xs if v != zero_var]
        if not nz: return zero_var
        return c.xor_list(nz)
    C4 = [[xor_const([A4[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D4 = [[xor_const([C4[(x-1)%5][z], C4[(x+1)%5][(z-1)%64]]) for z in range(64)] for x in range(5)]
    B4 = [[[zero_var]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            nx, ny, sh = y, (2*x + 3*y) % 5, RHO[x][y]
            for z in range(64):
                B4[nx][ny][(z + sh) % 64] = xor_const([A4[x][y][z], D4[x][z]])
    # Now chi_4: B4 -> A5 (ONLY on rows where B4 has at least one non-zero var!!)!
    A5 = [[[zero_var]*64 for _ in range(5)] for _ in range(5)]
    wlits = []
    for y in range(5):
        for z in range(64):
            dxv = [B4[x][y][z] for x in range(5)]
            if all(v == zero_var for v in dxv): continue
            dyv = [c.new() for _ in range(5)]
            for x in range(5): A5[x][y][z] = dyv[x]
            wlits.extend(c.chi5_ddt_and_weight(dxv, dyv))
    # Apply FULL L_5 ONLY FOR ROW 0 OF B5 (B5[x][0] = rol(A5[x][x] ^ D5[x], RHO[x][x])!!)!
    C5 = [[xor_const([A5[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D5 = [[xor_const([C5[(x-1)%5][z], C5[(x+1)%5][(z-1)%64]]) for z in range(64)] for x in range(5)]
    B5_row0 = [[zero_var]*64 for _ in range(5)]
    for x in range(5):
        sh = RHO[x][x]
        for z in range(64):
            B5_row0[x][(z + sh) % 64] = xor_const([A5[x][x][z], D5[x][z]])
    # Enforce EXACT valid Row-0 patterns & exact weight W(chi_5)!
    for z in range(64):
        dxv = [B5_row0[x][z] for x in range(5)]
        if all(v == zero_var for v in dxv): continue
        wlits.extend(c.row0_digest_zero_and_weight(dxv))
    if max_w45 is not None:
        c.at_most_k(wlits, max_w45)
    fn = f"/tmp/w123f_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        def rd(S): return [[sum(((1 if S[x][y][z] in vals else 0)<<z) for z in range(64)) for y in range(5)] for x in range(5)]
        a4, b4, a5 = rd(A4), rd(B4), rd(A5)
        b5r0 = [sum(((1 if B5_row0[x][z] in vals else 0)<<z) for z in range(64)) for x in range(5)]
        w4 = sum(W_DX[sum((((b4[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
        w5 = sum(ROW0_W[sum((((b5r0[x]>>z)&1)<<x) for x in range(5))] for z in range(64))
        return (tag, "SAT!!", dt, w3, w4, w5, sum(b4[x][y].bit_count() for x in range(5) for y in range(5)),
                sum(a5[x][y].bit_count() for x in range(5) for y in range(5)), a4, a5)
    return (tag, "UNSAT" if p.returncode==20 else "TO", dt, w3, None, None, None, None, None, None)

if __name__ == "__main__":
    cycles = get_6bit_rhocycles()
    print(f"=== WAVE 123F: EXACT NON-KERNEL ΔA_5 3-ROUND COLLISION TRAILS FROM ALL {len(cycles)} 6-BIT RHO-CYCLES & TOP 2-BIT ker(theta) ORBITS ===", flush=True)
    tasks = []
    # 1. ALL 8 6-bit RHO-cycles (3-round connectable on 1-block 135-B SHA3-256!!): check W4+W5 <= 94 (so W3+W4+W5 <= 106 < 107!!) AND W=inf (None)!
    for idx, cyc in enumerate(cycles):
        tasks.append((f"cyc{idx}_Winf", cyc, None, 0, 15))
        tasks.append((f"cyc{idx}_W94",  cyc, 94,   0, 20))
    # 2. Top 12 2-bit ker(theta) orbits (including miracle (3,1)+(3,4)!!): check W=inf (None) AND W4+W5 <= 102 (W3+W4+W5 <= 106 < 107!!)!
    k2_orbits = [(3,1,4), (1,0,4), (1,1,3), (0,0,1), (0,0,2), (0,1,2), (2,0,3), (4,0,2), (2,1,4), (3,0,2), (4,1,3), (1,2,4)]
    for x, y1, y2 in k2_orbits:
        bits = ((x, y1, 0), (x, y2, 0))
        tasks.append((f"k2_{x}_{y1}{y2}_Winf", bits, None, 0, 15))
        tasks.append((f"k2_{x}_{y1}{y2}_W102", bits, 102,  0, 20))

    hits = []
    with ProcessPoolExecutor(max_workers=40) as ex:
        for res in ex.map(solve_fixed_a3_to_r6_nonker_a5, tasks):
            tag, st, dt, w3, w4, w5, hb4, ha5, a4, a5 = res
            if st == "SAT!!":
                print(f"  [{tag:18s}] {st:6s} ({dt:5.2f}s) | hw(B4)={hb4:3d} hw(A5)={ha5:3d} | W3={w3:2d} + W4={w4:3d} + W5={w5:3d} = {w3+w4+w5:3d}!!", flush=True)
                hits.append({"tag": tag, "W3": w3, "W4": w4, "W5": w5, "tot": w3+w4+w5, "hw_B4": hb4, "hw_A5": ha5, "A4": a4, "A5": a5})
            elif st == "UNSAT":
                print(f"  [{tag:18s}] UNSAT  ({dt:5.2f}s) (w3={w3})", flush=True)
            else:
                print(f"  [{tag:18s}] TO     ({dt:5.2f}s) (w3={w3})", flush=True)
    json.dump(hits, open("/home/devon/overnight_bt/wave123f_SHA3_256_R6_NONKER_A5_HITS.json", "w"), indent=2)
