import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave97b_BLAKE3_2R_G4G6_EXACT_HW0_HUNT import CNF32, G, M32

sol = json.load(open("/home/devon/overnight_bt/wave97b_G4G6_HW0_SOL.json"))
oA, oB = sol["g3_o1"], sol["g3_o2"]
print(f"Wave 97B G_3 solution used in 224/256 record: dc7=0x{oA[1]^oB[1]:08x} (hw={(oA[1]^oB[1]).bit_count()}), dc15=0x{oA[3]^oB[3]:08x} (hw={(oA[3]^oB[3]).bit_count()}), SUM={((oA[1]^oB[1]).bit_count() + (oA[3]^oB[3]).bit_count())}!", flush=True)

# 1. FIND GLOBAL MINIMUM hw(dc7) + hw(dc15) (AND min hw(dc7) / min hw(dc15) / min G_4+G_6 output hw!)
#    for Δc3 = Δc11 = 0 across d_val in {1 (62v63B), 2 (60v62B), 4 (56v60B), 8 (48v56B), 16 (32v48B)}!
#    Wait: for R0_Col G_2 to cancel Δlen = d with Δm4 = +d, Δm5 = -d:
#    Check: lenA ^ lenB = d (e.g., lenA=62,lenB=63 -> d=1; lenA=60,lenB=62 -> d=2; lenA=56,lenB=60 -> d=4; lenA=48,lenB=56 -> d=8; lenA=32,lenB=48 -> d=16; lenA=0,lenB=32 -> d=32)!
#    In G_2(a, b, c, d; m4, m5): a1 = a + b + m4; if (a1 & d) == 0, then a1' = a1 + d == a1 ^ d -> d' ^ a1' == (lenA^d)^(a1^d) == lenA ^ a1 -> EXACT R0_Col CANCELLATION for EVERY power-of-2 d!!
def solve_min_g3_c3c11(args):
    d_val, k_bound, tlim = args
    cnf = CNF32()
    a, b, c, d, mx, my = [cnf.new_w() for _ in range(6)]
    mxp = cnf.add_w(mx, cnf.const_w(d_val))
    a1, b1, c1, d1 = cnf.G_cnf(a, b, c, d, mx, my)
    a2, b2, c2, d2 = cnf.G_cnf(a, b, c, d, mxp, my)
    cnf.eq_w(a1, a2) # Δc3 == 0
    cnf.eq_w(c1, c2) # Δc11 == 0
    db = cnf.xor_w(b1, b2) # Δc7
    dd = cnf.xor_w(d1, d2) # Δc15
    cnf.at_most(db + dd, k_bound)
    fn = f"/tmp/w103n_g3_d{d_val}_k{k_bound}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tlim}", fn], capture_output=True, text=True)
    st = {10:"SAT", 20:"UNSAT"}.get(r.returncode, "TO")
    dt = time.time() - t0
    if st != "SAT": return (d_val, k_bound, st, dt, None)
    vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
    def gw(ws): return sum((1<<i) for i in range(32) if ws[i] in vals)
    va,vb,vc,vd,vmx,vmy = gw(a),gw(b),gw(c),gw(d),gw(mx),gw(my)
    o1 = G(va,vb,vc,vd,vmx,vmy)
    o2 = G(va,vb,vc,vd,(vmx+d_val)&M32,vmy)
    assert o1[0]==o2[0] and o1[2]==o2[2]
    hw7 = (o1[1]^o2[1]).bit_count(); hw15 = (o1[3]^o2[3]).bit_count()
    return (d_val, k_bound, "SAT", dt, (va,vb,vc,vd,vmx,vmy, o1, o2, hw7, hw15))

if __name__ == "__main__":
    print("\n=== SCANNING EXACT MIN hw(Δc7) + hw(Δc15) FOR Δc3 = Δc11 = 0 ACROSS POWER-OF-2 d_val ===", flush=True)
    jobs = [(d, k, 20) for d in [1, 2, 4, 8, 16, 32] for k in [4, 6, 8, 10, 12, 14, 16]]
    res = {}
    with ProcessPoolExecutor(max_workers=42) as ex:
        for fut in as_completed([ex.submit(solve_min_g3_c3c11, j) for j in jobs]):
            d, k, st, dt, pl = fut.result()
            res[(d, k)] = (st, dt, pl)
    for d in [1, 2, 4, 8, 16, 32]:
        row = " ".join(f"k={k}:{res[(d,k)][0]}({res[(d,k)][1]:.1f}s)" for k in [4,6,8,10,12,14,16])
        print(f"  d={d:2d}: {row}", flush=True)
        best = min((k for k in [4,6,8,10,12,14,16] if res[(d,k)][0]=="SAT"), default=None)
        if best is not None:
            va,vb,vc,vd,vmx,vmy,o1,o2,hw7,hw15 = res[(d,best)][2]
            print(f"        BEST d={d}: hw7={hw7} (0x{o1[1]^o2[1]:08x}), hw15={hw15} (0x{o1[3]^o2[3]:08x}), SUM={hw7+hw15}!", flush=True)
            json.dump({"d_val":d, "k":best, "g3_in":[va,vb,vc,vd,vmx,vmy], "o1":list(o1), "o2":list(o2),
                       "dc7":o1[1]^o2[1], "dc15":o1[3]^o2[3], "hw7":hw7, "hw15":hw15},
                      open(f"/home/devon/overnight_bt/wave103n_g3_best_d{d}.json", "w"), indent=2)
