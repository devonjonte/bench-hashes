import sys, os, re, json, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from sha3_w_inf_auditor import audit_a4_orbit, RHO

M64 = (1 << 64) - 1
rol64 = lambda v, s: ((v << s) | (v >> (64 - s))) & M64 if s else v

def kv_kills_pts(pts):
    K = [[0]*5 for _ in range(5)]
    for x, y, z in pts: K[x][y] ^= (1 << z)
    CK = [K[x][0]^K[x][1]^K[x][2]^K[x][3]^K[x][4] for x in range(5)]
    DK = [CK[(x-1)%5] ^ rol64(CK[(x+1)%5], 1) for x in range(5)]
    gbK = [[0]*5 for _ in range(5)]
    for x in range(5):
        for y in range(5): gbK[y][(2*x+3*y)%5] = rol64(K[x][y] ^ DK[x], RHO[x][y])
    V1 = [[gbK[(x+1)%5][y] | gbK[(x+2)%5][y] for y in range(5)] for x in range(5)]
    K1 = [[gbK[x][y] & (~V1[x][y] & M64) for y in range(5)] for x in range(5)]
    CV = [V1[x][0]|V1[x][1]|V1[x][2]|V1[x][3]|V1[x][4] for x in range(5)]
    CK1 = [K1[x][0]^K1[x][1]^K1[x][2]^K1[x][3]^K1[x][4] for x in range(5)]
    DV = [CV[(x-1)%5] | rol64(CV[(x+1)%5], 1) for x in range(5)]
    DK1 = [CK1[(x-1)%5] ^ rol64(CK1[(x+1)%5], 1) for x in range(5)]
    rv = [rol64(V1[x][x] | DV[x], RHO[x][x]) for x in range(5)]
    rk = [rol64(K1[x][x] ^ DK1[x], RHO[x][x]) for x in range(5)]
    f1 = [rk[i] & (~rv[i] & M64) for i in range(5)]
    f0 = [(~rk[i] & M64) & (~rv[i] & M64) for i in range(5)]
    return (((f1[0]|f1[1]|f1[2]|f1[3]) & f0[4]) | (f1[4] & ((f1[0] & f0[2]) | (f1[1] & f0[3])))) != 0

def scan_base(base_pts):
    bset = set(base_pts); surv = []
    for x in range(5):
        for y in range(5):
            for z in range(64):
                p = (x, y, z)
                if p in bset: continue
                pts5 = base_pts + [p]
                if not kv_kills_pts(pts5): surv.append(pts5)
    return surv

def check_sat(pts5):
    spec = ";".join(f"{x},{y},{z}" for x,y,z in pts5)
    st = audit_a4_orbit(spec, tlim=10)
    return (spec, st)

if __name__ == "__main__":
    t0 = time.time()
    bases = []
    for ln in open("wave143b3_all50_raw.txt"):
        m = re.search(r"SURV #\s*\d+:\s*(.+)", ln)
        if m:
            pts = [tuple(map(int, p.split(","))) for p in m.group(1).strip().replace("(","").replace(")","").split(";")]
            bases.append(pts)
    with ProcessPoolExecutor(max_workers=50) as ex:
        chunks = list(ex.map(scan_base, bases))
    surv5 = []
    seen = set()
    for ch_ in chunks:
        for pts5 in ch_:
            key = tuple(sorted(pts5))
            if key not in seen: seen.add(key); surv5.append(list(key))
    print(f"[hw(ΔA_4)=5 NEIGHBOR SCAN (79,800 orbits, {time.time()-t0:.2f}s)] KV-survivors = {len(surv5)}!", flush=True)
    if surv5:
        with ProcessPoolExecutor(max_workers=min(50, len(surv5))) as ex:
            res = list(ex.map(check_sat, surv5[:200]))
        sats = [r for r in res if r[1] == "SAT"]
        unsats = [r for r in res if r[1] == "UNSAT"]
        print(f"  Exact W=inf Kissat on first {min(200,len(surv5))} hw=5 survivors: SAT={len(sats)}, UNSAT={len(unsats)}", flush=True)
        for s in sats[:10]: print("  >>> FOUND hw(ΔA_4)=5 W=inf SAT!!", s, flush=True)
        json.dump({"n_kv_surv5": len(surv5), "tested": min(200, len(surv5)), "sat_cnt": len(sats), "sats": sats[:20]},
                  open("wave143b5_HW5_RESULTS.json", "w"), indent=2)
