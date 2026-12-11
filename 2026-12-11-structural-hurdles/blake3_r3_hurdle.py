#!/usr/bin/env python3
"""Exact algebraic & SAT/DRAT hurdle proof for 3-round BLAKE3 full 256-bit collisions."""
import os, sys, subprocess, time

MSG_PERM = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]

def get_round_schedules(nrounds):
    s = list(range(16))
    out = []
    for _ in range(nrounds):
        out.append(s[:])
        s = [s[p] for p in MSG_PERM]
    return out

def part1_algebraic_audit():
    print("=== PART 1: EXACT ALGEBRAIC ANATOMY OF 2-ROUND vs 3-ROUND BLAKE3 ===")
    sched = get_round_schedules(3)
    for r, s in enumerate(sched):
        cols = [(i, s[2*i], s[2*i+1]) for i in range(4)]
        diags = [(i, s[8+2*i], s[8+2*i+1]) for i in range(4)]
        print(f"Round {r} columns (g, x, y): {cols}")
        print(f"Round {r} diags   (g, x, y): {diags}")

    print("\nExact trajectory of K2-canceled words (w4, w5):")
    for r, s in enumerate(sched):
        pos4 = s.index(4); pos5 = s.index(5)
        g4 = f"Col {pos4//2} ({'x' if pos4%2==0 else 'y'})" if pos4 < 8 else f"Diag {(pos4-8)//2} ({'x' if pos4%2==0 else 'y'})"
        g5 = f"Col {pos5//2} ({'x' if pos5%2==0 else 'y'})" if pos5 < 8 else f"Diag {(pos5-8)//2} ({'x' if pos5%2==0 else 'y'})"
        print(f"  Round {r}: w4 -> {g4:14s} | w5 -> {g5}")

    z_act_r1 = {1, 6, 11, 12, 3, 4, 9, 14}
    r2_cols = [(0,4,8,12), (1,5,9,13), (2,6,10,14), (3,7,11,15)]
    r2_diags = [(0,5,10,15), (1,6,11,12), (2,7,8,13), (3,4,9,14)]
    r2_col_hit = [i for i, c in enumerate(r2_cols) if (set(c) & z_act_r1) or (i == 0)]
    print(f"\nRound-1 active Z words (from E1 & E3): {sorted(z_act_r1)}")
    print(f"Round-2 columns hit (incl. w4 in Col 0): {r2_col_hit} (ALL 4/4 COLUMNS ACTIVE!)")

    w4_r2_c0 = {0, 4, 8, 12}
    diags_hit_from_w4_only = [i for i, d in enumerate(r2_diags) if set(d) & w4_r2_c0]
    out_words_hit = sorted({w % 8 for i in diags_hit_from_w4_only for w in r2_diags[i]})
    print(f"Even if Delta Z_R1 == 0 miraculously, w4 alone in R2_Col0 hits R2_Diags {diags_hit_from_w4_only} -> output words {out_words_hit} (ALL 8/8 OUTPUT WORDS!)")

class CNF:
    def __init__(self):
        self.nv = 0
        self.cls = []
    def var(self):
        self.nv += 1
        return self.nv
    def vec(self, n=32):
        return [self.var() for _ in range(n)]
    def add(self, *lits):
        self.cls.append(lits)
    def xor2(self, a, b):
        z = self.var()
        self.add(-a, -b, -z); self.add(-a, b, z); self.add(a, -b, z); self.add(a, b, -z)
        return z
    def fix0_vec(self, v):
        for b in v: self.add(-b)
    def eq_vec(self, a, b):
        for x, y in zip(a, b):
            self.add(-x, y); self.add(x, -y)
    def ror(self, v, r):
        return [v[(i + r) % 32] for i in range(32)]
    def xor_vec(self, a, b):
        return [self.xor2(x, y) for x, y in zip(a, b)]
    def xdp_add(self, a, b, c):
        self.add(-a[0], -b[0], -c[0])
        self.add(-a[0],  b[0],  c[0])
        self.add( a[0], -b[0],  c[0])
        self.add( a[0],  b[0], -c[0])
        wvars = []
        for i in range(31):
            self.add( a[i],  b[i],  c[i], -a[i+1], -b[i+1], -c[i+1])
            self.add( a[i],  b[i],  c[i], -a[i+1],  b[i+1],  c[i+1])
            self.add( a[i],  b[i],  c[i],  a[i+1], -b[i+1],  c[i+1])
            self.add( a[i],  b[i],  c[i],  a[i+1],  b[i+1], -c[i+1])
            self.add(-a[i], -b[i], -c[i],  a[i+1],  b[i+1],  c[i+1])
            self.add(-a[i], -b[i], -c[i],  a[i+1], -b[i+1], -c[i+1])
            self.add(-a[i], -b[i], -c[i], -a[i+1],  b[i+1], -c[i+1])
            self.add(-a[i], -b[i], -c[i], -a[i+1], -b[i+1],  c[i+1])
            w = self.var()
            self.add(w, -a[i],  b[i]); self.add(w, -b[i],  c[i]); self.add(w, -c[i],  a[i])
            self.add(-w, a[i], b[i], c[i]); self.add(-w, -a[i], -b[i], -c[i])
            wvars.append(w)
        return wvars
    def at_most_k(self, lits, k):
        n = len(lits)
        if k >= n: return
        if k == 0:
            for x in lits: self.add(-x)
            return
        prev = [self.var() for _ in range(k)]
        self.add(-lits[0], prev[0])
        for j in range(1, k): self.add(-prev[j])
        for i in range(1, n - 1):
            cur = [self.var() for _ in range(k)]
            self.add(-lits[i], cur[0])
            self.add(-prev[0], cur[0])
            for j in range(1, k):
                self.add(-lits[i], -prev[j-1], cur[j])
                self.add(-prev[j], cur[j])
            self.add(-lits[i], -prev[k-1])
            prev = cur
        self.add(-lits[n-1], -prev[k-1])
    def write(self, path):
        with open(path, "w") as f:
            f.write(f"p cnf {self.nv} {len(self.cls)}\n")
            for cl in self.cls:
                f.write(" ".join(map(str, cl)) + " 0\n")

