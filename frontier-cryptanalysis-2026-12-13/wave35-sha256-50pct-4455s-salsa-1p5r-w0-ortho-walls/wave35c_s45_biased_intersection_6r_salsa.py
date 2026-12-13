#!/usr/bin/env python3
"""
EXACT INTERSECTION TEST: S_biased(s_4.5, >= 7 sigma) INTERSECT Keystream-Invariant 1.5r Peels (s_4.5 -> s_6_ks)!
1. Re-dump ALL 657 hits (>= 7 sigma) at s_4.5 from wave35c_s45scan (0.8s).
2. Restrict g_4.5 in Kissat EXCLUSIVELY to those biased (ow, ob) bits:
   - Check 1-bit-in with cap_w = 0..8 AND unconstrained cap_w = None!
   - Check 2-bit-in with cap_w = 0..5!
3. If ANY SAT hits, immediately test it LIVE on unknown-key 6-round Salsa20 keystream!
"""
import subprocess, tempfile, os, time, sys, math
sys.path.insert(0, "/home/devon/overnight_bt")
import wave28c_salsa6r_chacha5r_live_ks as W28C
from wave35bcd_final import salsa_half2_qr_backward_wallen

KISSAT = "/home/devon/arx-sat-bin/kissat"

# Patch wave35c_s45scan.cpp to print ALL hits >= 6 sigma!
src = open("/home/devon/overnight_bt/wave35c_s45scan.cpp").read()
src = src.replace("size_t)40", "size_t)2000").replace("z >= 7.0", "z >= 6.0")
open("/home/devon/overnight_bt/wave35c_s45scan_all.cpp", "w").write(src)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave35c_s45scan_all.cpp", "-o", "/home/devon/overnight_bt/wave35c_s45scan_all"], check=True)
out = subprocess.run(["/home/devon/overnight_bt/wave35c_s45scan_all"], capture_output=True, text=True, check=True).stdout

biased_map = {} # (ow, ob) -> (abs_cor, cor, iw, ib)
for line in out.splitlines():
    if line.startswith("RAW:"):
        iw, ib, ow, ob, cor = line[4:].split(":")
        iw, ib, ow, ob, cor = int(iw), int(ib), int(ow), int(ob), float(cor)
        if (ow, ob) not in biased_map or abs(cor) > biased_map[(ow, ob)][0]:
            biased_map[(ow, ob)] = (abs(cor), cor, iw, ib)

words_hit = sorted(set(ow for ow, _ in biased_map))
print(f"Distinct biased s_4.5 bits (>=6 sigma at N=2^18): {len(biased_map)} across words {words_hit}", flush=True)

