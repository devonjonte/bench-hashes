import sys, os, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify, read_vec
from blake3_arx_sat import run_sat, _g_cnf

def decode_hw1():
    cnf = CNF()
    c1,c6,c11,c12,m12,m5 = [cnf.vec(32) for _ in range(6)]
    c3,c4,c9,c14,m15,m8  = [cnf.vec(32) for _ in range(6)]
    g5_a = _g_cnf(cnf, c1, c6, c11, c12, m12, m5)
    g5_b = _g_cnf(cnf, c1, c6, cnf.add_const(c11, 0x00100001), c12, m12, cnf.add_const(m5, (-16) & 0xFFFFFFFF))
    g7_a = _g_cnf(cnf, c3, c4, c9, c14, m15, m8)
    g7_b = _g_cnf(cnf, cnf.add_const(c3, (-0x00100001) & 0xFFFFFFFF), c4, c9, c14, m15, m8)
    folds = []
    for x1, x2, y1, y2 in [
        (g5_a[0], g7_a[2], g5_b[0], g7_b[2]), (g7_a[0], g5_a[2], g7_b[0], g5_b[2]),
        (g7_a[1], g5_a[3], g7_b[1], g5_b[3]), (g5_a[1], g7_a[3], g5_b[1], g7_b[3]),
    ]:
        folds.extend(cnf.xor_vec(cnf.xor_vec(x1, x2), cnf.xor_vec(y1, y2)))
    cnf.at_most_k(folds, 1)
    st, vals, dt = solve_and_certify(cnf, "decode G5xG7 hw<=1 s=4", tlim=120, seed=4, return_model=True)
    assert st == "SAT" and vals is not None
    w = {nm: read_vec(v, vals) for nm, v in [
        ("c1",c1),("c6",c6),("c11",c11),("c12",c12),("m12",m12),("m5",m5),
        ("c3",c3),("c4",c4),("c9",c9),("c14",c14),("m15",m15),("m8",m8)
    ]}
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
    assert hw == 1, f"Expected hw==1, got {hw}"
    print(f"  !!! VERIFIED EXACT-FLOOR G5xG7 hw=1 (255/256!!) WITNESS: { {k: f'{v:#010x}' for k,v in w.items()} }", flush=True)
    print(f"  Folded diffs = {[f'{x:#010x}' for x in df]} (EXACT FLOOR hw = 1!!)", flush=True)
    return {"witness": w, "diffs": df, "hw": hw, "sec": round(dt, 2)}

def cert_4w():
    out = []
    for ws, mw in [([9,11,13,15], 20), ([9,11,13,15], 24), ([9,11,13], 24), ([9,11,15], 24), ([9,13,15], 24), ([11,13,15], 24)]:
        tag = "_".join(map(str, ws))
        drat = f"/tmp/w145_b3_{tag}_w{mw}.drat"
        t0 = time.time()
        st = run_sat("blake3", 6, "fixed", "folded", set(ws), False, True, mw, drat_out=drat, tlim=60)
        dt = time.time() - t0
        if os.path.exists(drat): os.remove(drat)
        print(f"  DRAT-TRIM m{ws} W<={mw}: {st} in {dt:.2f}s!", flush=True)
        out.append({"words": ws, "max_w": mw, "status": st, "sec": round(dt, 2)})
    return out

if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=2) as ex:
        f1 = ex.submit(decode_hw1)
        f2 = ex.submit(cert_4w)
        r1, r2 = f1.result(), f2.result()
    json.dump({"g5g7_hw1": r1, "multi_drat": r2}, open("wave145c2_RESULTS.json", "w"), indent=2)
    print("WAVE145C2_DONE", flush=True)
