import sys, os, time, json
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from _sat_core import CNF, solve_and_certify, read_vec
from sha2_tail_auditor import K256, M32, H, Y0, Z0, D19, S0, S1, ch, maj, sha256_step

sd_vals = (0, 1, -1); sd_enc = {0: (0,0), 1: (1,0), -1: (0,1)}
def fn3_ok(fn):
    ok = set()
    for dx in sd_vals:
        xs = [(0,0),(1,1)] if dx==0 else ([(0,1)] if dx==1 else [(1,0)])
        for dy in sd_vals:
            ys = [(0,0),(1,1)] if dy==0 else ([(0,1)] if dy==1 else [(1,0)])
            for dz in sd_vals:
                zs = [(0,0),(1,1)] if dz==0 else ([(0,1)] if dz==1 else [(1,0)])
                for x,xp in xs:
                    for y,yp in ys:
                        for z,zp in zs: ok.add((dx,dy,dz,fn(xp,yp,zp)-fn(x,y,z)))
    return ok
xor3_ok = fn3_ok(lambda x,y,z: x^y^z)
ch_ok   = fn3_ok(lambda x,y,z: (x&y)^((1-x)&z))
maj_ok  = fn3_ok(lambda x,y,z: (x&y)^(x&z)^(y&z))
add2_ok = set()
for dx in sd_vals:
    xs = [(0,0),(1,1)] if dx==0 else ([(0,1)] if dx==1 else [(1,0)])
    for dy in sd_vals:
        ys = [(0,0),(1,1)] if dy==0 else ([(0,1)] if dy==1 else [(1,0)])
        for dc in sd_vals:
            cs = [(0,0),(1,1)] if dc==0 else ([(0,1)] if dc==1 else [(1,0)])
            for x,xp in xs:
                for y,yp in ys:
                    for ci,cip in cs:
                        s, sp = x+y+ci, xp+yp+cip
                        add2_ok.add((dx,dy,dc,(sp>>1)-(s>>1),(sp&1)-(s&1)))

DW = {
    8: H, 9: 0x0f002000, 10: H,
    11: (0x4179c075 - 0x557d8add) & M32,
    12: (-0x00205000) & M32,
    13: 0, 14: 0, 15: 0, 16: 0x0f002000, 17: H,
}

