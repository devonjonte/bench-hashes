#!/usr/bin/env python3
"""1,000-key concrete Z3 audit (ProcessPoolExecutor, zero thread races!) + C1/C2 exact R0 trail check."""
import concurrent.futures, os, random, sys, time
import z3

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp3_drat_xu_clustering as e3

IV32 = e3.IV32
SOLVER = "/home/devon/arx-sat-bin/kissat"

def rotr_bv(x, r): return z3.RotateRight(x, r)

def r0_concrete(key_vals, m_vars, addr_vals, blen):
    s = [z3.BitVecVal(k, 32) for k in key_vals] + [
        z3.BitVecVal(IV32[0], 32), z3.BitVecVal(IV32[1], 32),
        z3.BitVecVal(IV32[2], 32), z3.BitVecVal(IV32[3], 32),
        z3.BitVecVal(0, 32), z3.BitVecVal(0, 32),
        z3.BitVecVal(blen, 32), z3.BitVecVal(27, 32),
    ]
    if blen == 24:
        m = list(m_vars) + [z3.BitVecVal(addr_vals[0], 32), z3.BitVecVal(addr_vals[1], 32)] + [z3.BitVecVal(0, 32)] * 10
    else:
        m = list(m_vars) + [z3.BitVecVal(addr_vals[0], 32), z3.BitVecVal(addr_vals[1], 32)] + [z3.BitVecVal(0, 32)] * 6
    def G(a, b, c, d, mx, my):
        s[a] = s[a] + s[b] + mx
        s[d] = rotr_bv(s[d] ^ s[a], 16)
        s[c] = s[c] + s[d]
        s[b] = rotr_bv(s[b] ^ s[c], 12)
        s[a] = s[a] + s[b] + my
        s[d] = rotr_bv(s[d] ^ s[a], 8)
        s[c] = s[c] + s[d]
        s[b] = rotr_bv(s[b] ^ s[c], 7)
    G(0, 4,  8, 12, m[0], m[1]); G(1, 5,  9, 13, m[2], m[3])
    G(2, 6, 10, 14, m[4], m[5]); G(3, 7, 11, 15, m[6], m[7])
    G(0, 5, 10, 15, m[8],  m[9]); G(1, 6, 11, 12, m[10], m[11])
    G(2, 7,  8, 13, m[12], m[13]); G(3, 4,  9, 14, m[14], m[15])
    return s

def worker_c1(args):
    k_idx, dm_opt, ds_opt = args
    rng = random.Random(20261210 + k_idx)
    key = [rng.getrandbits(32) for _ in range(8)]
    addr = [rng.getrandbits(32) & 0xFFFFFFF0, (rng.getrandbits(32) & 0x000FFFFF) | 0x67900000]
    out = []
    for step in (0, 1, 2):
        sol = z3.Solver()
        sol.set("timeout", 15000)
        m1 = [z3.BitVec(f"m_{j}", 32) for j in range(4)]
        m2 = [m1[j] ^ z3.BitVecVal(dm_opt[j], 32) for j in range(4)]
        s1 = r0_concrete(key, m1, [addr[0] | step, addr[1]], 24)
        s2 = r0_concrete(key, m2, [addr[0] | step, addr[1]], 24)
        for i in range(16):
            sol.add((s1[i] ^ s2[i]) == z3.BitVecVal(ds_opt[i], 32))
        r = sol.check()
        out.append("sat" if r == z3.sat else ("unsat" if r == z3.unsat else "unk"))
    return tuple(out)

def worker_c2(args):
    k_idx, dm_opt, ds_opt = args
    rng = random.Random(90261210 + k_idx)
    key = [rng.getrandbits(32) for _ in range(8)]
    addr = [rng.getrandbits(32), (rng.getrandbits(32) & 0x000FFFFF) | 0x67600000]
    sol = z3.Solver()
    sol.set("timeout", 15000)
    m1 = [z3.BitVec(f"m_{j}", 32) for j in range(8)]
    m2 = [m1[j] ^ z3.BitVecVal(dm_opt[j], 32) for j in range(8)]
    s1 = r0_concrete(key, m1, addr, 40)
    s2 = r0_concrete(key, m2, addr, 40)
    for i in range(16):
        sol.add((s1[i] ^ s2[i]) == z3.BitVecVal(ds_opt[i], 32))
    r = sol.check()
    return "sat" if r == z3.sat else ("unsat" if r == z3.unsat else "unk")

if __name__ == "__main__":
    # 1. C1 optimal w=25 differential
    cnf1, st1, msg1, _ = e3.build_exact_diff_cnf([0,1,2,3], [4,5], 0, 2, 25)
    st, _, mod1, _, _ = e3.solve_with_drat(cnf1, SOLVER, "", verify_drat=False, timeout_s=30)
    assert st == "SAT"
    dm1 = [sum((1<<b) for b in range(32) if msg1[j][b] in mod1) for j in range(16)]
    ds1 = [sum((1<<b) for b in range(32) if st1[i][b] in mod1) for i in range(16)]
    print(f"C1 R0 optimal (w=25): dm={[hex(x) for x in dm1[:4]]}")
    t0 = time.time()
    with concurrent.futures.ProcessPoolExecutor(max_workers=32) as ex:
        res1 = list(ex.map(worker_c1, [(k, dm1, ds1) for k in range(1000)]))
    dt = time.time() - t0
    s0 = sum(1 for r in res1 if r[0] == "sat")
    u0 = sum(1 for r in res1 if r[0] == "unsat")
    all3 = sum(1 for r in res1 if r == ("sat","sat","sat"))
    none3 = sum(1 for r in res1 if r == ("unsat","unsat","unsat"))
    flips = sum(1 for r in res1 if "sat" in r and "unsat" in r)
    print(f"  1,000-key C1 exact Z3 ({dt:.1f}s): s=0 SAT={s0}/1000 ({s0/10:.1f}%), UNSAT={u0}/1000, ALL3={all3}, NONE3={none3}, FLIPS_in_w4={flips}/1000 ({flips/10:.1f}%)")

    # 2. C2 optimal w=23 fixed_c-relaxed differential (check if real or phantom under concrete addr_8!)
    cnf2, st2, msg2, _ = e3.build_exact_diff_cnf(list(range(8)), [8,9], 0, 2, 23)
    st, _, mod2, _, _ = e3.solve_with_drat(cnf2, SOLVER, "", verify_drat=False, timeout_s=30)
    assert st == "SAT"
    dm2 = [sum((1<<b) for b in range(32) if msg2[j][b] in mod2) for j in range(16)]
    ds2 = [sum((1<<b) for b in range(32) if st2[i][b] in mod2) for i in range(16)]
    print(f"C2 R0 fixed_c-relaxed (w=23): dm={[hex(x) for x in dm2[:8]]}")
    t0 = time.time()
    with concurrent.futures.ProcessPoolExecutor(max_workers=32) as ex:
        res2 = list(ex.map(worker_c2, [(k, dm2, ds2) for k in range(1000)]))
    dt = time.time() - t0
    print(f"  1,000-key C2 w=23 exact Z3 ({dt:.1f}s): SAT={res2.count('sat')}/1000, UNSAT={res2.count('unsat')}/1000, UNK={res2.count('unk')}/1000")
