import sys, os, itertools, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify
from sha3_w_inf_auditor import RHO, DDT, VALID_ROW0_DIG0, W_DX, encode_linear_layer

def check_a4_w_inf(pts):
    A4 = [[0]*5 for _ in range(5)]
    for x, y, z in pts: A4[x][y] ^= (1 << z)
    C4 = [A4[x][0]^A4[x][1]^A4[x][2]^A4[x][3]^A4[x][4] for x in range(5)]
    rol64 = lambda v, r: ((v << r) | (v >> (64 - r))) & ((1 << 64) - 1) if r else v
    D4 = [C4[(x-1)%5] ^ rol64(C4[(x+1)%5], 1) for x in range(5)]
    B4 = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): B4[y][(2*x + 3*y) % 5] = rol64(A4[x][y] ^ D4[x], RHO[x][y])
    hw_b4 = sum(B4[x][y].bit_count() for x in range(5) for y in range(5))
    w4 = sum(W_DX[sum((((B4[x][y]>>z)&1)<<x) for x in range(5))] for y in range(5) for z in range(64))
    c = CNF()
    A5 = [[[c.F]*64 for _ in range(5)] for _ in range(5)]
    for y in range(5):
        for z in range(64):
            dx = sum((((B4[x][y] >> z) & 1) << x) for x in range(5))
            if dx == 0: continue
            dyv = [c.new() for _ in range(5)]
            for x in range(5): A5[x][y][z] = dyv[x]
            for dy in range(32):
                if DDT[dx][dy] == 0:
                    c.add([(-dyv[x] if ((dy >> x) & 1) else dyv[x]) for x in range(5)])
    B5 = encode_linear_layer(c, A5)
    for z in range(64):
        row = [B5[x][0][z] for x in range(5)]
        if all(v == c.F for v in row): continue
        for pat in range(32):
            if pat not in VALID_ROW0_DIG0:
                lits, skip = [], False
                for x in range(5):
                    bit = (pat >> x) & 1; v = row[x]
                    if v == c.F:
                        if bit: skip = True; break
                    elif v == c.T:
                        if not bit: skip = True; break
                    else: lits.append(-v if bit else v)
                if not skip: c.add(lits)
    st, _, dt = solve_and_certify(c, "a4", tlim=10, return_model=True, quiet=True)
    return st, hw_b4, w4, round(dt, 4)

def run_1col(item):
    k, pts = item
    st, hb4, w4, dt = check_a4_w_inf(pts)
    return (k, pts, st, hb4, w4, dt)

def check_2bit_nonker_chunk(x1_x2):
    x1, x2 = x1_x2
    rol64 = lambda v, r: ((v << r) | (v >> (64 - r))) & ((1 << 64) - 1) if r else v
    K_ddt = [0]*32; V_ddt = [0]*32
    for dx in range(32):
        and1 = 31; or1 = 0
        for dy in range(32):
            if DDT[dx][dy]: and1 &= dy; or1 |= dy
        K_ddt[dx] = ~(and1 ^ or1) & 31; V_ddt[dx] = and1
    BAD_KV = {(km, vm) for km in range(32) for vm in range(32)
              if (vm & km) == vm and not any((pat & km) == vm for pat in VALID_ROW0_DIG0)}
    n_tot = n_kv = 0; surv = []
    for y1 in range(5):
        for y2 in range(5):
            for dz in range(64):
                n_tot += 1
                A4 = [[0]*5 for _ in range(5)]; A4[x1][y1] ^= 1; A4[x2][y2] ^= (1 << dz)
                C4 = [A4[x][0]^A4[x][1]^A4[x][2]^A4[x][3]^A4[x][4] for x in range(5)]
                D4 = [C4[(x-1)%5] ^ rol64(C4[(x+1)%5], 1) for x in range(5)]
                B4 = [[0]*5 for _ in range(5)]
                for x in range(5):
                    for y in range(5): B4[y][(2*x + 3*y) % 5] = rol64(A4[x][y] ^ D4[x], RHO[x][y])
                KA = [[(1<<64)-1]*5 for _ in range(5)]; VA = [[0]*5 for _ in range(5)]
                for y in range(5):
                    act = B4[0][y] | B4[1][y] | B4[2][y] | B4[3][y] | B4[4][y]
                    while act:
                        z = (act & -act).bit_length() - 1; act ^= (1 << z)
                        dx = sum((((B4[x][y]>>z)&1)<<x) for x in range(5))
                        km, vm = K_ddt[dx], V_ddt[dx]
                        for x in range(5):
                            if not ((km >> x) & 1): KA[x][y] ^= (1 << z)
                            elif (vm >> x) & 1: VA[x][y] |= (1 << z)
                KC = [KA[x][0]&KA[x][1]&KA[x][2]&KA[x][3]&KA[x][4] for x in range(5)]
                VC = [VA[x][0]^VA[x][1]^VA[x][2]^VA[x][3]^VA[x][4] for x in range(5)]
                KD = [KC[(x-1)%5] & rol64(KC[(x+1)%5], 1) for x in range(5)]
                VD = [VC[(x-1)%5] ^ rol64(VC[(x+1)%5], 1) for x in range(5)]
                KR0 = [rol64(KA[x][x] & KD[x], RHO[x][x]) for x in range(5)]
                VR0 = [rol64((VA[x][x] ^ VD[x]) & (KA[x][x] & KD[x]), RHO[x][x]) for x in range(5)]
                killed = False
                for z in range(64):
                    if (sum((((KR0[x]>>z)&1)<<x) for x in range(5)),
                        sum((((VR0[x]>>z)&1)<<x) for x in range(5))) in BAD_KV:
                        killed = True; break
                if killed: n_kv += 1
                else: surv.append([(x1,y1,0),(x2,y2,dz)])
    return n_tot, n_kv, surv

