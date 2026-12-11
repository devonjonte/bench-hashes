#!/usr/bin/env python3
"""Exact Lipmaa-Moriai XDP + drat-trim hurdle proof for 40-step SHA-256 message expansion.

Soundness: Every real pair of 32-bit SHA-256 expanded messages (W_0..W_{R-1}, W'_0..W'_{R-1})
induces XOR differences dW_t = W_t ^ W'_t satisfying:
  - exact GF(2)-linear propagation through s0 and s1 (no approximation!), and
  - exact Lipmaa-Moriai XDP differential constraints for the three 32-bit modular additions
    u_t = s1(W_{t-2}) + W_{t-7}, v_t = s0(W_{t-15}) + W_{t-16}, W_t = u_t + v_t.
If the XDP formula with weight <= B is drat-trim UNSAT, NO concrete 32-bit modular message
pair (W, W') can satisfy the pattern with message-schedule differential weight <= B.
"""
import os, sys, subprocess, time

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
    def fix0_vec(self, v):
        for b in v: self.add(-b)
    def eq_vec(self, a, b):
        for x, y in zip(a, b):
            self.add(-x, y); self.add(x, -y)
    def xor2(self, a, b):
        z = self.var()
        self.add(-a, -b, -z); self.add(-a, b, z); self.add(a, -b, z); self.add(a, b, -z)
        return z
    def xor3(self, a, b, c):
        return self.xor2(self.xor2(a, b), c)
    def s0(self, x):
        out = []
        for i in range(32):
            a, b = x[(i + 7) % 32], x[(i + 18) % 32]
            out.append(self.xor3(a, b, x[i + 3]) if i + 3 < 32 else self.xor2(a, b))
        return out
    def s1(self, x):
        out = []
        for i in range(32):
            a, b = x[(i + 17) % 32], x[(i + 19) % 32]
            out.append(self.xor3(a, b, x[i + 10]) if i + 10 < 32 else self.xor2(a, b))
        return out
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

def build_xdp_schedule(R, zero_set, req_nonzero_list, max_w=None, min_nonzero_any=False):
    c = CNF()
    zeros = set(zero_set)
    W = [None]*R
    for t in range(R):
        W[t] = c.vec(32)
        if t in zeros:
            c.fix0_vec(W[t])
    for t in req_nonzero_list:
        c.add(*W[t])
    if min_nonzero_any:
        free_bits = [b for t in range(16) if t not in zeros for b in W[t]]
        c.add(*free_bits)
    w_all = []
    for t in range(16, R):
        # Optimization: if all 4 taps are forced zero, W[t] must be zero (0 weight)!
        if (t-2 in zeros) and (t-7 in zeros) and (t-15 in zeros) and (t-16 in zeros):
            if t not in zeros: c.fix0_vec(W[t])
            continue
        # Count non-zero taps to simplify 0+x=x exactly (zero carries when one addend is 0!):
        taps = []
        if t-2 not in zeros: taps.append(c.s1(W[t-2]))
        if t-7 not in zeros: taps.append(W[t-7])
        if t-15 not in zeros: taps.append(c.s0(W[t-15]))
        if t-16 not in zeros: taps.append(W[t-16])
        if len(taps) == 1:
            c.eq_vec(taps[0], W[t])
        elif len(taps) == 2:
            w_all.extend(c.xdp_add(taps[0], taps[1], W[t]))
        elif len(taps) == 3:
            u = c.vec(32)
            w_all.extend(c.xdp_add(taps[0], taps[1], u))
            w_all.extend(c.xdp_add(u, taps[2], W[t]))
        else:
            u = c.vec(32); v = c.vec(32)
            w_all.extend(c.xdp_add(taps[0], taps[1], u))
            w_all.extend(c.xdp_add(taps[2], taps[3], v))
            w_all.extend(c.xdp_add(u, v, W[t]))
    if max_w is not None:
        c.at_most_k(w_all, max_w)
    return c, W, w_all

