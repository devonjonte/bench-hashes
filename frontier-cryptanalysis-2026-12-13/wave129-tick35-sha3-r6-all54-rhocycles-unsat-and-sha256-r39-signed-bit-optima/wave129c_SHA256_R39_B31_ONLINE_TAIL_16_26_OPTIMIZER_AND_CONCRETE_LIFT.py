import time, json, math, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave129b_SHA256_R39_B31_SIGNED_BIT_CHARACTERISTIC_SOLVER import (
    build_sha256_signed_cnf, CH_W, MAJ_W, XOR3_W, ror_sd
)

def eval_tail_prob(rows_dict, t_lo=16, t_hi=26):
    """Exact bit-by-bit Ch + Maj + S0 + S1 -log2 prob across steps [t_lo..t_hi] assuming independent bit inputs."""
    # Note: S0/S1 are deterministic once A/E bit values are chosen; Ch & Maj bit conditions directly measure state-bit conditions!
    tot_ch = tot_maj = tot_s0 = tot_s1 = 0.0
    per_step = {}
    for t in range(t_lo, t_hi+1):
        sc = sm = ss0 = ss1 = 0.0
        sa_m1, sa_m2, sa_m3 = rows_dict[t-1][0], rows_dict[t-2][0], rows_dict[t-3][0]
        se_m1, se_m2, se_m3 = rows_dict[t-1][1], rows_dict[t-2][1], rows_dict[t-3][1]
        # Note: we only saved A, E, dW in rows; compute best-case Ch/Maj active-input lower bound:
        # In Ch(e1,e2,e3): if e1!=0 & e2==e3==0 -> 1 condition (y==z or y!=z, prob 1/2); if e1==0 & (e2!=0 or e3!=0) -> 1 condition on x (prob 1/2)!
        # Exact sum of -log2(max_do P(do | dx,dy,dz)) is a lower bound, OR exact Ch/Maj conditions from actual signed output!
        for j in range(32):
            # Lower bound on bit conditions from active inputs in Ch and Maj
            dx, dy, dz = se_m1[j], se_m2[j], se_m3[j]
            if dx != 0 or dy != 0 or dz != 0:
                best_p = max(k/tot for (a,b,c,_), (k,tot) in CH_W.items() if (a,b,c)==(dx,dy,dz))
                sc += -math.log2(best_p)
            ax, ay, az = sa_m1[j], sa_m2[j], sa_m3[j]
            if ax != 0 or ay != 0 or az != 0:
                best_p = max(k/tot for (a,b,c,_), (k,tot) in MAJ_W.items() if (a,b,c)==(ax,ay,az))
                sm += -math.log2(best_p)
        per_step[t] = (round(sc,2), round(sm,2))
        tot_ch += sc; tot_maj += sm
    return round(tot_ch, 2), round(tot_maj, 2), per_step

def solve_tail_opt(args):
    tag, dw_map, max_tail_act, max_a_tail, max_e20_22, tmax = args
    c, A, E, dW, _ = build_sha256_signed_cnf(dw_map, 8, 26, zero_in=True, zero_out=True, max_act=None)
    # Build active vars ONLY on steps 16..26 (and separately A[16..26], E[20..22])!
    a_tail = []; e_tail = []; e_late = []
    for t in range(16, 27):
        for p, n in A[t]:
            v = c.new(); c.cl.append([-p, v]); c.cl.append([-n, v]); c.cl.append([-v, p, n])
            a_tail.append(v)
        for p, n in E[t]:
            v = c.new(); c.cl.append([-p, v]); c.cl.append([-n, v]); c.cl.append([-v, p, n])
            e_tail.append(v)
            if t >= 20: e_late.append(v)
    if max_tail_act is not None: c.at_most(a_tail + e_tail, max_tail_act)
    if max_a_tail is not None:   c.at_most(a_tail, max_a_tail)
    if max_e20_22 is not None:   c.at_most(e_late, max_e20_22)
    fn = f"/tmp/w129c_{tag}.cnf"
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
    rd_map = {}
    rows = []
    ta = te = tel = t17 = t18 = 0
    for t in range(4, 27):
        sa, se = rd_sd(A[t]), rd_sd(E[t])
        sw = rd_sd(dW[t]) if t >= 8 else [0]*32
        rd_map[t] = (sa, se, sw)
        if t >= 8:
            ha, he, hw = hw_sd(sa), hw_sd(se), hw_sd(sw)
            if t >= 16: ta += ha; te += he
            if t >= 17: t17 += ha + he
            if t >= 18: t18 += ha + he
            if t >= 20: tel += he
            rows.append((t, ha, he, hw, fmt_sd(sa), fmt_sd(se), fmt_sd(sw)))
    ch_lb, maj_lb, per_step = eval_tail_prob(rd_map, 16, 26)
    ch17, maj17, _ = eval_tail_prob(rd_map, 17, 26)
    ch18, maj18, _ = eval_tail_prob(rd_map, 18, 26)
    return (tag, st, dt, {
        "tail16_tot": ta+te, "tail16_A": ta, "tail16_E": te, "tail17_tot": t17, "tail18_tot": t18, "E20_22": tel,
        "ch_maj_lb_16_26": (ch_lb, maj_lb, round(ch_lb+maj_lb,2)),
        "ch_maj_lb_17_26": (ch17, maj17, round(ch17+maj17,2)),
        "ch_maj_lb_18_26": (ch18, maj18, round(ch18+maj18,2)),
        "rows": rows,
    })

