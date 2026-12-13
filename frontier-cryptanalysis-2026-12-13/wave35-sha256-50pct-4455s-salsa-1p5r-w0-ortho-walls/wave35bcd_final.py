#!/usr/bin/env python3
import subprocess, tempfile, os, time, sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave28c_salsa6r_chacha5r_live_ks as W28C
import wave35bcd_ts6r_salsa1p5r_blake2b3r as M35

KISSAT = "/home/devon/arx-sat-bin/kissat"

def salsa_half2_qr_backward_wallen(clauses, new_v, w_bits, ga_out, gb_out, gc_out, gd_out):
    """Exact backward Wallen LAT through second half of Salsa20 QR:
       d ^= rol32(c + b, 13); a ^= rol32(d + c, 18)."""
    w = 32
    def new_w(): return [new_v() for _ in range(w)]
    def eq(x, y): clauses.append(f"{-x} {y} 0"); clauses.append(f"{x} {-y} 0")
    def xor2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} {b} 0"); clauses.append(f"{c} {-a} {b} 0")
        clauses.append(f"{c} {a} {-b} 0"); clauses.append(f"{-c} {-a} {-b} 0")
        return c
    def xor_w(A, B): return [xor2(A[i], B[i]) for i in range(w)]
    def ror(A, r): return [A[(i+r)%w] for i in range(w)]
    def wallen(go):
        gx = new_w(); gy = new_w(); s = [None]*(w+1)
        for i in range(w-1, -1, -1):
            if i == w-1: eq(gx[i], go[i]); eq(gy[i], go[i]); s[i] = go[i]
            else:
                sp = s[i+1]
                clauses.append(f"{sp} {-gx[i]} {go[i]} 0"); clauses.append(f"{sp} {gx[i]} {-go[i]} 0")
                clauses.append(f"{sp} {-gy[i]} {go[i]} 0"); clauses.append(f"{sp} {gy[i]} {-go[i]} 0")
                s[i] = xor2(xor2(sp, go[i]), xor2(gx[i], gy[i]))
        for j in range(1, w): w_bits.append(s[j])
        return gx, gy
    a, b, c, d = ga_out, gb_out, gc_out, gd_out
    gd_a, gc_a = wallen(ror(a, 18)); d = xor_w(d, gd_a); c = xor_w(c, gc_a)
    gc_a, gb_a = wallen(ror(d, 13)); c = xor_w(c, gc_a); b = xor_w(b, gb_a)
    return a, b, c, d

def solve_salsa_1p5r_ks(cap_w, max_in_hw=None, timeout_s=10):
    """Exact 1.5-round (half2-Col5 + full-Row6, s_4.5 -> s_6_ks) keystream-invariant Wallen SAT for Salsa20!
       In Salsa20: public words = {0,5,10,15} (consts) + {6,7,8,9} (nonce+counter);
       secret key words = {1,2,3,4,11,12,13,14} (ONLY bit 0 allowed in keystream-invariant output mask!)."""
    pub = {0, 5, 10, 15, 6, 7, 8, 9}
    nv = [0]
    def new_v(): nv[0] += 1; return nv[0]
    clauses = []; w_bits = []
    g6 = [[new_v() for _ in range(32)] for _ in range(16)]
    for i in range(16):
        if i not in pub:
            for b in range(1, 32): clauses.append(f"{-g6[i][b]} 0")
    clauses.append(" ".join(str(v) for W in g6 for v in W) + " 0")
    # Backward through full Row6: (0,1,2,3), (5,6,7,4), (10,11,8,9), (15,12,13,14)
    g5 = [None]*16
    for (ia,ib,ic,id_) in [(0,1,2,3),(5,6,7,4),(10,11,8,9),(15,12,13,14)]:
        g5[ia], g5[ib], g5[ic], g5[id_] = W28C.salsa_qr_backward_wallen(clauses, new_v, w_bits, g6[ia], g6[ib], g6[ic], g6[id_])
    # Backward through half2-Col5: (0,4,8,12), (5,9,13,1), (10,14,2,6), (15,3,7,11)
    g45 = [None]*16
    for (ia,ib,ic,id_) in [(0,4,8,12),(5,9,13,1),(10,14,2,6),(15,3,7,11)]:
        g45[ia], g45[ib], g45[ic], g45[id_] = salsa_half2_qr_backward_wallen(clauses, new_v, w_bits, g5[ia], g5[ib], g5[ic], g5[id_])
    if max_in_hw is not None:
        g_flat = [v for W in g45 for v in W]
        n = len(g_flat)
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
            gin = {i: hex(rd(g45[i])) for i in range(16) if rd(g45[i])}
            gout = {i: hex(rd(g6[i])) for i in range(16) if rd(g6[i])}
            hw_in = sum(rd(g45[i]).bit_count() for i in range(16))
            return "SAT", dt, (sum(1 for v in w_bits if v in vals), hw_in, gin, gout)
        return ("UNSAT" if r.returncode == 20 else "ERR"), dt, None
    except subprocess.TimeoutExpired:
        return "TO", time.time() - t0, None
    finally:
        try: os.unlink(path)
        except: pass

def run_35c_actual():
    print("\n=== WAVE 35C: EXACT 1.5-ROUND Salsa20 (s_4.5 -> s_6_ks) KEYSTREAM-INVARIANT PHASE TRANSITION ===", flush=True)
    # 1. Check 1-bit-input unconstrained (cap_w=None) & capped!
    st, dt, sol = solve_salsa_1p5r_ks(None, max_in_hw=1, timeout_s=10)
    print(f"  Salsa20 1.5r 1-bit-in unconstrained cap_w=None: {st} ({dt:.2f}s) -> {sol}", flush=True)
    for cap in (0, 1, 2, 3, 4):
        st, dt, sol = solve_salsa_1p5r_ks(cap, max_in_hw=1, timeout_s=8)
        print(f"  Salsa20 1.5r 1-bit-in cap_w <= {cap}: {st} ({dt:.2f}s)" + (f" -> W={sol[0]}, in={sol[2]}, out={sol[3]}" if sol else ""), flush=True)
        if st == "SAT": break
    # 2. Check TRUE UNRESTRICTED multi-bit input cap_w = 0, 1, 2!
    for cap in (0, 1, 2):
        st, dt, sol = solve_salsa_1p5r_ks(cap, max_in_hw=None, timeout_s=10)
        print(f"  Salsa20 1.5r TRUE MULTI-BIT-IN cap_w <= {cap}: {st} ({dt:.2f}s)" + (f" -> W={sol[0]}, hw_in={sol[1]}, in={sol[2]}, out={sol[3]}" if sol else ""), flush=True)
        if st == "SAT": break
    # 3. Check sparse hw_in <= 2, 3!
    for ihw in (2, 3):
        for cap in (0, 1, 2):
            st, dt, sol = solve_salsa_1p5r_ks(cap, max_in_hw=ihw, timeout_s=8)
            print(f"  Salsa20 1.5r hw_in <= {ihw}, cap_w <= {cap}: {st} ({dt:.2f}s)" + (f" -> W={sol[0]}, hw={sol[1]}, in={sol[2]}, out={sol[3]}" if sol else ""), flush=True)
            if st == "SAT": break

if __name__ == "__main__":
    M35.run_35b()
    run_35c_actual()
    M35.run_35d()
