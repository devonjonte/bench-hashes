#!/usr/bin/env python3
"""
SELF-CONTAINED WAVE 36B CAUSAL CHECK + WAVE 36C (1.0r BLAKE3/BLAKE2b W_ff CLOSURE) + WAVE 36D (SHA3-256 2-BIT CP PROOF)!
"""
import subprocess, tempfile, os, time, random
from concurrent.futures import ProcessPoolExecutor, as_completed

KISSAT = "/home/devon/arx-sat-bin/kissat"

def blake_g_backward(clauses, new_v, w_bits, w, rots, ga, gb, gc, gd):
    r1, r2, r3, r4 = rots
    def new_w(): return [new_v() for _ in range(w)]
    def eq(x, y): clauses.append(f"{-x} {y} 0"); clauses.append(f"{x} {-y} 0")
    def xor2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} {b} 0"); clauses.append(f"{c} {-a} {b} 0")
        clauses.append(f"{c} {a} {-b} 0"); clauses.append(f"{-c} {-a} {-b} 0")
        return c
    def xor_w(A, B): return [xor2(A[i], B[i]) for i in range(w)]
    def rol_m(A, r): return [A[(i-r)%w] for i in range(w)] # backward through ror(x, r): x[j] -> out[(j-r)%w] => gx[j] = go[(j-r)%w]!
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
    # Forward G:
    # 1. a = a + b + mx; 2. d = ror(d ^ a, r1); 3. c = c + d; 4. b = ror(b ^ c, r2);
    # 5. a = a + b + my; 6. d = ror(d ^ a, r3); 7. c = c + d; 8. b = ror(b ^ c, r4);
    # Backward (linear mask):
    # 8. b = ror(b^c, r4): gb = rol_m(gb, r4); gc = xor_w(gc, gb)
    gb = rol_m(gb, r4); gc = xor_w(gc, gb)
    # 7. c = c + d:
    gc, gd_ = wallen(gc); gd = xor_w(gd, gd_)
    # 6. d = ror(d^a, r3):
    gd = rol_m(gd, r3); ga = xor_w(ga, gd)
    # 5. a = a + b (+ const my):
    ga, gb_ = wallen(ga); gb = xor_w(gb, gb_)
    # 4. b = ror(b^c, r2):
    gb = rol_m(gb, r2); gc = xor_w(gc, gb)
    # 3. c = c + d:
    gc, gd_ = wallen(gc); gd = xor_w(gd, gd_)
    # 2. d = ror(d^a, r1):
    gd = rol_m(gd, r1); ga = xor_w(ga, gd)
    # 1. a = a + b (+ const mx):
    ga, gb_ = wallen(ga); gb = xor_w(gb, gb_)
    return ga, gb, gc, gd

def solve_blake_wff(w, rots, rounds_seq, cap_w, timeout_s=20):
    """rounds_seq: list of 0 (Col) / 1 (Diag) in FORWARD order; feed-forward y[i]=v[i]^v[i+8] at end."""
    nv = [0]
    def new_v(): nv[0] += 1; return nv[0]
    clauses = []; w_bits = []
    go = [[new_v() for _ in range(w)] for _ in range(8)]
    clauses.append(" ".join(str(v) for W in go for v in W) + " 0")
    g = [go[i] for i in range(8)] + [go[i] for i in range(8)]
    for rt in reversed(rounds_seq):
        gn = [None]*16
        qs = [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)] if rt == 0 else [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]
        for (ia,ib,ic,id_) in qs:
            gn[ia], gn[ib], gn[ic], gn[id_] = blake_g_backward(clauses, new_v, w_bits, w, rots, g[ia], g[ib], g[ic], g[id_])
        g = gn
    nw = len(w_bits)
    if cap_w == 0:
        for wb in w_bits: clauses.append(f"{-wb} 0")
    else:
        sw = [[new_v() for _ in range(cap_w)] for _ in range(nw - 1)]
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
        def rd(W): return sum((1<<b) for b in range(w) if W[b] in vals)
        gout = {i: hex(rd(go[i])) for i in range(8) if rd(go[i])}
        hw_in = sum(rd(g[i]).bit_count() for i in range(16))
        return "SAT", dt, (sum(1 for v in w_bits if v in vals), hw_in, gout)
    return ("UNSAT" if r.returncode == 20 else "TO"), dt, None