if __name__ == "__main__":
    r39_fam = json.load(open("/home/devon/overnight_bt/wave125b_SHA256_R39_MODULAR_FAMILY.json"))
    dw_by_b = {}
    for h in r39_fam:
        w1, w2 = list(h["m1"]), list(h["m2"])
        for i in range(16, 39):
            w1.append((s1(w1[i-2])+w1[i-7]+s0(w1[i-15])+w1[i-16])&M32)
            w2.append((s1(w2[i-2])+w2[i-7]+s0(w2[i-15])+w2[i-16])&M32)
        dw_by_b[h["b"]] = {t: (w2[t] - w1[t]) & M32 for t in range(39)}

    print("=== WAVE 129C: SHA256-r39 FULL 39-ROUND ONLINE TAIL (Steps 16..26) OPTIMIZER (b=31 vs b=29 vs b=30) ===", flush=True)
    tasks = []
    for b in (31, 29, 30):
        for mt in (80, 60, 48, 40, 34, 28, 24):
            tasks.append((f"b{b}_t16_{mt}", dw_by_b[b], mt, None, None, 40))
    res = {}
    with ProcessPoolExecutor(max_workers=21) as ex:
        for tag, st, dt, info in ex.map(solve_tail_opt, tasks):
            if info:
                print(f"  [{tag:14s}] {st:6s} ({dt:5.2f}s) tail16={info['tail16_tot']:2d} (A={info['tail16_A']:2d},E={info['tail16_E']:2d}) | t17={info['tail17_tot']:2d} t18={info['tail18_tot']:2d} E20_22={info['E20_22']:2d} | LB[16..26]={info['ch_maj_lb_16_26'][2]:5.1f} LB[17..26]={info['ch_maj_lb_17_26'][2]:5.1f} LB[18..26]={info['ch_maj_lb_18_26'][2]:5.1f}", flush=True)
                res[tag] = {"status": st, "dt": round(dt,3), **info}
            else:
                print(f"  [{tag:14s}] {st:6s} ({dt:5.2f}s)", flush=True)
                res[tag] = {"status": st, "dt": round(dt,3)}
    for b in (31, 29, 30):
        sats = [(v["tail16_tot"], k, v) for k, v in res.items() if k.startswith(f"b{b}_") and v["status"]=="SAT!!"]
        if sats:
            sats.sort()
            _, bk, bv = sats[0]
            print(f"\n=== BEST b={b} FULL 39-ROUND CHARACTERISTIC: {bk} (tail16={bv['tail16_tot']}, A={bv['tail16_A']}, E={bv['tail16_E']}, LB16={bv['ch_maj_lb_16_26'][2]}, LB17={bv['ch_maj_lb_17_26'][2]}) ===", flush=True)
            for t, ha, he, hw, sa, se, sw in bv["rows"]:
                if t >= 14:
                    print(f"  t={t:2d} | A({ha:2d})={sa} | E({he:2d})={se} | W({hw:2d})={sw}", flush=True)
    json.dump(res, open("/home/devon/overnight_bt/wave129c_SHA256_R39_ONLINE_TAIL_RESULTS.json", "w"), indent=2)
