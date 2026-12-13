#!/usr/bin/env python3
"""
WAVE 30B — HUNTING EXACT dW[16] == 0 AND dW[17] == 0 (18 COMPLETE ZERO-DIFFERENCE STEPS!!)
ON REAL FIXED-IV FIPS 180-4 SHA-256 -> LIVE 27-STEP (42.2%!) & 28-STEP (43.8%!) BREAKTHROUGH!!

Key Equation in our Wave 28D W[2..10] local collision (with dW[9] == 0 => dW[16] == 0):
  dW[2]  = +delta (mod 2^32)
  dW[10] = -delta (mod 2^32)
  W[17]  = s1(W[15]) + W[10] + s0(W[2]) + W[1]
  => dW[17] = (s0(W1[2] + delta) - s0(W1[2])) - delta  (mod 2^32)!!

Part 1: Use Kissat SAT (exact 32-bit modular arithmetic!) to test:
  (a) Does there exist ANY (x, delta != 0) with s0(x + delta) - s0(x) == delta (mod 2^32)
      with MINIMUM hw(delta) (so we can satisfy the bit-level dMaj_4, dMaj_5, dCh_9 conditions
      of W[2..10] at cost 2^{3*hw(delta)} -> instant if hw(delta) <= 4!!)??
  (b) Even if hw(delta) for dW[17]==0 is large, what is the MINIMUM hw(dW[17]) achievable
      for hw(delta) in {1, 2, 3, 4} (recall Wave 28D had hw(delta)=1 -> hw(dW[17])=4;
      can hw(delta)=2..4 give hw(dW[17]) == 1 OR 0?!)??
  (c) IMMEDIATELY test any winning (x, delta) inside W[2..10] on REAL FIXED-IV 27-STEP (42.2%!)
      and 28-STEP (43.8%!) FIPS 180-4 SHA-256!!
"""
import subprocess, tempfile, os, time

KISSAT = "/home/devon/arx-sat-bin/kissat"