def blake3_g_xdp(cnf, v, a, b, c, d, mx, my, collect_w=True):
    w = []
    t1 = cnf.vec(32); a1 = cnf.vec(32)
    w1 = cnf.xdp_add(v[a], v[b], t1)
    w2 = cnf.xdp_add(t1, mx, a1)
    d1 = cnf.ror(cnf.xor_vec(v[d], a1), 16)
    c1 = cnf.vec(32)
    w3 = cnf.xdp_add(v[c], d1, c1)
    b1 = cnf.ror(cnf.xor_vec(v[b], c1), 12)
    t2 = cnf.vec(32); a2 = cnf.vec(32)
    w4 = cnf.xdp_add(a1, b1, t2)
    w5 = cnf.xdp_add(t2, my, a2)
    d2 = cnf.ror(cnf.xor_vec(d1, a2), 8)
    c2 = cnf.vec(32)
    w6 = cnf.xdp_add(c1, d2, c2)
    b2 = cnf.ror(cnf.xor_vec(b1, c2), 7)
    v[a], v[b], v[c], v[d] = a2, b2, c2, d2
    if collect_w:
        w.extend(w1); w.extend(w2); w.extend(w3); w.extend(w4); w.extend(w5); w.extend(w6)
    return w

def build_blake3_hurdle_cnf(nrounds, mode, max_w):
    cnf = CNF()
    sched = get_round_schedules(nrounds)
    dm = [cnf.vec(32) for _ in range(16)]
    v = [cnf.vec(32) for _ in range(16)]
    if mode == "k2_cancel":
        for i in range(16): cnf.fix0_vec(v[i])
        for i in range(16):
            if i not in (4, 5): cnf.fix0_vec(dm[i])
        cnf.add(*(dm[4] + dm[5]))
    elif mode == "free_r0":
        all_bits = [b for vec in (v + dm) for b in vec]
        cnf.add(*all_bits)
    elif mode == "single_blk_free_r0":
        for i in range(16):
            if i != 14: cnf.fix0_vec(v[i])
        cnf.add(*(v[14] + [b for vec in dm for b in vec]))
        s0 = sched[0]
        blake3_g_xdp(cnf, v, 0, 4,  8, 12, dm[s0[0]], dm[s0[1]], collect_w=False)
        blake3_g_xdp(cnf, v, 1, 5,  9, 13, dm[s0[2]], dm[s0[3]], collect_w=False)
        blake3_g_xdp(cnf, v, 2, 6, 10, 14, dm[s0[4]], dm[s0[5]], collect_w=False)
        blake3_g_xdp(cnf, v, 3, 7, 11, 15, dm[s0[6]], dm[s0[7]], collect_w=False)
        blake3_g_xdp(cnf, v, 0, 5, 10, 15, dm[s0[8]],  dm[s0[9]],  collect_w=False)
        blake3_g_xdp(cnf, v, 1, 6, 11, 12, dm[s0[10]], dm[s0[11]], collect_w=False)
        blake3_g_xdp(cnf, v, 2, 7,  8, 13, dm[s0[12]], dm[s0[13]], collect_w=False)
        blake3_g_xdp(cnf, v, 3, 4,  9, 14, dm[s0[14]], dm[s0[15]], collect_w=False)
    else:
        raise ValueError(mode)

    w_all = []
    for r in range(1, nrounds):
        s = sched[r]
        w_all.extend(blake3_g_xdp(cnf, v, 0, 4,  8, 12, dm[s[0]], dm[s[1]]))
        w_all.extend(blake3_g_xdp(cnf, v, 1, 5,  9, 13, dm[s[2]], dm[s[3]]))
        w_all.extend(blake3_g_xdp(cnf, v, 2, 6, 10, 14, dm[s[4]], dm[s[5]]))
        w_all.extend(blake3_g_xdp(cnf, v, 3, 7, 11, 15, dm[s[6]], dm[s[7]]))
        w_all.extend(blake3_g_xdp(cnf, v, 0, 5, 10, 15, dm[s[8]],  dm[s[9]]))
        w_all.extend(blake3_g_xdp(cnf, v, 1, 6, 11, 12, dm[s[10]], dm[s[11]]))
        w_all.extend(blake3_g_xdp(cnf, v, 2, 7,  8, 13, dm[s[12]], dm[s[13]]))
        w_all.extend(blake3_g_xdp(cnf, v, 3, 4,  9, 14, dm[s[14]], dm[s[15]]))

    for i in range(8):
        cnf.eq_vec(v[i], v[i+8])
    cnf.at_most_k(w_all, max_w)
    return cnf

