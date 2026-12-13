#!/usr/bin/env python3
from wave55b_lib import CNF, run_kissat
def build_blincs_2r(w_cap, rounds=2):
    cnf = CNF()
    v = [cnf.vec() for _ in range(16)]
    for i in range(16):
        if i not in (12, 13): cnf.fix_vec0(v[i])
    for b in range(22, 32): cnf.fix0(v[13][b])
    cnf.add(*(v[12] + v[13][:22]))
    wvars = []
    def G0(a, b, c, d):
        na = cnf.vec(); cnf.xdp_add(v[a], v[b], na, wvars); v[a] = na
        v[d] = cnf.ror_vec(cnf.xor_vec(v[d], v[a]), 16)
        nc = cnf.vec(); cnf.xdp_add(v[c], v[d], nc, wvars); v[c] = nc
        v[b] = cnf.ror_vec(cnf.xor_vec(v[b], v[c]), 12)
        na2 = cnf.vec(); cnf.xdp_add(v[a], v[b], na2, wvars); v[a] = na2
        v[d] = cnf.ror_vec(cnf.xor_vec(v[d], v[a]), 8)
        nc2 = cnf.vec(); cnf.xdp_add(v[c], v[d], nc2, wvars); v[c] = nc2
        v[b] = cnf.ror_vec(cnf.xor_vec(v[b], v[c]), 7)
    for r in range(rounds):
        G0(0,4,8,12); G0(1,5,9,13); G0(2,6,10,14); G0(3,7,11,15)
        G0(0,5,10,15); G0(1,6,11,12); G0(2,7,8,13); G0(3,4,9,14)
    for i in range(8): cnf.eq_vec(v[i], v[i+8])
    cnf.add_at_most_k(wvars, w_cap)
    return cnf

for wc in [36, 44, 52]:
    st, dt, dok = run_kissat(build_blincs_2r(wc, rounds=2), f"blincs2r_{wc}", timeout=30, check_drat=(wc==36))
    print(f"  BLINCS 2.0r m=0 tweak-only collision W<={wc:2d}: {st:7s} ({dt:5.2f}s){dok}", flush=True)
    if st != "UNSAT": break
