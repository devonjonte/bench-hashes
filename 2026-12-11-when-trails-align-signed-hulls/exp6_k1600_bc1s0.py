#!/usr/bin/env python3
import json, sys, time
sys.path.insert(0, "/home/devon/paper_a_hulls")
sys.path.insert(0, "/home/devon/exp_v5")
import signed_arx_core as core, exp3_sha3_keccak_hulls as e3, blake3_arx_sat as b3

W = 64; RHO = e3.RHO
def apply_LT_64(bc_25):
    mc = [[bc_25[y*5 + ((2*x+3*y)%5)] for y in range(5)] for x in range(5)]
    mask = (1 << 64) - 1
    mb = [[((mc[x][y] >> RHO[x][y]) | ((mc[x][y] << (64 - RHO[x][y])) & mask)) & mask if RHO[x][y] else mc[x][y] for y in range(5)] for x in range(5)]
    par = [mb[x][0]^mb[x][1]^mb[x][2]^mb[x][3]^mb[x][4] for x in range(5)]
    out = [0]*25
    for x in range(5):
        pp = par[(x-1)%5]; pr = ((pp >> 1) | ((pp & 1) << 63)) & mask; d = par[(x+1)%5] ^ pr
        for y in range(5): out[x*5+y] = mb[x][y] ^ d
    return out

# Check 2-round Keccak-f[1600] where bc1_a != bc1_b BOTH live in slice z=0 (so gout ALSO lives in slice z=0!),
# while bc0 is FREE across ALL 64 slices of REAL FIPS 202 Keccak-f[1600]!
def find_k1600(b_target=12, blocked=()):
    cnf = b3.CNF()
    def app_LT(md):
        mc = [[[md[y][(2*x+3*y)%5][z] for z in range(W)] for y in range(5)] for x in range(5)]
        mb = [[[mc[x][y][(z + RHO[x][y])%W] for z in range(W)] for y in range(5)] for x in range(5)]
        par = [[None]*W for _ in range(5)]
        for x in range(5):
            for z in range(W):
                t1=cnf.new_var(); cnf.xor2(mb[x][0][z], mb[x][1][z], t1)
                t2=cnf.new_var(); cnf.xor2(mb[x][2][z], mb[x][3][z], t2)
                t3=cnf.new_var(); cnf.xor2(t1, t2, t3)
                p =cnf.new_var(); cnf.xor2(t3, mb[x][4][z], p)
                par[x][z]=p
        ma = [[[None]*W for _ in range(5)] for _ in range(5)]
        for x in range(5):
            for z in range(W):
                d=cnf.new_var(); cnf.xor2(par[(x+1)%5][z], par[(x-1)%5][(z+1)%W], d)
                for y in range(5):
                    v=cnf.new_var(); cnf.xor2(mb[x][y][z], d, v); ma[x][y][z]=v
        return ma
    def new_st(): return [[[cnf.new_var() for _ in range(W)] for _ in range(5)] for _ in range(5)]
    def add_chi(bc, ac, ws):
        for y in range(5):
            for z in range(W):
                w0, w1 = cnf.new_var(), cnf.new_var(); ws.append(w0); ws.append(w1)
                v12 = [bc[0][y][z],bc[1][y][z],bc[2][y][z],bc[3][y][z],bc[4][y][z],
                       ac[0][y][z],ac[1][y][z],ac[2][y][z],ac[3][y][z],ac[4][y][z], w0, w1]
                for cl in e3.CHI_CLAUSES: cnf.add(*(pol * v12[b] for b, pol in cl))
    bc0, gout = new_st(), new_st()
    bc1_a, bc1_b = new_st(), new_st()
    # Pin bc1_a, bc1_b, gout to slice z=0 (bc0 stays 100% FREE across all 64 slices!)
    for x in range(5):
        for y in range(5):
            for z in [zz for zz in range(W) if zz not in (0, 1, 27, 28)]:
                cnf.fix(bc1_a[x][y][z], 0); cnf.fix(bc1_b[x][y][z], 0); cnf.fix(gout[x][y][z], 0)
    cnf.add(*[gout[x][y][zz] for x in range(5) for y in range(5) for zz in (0,1,27,28)])
    ac0_a, ac0_b = app_LT(bc1_a), app_LT(bc1_b)
    wa, wb = [], []
    add_chi(bc0, ac0_a, wa); add_chi(bc1_a, gout, wa)
    add_chi(bc0, ac0_b, wb); add_chi(bc1_b, gout, wb)
    dvs = []
    for x in range(5):
        for y in range(5):
            for zz in (0,1,27,28):
                dv = cnf.new_var(); cnf.xor2(bc1_a[x][y][zz], bc1_b[x][y][zz], dv); dvs.append(dv)
    cnf.add(*dvs)
    for p_gout in blocked:
        cl = [(-gout[x][y][0] if ((p_gout[x*5+y]>>0)&1) else gout[x][y][0]) for x in range(5) for y in range(5)]
        cnf.add(*cl)
    cnf.add_at_most(wa, b_target); cnf.add_at_most(wb, b_target + 2)
    return cnf, bc0, gout, wa

found, blocked = [], []
for b_try in [8, 10, 12]:
    for idx in range(3):
        t0 = time.monotonic()
        cnf, bc0, gout_v, wa = find_k1600(b_try, blocked)
        vals = core.solve_kissat(cnf, timeout=45)
        if not vals: break
        ext = lambda st: [sum((1<<z) for z in range(64) if vals.get(st[x][y][z], False)) for x in range(5) for y in range(5)]
        bc0_i, gout_i = ext(bc0), ext(gout_v)
        blocked.append(gout_i)
        gin_i = apply_LT_64(bc0_i)
        w_a = sum(1 for v in wa if vals.get(v, False))
        # FULL UNCONSTRAINED 1600-bit AllSAT over all 64 slices!
        cnf2, _, _, _, _, p2, w2 = e3.build_keccak_lin(2, lane_bits=64, fixed_in=gin_i, fixed_out=gout_i)
        shells, trails = core.run_allsat_dump_all(cnf2, p2, w2, 2, w_a + 4, max_per_shell=20000, timeout_sec=45.0)
        ev = e3.eval_keccak_signed_trails(trails, 2, 64, gout_i)
        w_min = min(sh["w"] for sh in shells if sh["count"] > 0)
        nm = f"K1600_2r_b{b_try}_{idx}"
        nt, pi, ni = ev["n_trails"], ev["pos_iota"], ev["neg_iota"]
        pb, sb, nb, ub = ev["parseval_cor2_bits"], ev["iota_cor2_bits"], ev["no_iota_cor2_bits"], ev["unsigned_cor2_bits"]
        print(f"[{nm:16s}] w_min={w_min:2d} | trails={nt:3d} (+{pi}/-{ni}) | single=2^-{2*w_min:5.2f} pars=2^-{pb:5.2f} SIGNED=2^-{sb:5.2f} noIota=2^-{nb:5.2f} max=2^-{ub:5.2f} | {time.monotonic()-t0:.1f}s", flush=True)
        found.append({"name": nm, "rounds": 2, "lane_bits": 64, "opt_w": w_min, "gin": gin_i, "gout": gout_i, "shells": shells, "signed_eval": ev})
    if found: break
if found:
    c_out = e3.verify_keccak_in_c(found)
    json.dump({"keccak1600_multi": found, "c_verify": c_out}, open("/home/devon/paper_a_hulls/exp6_keccak1600.json", "w"), indent=2)
