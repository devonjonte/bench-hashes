#!/usr/bin/env python3
"""
WAVE 34D (CAUSAL-TESTED & CORRECTED):
1. First confirm 1-bit-input 1.5r ChaCha20 (s_3.5 -> s_5_ks) transitions UNSAT -> SAT (find exact min W_ks for 1-bit-in!).
2. Then REMOVE the at-most-1 constraint on g_3.5 completely -> solve TRUE UNRESTRICTED MULTI-BIT-INPUT
   1.5-round ChaCha20 (s_3.5 -> s_5_ks) keystream-invariant Wallen SAT for cap_w = 0, 1, 2, 3, 4, 5!
   (Causal test: cap_w=0..5 -> find exact min W_ks, and print exact input mask g_3.5 & keystream mask g_5!)
"""
import subprocess, tempfile, os, time, sys
sys.path.insert(0, "/home/devon/overnight_bt")
W28C = None
import wave30cd_chacha5r_1p5r_and_blake_folded_boom as W30CD

KISSAT = "/home/devon/arx-sat-bin/kissat"

def solve_chacha_1p5r_ks_true(cap_w, max_in_hw=None, timeout_s=15):
    """Exact 1.5-round (half2-Diag4 + full-Col5) keystream-invariant Wallen SAT for ChaCha20.
       If max_in_hw is None: TRUE UNRESTRICTED multi-bit input mask at s_3.5!"""
    pub = {0, 1, 2, 3, 12, 13, 14, 15}
    nv = [0]
    def new_v(): nv[0] += 1; return nv[0]
    clauses = []; w_bits = []
    g5 = [[new_v() for _ in range(32)] for _ in range(16)]
    for i in range(16):
        if i not in pub:
            for b in range(1, 32): clauses.append(f"{-g5[i][b]} 0")
    clauses.append(" ".join(str(v) for W in g5 for v in W) + " 0")
    # Backward through full Col5
    g4 = [None]*16
    for (ia,ib,ic,id_) in [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)]:
        g4[ia], g4[ib], g4[ic], g4[id_] = W30CD.W28C.chacha_qr_backward_wallen(clauses, new_v, w_bits, g5[ia], g5[ib], g5[ic], g5[id_])
    # Backward through second half of Diag4
    g35 = [None]*16
    for (ia,ib,ic,id_) in [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]:
        g35[ia], g35[ib], g35[ic], g35[id_] = W30CD.chacha_half2_qr_backward_wallen(clauses, new_v, w_bits, g4[ia], g4[ib], g4[ic], g4[id_])
    # Optional max_in_hw (if None: NO restriction at all!)
    if max_in_hw is not None:
        g_flat = [v for W in g35 for v in W]
        n = len(g_flat)
        if max_in_hw == 1:
            sc = [new_v() for _ in range(n - 1)]
            clauses.append(f"{-g_flat[0]} {sc[0]} 0")
            for i in range(1, n - 1):
                clauses.append(f"{-g_flat[i]} {sc[i]} 0"); clauses.append(f"{-sc[i-1]} {sc[i]} 0"); clauses.append(f"{-g_flat[i]} {-sc[i-1]} 0")
            clauses.append(f"{-g_flat[n-1]} {-sc[n-2]} 0")
        else:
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
    try:
        r = subprocess.run([KISSAT, "-q", path], capture_output=True, text=True, timeout=timeout_s)
        dt = time.time() - t0
        if r.returncode == 10:
            vals = set()
            for line in r.stdout.splitlines():
                if line.startswith("v "):
                    for tok in line[2:].split():
                        v = int(tok)
                        if v > 0: vals.add(v)
            def rd(W): return sum((1<<b) for b in range(32) if W[b] in vals)
            gin = {i: hex(rd(g35[i])) for i in range(16) if rd(g35[i])}
            gout = {i: hex(rd(g5[i])) for i in range(16) if rd(g5[i])}
            hw_in = sum(rd(g35[i]).bit_count() for i in range(16))
            return "SAT", dt, (sum(1 for v in w_bits if v in vals), hw_in, gin, gout)
        return ("UNSAT" if r.returncode == 20 else "ERR"), dt, None
    except subprocess.TimeoutExpired:
        return "TO", time.time() - t0, None
    finally:
        try: os.unlink(path)
        except: pass

if __name__ == "__main__":
    print("=== 1. CAUSAL CHECK: 1-BIT-INPUT 1.5r ChaCha20 (cap_w = None [unconstrained] & 13..22) ===", flush=True)
    st, dt, sol = solve_chacha_1p5r_ks_true(None, max_in_hw=1)
    print(f"  1-bit-in unconstrained cap_w=None: {st} ({dt:.2f}s) -> {sol}", flush=True)
    for cap in (14, 16, 18, 20):
        st, dt, sol = solve_chacha_1p5r_ks_true(cap, max_in_hw=1, timeout_s=8)
        print(f"  1-bit-in cap_w <= {cap:2d}: {st} ({dt:.2f}s)" + (f" -> W={sol[0]}" if sol else ""), flush=True)
        if st == "SAT": break

    print("\n=== 2. TRUE UNRESTRICTED MULTI-BIT-INPUT 1.5r ChaCha20 (s_3.5 -> s_5_ks)!! ===", flush=True)
    for cap in (0, 1, 2, 3, 4, 5):
        st, dt, sol = solve_chacha_1p5r_ks_true(cap, max_in_hw=None, timeout_s=10)
        print(f"  TRUE MULTI-BIT-IN cap_w <= {cap}: {st} ({dt:.2f}s)", flush=True)
        if st == "SAT":
            print(f"    -> W_ks={sol[0]}, hw(g_3.5)={sol[1]}, g_3.5={sol[2]}, g_5={sol[3]}", flush=True)
            break

    print("\n=== 3. SPARSE MULTI-BIT-INPUT (hw(g_3.5) <= 2, 3, 4) 1.5r ChaCha20!! ===", flush=True)
    for ihw in (2, 3, 4):
        for cap in (0, 1, 2, 3, 4):
            st, dt, sol = solve_chacha_1p5r_ks_true(cap, max_in_hw=ihw, timeout_s=8)
            print(f"  hw(g_3.5)<={ihw}, cap_w<={cap}: {st} ({dt:.2f}s)" + (f" -> W={sol[0]}, hw={sol[1]}, in={sol[2]}, out={sol[3]}" if sol else ""), flush=True)
            if st == "SAT": break