if __name__ == "__main__":
    t0 = time.time()
    orbits_1col = [(k, [(x, y, 0) for y in ys]) for x in range(5) for k in (1, 3, 5) for ys in itertools.combinations(range(5), k)]
    with ProcessPoolExecutor(max_workers=32) as ex:
        r1 = list(ex.map(run_1col, orbits_1col))
    by_k = {1: [0,0], 3: [0,0], 5: [0,0]}; sat1 = []
    for k, pts, st, hb4, w4, dt in r1:
        by_k[k][0 if st == "UNSAT" else 1] += 1
        if st != "UNSAT": sat1.append((k, pts, st, hb4, w4))
    print(f"[1-COL ODD-PARITY c4_nz=1 ΔA_4 2r W=inf] ({time.time()-t0:.2f}s):", flush=True)
    for k in (1, 3, 5): print(f"  hw={k}: UNSAT={by_k[k][0]}, SAT/OTHER={by_k[k][1]} / {by_k[k][0]+by_k[k][1]}", flush=True)
    if sat1: print("  1-col SAT examples:", sat1[:5], flush=True)

    t1 = time.time()
    pairs = list(itertools.combinations(range(5), 2))
    with ProcessPoolExecutor(max_workers=10) as ex:
        c2 = list(ex.map(check_2bit_nonker_chunk, pairs))
    tot2 = sum(r[0] for r in c2); kv2 = sum(r[1] for r in c2)
    surv2 = [p for r in c2 for p in r[2]]
    print(f"[2-BIT NON-KERNEL c4_nz=2 ΔA_4 (16,000 orbits = 1,024,000 states)] KV-killed={kv2}/{tot2} ({100*kv2/tot2:.2f}%), survivors={len(surv2)} in {time.time()-t1:.2f}s!", flush=True)
    sat2 = []; unsat2 = 0
    if surv2:
        t2 = time.time()
        with ProcessPoolExecutor(max_workers=48) as ex:
            rs = list(ex.map(check_a4_w_inf, surv2[:1000]))
        for pts, (st, hb4, w4, dt) in zip(surv2[:1000], rs):
            if st == "UNSAT": unsat2 += 1
            else: sat2.append((pts, st, hb4, w4))
        print(f"  Kissat on first {min(len(surv2),1000)} survivors ({time.time()-t2:.2f}s): UNSAT={unsat2}, SAT={len(sat2)}", flush=True)
        if sat2:
            sat2.sort(key=lambda t: t[3])
            print("  Lowest-W_4 SAT 2-bit non-kernel ΔA_4:", sat2[:5], flush=True)
    json.dump({"1col_by_k": by_k, "1col_sat": sat1[:10], "2bit_tot": tot2, "2bit_kv_killed": kv2,
               "2bit_surv_cnt": len(surv2), "2bit_unsat_tested": unsat2, "2bit_sat_cnt": len(sat2), "2bit_sat_best": sat2[:10]},
              open("wave141b3_RESULTS.json", "w"), indent=2)
    print("WAVE141B3_DONE", flush=True)
