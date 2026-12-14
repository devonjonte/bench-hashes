import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave97b_BLAKE3_2R_G4G6_EXACT_HW0_HUNT import CNF32, G, M32
from wave87b_REAL_FIXED_IV_2R_BLAKE3_COMPACT_STRIKE import IV, PERM, ror32, g_py, b3_round_py, perm_m
from wave87d_2R_REAL_IV_BLAKE3_CLOSED_FORM_300M_SWEEP import connect_r0_real_iv

# PART 1: EXACT EXISTENCE & MIN-HW OF Δc3 = Δc11 = 0 ACROSS ALL 32 SINGLE-BIT d = 2^b (b=0..31)!!
def check_c3c11_d(args):
    b, k_bound, tlim = args
    d_val = 1 << b
    cnf = CNF32()
    a, bb, c, d, mx, my = [cnf.new_w() for _ in range(6)]
    mxp = cnf.add_w(mx, cnf.const_w(d_val))
    a1, b1, c1, d1 = cnf.G_cnf(a, bb, c, d, mx, my)
    a2, b2, c2, d2 = cnf.G_cnf(a, bb, c, d, mxp, my)
    cnf.eq_w(a1, a2)
    cnf.eq_w(c1, c2)
    if k_bound < 64:
        db = cnf.xor_w(b1, b2); dd = cnf.xor_w(d1, d2)
        cnf.at_most(db + dd, k_bound)
    fn = f"/tmp/w103o_b{b}_k{k_bound}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tlim}", fn], capture_output=True, text=True)
    st = {10:"SAT", 20:"UNSAT"}.get(r.returncode, "TO")
    dt = time.time() - t0
    pl = None
    if st == "SAT":
        vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        def gw(ws): return sum((1<<i) for i in range(32) if ws[i] in vals)
        va,vb,vc,vd,vmx,vmy = gw(a),gw(bb),gw(c),gw(d),gw(mx),gw(my)
        o1 = G(va,vb,vc,vd,vmx,vmy); o2 = G(va,vb,vc,vd,(vmx+d_val)&M32,vmy)
        assert o1[0]==o2[0] and o1[2]==o2[2]
        pl = (va,vb,vc,vd,vmx,vmy, o1[1]^o2[1], o1[3]^o2[3], (o1[1]^o2[1]).bit_count(), (o1[3]^o2[3]).bit_count())
    return (b, k_bound, st, dt, pl)

if __name__ == "__main__":
    print("=== PART 1: ALL 32 SINGLE-BIT d = 2^b (b=0..31) EXISTENCE OF Δc3 = Δc11 = 0 IN BLAKE3 G ===", flush=True)
    with ProcessPoolExecutor(max_workers=32) as ex:
        futs = [ex.submit(check_c3c11_d, (b, 64, 15)) for b in range(32)]
        res = sorted([f.result() for f in as_completed(futs)])
    sat_bs = []
    for b, _, st, dt, pl in res:
        if st == "SAT":
            sat_bs.append(b)
            va,vb,vc,vd,vmx,vmy,dc7,dc15,h7,h15 = pl
            print(f"  b={b:2d} (d=0x{1<<b:08x}): SAT in {dt:.3f}s | dc7=0x{dc7:08x}(hw={h7:2d}) dc15=0x{dc15:08x}(hw={h15:2d}) sum={h7+h15}", flush=True)
        else:
            print(f"  b={b:2d} (d=0x{1<<b:08x}): {st:5s} in {dt:.3f}s", flush=True)
    print(f"TOTAL SAT single-bit d = 2^b for Δc3 = Δc11 = 0: {len(sat_bs)}/32 -> b in {sat_bs}!", flush=True)

    # Also find exact min hw(dc7)+hw(dc15) for b=0 (d=1) across k in [20, 24, 28, 32, 36, 40, 44, 48, 52]!
    print("\n=== PART 2: EXACT MIN hw(Δc7)+hw(Δc15) FOR d = 1 (62v63B) Δc3 = Δc11 = 0 ===", flush=True)
    with ProcessPoolExecutor(max_workers=16) as ex:
        futs = [ex.submit(check_c3c11_d, (0, k, 20)) for k in [18,20,22,24,26,28,30,32,36,40,44,48,52]]
        res2 = sorted([f.result() for f in as_completed(futs)], key=lambda x: x[1])
    for _, k, st, dt, pl in res2:
        extra = f" | dc7=0x{pl[6]:08x}({pl[8]}) dc15=0x{pl[7]:08x}({pl[9]})" if pl else ""
        print(f"  d=1 k={k:2d}: {st:5s} in {dt:.2f}s{extra}", flush=True)
