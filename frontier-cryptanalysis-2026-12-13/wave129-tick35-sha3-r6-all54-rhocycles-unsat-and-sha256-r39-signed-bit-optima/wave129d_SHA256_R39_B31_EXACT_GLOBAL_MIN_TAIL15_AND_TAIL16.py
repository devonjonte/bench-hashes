import time, json, math, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave129b_SHA256_R39_B31_SIGNED_BIT_CHARACTERISTIC_SOLVER import build_sha256_signed_cnf, CH_W, MAJ_W

def solve_window_opt(args):
    tag, dw_map, w_start, max_act, tmax = args
    c, A, E, dW, _ = build_sha256_signed_cnf(dw_map, 8, 26, zero_in=True, zero_out=True, max_act=None)
    # Build active vars on steps [w_start..26]
    w_vars = []
    for t in range(w_start, 27):
        for W in (A[t], E[t]):
            for p, n in W:
                v = c.new(); c.cl.append([-p, v]); c.cl.append([-n, v]); c.cl.append([-v, p, n])
                w_vars.append(v)
    c.at_most(w_vars, max_act)
    fn = f"/tmp/w129d_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    if st != "SAT!!": return (tag, st, dt, None)
    vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
    def rd_sd(W): return [(1 if p in vals else (-1 if n in vals else 0)) for p, n in W]
    def hw_sd(sd): return sum(1 for x in sd if x != 0)
    def fmt_sd(sd): return "".join("+" if x==1 else ("-" if x==-1 else ".") for x in reversed(sd))
    rows = []; act_by_t = {}
    for t in range(8, 27):
        sa, se, sw = rd_sd(A[t]), rd_sd(E[t]), rd_sd(dW[t])
        ha, he, hw = hw_sd(sa), hw_sd(se), hw_sd(sw)
        act_by_t[t] = (ha, he)
        rows.append((t, ha, he, hw, fmt_sd(sa), fmt_sd(se), fmt_sd(sw)))
    s15 = sum(act_by_t[t][0]+act_by_t[t][1] for t in range(15, 27))
    s16 = sum(act_by_t[t][0]+act_by_t[t][1] for t in range(16, 27))
    s17 = sum(act_by_t[t][0]+act_by_t[t][1] for t in range(17, 27))
    s18 = sum(act_by_t[t][0]+act_by_t[t][1] for t in range(18, 27))
    return (tag, st, dt, {"s15": s15, "s16": s16, "s17": s17, "s18": s18, "rows": rows})

if __name__ == "__main__":
    r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
    dw_by_b = {}
    for h in r39_fam:
        w1, w2 = list(h["m1"]), list(h["m2"])
        for i in range(16, 39):
            w1.append((s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32)
            w2.append((s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32)
        dw_by_b[h["b"]] = {t: (w2[t] - w1[t]) & M32 for t in range(39)}

    print("=== WAVE 129D: EXACT MINIMUM ONLINE-TAIL ACTIVE BITS (tail16 [16..26] & tail15 [15..26]) FOR b=31 vs b=29 ===", flush=True)
    tasks = []
    for b in (31, 29):
        for m in (20, 18, 16, 14, 12, 10, 8):
            tasks.append((f"b{b}_w16_{m:02d}", dw_by_b[b], 16, m, 45))
        for m in (40, 32, 26, 22, 18, 15):
            tasks.append((f"b{b}_w15_{m:02d}", dw_by_b[b], 15, m, 45))
    res = {}
    with ProcessPoolExecutor(max_workers=26) as ex:
        for tag, st, dt, info in ex.map(solve_window_opt, tasks):
            if info:
                print(f"  [{tag:12s}] {st:6s} ({dt:5.2f}s) s15={info['s15']:2d} s16={info['s16']:2d} s17={info['s17']:2d} s18={info['s18']:2d}", flush=True)
                res[tag] = {"status": st, "dt": round(dt,3), **info}
            else:
                print(f"  [{tag:12s}] {st:6s} ({dt:5.2f}s)", flush=True)
                res[tag] = {"status": st, "dt": round(dt,3)}
    for grp, key in [("b31_w16", "s16"), ("b29_w16", "s16"), ("b31_w15", "s15"), ("b29_w15", "s15")]:
        sats = [(v[key], k, v) for k, v in res.items() if k.startswith(grp) and v["status"]=="SAT!!"]
        if sats:
            sats.sort()
            _, bk, bv = sats[0]
            print(f"\n=== BEST {grp}: {bk} (s15={bv['s15']}, s16={bv['s16']}, s17={bv['s17']}, s18={bv['s18']}) ===", flush=True)
            for t, ha, he, hw, sa, se, sw in bv["rows"]:
                if t >= 13:
                    print(f"  t={t:2d} | A({ha:2d})={sa} | E({he:2d})={se} | W({hw:2d})={sw}", flush=True)
    json.dump(res, open("/home/devon/overnight_bt/wave129d_SHA256_R39_GLOBAL_MIN_TAIL_RESULTS.json", "w"), indent=2)
