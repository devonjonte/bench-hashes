import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from blake3_arx_sat import run_sat
from _sat_core import CNF, solve_and_certify
from sha3_w_inf_auditor import RHO, DDT

def cert_b3(task):
    tag, ws, mw = task
    drat = f"/tmp/w148_b3_{tag}.drat"
    t0 = time.time()
    st = run_sat("blake3", 6, "fixed", "folded", set(ws) if len(ws) < 16 else None, False, True, mw, drat_out=drat, tlim=90)
    dt = time.time() - t0
    if os.path.exists(drat): os.remove(drat)
    print(f"  [B3 DRAT] {tag} ({len(ws)}w, W<={mw}): {st} in {dt:.2f}s!", flush=True)
    return {"kind": "b3", "tag": tag, "words": ws, "max_w": mw, "status": st, "sec": round(dt, 2)}

def cert_s3_pullback(task):
    tag, spec, cap = task
    pts = [tuple(map(int, p.split(","))) for p in spec.split(";")]
    A4 = [[0]*5 for _ in range(5)]
    for x,y,z in pts: A4[x][y] ^= (1<<z)
    c = CNF(); B3 = [[[c.F]*64 for _ in range(5)] for _ in range(5)]
    for y in range(5):
        for z in range(64):
            dy = sum((((A4[x][y]>>z)&1)<<x) for x in range(5))
            if dy == 0: continue
            dxv = [c.new() for _ in range(5)]
            for x in range(5): B3[x][y][z] = dxv[x]
            for dx in range(32):
                if DDT[dx][dy] == 0: c.add([(-dxv[x] if ((dx>>x)&1) else dxv[x]) for x in range(5)])
    A3 = [[[c.new() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    C3 = [[c.xor_list([A3[x][y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D3 = [[c.xor2(C3[(x-1)%5][z], C3[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    for x in range(5):
        for y in range(5):
            bx, by, r = y, (2*x+3*y)%5, RHO[x][y]
            for z in range(64):
                lhs = c.xor2(A3[x][y][z], D3[x][z]); rhs = B3[bx][by][(z+r)%64]
                if rhs == c.F: c.eq_const(lhs, 0)
                else: c.eq_vec([lhs], [rhs])
    c.at_most_k([A3[x][y][z] for x in range(5) for y in range(5) for z in range(64)], cap)
    drat = f"/tmp/w148_s3_{tag}.drat"
    t0 = time.time()
    st = solve_and_certify(c, f"S3_PB {tag} hwA3<={cap}", drat_out=drat, tlim=60)
    dt = time.time() - t0
    if os.path.exists(drat): os.remove(drat)
    print(f"  [S3 PB DRAT] {tag} hw(ΔA_3)<={cap}: {st} in {dt:.2f}s!", flush=True)
    return {"kind": "s3_pb", "tag": tag, "spec": spec, "cap": cap, "status": st, "sec": round(dt, 2)}

if __name__ == "__main__":
    b3_tasks = [
        ("all16_W8",  list(range(16)), 8),
        ("r0diag8_W16", [8,9,10,11,12,13,14,15], 16),
        ("r0diag_mx4_W20", [8,10,12,14], 20),
        ("r0col_my4_W16",  [1,3,5,7], 16),
    ]
    s3_tasks = [
        ("G1_5row_hw128", "1,1,0;1,3,0;2,0,48;2,4,48;3,1,53;3,4,53", 128),
        ("G2_cyc0_hw256", "2,0,0;2,4,0;3,0,34;3,3,34;4,3,47;4,4,47", 256),
        ("G3_6row_hw256", "2,0,0;2,4,0;3,1,12;3,3,12;4,1,47;4,4,47", 256),
    ]
    with ProcessPoolExecutor(max_workers=7) as ex:
        f_b3 = [ex.submit(cert_b3, t) for t in b3_tasks]
        f_s3 = [ex.submit(cert_s3_pullback, t) for t in s3_tasks]
        res = [f.result() for f in f_b3] + [f.result() for f in f_s3]
    json.dump(res, open("wave148_DRAT_RESULTS.json", "w"), indent=2)
    print(f"WAVE148_DRAT_ALL: {sum(1 for r in res if r['status']=='UNSAT')}/{len(res)} s VERIFIED!", flush=True)
