#!/usr/bin/env python3
"""100% SELF-CONTAINED Wave 62C (imports ONLY wave55b_lib & wave57b_CLEAN_R40_ALL8_SHIFTS which is guarded!)."""
from concurrent.futures import ProcessPoolExecutor
from wave55b_lib import CNF, run_kissat
from wave57b_CLEAN_R40_ALL8_SHIFTS import build_ms

def add_xlp_wallen(cnf, A, B, C, wvars):
    n = len(A)
    S = [cnf.var() for _ in range(n)]
    cnf.add(-S[n-1])
    for i in range(n):
        cnf.add(S[i], -A[i], B[i]); cnf.add(S[i], A[i], -B[i])
        cnf.add(S[i], -A[i], C[i]); cnf.add(S[i], A[i], -C[i])
        if i > 0:
            t1 = cnf.xor2(S[i], A[i]); t2 = cnf.xor2(B[i], C[i])
            cnf.eq(S[i-1], cnf.xor2(t1, t2)); wvars.append(S[i-1])

def build_blincs_xlp_hr(half_rounds, w_cap):
    cnf = CNF()
    v = [cnf.vec() for _ in range(16)]
    for i in range(8): cnf.eq_vec(v[i], v[i+8])
    cnf.add(*[b for i in range(8) for b in v[i]])
    wvars = []
    def rol_vec(A, n): return [A[(i-n)%32] for i in range(32)]
    def inv_halfG(a, b, c, d, r1, r2):
        mb_xor = rol_vec(v[b], r2); mc_out = cnf.xor_vec(v[c], mb_xor); v[b] = mb_xor
        mc_in = cnf.vec(); md_add = cnf.vec(); add_xlp_wallen(cnf, mc_in, md_add, mc_out, wvars)
        v[c] = mc_in; md_out = cnf.xor_vec(v[d], md_add); md_xor = rol_vec(md_out, r1)
        ma_out = cnf.xor_vec(v[a], md_xor); v[d] = md_xor
        ma_in = cnf.vec(); mb_add = cnf.vec(); add_xlp_wallen(cnf, ma_in, mb_add, ma_out, wvars)
        v[a] = ma_in; v[b] = cnf.xor_vec(v[b], mb_add)
    def inv_G(a, b, c, d):
        inv_halfG(a, b, c, d, 8, 7); inv_halfG(a, b, c, d, 16, 12)
    for h in range(half_rounds - 1, -1, -1):
        if (h & 1) == 1: inv_G(0,5,10,15); inv_G(1,6,11,12); inv_G(2,7,8,13); inv_G(3,4,9,14)
        else:            inv_G(0,4,8,12);  inv_G(1,5,9,13);  inv_G(2,6,10,14); inv_G(3,7,11,15)
    cnf.add(*(v[12] + v[13][:22]))
    cnf.add_at_most_k(wvars, w_cap)
    return cnf

def run_job(job):
    if job[0] == "b3":
        _, hr, wc, to = job
        st, dt, dok = run_kissat(build_blincs_xlp_hr(hr, wc), f"w62c2_b3_hr{hr}_w{wc}", timeout=to, check_drat=(hr==4 and wc==10))
        return (f"BLINCS_xlp HR={hr} ({hr*0.5:.1f}r) W<={wc:2d}", st, dt, dok)
    else:
        _, nr, s, q, wc, to = job
        st, dt, dok = run_kissat(build_ms(nr, s, q, wc), f"w62c2_s256_r{nr}_q{q}_w{wc}", timeout=to)
        return (f"SHA256-r{nr} s={s} q={q} W<={wc:2d}", st, dt, dok)

if __name__ == "__main__":
    jobs = [
        ("b3", 1, 0, 20), ("b3", 1, 1, 20),
        ("b3", 2, 0, 20), ("b3", 2, 1, 20), ("b3", 2, 2, 20), ("b3", 2, 3, 20),
        ("b3", 3, 2, 30), ("b3", 3, 3, 30), ("b3", 3, 4, 30), ("b3", 3, 5, 30), ("b3", 3, 6, 30),
        ("b3", 4, 10, 60), ("b3", 4, 12, 75),
        ("s256", 38, 8, 12, 16, 30), ("s256", 38, 8, 12, 20, 30), ("s256", 38, 8, 12, 24, 30),
        ("s256", 39, 8, 13, 28, 45), ("s256", 40, 8, 14, 36, 45),
    ]
    print("=== WAVE 62C (CLEAN): CROSS-FAMILY ANTI-CHAINING LADDER ===", flush=True)
    with ProcessPoolExecutor(max_workers=16) as ex:
        for lbl, st, dt, dok in ex.map(run_job, jobs):
            print(f"  {lbl:34s}: {st:7s} ({dt:5.2f}s){dok}", flush=True)