def solve_restricted(allowed_bits, max_in_hw, cap_w, timeout_s=10):
    pub = {0, 5, 10, 15, 6, 7, 8, 9}
    nv = [0]
    def new_v(): nv[0] += 1; return nv[0]
    clauses = []; w_bits = []
    g6 = [[new_v() for _ in range(32)] for _ in range(16)]
    for i in range(16):
        if i not in pub:
            for b in range(1, 32): clauses.append(f"{-g6[i][b]} 0")
    clauses.append(" ".join(str(v) for W in g6 for v in W) + " 0")
    g5 = [None]*16
    for (ia,ib,ic,id_) in [(0,1,2,3),(5,6,7,4),(10,11,8,9),(15,12,13,14)]:
        g5[ia], g5[ib], g5[ic], g5[id_] = W28C.salsa_qr_backward_wallen(clauses, new_v, w_bits, g6[ia], g6[ib], g6[ic], g6[id_])
    g45 = [None]*16
    for (ia,ib,ic,id_) in [(0,4,8,12),(5,9,13,1),(10,14,2,6),(15,3,7,11)]:
        g45[ia], g45[ib], g45[ic], g45[id_] = salsa_half2_qr_backward_wallen(clauses, new_v, w_bits, g5[ia], g5[ib], g5[ic], g5[id_])
    for i in range(16):
        for b in range(32):
            if (i, b) not in allowed_bits:
                clauses.append(f"{-g45[i][b]} 0")
    if max_in_hw is not None:
        g_flat = [g45[i][b] for (i, b) in sorted(allowed_bits)]
        n = len(g_flat)
        if n > max_in_hw:
            sw = [[new_v() for _ in range(max_in_hw)] for _ in range(n - 1)]
            clauses.append(f"{-g_flat[0]} {sw[0][0]} 0")
            for j in range(1, max_in_hw): clauses.append(f"{-sw[0][j]} 0")
            for i in range(1, n - 1):
                clauses.append(f"{-g_flat[i]} {sw[i][0]} 0"); clauses.append(f"{-sw[i-1][0]} {sw[i][0]} 0")
                for j in range(1, max_in_hw):
                    clauses.append(f"{-g_flat[i]} {-sw[i-1][j-1]} {sw[i][j]} 0"); clauses.append(f"{-sw[i-1][j]} {sw[i][j]} 0")
                clauses.append(f"{-g_flat[i]} {-sw[i-1][max_in_hw-1]} 0")
            clauses.append(f"{-g_flat[n-1]} {-sw[n-2][max_in_hw-1]} 0")
    if cap_w == 0:
        for wb in w_bits: clauses.append(f"{-wb} 0")
    elif cap_w is not None:
        nw = len(w_bits); sw = [[new_v() for _ in range(cap_w)] for _ in range(nw - 1)]
        clauses.append(f"{-w_bits[0]} {sw[0][0]} 0")
        for j in range(1, cap_w): clauses.append(f"{-sw[0][j]} 0")
        for i in range(1, nw - 1):
            clauses.append(f"{-w_bits[i]} {sw[i][0]} 0"); clauses.append(f"{-sw[i-1][0]} {sw[i][0]} 0")
            for j in range(1, cap_w):
                clauses.append(f"{-w_bits[i]} {-sw[i-1][j-1]} {sw[i][j]} 0"); clauses.append(f"{-sw[i-1][j]} {sw[i][j]} 0")
            clauses.append(f"{-w_bits[i]} {-sw[i-1][cap_w-1]} 0")
        clauses.append(f"{-w_bits[nw-1]} {-sw[nw-2][cap_w-1]} 0")
    cnf = f"p cnf {nv[0]} {len(clauses)}\n" + "\n".join(clauses) + "\n"
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tf:
        tf.write(cnf); path = tf.name
    t0 = time.time()
    r = subprocess.run([KISSAT, "-q", f"--time={timeout_s}", path], capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(path)
    if r.returncode == 10:
        vals = set()
        for line in r.stdout.splitlines():
            if line.startswith("v "):
                for tok in line[2:].split():
                    v = int(tok)
                    if v > 0: vals.add(v)
        def rd(W): return sum((1<<b) for b in range(32) if W[b] in vals)
        gin = {i: hex(rd(g45[i])) for i in range(16) if rd(g45[i])}
        gout = {i: hex(rd(g6[i])) for i in range(16) if rd(g6[i])}
        return "SAT", dt, (sum(1 for v in w_bits if v in vals), gin, gout)
    return ("UNSAT" if r.returncode == 20 else "TO"), dt, None

allowed = set(biased_map.keys())
for mhw in (1, 2, None):
    st, dt, sol = solve_restricted(allowed, mhw, None, timeout_s=10)
    print(f"  S_biased(s_4.5) max_in_hw={str(mhw):4s}, cap_w=None (W=inf!): {st} ({dt:.2f}s) -> {sol}", flush=True)
    if st == "SAT":
        for cw in (0, 1, 2, 3, 4, 5, 6):
            st2, dt2, sol2 = solve_restricted(allowed, mhw, cw, timeout_s=10)
            print(f"    max_in_hw={str(mhw):4s}, cap_w<={cw}: {st2} ({dt2:.2f}s) -> {sol2}", flush=True)
            if st2 == "SAT": break