def run_signed_task(task):
    mode, max_act, dw9_sign, seed, tlim = task
    dw = dict(DW)
    if dw9_sign == "neg": dw[9] = dw[16] = (-0x0f002000) & M32
    c = CNF()
    def new_sd(): p, n = c.new(), c.new(); c.add([-p, -n]); return (p, n)
    def new_w(): return [new_sd() for _ in range(32)]
    def zero_w(W):
        for p, n in W: c.add([-p]); c.add([-n])
    def fix_sd_word(W, pos_mask, neg_mask):
        for j in range(32):
            p, n = W[j]
            if (pos_mask >> j) & 1: c.add([p]); c.add([-n])
            elif (neg_mask >> j) & 1: c.add([-p]); c.add([n])
            else: c.add([-p]); c.add([-n])
    def mod_w(W, dm):
        cs = [None] + [c.new() for _ in range(32)]
        for j in range(32):
            bj = (dm >> j) & 1; p, n = W[j]; c1 = cs[j+1]
            if j == 0:
                if bj == 0: c.cl.extend([[-c1],[-p],[-n]])
                else: c.cl.extend([[p,c1],[-p,-c1],[n,-c1],[-n,c1]])
            else:
                c0 = cs[j]
                ok = {(v0,v1,*sd_enc[bj+v0-2*v1]) for v0 in (0,1) for v1 in (0,1) if bj+v0-2*v1 in (-1,0,1)}
                for v0 in (0,1):
                    for v1 in (0,1):
                        for vp, vn in ((0,0),(1,0),(0,1)):
                            if (v0,v1,vp,vn) not in ok:
                                c.add([(-c0 if v0 else c0),(-c1 if v1 else c1),(-p if vp else p),(-n if vn else n)])
    def f3_b(bx, by, bz, bo, ok):
        for dx in sd_vals:
            for dy in sd_vals:
                for dz in sd_vals:
                    for do in sd_vals:
                        if (dx,dy,dz,do) not in ok:
                            lits = []
                            for (p, n), d in ((bx,dx),(by,dy),(bz,dz),(bo,do)):
                                if d == 0: lits.extend([p, n])
                                else: lits.append(-p if d == 1 else -n)
                            c.add(lits)
    def add2_w(X, Y, O):
        cs = [None] + [new_sd() for _ in range(32)]
        for j in range(32):
            bx, by, bo, bco = X[j], Y[j], O[j], cs[j+1]
            if j == 0:
                for dx in sd_vals:
                    for dy in sd_vals:
                        for dco in sd_vals:
                            for do in sd_vals:
                                if (dx,dy,0,dco,do) not in add2_ok:
                                    lits = []
                                    for (p, n), d in ((bx,dx),(by,dy),(bco,dco),(bo,do)):
                                        if d == 0: lits.extend([p, n])
                                        else: lits.append(-p if d == 1 else -n)
                                    c.add(lits)
            else:
                bci = cs[j]
                for dx in sd_vals:
                    for dy in sd_vals:
                        for dci in sd_vals:
                            for dco in sd_vals:
                                for do in sd_vals:
                                    if (dx,dy,dci,dco,do) not in add2_ok:
                                        lits = []
                                        for (p, n), d in ((bx,dx),(by,dy),(bci,dci),(bco,dco),(bo,do)):
                                            if d == 0: lits.extend([p, n])
                                            else: lits.append(-p if d == 1 else -n)
                                        c.add(lits)
    ror_sd = lambda W, r: [W[(j + r) % 32] for j in range(32)]
    A = {i: new_w() for i in range(4, 18)}; E = {i: new_w() for i in range(4, 18)}
    for i in (4, 5, 6, 7): zero_w(A[i]); zero_w(E[i])
    for t in range(8, 18):
        dWt = new_w()
        if dw[t]: mod_w(dWt, dw[t])
        else: zero_w(dWt)
        S1w, Chw = new_w(), new_w()
        e6, e11, e25 = ror_sd(E[t-1], 6), ror_sd(E[t-1], 11), ror_sd(E[t-1], 25)
        for j in range(32):
            f3_b(e6[j], e11[j], e25[j], S1w[j], xor3_ok)
            f3_b(E[t-1][j], E[t-2][j], E[t-3][j], Chw[j], ch_ok)
        u1, u2, T1 = new_w(), new_w(), new_w()
        add2_w(E[t-4], S1w, u1); add2_w(u1, Chw, u2); add2_w(u2, dWt, T1); add2_w(A[t-4], T1, E[t])
        S0w, Majw = new_w(), new_w()
        a2, a13, a22 = ror_sd(A[t-1], 2), ror_sd(A[t-1], 13), ror_sd(A[t-1], 22)
        for j in range(32):
            f3_b(a2[j], a13[j], a22[j], S0w[j], xor3_ok)
            f3_b(A[t-1][j], A[t-2][j], A[t-3][j], Majw[j], maj_ok)
        v1 = new_w(); add2_w(T1, S0w, v1); add2_w(v1, Majw, A[t])

    zero_w(A[17])
    fix_sd_word(A[16], 0, Z0)
    fix_sd_word(E[17], 0x01000000, 0x00084801)
    fix_sd_word(E[16], 0x00000200, 0x00002000)
    if mode == "k31_max":
        mod_w(A[14], H)
        dB15 = (D19 + S0(H)) & M32
        dF15 = (D19 - dB15 - ((0x00000200 - 0x00002000) & M32)) & M32
        mod_w(A[15], dB15); mod_w(E[15], dF15)
    elif mode == "k31_naf5":
        mod_w(A[14], (0xfa962ce7 - 0x7a9e2ca7) & M32)
        mod_w(A[15], (0x6d331cde - 0x4d3f1e9e) & M32)
        mod_w(E[15], (0x00044200 - 0x20000000) & M32)
    elif mode == "k31_naf5_only16_17":
        # Ultra-free: ONLY constrain A[17]=0, A[16]=-Z0, E[17]=+0x01000000-0x00084801, E[16]=+0x200-0x2000!
        pass

    if max_act >= 0:
        act_vars = []
        for t in range(9, 16):
            for W in (A[t], E[t]):
                for p, n in W:
                    v = c.new(); c.cl.extend([[-p, v], [-n, v], [-v, p, n]]); act_vars.append(v)
        c.at_most_k(act_vars, max_act)
    lbl = f"{mode} dw9={dw9_sign} act<={max_act}"
    st, vals, dt = solve_and_certify(c, lbl, tlim=tlim, seed=seed, return_model=True, quiet=True)
    tot = None; path = None
    if st == "SAT" and vals is not None:
        path = {"A": {}, "E": {}}; tot = 0
        for nm, D in [("A", A), ("E", E)]:
            for t in range(8, 18):
                pos = sum((1<<j) for j,(p,n) in enumerate(D[t]) if p in vals)
                neg = sum((1<<j) for j,(p,n) in enumerate(D[t]) if n in vals)
                path[nm][t] = (pos, neg)
                if 9 <= t <= 15: tot += (pos | neg).bit_count()
    print(f"  [{lbl:40s}] {st:5s} in {dt:5.2f}s (act[9..15]={tot})", flush=True)
    return {"mode": mode, "dw9": dw9_sign, "max_act": max_act, "status": st, "sec": round(dt, 3), "tot_act": tot, "path": path}

if __name__ == "__main__":
    tasks = [
        ("k31_max",           -1, "pos", 1, 35),
        ("k31_max",           -1, "neg", 1, 35),
        ("k31_naf5",          -1, "pos", 1, 35),
        ("k31_naf5",          -1, "neg", 1, 35),
        ("k31_naf5_only16_17",-1, "pos", 1, 35),
        ("k31_naf5_only16_17",60, "pos", 1, 35),
        ("k31_naf5_only16_17",45, "pos", 1, 35),
        ("k31_naf5_only16_17",35, "pos", 1, 35),
    ]
    with ProcessPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(run_signed_task, tasks))
    json.dump([{k:v for k,v in r.items() if k != "path"} for r in res], open("wave141a4_RESULTS.json", "w"), indent=2)
    # Save any SAT paths!
    sats = [r for r in res if r["status"] == "SAT"]
    if sats:
        json.dump(sats, open("wave141a4_SAT_PATHS.json", "w"), indent=2)
        print(f"SAVED {len(sats)} SAT SIGNED-BIT PATHS!!", flush=True)
    print("WAVE141A4_DONE", flush=True)