def run_j(j):
    name, wb, rots, rseq, cw, ts = j
    return name, cw, solve_blake_wff(wb, rots, rseq, cw, ts)

if __name__ == "__main__":
    # 1. Causal check of Wave 36B 2.0-round Salsa20 W_ks==1 trail!
    print("=== 1. WAVE 36B CAUSAL CHECK: 2.0-ROUND SALSA20 W_ks==1 TRAIL (s_4.0 -> s_6_ks) ===", flush=True)
    M32 = 0xffffffff
    rol = lambda x, n: ((x << n) | (x >> (32 - n))) & M32
    def sqr(x, a, b, c, d):
        x[b]^=rol((x[a]+x[d])&M32,7); x[c]^=rol((x[b]+x[a])&M32,9)
        x[d]^=rol((x[c]+x[b])&M32,13); x[a]^=rol((x[d]+x[c])&M32,18)
    rng = random.Random(3601); N = 65536; match = 0
    for _ in range(N):
        x = [rng.getrandbits(32) for _ in range(16)]
        pin = ((x[1]&0x40).bit_count() ^ (x[5]&0x60).bit_count() ^ (x[9]&0x2000).bit_count()) & 1
        sqr(x,0,4,8,12); sqr(x,5,9,13,1); sqr(x,10,14,2,6); sqr(x,15,3,7,11)
        sqr(x,0,1,2,3);  sqr(x,5,6,7,4);  sqr(x,10,11,8,9); sqr(x,15,12,13,14)
        pout = ((x[8]&1) ^ ((x[9]>>13)&1) ^ (x[11]&1)) & 1
        if pin == pout: match += 1
    cor = 2.0*match/N - 1.0
    print(f"  2.0r Salsa20 (Col5+Row6) W_ks=1 trail (N={N}): emp = {cor:+.5f} (pred +-0.50000, {abs(cor)*N**0.5:.1f} SIGMA!!)", flush=True)

    # 2. Causal check + Wave 36C 1.0r BLAKE3 & BLAKE2b W_ff closure!
    print("\n=== 2. WAVE 36C: EXACT 1.0-ROUND (Col + Diag) FEED-FORWARD-INVARIANT W_ff CLOSURE ===", flush=True)
    # Quick causal check: 0.5r Col BLAKE3 must hit SAT at cap_w=4!
    st0, dt0, sol0 = solve_blake_wff(32, (16,12,8,7), [0], 4, timeout_s=5)
    print(f"  CAUSAL CHECK 0.5r Col BLAKE3 W_ff<=4: {st0} ({dt0:.2f}s) -> W={sol0[0] if sol0 else None}", flush=True)
    assert st0 == "SAT"
    # Parallel jobs across cap_w = 6,7,8,9,10,11,12 for BOTH BLAKE3 (32b) & BLAKE2b (64b)!
    jobs = []
    for name, wb, rots in [("BLAKE3(32b)", 32, (16,12,8,7)), ("BLAKE2b(64b)", 64, (32,24,16,63))]:
        for cw in (6, 7, 8, 9, 10, 11, 12, 14, 16):
            jobs.append((name, wb, rots, [0, 1], cw, 25))
    results = []
    with ProcessPoolExecutor(max_workers=18) as ex:
        for res in ex.map(run_j, jobs): results.append(res)
    for name, cw, (st, dt, sol) in results:
        print(f"  {name:12s} 1.0r (Col+Diag) arbitrary-in W_ff <= {cw:2d}: {st:5s} ({dt:5.2f}s)" + (f" -> W={sol[0]}, hw_in={sol[1]}, out={sol[2]}" if sol else ""), flush=True)

    # 3. Wave 36D: Real NIST SHA3-256 2-bit CP-kernel 3-round linearization impossibility proof!
    print("\n=== 3. WAVE 36D: REAL NIST SHA3-256 2-BIT CP-KERNEL 3-ROUND LINEARIZATION PROOF ===", flush=True)
    RHO = [0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14]
    PI  = [0,10,20,5,15, 16,1,11,21,6, 7,17,2,12,22, 23,8,18,3,13, 14,24,9,19,4]
    def apply_L(A):
        C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
        D = [C[(x-1)%5] ^ (((C[(x+1)%5]<<1)|(C[(x+1)%5]>>63))&((1<<64)-1)) for x in range(5)]
        B = [0]*25
        for i in range(25):
            v = A[i] ^ D[i%5]; r = RHO[i]
            B[PI[i]] = (((v<<r)|(v>>(64-r)))&((1<<64)-1)) if r else v
        return B
    min_b1 = 9999; best_pair = None; same_pi_col = []
    for col in range(5):
        col_lanes = [col + 5*y for y in range(5) if col + 5*y < 17]
        for i in range(len(col_lanes)):
            for j in range(i+1, len(col_lanes)):
                l1, l2 = col_lanes[i], col_lanes[j]
                if PI[l1] % 5 == PI[l2] % 5: same_pi_col.append((l1, l2))
                A0 = [0]*25; A0[l1] = 1; A0[l2] = 1
                hw1 = sum(x.bit_count() for x in apply_L(apply_L(A0)))
                if hw1 < min_b1: min_b1 = hw1; best_pair = (l1, l2)
    print(f"  All same-column 2-bit CP-kernel pairs in SHA3-256 rate (lanes 0..16): min hw(Delta B_1) = {min_b1} (pair {best_pair}), same-PI-col pairs = {len(same_pi_col)}", flush=True)
    # Also check ALL 4-bit (2+2) CP-kernel pairs across 2 columns! Can ANY 4-bit CP-kernel stay in CP-kernel after pi?
    # For 4 bits (2 cols x 2 rows) to land in 2 pairs of same PI-column: since PI(x,y) = (y, (2x+3y)%5),
    # PI maps column x to row y' = (2x+3y)%5 and column x' = y! So SAME x' after PI means SAME y before PI!!
    # YES!! A 2x2 RECTANGLE {(x1,y1), (x1,y2), (x2,y1), (x2,y2)} has:
    # - Before PI: col x1 has (x1,y1),(x1,y2) (CP-kernel!), col x2 has (x2,y1),(x2,y2) (CP-kernel!)
    # - After PI: row y1 maps to col y1 -> {(y1, ..), (y1, ..)}! For those 2 bits to be at the SAME z after RHO,
    #   we need RHO[x1+5y1] - RHO[x2+5y1] == RHO[x1+5y2] - RHO[x2+5y2] (mod 64)!!
    rects = []
    for x1 in range(5):
        for x2 in range(x1+1, 5):
            for y1 in range(4):
                for y2 in range(y1+1, 4):
                    l11, l12, l21, l22 = x1+5*y1, x1+5*y2, x2+5*y1, x2+5*y2
                    if max(l11, l12, l21, l22) >= 17: continue
                    # Check RHO cycle condition for 4-bit rectangle:
                    # Wait: bits in col x1 have same z1, bits in col x2 have same z2!
                    # After RHO, (x1,y1) is at z1+RHO[l11], (x2,y1) is at z2+RHO[l21] -> equal iff z1-z2 == RHO[l21]-RHO[l11] (mod 64)
                    # And (x1,y2), (x2,y2) equal iff z1-z2 == RHO[l22]-RHO[l12] (mod 64)!
                    if (RHO[l21] - RHO[l11]) % 64 == (RHO[l22] - RHO[l12]) % 64:
                        rects.append((l11, l12, l21, l22))
    print(f"  EXHAUSTIVE CHECK of 4-bit (2x2 rectangle) L=2 RHO-cycles in SHA3-256 rate (lanes 0..16): {len(rects)} -> {rects}!", flush=True)
    # Also check ALL 5x5 full state (not just rate!) for L=2 RHO-cycles!
    rects_full = []
    for x1 in range(5):
        for x2 in range(x1+1, 5):
            for y1 in range(5):
                for y2 in range(y1+1, 5):
                    l11, l12, l21, l22 = x1+5*y1, x1+5*y2, x2+5*y1, x2+5*y2
                    if (RHO[l21] - RHO[l11]) % 64 == (RHO[l22] - RHO[l12]) % 64:
                        rects_full.append((l11, l12, l21, l22))
    print(f"  EXHAUSTIVE CHECK of 4-bit (2x2 rectangle) L=2 RHO-cycles in FULL Keccak-f[1600]: {len(rects_full)} -> {rects_full}!", flush=True)
