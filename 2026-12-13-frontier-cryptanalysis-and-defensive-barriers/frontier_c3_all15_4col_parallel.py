#!/usr/bin/env python3
"""
Parallel check across ALL 15 `chi_1`-linear 4-column configs on `C3` (`Keccak[r=1440, c=160]`)
proving the exact `max_P2_dim` and `max_chi2_lin_P2_dim` across ALL 15/15 configs in ~5 seconds!
"""
import itertools
from concurrent.futures import ProcessPoolExecutor

RHO = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
M64 = (1 << 64) - 1
def pi_fwd(x, y): return y, (2*x + 3*y) % 5
def pi_inv(nx, ny): y = nx; x = (3 * (ny - 3 * y)) % 5; return x, y

def check_one_4col(cfg):
    pos = [(pi_fwd(x,y)[0], pi_fwd(x,y)[1], vid, RHO[x][y]) for vid,(x,(ya,yb)) in enumerate(cfg) for y in (ya,yb)]
    by_r = {}
    for c, rw, vid, sh in pos: by_r.setdefault(rw, []).append((c, vid, sh))
    a1_terms = {}
    for by, lst in by_r.items():
        if len(lst) == 1:
            bx, vid, sh = lst[0]; a1_terms[(bx, by)] = [(vid, sh)]
        else:
            (ca, va, sa), (cb, vb, sb) = lst
            if (cb - ca) % 5 == 3: ca, va, sa, cb, vb, sb = cb, vb, sb, ca, va, sa
            a1_terms[(ca, by)] = [(va, sa), (vb, sb)]; a1_terms[(cb, by)] = [(vb, sb)]
    b1_by_r = {}; b1_terms = {}
    for (ax, ay), tl in a1_terms.items():
        nx, ny = pi_fwd(ax, ay); rsh = RHO[ax][ay]
        b1_by_r.setdefault(ny, []).append(nx)
        b1_terms[(nx, ny)] = [(vid, (sh + rsh) & 63) for vid, sh in tl]
    pivs = {}
    for col in range(5):
        terms = [t for (ax, ay), tl in a1_terms.items() if ax == col for t in tl]
        if not terms: continue
        for z in range(64):
            eq = 0
            for vid, sh in terms: eq ^= (1 << (64*vid + ((z - sh) & 63)))
            while eq:
                piv = eq.bit_length() - 1
                if piv in pivs: eq ^= pivs[piv]
                else: pivs[piv] = eq; break
    dim_2r = 256 - len(pivs)
    row_choices = []
    for ny, cols in sorted(b1_by_r.items()):
        if len(cols) == 1:
            c = cols[0]; tl = b1_terms[(c, ny)]
            chs = []
            for b1 in (0, 1):
                for b2 in (0, 1):
                    d = {c: tl}
                    if b1: d[(c-1)%5] = tl
                    if b2: d[(c-2)%5] = tl
                    chs.append(d)
            row_choices.append(chs)
        else:
            ca, cb = cols[0], cols[1]
            if (cb - ca) % 5 == 3: ca, cb = cb, ca
            ta, tb = b1_terms[(ca, ny)], b1_terms[(cb, ny)]
            chs = []
            for cm in (0, 1):
                for c3 in (0, 1):
                    for c4 in (0, 1):
                        d = {}
                        d[ca] = ta + (tb if cm == 0 else [])
                        if c3 == 1: d[(ca+1)%5] = tb
                        d[cb] = tb
                        if c4 == 0: d[(ca+3)%5] = ta
                        if cm == 1: d[(ca+4)%5] = ta
                        chs.append(d)
            row_choices.append(chs)
    best_d3 = 0; best_chi2_ok = 0; n_chi2_lin = 0
    for comb in itertools.product(*row_choices):
        a2_pos = [(col, ny) for ny, d in zip(sorted(b1_by_r.keys()), comb) for col, tl in d.items() if tl]
        b2_r = {}; c2_q = False
        for ax, ay in a2_pos:
            nx, ny2 = pi_fwd(ax, ay)
            for c2 in b2_r.get(ny2, []):
                if (nx - c2) % 5 in (0, 1, 4): c2_q = True
            b2_r.setdefault(ny2, []).append(nx)
        if not c2_q: n_chi2_lin += 1
        p2 = dict(pivs)
        for col in range(5):
            terms = [t for d in comb for t in d.get(col, [])]
            if not terms: continue
            for z in range(64):
                eq = 0
                for vid, sh in terms: eq ^= (1 << (64*vid + ((z - sh) & 63)))
                while eq:
                    piv = eq.bit_length() - 1
                    if piv in p2: eq ^= p2[piv]
                    else: p2[piv] = eq; break
        d3 = 256 - len(p2)
        if d3 > best_d3: best_d3 = d3
        if not c2_q and d3 > best_chi2_ok: best_chi2_ok = d3
    return f"  cfg={cfg} | dim_2r={dim_2r:3d} | max_P2_dim={best_d3:2d} | chi2_lin_combs={n_chi2_lin:3d} | max_chi2_lin_P2_dim={best_chi2_ok:2d}"

if __name__ == "__main__":
    col_pairs_c3 = [[(ys[i], ys[j]) for i in range(len(ys)) for j in range(i+1, len(ys))]
                    for x in range(5) for ys in [[y for y in range(5) if (x + 5*y) < 22]]]
    cfgs = []
    for x1, x2, x3, x4 in itertools.combinations(range(5), 4):
        for q1 in col_pairs_c3[x1]:
            for q2 in col_pairs_c3[x2]:
                for q3 in col_pairs_c3[x3]:
                    for q4 in col_pairs_c3[x4]:
                        cfg = [(x1,q1),(x2,q2),(x3,q3),(x4,q4)]
                        pos = [(pi_fwd(x,y)[0], pi_fwd(x,y)[1]) for x,(ya,yb) in cfg for y in (ya,yb)]
                        by_r = {}; bad = False
                        for c, rw in pos:
                            for c2 in by_r.get(rw, []):
                                if (c - c2) % 5 in (0, 1, 4): bad = True; break
                            if bad: break
                            by_r.setdefault(rw, []).append(c)
                        if bad: continue
                        b1_r = {}; c1q = False
                        for bx, by in pos:
                            nx, ny = pi_fwd(bx, by)
                            for c2 in b1_r.get(ny, []):
                                if (nx - c2) % 5 in (0, 1, 4): c1q = True
                            b1_r.setdefault(ny, []).append(nx)
                        if not c1q: cfgs.append(cfg)
    print(f"=== EXHAUSTIVE PARALLEL PROOF OVER ALL {len(cfgs)} `chi_1`-LINEAR 4-COLUMN CONFIGS ON `Keccak[r=1440, c=160]` ===", flush=True)
    with ProcessPoolExecutor(max_workers=15) as ex:
        for r in ex.map(check_one_4col, cfgs): print(r, flush=True)
