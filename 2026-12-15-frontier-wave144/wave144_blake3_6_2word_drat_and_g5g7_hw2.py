import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify, read_vec
from blake3_arx_sat import run_sat, _g_cnf

def cert_pair(ws):
    tag = "_".join(map(str, ws))
    drat = f"/tmp/w144_b3_2w_{tag}_w32.drat"
    t0 = time.time()
    st = run_sat("blake3", 6, "fixed", "folded", set(ws), False, True, 32, drat_out=drat, tlim=60)
    dt = time.time() - t0
    if os.path.exists(drat): os.remove(drat)
    print(f"  DONE 2-word m{ws} UNRESTRICTED W<=32: {st} in {dt:.2f}s (incl. drat-trim!)", flush=True)
    return {"words": ws, "status": st, "sec": round(dt, 2)}

def decode_g5g7_hw2():
    cnf = CNF()
    c1,c6,c11,c12,m12,m5 = [cnf.vec(32) for _ in range(6)]
    c3,c4,c9,c14,m15,m8  = [cnf.vec(32) for _ in range(6)]
    g5_a = _g_cnf(cnf, c1, c6, c11, c12, m12, m5)
    g5_b = _g_cnf(cnf, c1, c6, cnf.add_const(c11, 0x00100001), c12, m12, cnf.add_const(m5, (-16) & 0xFFFFFFFF))
    g7_a = _g_cnf(cnf, c3, c4, c9, c14, m15, m8)
    g7_b = _g_cnf(cnf, cnf.add_const(c3, (-0x00100001) & 0xFFFFFFFF), c4, c9, c14, m15, m8)
    folds = []
    for x1, x2, y1, y2 in [
        (g5_a[0], g7_a[2], g5_b[0], g7_b[2]),
        (g7_a[0], g5_a[2], g7_b[0], g5_b[2]),
        (g7_a[1], g5_a[3], g7_b[1], g5_b[3]),
        (g5_a[1], g7_a[3], g5_b[1], g7_b[3]),
    ]:
        folds.extend(cnf.xor_vec(cnf.xor_vec(x1, x2), cnf.xor_vec(y1, y2)))
    cnf.at_most_k(folds, 2)
    st, vals, dt = solve_and_certify(cnf, "decode G5xG7 hw<=2", tlim=80, return_model=True)
    assert st == "SAT" and vals is not None
    w = {nm: read_vec(v, vals) for nm, v in [
        ("c1",c1),("c6",c6),("c11",c11),("c12",c12),("m12",m12),("m5",m5),
        ("c3",c3),("c4",c4),("c9",c9),("c14",c14),("m15",m15),("m8",m8)
    ]}
    # Independently verify in pure Python!
    M = 0xFFFFFFFF; ror = lambda x, n: ((x >> n) | (x << (32 - n))) & M
    def g(a, b, c, d, mx, my):
        a=(a+b+mx)&M; d=ror(d^a,16); c=(c+d)&M; b=ror(b^c,12)
        a=(a+b+my)&M; d=ror(d^a,8);  c=(c+d)&M; b=ror(b^c,7)
        return a, b, c, d
    o5a = g(w["c1"],w["c6"],w["c11"],w["c12"],w["m12"],w["m5"])
    o5b = g(w["c1"],w["c6"],(w["c11"]+0x00100001)&M,w["c12"],w["m12"],(w["m5"]-16)&M)
    o7a = g(w["c3"],w["c4"],w["c9"],w["c14"],w["m15"],w["m8"])
    o7b = g((w["c3"]-0x00100001)&M,w["c4"],w["c9"],w["c14"],w["m15"],w["m8"])
    df = [(o5a[0]^o7a[2])^(o5b[0]^o7b[2]), (o7a[0]^o5a[2])^(o7b[0]^o5b[2]),
          (o7a[1]^o5a[3])^(o7b[1]^o5b[3]), (o5a[1]^o7a[3])^(o5b[1]^o7b[3])]
    hw = sum(x.bit_count() for x in df)
    assert hw <= 2, f"Expected hw<=2, got {hw}"
    print(f"  DECODED & VERIFIED G5xG7 hw={hw} WITNESS: { {k: f'{v:#010x}' for k,v in w.items()} }", flush=True)
    print(f"  Folded diffs = {[f'{x:#010x}' for x in df]} (total hw = {hw}!!)", flush=True)
    return {"witness": w, "diffs": df, "hw": hw}

if __name__ == "__main__":
    pairs = [[9,11],[9,13],[9,15],[11,13],[11,15],[13,15]]
    with ProcessPoolExecutor(max_workers=7) as ex:
        futs = [ex.submit(cert_pair, p) for p in pairs]
        fw = ex.submit(decode_g5g7_hw2)
        res_p = [f.result() for f in futs]
        res_w = fw.result()
    json.dump({"pairs": res_p, "g5g7_hw2": res_w}, open("wave144_RESULTS.json", "w"), indent=2)
    print(f"WAVE144_REMOTE_DONE: {sum(1 for r in res_p if r['status']=='UNSAT')}/6 2-word drat-trim s VERIFIED + hw={res_w['hw']} witness!", flush=True)