def run_kissat(cnf_path, drat_path=None, timeout_s=120):
    kissat = os.path.expanduser("~/arx-sat-bin/kissat")
    if not os.path.exists(kissat): kissat = "kissat"
    cmd = [kissat, cnf_path] + ([drat_path, "--no-binary"] if drat_path else [])
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        dt = time.time() - t0
        if p.returncode == 10: return "SAT", dt, None
        if p.returncode == 20:
            ok = None
            if drat_path:
                dt_bin = os.path.expanduser("~/arx-sat-bin/drat-trim")
                if os.path.exists(dt_bin):
                    v = subprocess.run([dt_bin, cnf_path, drat_path], capture_output=True, text=True, timeout=240)
                    ok = ("s VERIFIED" in v.stdout)
            return "UNSAT", dt, ok
        return f"RC={p.returncode}", dt, None
    except subprocess.TimeoutExpired:
        return "TIMEOUT", time.time() - t0, None

def main():
    part1_algebraic_audit()
    if len(sys.argv) < 2 or sys.argv[1] != "--sat":
        return
    outdir = sys.argv[2] if len(sys.argv) > 2 else "/tmp/blake3_r3_sat"
    os.makedirs(outdir, exist_ok=True)
    print("\n=== PART 2: MACHINE-CHECKED KISSAT + DRAT-TRIM DIFFERENTIAL BOUNDS (R=2 vs R=3) ===")
    for mode, bounds in [
        ("k2_cancel", [0, 4, 8, 12, 16, 20, 24, 30, 40, 50, 60]),
        ("single_blk_free_r0", [0, 4, 6, 7, 8, 10, 12]),
    ]:
        print(f"\n--- R=2 (Rounds 1 only) mode={mode} ---", flush=True)
        for w in bounds:
            cnf = build_blake3_hurdle_cnf(2, mode, w)
            cp = os.path.join(outdir, f"b3_r2_{mode}_w{w}.cnf")
            cnf.write(cp)
            res, dt, _ = run_kissat(cp, None, timeout_s=30)
            print(f"  R=2 {mode:18s} w<={w:3d}: {res:7s} ({dt:.2f}s)", flush=True)
            if res == "SAT": break

    for mode, bounds, to in [
        ("k2_cancel", [20, 40, 60, 80, 100, 120, 140], 120),
        ("single_blk_free_r0", [12, 20, 28, 36, 44, 52], 120),
        ("free_r0", [10, 20, 30, 40, 50], 120),
    ]:
        print(f"\n--- R=3 (Rounds 1+2 full 256-bit collision) mode={mode} ---", flush=True)
        for w in bounds:
            cnf = build_blake3_hurdle_cnf(3, mode, w)
            cp = os.path.join(outdir, f"b3_r3_{mode}_w{w}.cnf")
            dp = os.path.join(outdir, f"b3_r3_{mode}_w{w}.drat")
            cnf.write(cp)
            res, dt, ok = run_kissat(cp, dp, timeout_s=to)
            if res == "SAT" and os.path.exists(dp): os.remove(dp)
            print(f"  R=3 {mode:18s} w<={w:3d}: {res:7s} ({dt:.2f}s) drat_verified={ok}", flush=True)
            if res in ("SAT", "TIMEOUT"): break

if __name__ == "__main__":
    main()