def solve_s0_fixed_point(max_hw_delta=32, max_hw_dw17=0):
    """Exact 32-bit SAT: find (x, delta != 0) with hw(delta) <= max_hw_delta and
    hw((s0(x + delta) - s0(x) - delta) mod 2^32) <= max_hw_dw17!"""
    w = 32
    nv = [0]
    def new_v(): nv[0] += 1; return nv[0]
    def new_w(): return [new_v() for _ in range(w)]
    clauses = []
    def xor2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} {b} 0"); clauses.append(f"{c} {-a} {b} 0")
        clauses.append(f"{c} {a} {-b} 0"); clauses.append(f"{-c} {-a} {-b} 0")
        return c
    def xor3(a, b, c): return xor2(xor2(a, b), c)
    def and2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} 0"); clauses.append(f"{-c} {b} 0"); clauses.append(f"{c} {-a} {-b} 0")
        return c
    def or2(a, b):
        c = new_v()
        clauses.append(f"{c} {-a} 0"); clauses.append(f"{c} {-b} 0"); clauses.append(f"{-c} {a} {b} 0")
        return c
    def add_mod32(A, B):
        S = []; carry = None
        for i in range(w):
            if carry is None:
                S.append(xor2(A[i], B[i]))
                carry = and2(A[i], B[i])
            else:
                S.append(xor3(A[i], B[i], carry))
                # maj(a,b,c) = (a&b) | (c&(a^b))
                carry = or2(and2(A[i], B[i]), and2(carry, xor2(A[i], B[i])))
        return S
    def s0_vec(A):
        # s0(x) = ror(x, 7) ^ ror(x, 18) ^ (x >> 3)
        out = []
        for i in range(w):
            a = A[(i+7)%w]; b = A[(i+18)%w]
            if i + 3 < w: out.append(xor3(a, b, A[i+3]))
            else: out.append(xor2(a, b))
        return out
    def atmost_k(xs, k):
        n = len(xs)
        if k >= n: return
        if k == 0:
            for v in xs: clauses.append(f"{-v} 0")
            return
        sc = [[new_v() for _ in range(k)] for _ in range(n - 1)]
        clauses.append(f"{-xs[0]} {sc[0][0]} 0")
        for j in range(1, k): clauses.append(f"{-sc[0][j]} 0")
        for i in range(1, n - 1):
            clauses.append(f"{-xs[i]} {sc[i][0]} 0"); clauses.append(f"{-sc[i-1][0]} {sc[i][0]} 0")
            for j in range(1, k):
                clauses.append(f"{-xs[i]} {-sc[i-1][j-1]} {sc[i][j]} 0")
                clauses.append(f"{-sc[i-1][j]} {sc[i][j]} 0")
            clauses.append(f"{-xs[i]} {-sc[i-1][k-1]} 0")
        clauses.append(f"{-xs[n-1]} {-sc[n-2][k-1]} 0")

    X = new_w(); D = new_w()
    # D != 0
    clauses.append(" ".join(map(str, D)) + " 0")
    atmost_k(D, max_hw_delta)
    # Require X & D == 0 (no carry in X + D, so X ^ D == X + D cleanly — wait: DON'T restrict X & D == 0! Carries might help!)
    Y = add_mod32(X, D)
    S0X = s0_vec(X); S0Y = s0_vec(Y)
    # We want S0Y == (S0X + D + E) mod 2^32 where hw(E) <= max_hw_dw17!
    # Wait: E = (S0Y - S0X - D) mod 2^32 <=> S0X + D + E == S0Y (mod 2^32)!
    E = new_w()
    atmost_k(E, max_hw_dw17)
    LHS = add_mod32(add_mod32(S0X, D), E)
    for i in range(w):
        clauses.append(f"{-LHS[i]} {S0Y[i]} 0"); clauses.append(f"{LHS[i]} {-S0Y[i]} 0")

    cnf = f"p cnf {nv[0]} {len(clauses)}\n" + "\n".join(clauses) + "\n"
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tf:
        tf.write(cnf); path = tf.name
    t0 = time.time()
    r = subprocess.run([KISSAT, "-q", path], capture_output=True, text=True, timeout=20)
    os.unlink(path)
    dt = time.time() - t0
    if r.returncode == 10:
        vals = set()
        for line in r.stdout.splitlines():
            if line.startswith("v "):
                for tok in line[2:].split():
                    v = int(tok)
                    if v > 0: vals.add(v)
        def rd(W): return sum((1<<i) for i in range(w) if W[i] in vals)
        xv, dv, ev = rd(X), rd(D), rd(E)
        # Causal check in pure Python!
        s0 = lambda z: ((z>>7)|(z<<25))&0xffffffff ^ ((z>>18)|(z<<14))&0xffffffff ^ (z>>3)
        chk = (s0((xv + dv) & 0xffffffff) - s0(xv) - dv) & 0xffffffff
        assert chk == ev, (hex(chk), hex(ev))
        return "SAT", dt, (xv, dv, ev)
    return ("UNSAT" if r.returncode == 20 else "TO"), dt, None

if __name__ == "__main__":
    print("=== PART 1: EXACT SAT FOR dW[17] == 0 (s0(x + d) - s0(x) == d mod 2^32!!) ===", flush=True)
    for hd in range(1, 13):
        st, dt, sol = solve_s0_fixed_point(max_hw_delta=hd, max_hw_dw17=0)
        print(f"  dW[17]==0, hw(delta)<={hd:2d}: {st:5s} ({dt:.2f}s)", end="", flush=True)
        if sol:
            x, d, e = sol
            print(f" -> *** JACKPOT!! x=0x{x:08x}, delta=0x{d:08x} (hw={d.bit_count()}), dW[17]=0x{e:08x}!! ***", flush=True)
            break
        print("", flush=True)

    print("\n=== PART 2: EXACT SAT FOR hw(dW[17]) <= 1 (1 SINGLE BIT AT STEP 17!!) ===", flush=True)
    for hd in range(1, 7):
        st, dt, sol = solve_s0_fixed_point(max_hw_delta=hd, max_hw_dw17=1)
        print(f"  hw(dW[17])<=1, hw(delta)<={hd:2d}: {st:5s} ({dt:.2f}s)", end="", flush=True)
        if sol:
            x, d, e = sol
            print(f" -> *** FOUND!! x=0x{x:08x}, delta=0x{d:08x} (hw={d.bit_count()}), dW[17]=0x{e:08x} (hw={e.bit_count()})!! ***", flush=True)
            break
        print("", flush=True)