def run_kissat(cnf_path, drat_path=None, timeout_s=90):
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
    outdir = sys.argv[1] if len(sys.argv) > 1 else "/tmp/sha256_r40_xdp"
    os.makedirs(outdir, exist_ok=True)
    print("=== PART A: EXACT MODULAR XDP SAT/UNSAT ON SPECIFIC MINIMAL SCHEDULES ===", flush=True)
    fixed_cases = [
        ("ctrl_gz38_w6",     38, [7, 8, 10, 15, 23, 24]),
        ("ctrl_por39_w9",    39, [8, 9, 10, 11, 12, 16, 17, 24, 26]),
        ("ctrl_shf39_w6",    39, [8, 9, 11, 16, 24, 25]),
        ("r40_w9_s9_t11",    40, [9, 10, 14, 17, 19, 25, 26, 27, 28]),
        ("r40_w9_s10_t10",   40, [10, 11, 15, 18, 20, 26, 27, 28, 29]),
        ("r40_w8_s7_t7",     40, [7, 8, 22, 23, 25, 27, 30, 32]),
        ("r40_w8_s6_t7",     40, [6, 15, 17, 19, 24, 26, 28, 32]),
        ("r40_w11_s10_t12",  40, [10, 12, 13, 15, 19, 20, 21, 22, 23, 24, 27]),
        ("r40_w7_s0_t13",    40, [0, 9, 10, 12, 17, 25, 26]),
    ]
    for name, R, act in fixed_cases:
        zeros = [t for t in range(R) if t not in act]
        cnf, _, _ = build_xdp_schedule(R, zeros, act, max_w=None)
        cp = os.path.join(outdir, f"{name}.cnf")
        dp = os.path.join(outdir, f"{name}.drat")
        cnf.write(cp)
        res, dt, ok = run_kissat(cp, dp, timeout_s=60)
        if res == "SAT" and os.path.exists(dp): os.remove(dp)
        # If SAT, also find minimum XDP weight!
        minw = None
        if res == "SAT":
            for b in [0, 2, 4, 6, 8, 10, 12, 16, 20, 24, 32, 48, 64]:
                c2, _, _ = build_xdp_schedule(R, zeros, act, max_w=b)
                c2p = os.path.join(outdir, f"{name}_w{b}.cnf")
                c2.write(c2p)
                r2, _, _ = run_kissat(c2p, None, timeout_s=20)
                if r2 == "SAT": minw = f"<={b}"; break
                elif r2 == "TIMEOUT": minw = f">{b}?(TO)"; break
        print(f"  [{name:16s}] R={R} w={len(act):2d} -> {res:7s} ({dt:.2f}s) drat={ok} min_xdp_w={minw}", flush=True)

    print("\n=== PART B: UNCONSTRAINED R=39 vs R=40 FREE-WORD HEAD + ZERO TAIL (ALL W_{s..R-t-1} FREE!) ===", flush=True)
    # No restriction whatsoever on intermediate words! Only W_0..W_{s-1}=0 and W_{R-t}..W_{R-1}=0!
    uncon_cases = [
        ("R39_s8_t12", 39, 8, 12, [0, 2, 4]),
        ("R40_s8_t12", 40, 8, 12, [0, 4, 8, 12, 16, 20, 24, 30, 36]),
        ("R40_s7_t12", 40, 7, 12, [0, 4, 8, 12, 16, 20, 24]),
        ("R40_s8_t11", 40, 8, 11, [0, 4, 8, 12, 16, 20]),
        ("R40_s9_t12", 40, 9, 12, [0, 4, 8, 12, 16, 20, 24, 30]),
        ("R40_s8_t10", 40, 8, 10, [0, 4, 8, 12, 16]),
    ]
    for name, R, s, t, bounds in uncon_cases:
        zeros = list(range(s)) + list(range(R - t, R))
        print(f"\n--- {name} (W_0..W_{s-1}=0, W_{R-t}..W_{R-1}=0; ZERO intermediate constraints!) ---", flush=True)
        for b in bounds:
            cnf, _, _ = build_xdp_schedule(R, zeros, [], max_w=b, min_nonzero_any=True)
            cp = os.path.join(outdir, f"{name}_w{b}.cnf")
            dp = os.path.join(outdir, f"{name}_w{b}.drat")
            cnf.write(cp)
            res, dt, ok = run_kissat(cp, dp, timeout_s=60)
            if res == "SAT" and os.path.exists(dp): os.remove(dp)
            print(f"  {name:12s} xdp_w<={b:2d}: {res:7s} ({dt:.2f}s) drat={ok}", flush=True)
            if res in ("SAT", "TIMEOUT"): break

if __name__ == "__main__":
    main()
