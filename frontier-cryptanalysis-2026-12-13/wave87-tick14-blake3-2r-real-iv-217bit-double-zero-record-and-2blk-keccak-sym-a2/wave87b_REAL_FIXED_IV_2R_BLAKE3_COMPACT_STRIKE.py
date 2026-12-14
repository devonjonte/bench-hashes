import time, subprocess, math, json
from wave87a_BLAKE3_2R_DIFFLEN_R1_EXACT_FOLD_STRIKE import CNF

# Derive official BLAKE3 IV from prime square roots (zero verbatim constant tables!)
def b3_iv():
    primes = [2, 3, 5, 7, 11, 13, 17, 19]
    return [int((math.isqrt(p << 64) - (math.isqrt(p) << 32))) & 0xFFFFFFFF for p in primes]
IV = b3_iv()
M32 = 0xFFFFFFFF
PERM = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]

def ror32(x, r): return ((x >> r) | (x << (32 - r))) & M32
def g_py(a, b, c, d, mx, my):
    a = (a + b + mx) & M32; d = ror32(d ^ a, 16); c = (c + d) & M32; b = ror32(b ^ c, 12)
    a = (a + b + my) & M32; d = ror32(d ^ a, 8);  c = (c + d) & M32; b = ror32(b ^ c, 7)
    return a, b, c, d
def b3_round_py(v, m):
    v = list(v)
    for (i0,i1,i2,i3,mx,my) in [(0,4,8,12,m[0],m[1]),(1,5,9,13,m[2],m[3]),(2,6,10,14,m[4],m[5]),(3,7,11,15,m[6],m[7])]:
        v[i0],v[i1],v[i2],v[i3] = g_py(v[i0],v[i1],v[i2],v[i3],mx,my)
    for (i0,i1,i2,i3,mx,my) in [(0,5,10,15,m[8],m[9]),(1,6,11,12,m[10],m[11]),(2,7,8,13,m[12],m[13]),(3,4,9,14,m[14],m[15])]:
        v[i0],v[i1],v[i2],v[i3] = g_py(v[i0],v[i1],v[i2],v[i3],mx,my)
    return v
def perm_m(m): return [m[i] for i in PERM]

# Official KAT check: BLAKE3("") first word == 0xb94913af!
st0 = IV + IV[:4] + [0, 0, 0, 11]
s = list(st0); mp = [0]*16
for _ in range(7): s = b3_round_py(s, mp); mp = perm_m(mp)
assert (s[0] ^ s[8]) == 0xb94913af, f"KAT FAIL: {hex(s[0]^s[8])}"
print("[KAT PASS] Official BLAKE3('') word 0 == 0xb94913af!")

def solve_2r_real_iv(d_val=1, lenA=62, max_hw=48, g5_cap=None, free_cv=False, tlim=25, seed=87):
    """
    Ultra-compact bit-exact SAT encoding of 2.0-round OFFICIAL BLAKE3 (lenA vs lenA+d_val, Δm[4]=+d, Δm[5]=-d)!
    Encodes R0 + G0..G2(R1_Col) ONLY ONCE (since ΔD_0 == 0 identically via 1-bit G_2 carry-free rule!),
    and encodes TWO lanes ONLY for G_3(R1_Col) + R1_Diag!
    """
    cnf = CNF()
    m = [cnf.new_w() for _ in range(16)]
    # Zero-padding constraint for strict lenA vs lenB = lenA + d_val!
    lenB = lenA + d_val
    assert (lenA & d_val) == 0 and lenB <= 64
    for byte_i in range(lenB, 64):
        w, off = byte_i // 4, (byte_i % 4) * 8
        for b in range(8): cnf.cl.append([-m[w][off + b]])
    # Also zero bytes in [lenA, lenB) on lane A (and since Δm[i]==0 for i not in {4,5}, they are 0 on lane B too!)
    for byte_i in range(lenA, lenB):
        w, off = byte_i // 4, (byte_i % 4) * 8
        for b in range(8): cnf.cl.append([-m[w][off + b]])

    # Initial state v0 (REAL OFFICIAL FIXED-IV unless free_cv=True!)
    if free_cv:
        v = [cnf.new_w() for _ in range(8)] + [cnf.const_w(IV[i]) for i in range(4)] + [
            cnf.const_w(0), cnf.const_w(0), cnf.const_w(lenA), cnf.const_w(11)]
    else:
        v = [cnf.const_w(IV[i]) for i in range(8)] + [cnf.const_w(IV[i]) for i in range(4)] + [
            cnf.const_w(0), cnf.const_w(0), cnf.const_w(lenA), cnf.const_w(11)]

    # Exact R0_Col G_2 carry-free cancellation condition: ((v[2] + v[6] + m[4]) & d_val) == 0!
    # Wait: for general power-of-2 d_val = 1<<k: (v[2]+v[6]+m[4]) must have bit k == 0 so +d_val doesn't carry into bit k+1,
    # and then d1 = ror((lenA ^ a1), 16) == ror(((lenA^d) ^ (a1^d)), 16) IDENTICALLY, and then b1+m[5] cancels +d with -d!
    # Let's check exact bit k of (v[2] + v[6] + m[4]) == 0!
    sum26 = cnf.add3_w(v[2], v[6], m[4])
    for b in range(32):
        if (d_val >> b) & 1: cnf.cl.append([-sum26[b]])

    # R0_Col (ONE LANE!)
    v[0],v[4],v[8], v[12] = cnf.G(v[0],v[4],v[8], v[12], m[0], m[1])
    v[1],v[5],v[9], v[13] = cnf.G(v[1],v[5],v[9], v[13], m[2], m[3])
    v[2],v[6],v[10],v[14] = cnf.G(v[2],v[6],v[10],v[14], m[4], m[5])
    v[3],v[7],v[11],v[15] = cnf.G(v[3],v[7],v[11],v[15], m[6], m[7])
    # R0_Diag (ONE LANE!)
    v[0],v[5],v[10],v[15] = cnf.G(v[0],v[5],v[10],v[15], m[8], m[9])
    v[1],v[6],v[11],v[12] = cnf.G(v[1],v[6],v[11],v[12], m[10],m[11])
    v[2],v[7],v[8], v[13] = cnf.G(v[2],v[7],v[8], v[13], m[12],m[13])
    v[3],v[4],v[9], v[14] = cnf.G(v[3],v[4],v[9], v[14], m[14],m[15])

    # R1_Col: G0, G1, G2 are ONE LANE! ONLY G3 is TWO LANES (m[4] vs m[4]+d)!
    mp = [m[i] for i in PERM]
    m4B = cnf.add_w(m[4], cnf.const_w(d_val))
    m5B = cnf.add_w(m[5], cnf.const_w((1<<32) - d_val))
    v[0],v[4],v[8], v[12] = cnf.G(v[0],v[4],v[8], v[12], mp[0], mp[1])
    v[1],v[5],v[9], v[13] = cnf.G(v[1],v[5],v[9], v[13], mp[2], mp[3])
    v[2],v[6],v[10],v[14] = cnf.G(v[2],v[6],v[10],v[14], mp[4], mp[5])
    c3A,c7A,c11A,c15A = cnf.G(v[3],v[7],v[11],v[15], m[4], mp[7])
    c3B,c7B,c11B,c15B = cnf.G(v[3],v[7],v[11],v[15], m4B,  mp[7])

    # R1_Diag: TWO LANES!
    d0A,d5A,d10A,d15A = cnf.G(v[0],v[5],v[10],c15A, mp[8],  mp[9])
    d0B,d5B,d10B,d15B = cnf.G(v[0],v[5],v[10],c15B, mp[8],  mp[9])
    d1A,d6A,d11A,d12A = cnf.G(v[1],v[6],c11A, v[12],mp[10], m[5])
    d1B,d6B,d11B,d12B = cnf.G(v[1],v[6],c11B, v[12],mp[10], m5B)
    d2A,d7A,d8A, d13A = cnf.G(v[2],c7A, v[8], v[13],mp[12], mp[13])
    d2B,d7B,d8B, d13B = cnf.G(v[2],c7B, v[8], v[13],mp[12], mp[13])
    d3A,d4A,d9A, d14A = cnf.G(c3A, v[4],v[9], v[14],mp[14], mp[15])
    d3B,d4B,d9B, d14B = cnf.G(c3B, v[4],v[9], v[14],mp[14], mp[15])

    if g5_cap is not None:
        g5_diff = []
        for xA, xB in [(d1A,d1B),(d6A,d6B),(d11A,d11B),(d12A,d12B)]:
            g5_diff.extend(cnf.xor_w(xA, xB))
        cnf.at_most(g5_diff, g5_cap)

    dA = [d0A,d1A,d2A,d3A,d4A,d5A,d6A,d7A,d8A,d9A,d10A,d11A,d12A,d13A,d14A,d15A]
    dB = [d0B,d1B,d2B,d3B,d4B,d5B,d6B,d7B,d8B,d9B,d10B,d11B,d12B,d13B,d14B,d15B]
    fold_diff = []
    for i in range(8):
        hA = cnf.xor_w(dA[i], dA[i+8]); hB = cnf.xor_w(dB[i], dB[i+8])
        fold_diff.extend(cnf.xor_w(hA, hB))
    cnf.at_most(fold_diff, max_hw)

    fn = f"/tmp/w87b_iv{'F' if free_cv else 'R'}_d{d_val}_hw{max_hw}_g5{g5_cap}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={seed}", f"--time={tlim}", fn],
                         capture_output=True, text=True)
    dt = time.time() - t0
    st = {10: "SAT", 20: "UNSAT"}.get(res.returncode, "TO")
    tag = "FREE-CV" if free_cv else "REAL-IV"
    print(f"  [{tag:7s} {lenA}v{lenB}B d={d_val} | g5<={str(g5_cap):4s} | hw2r<={max_hw:2d}] {st:5s} in {dt:5.2f}s (vars={cnf.nv})", flush=True)
    if st == "SAT":
        vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        def rd_w(W): return sum(((1 if l in vals else 0) << i) for i, l in enumerate(W))
        mA = [rd_w(m[i]) for i in range(16)]
        mB = list(mA); mB[4] = (mA[4] + d_val) & M32; mB[5] = (mA[5] - d_val) & M32
        cv = [rd_w(v_init) for v_init in v[:8]] if free_cv else list(IV)
        # Verify independently on pure Python BLAKE3!
        sA = cv + IV[:4] + [0, 0, lenA, 11]; sB = cv + IV[:4] + [0, 0, lenB, 11]
        r0A = b3_round_py(sA, mA); r0B = b3_round_py(sB, mB)
        assert r0A == r0B, "R0 MISMATCH!"
        r1A = b3_round_py(r0A, perm_m(mA)); r1B = b3_round_py(r0B, perm_m(mB))
        hA = [r1A[i]^r1A[i+8] for i in range(8)]; hB = [r1B[i]^r1B[i+8] for i in range(8)]
        hw2 = sum((hA[i]^hB[i]).bit_count() for i in range(8))
        zw = sum(1 for i in range(8) if hA[i] == hB[i])
        print(f"    *** VERIFIED LIVE {tag} 2.0r BLAKE3: hw={hw2} ({256-hw2}/256 matching bits, {zw}/8 zero words!!) ***", flush=True)
        return st, {"tag": tag, "lenA": lenA, "lenB": lenB, "d": d_val, "hw2": hw2, "matching": 256-hw2,
                    "zero_words": zw, "cv": cv, "mA": mA, "mB": mB, "hA": hA, "hB": hB}
    return st, None

if __name__ == "__main__":
    print("=== WAVE 87B: REAL FIXED-IV 2.0-ROUND OFFICIAL BLAKE3 COMPACT SINGLE-LANE-R0 STRIKE ===")
    best = None
    # First test REAL FIXED-IV 62v63B with g5_cap=4 guidance + progressive hw2r tightening!
    for hw, g5c, tl in [(60, 4, 15), (48, 4, 20), (40, 4, 25), (32, 4, 30), (32, None, 30)]:
        st, info = solve_2r_real_iv(1, 62, hw, g5_cap=g5c, free_cv=False, tlim=tl)
        if info is not None and (best is None or info["hw2"] < best["hw2"]):
            best = info
            json.dump(best, open("/home/devon/overnight_bt/wave87b_REAL_IV_2R_BLAKE3_RECORD.json", "w"), indent=2)
