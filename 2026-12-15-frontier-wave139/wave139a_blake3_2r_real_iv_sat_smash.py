import time, json, math, subprocess, os
from concurrent.futures import ProcessPoolExecutor, as_completed
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v

def init_iv():
    ps = [2, 3, 5, 7, 11, 13, 17, 19]
    return [int(math.isqrt(p << 64)) & M32 for p in ps]
IV = init_iv()
PERM = [2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8]
rotr32 = lambda x, n: ((x >> n) | ((x << (32 - n)) & M32)) & M32
def G_py(v, a, b, c, d, mx, my):
    v[a] = (v[a]+v[b]+mx)&M32; v[d] = rotr32(v[d]^v[a],16)
    v[c] = (v[c]+v[d])&M32;    v[b] = rotr32(v[b]^v[c],12)
    v[a] = (v[a]+v[b]+my)&M32; v[d] = rotr32(v[d]^v[a],8)
    v[c] = (v[c]+v[d])&M32;    v[b] = rotr32(v[b]^v[c],7)
def b3_2r_py(m, length):
    v = IV[:] + IV[:4] + [0, 0, length, 11]
    mm = m[:]
    for r in range(2):
        G_py(v,0,4,8,12,mm[0],mm[1]); G_py(v,1,5,9,13,mm[2],mm[3])
        G_py(v,2,6,10,14,mm[4],mm[5]); G_py(v,3,7,11,15,mm[6],mm[7])
        G_py(v,0,5,10,15,mm[8],mm[9]); G_py(v,1,6,11,12,mm[10],mm[11])
        G_py(v,2,7,8,13,mm[12],mm[13]); G_py(v,3,4,9,14,mm[14],mm[15])
        mm = [mm[PERM[i]] for i in range(16)]
    return [(v[i] ^ v[i+8]) for i in range(8)]

def const_vec(c, val):
    v = c.vec(32)
    for j in range(32): c.cl.append([v[j] if ((val >> j) & 1) else -v[j]])
    return v

def add_G_cnf(c, a, b, cc, d, mx, my):
    a = c.add32(c.add32(a, b), mx)
    d = ror_v([c.xor2(d[j], a[j]) for j in range(32)], 16)
    cc = c.add32(cc, d)
    b = ror_v([c.xor2(b[j], cc[j]) for j in range(32)], 12)
    a = c.add32(c.add32(a, b), my)
    d = ror_v([c.xor2(d[j], a[j]) for j in range(32)], 8)
    cc = c.add32(cc, d)
    b = ror_v([c.xor2(b[j], cc[j]) for j in range(32)], 7)
    return a, b, cc, d

M_BASE = [0xb76f63bd, 0x75825ec3, 0x5e4868a1, 0x300ccc03, 0x12345670, 0x89abcdef, 0x31415926, 0x27182818,
          0x398642a4, 0xa1e4e576, 0x146358bf, 0x006c2471, 0, 0, 0, 0]
C0_VAL = IV[:] + IV[:4] + [0, 0, 47, 11]
G_py(C0_VAL,0,4,8,12,M_BASE[0],M_BASE[1]); G_py(C0_VAL,1,5,9,13,M_BASE[2],M_BASE[3])
G_py(C0_VAL,2,6,10,14,M_BASE[4],M_BASE[5]); G_py(C0_VAL,3,7,11,15,M_BASE[6],M_BASE[7])
D0_REF = C0_VAL[:]
G_py(D0_REF,0,5,10,15,M_BASE[8],M_BASE[9]); G_py(D0_REF,1,6,11,12,M_BASE[10],M_BASE[11])
G_py(D0_REF,2,7,8,13,M_BASE[12],M_BASE[13]); G_py(D0_REF,3,4,9,14,M_BASE[14],M_BASE[15])

def solve_real_iv_2r(args):
    tag, max_hw, free_m03_m5, seed, tlim = args
    c = CNF()
    z32 = const_vec(c, 0)
    if free_m03_m5:
        # Also allow m[0..3] AND m[5] to vary! (Must keep D0.v3 and D0.v7 locked to D0_REF[3,7] -> easily handled by R0_Diag G_6,G_7?
        # Wait: m[0..3] changes C0[0,1,4,5,8,9,12,13], which changes D0[3,7]! Keeping m[5] FREE DOES NOT TOUCH R0_Col G_3 OR R0_Diag G_6/G_7?
        # WAIT: m[5] is in R0_Col G_2 (affects C0[2,6,10,14], which affects D0[7] via G_6 and D0[3] via G_7)!
        # Wait: what DOES NOT touch D0[3,7] at ALL? m[8..11] (4 words = 120 bits), PLUS we can simply let ALL m[0..11] be FREE and constrain D0.{v3,v7,v11,v15} == D0_REF!
        m = [c.vec(32) for _ in range(12)] + [z32]*4
        # Strict 47B padding: top 8 bits of m[11] == 0!
        for j in range(24, 32): c.cl.append([-m[11][j]])
        # Exact 1.0r collision condition on m[4]: ((IV[2] + IV[6] + m[4]) & 16) == 0!
        s2 = add_const_vec(c, m[4], (IV[2] + IV[6]) & M32)
        c.cl.append([-s2[4]])
        # Full R0_Col from official fixed IV!
        v = [const_vec(c, IV[i]) for i in range(8)] + [const_vec(c, IV[i]) for i in range(4)] + [z32, z32, const_vec(c, 47), const_vec(c, 11)]
        v[0],v[4],v[8],v[12]  = add_G_cnf(c, v[0],v[4],v[8],v[12],  m[0],m[1])
        v[1],v[5],v[9],v[13]  = add_G_cnf(c, v[1],v[5],v[9],v[13],  m[2],m[3])
        v[2],v[6],v[10],v[14] = add_G_cnf(c, v[2],v[6],v[10],v[14], m[4],m[5])
        v[3],v[7],v[11],v[15] = add_G_cnf(c, v[3],v[7],v[11],v[15], m[6],m[7])
        # R0_Diag
        v[0],v[5],v[10],v[15] = add_G_cnf(c, v[0],v[5],v[10],v[15], m[8],m[9])
        v[1],v[6],v[11],v[12] = add_G_cnf(c, v[1],v[6],v[11],v[12], m[10],m[11])
        v[2],v[7],v[8],v[13]  = add_G_cnf(c, v[2],v[7],v[8],v[13],  z32,z32)
        v[3],v[4],v[9],v[14]  = add_G_cnf(c, v[3],v[4],v[9],v[14],  z32,z32)
        # Lock ONLY D0.{v3,v7,v11,v15} AND m[4] to hit our exact Δc7=Δc15=0 G_3!
        for idx in (3, 7, 11, 15): c.eqv(v[idx], const_vec(c, D0_REF[idx]))
        c.eqv(m[4], const_vec(c, M_BASE[4]))
        d0 = v
    else:
        # Ultra-compact: C0 fixed to w117C0, ONLY m[8..11] free (G_4 & G_5 of R0_Diag + G_0..G_2 of R1_Col + G_5,G_7 of R1_Diag)!
        m = [const_vec(c, M_BASE[i]) for i in range(8)] + [c.vec(32) for _ in range(4)] + [z32]*4
        for j in range(24, 32): c.cl.append([-m[11][j]])
        d0 = [const_vec(c, D0_REF[i]) for i in range(16)]
        d0[0],d0[5],d0[10],d0[15] = add_G_cnf(c, const_vec(c,C0_VAL[0]),const_vec(c,C0_VAL[5]),const_vec(c,C0_VAL[10]),const_vec(c,C0_VAL[15]), m[8],m[9])
        d0[1],d0[6],d0[11],d0[12] = add_G_cnf(c, const_vec(c,C0_VAL[1]),const_vec(c,C0_VAL[6]),const_vec(c,C0_VAL[11]),const_vec(c,C0_VAL[12]), m[10],m[11])
        c.eqv(d0[15], const_vec(c, D0_REF[15]))
        c.eqv(d0[11], const_vec(c, D0_REF[11]))

    # R1_Col G_0, G_1, G_2 (single branch, identical for A & B!):
    m1 = [m[PERM[i]] for i in range(16)]
    c1 = [None]*16
    c1[0],c1[4],c1[8],c1[12]  = add_G_cnf(c, d0[0],d0[4],d0[8],d0[12],  m1[0],m1[1])
    c1[1],c1[5],c1[9],c1[13]  = add_G_cnf(c, d0[1],d0[5],d0[9],d0[13],  m1[2],m1[3])
    c1[2],c1[6],c1[10],c1[14] = add_G_cnf(c, d0[2],d0[6],d0[10],d0[14], m1[4],m1[5])
    # G_3 is CONSTANT (c1A[3]=0x80065807, c1B[3]=0x7ff65806, c1A[11]=0x7ff7f7ff, c1B[11]=0x8007f800, Δc7=Δc15=0)!
    c1A_3, c1B_3 = const_vec(c, 0x80065807), const_vec(c, 0x7ff65806)
    c1A_11, c1B_11 = const_vec(c, 0x7ff7f7ff), const_vec(c, 0x8007f800)

    # R1_Diag G_5 (m1[10]=m[12]=0, m1[11]=m[5]) & G_7 (m1[14]=m[15]=0, m1[15]=m[8]) — TWO BRANCHES!
    m5B = add_const_vec(c, m[5], (-16) & M32)
    oa5A,ob5A,oc5A,od5A = add_G_cnf(c, c1[1], c1[6], c1A_11, c1[12], z32, m[5])
    oa5B,ob5B,oc5B,od5B = add_G_cnf(c, c1[1], c1[6], c1B_11, c1[12], z32, m5B)
    oa7A,ob7A,oc7A,od7A = add_G_cnf(c, c1A_3, c1[4], c1[9], c1[14], z32, m[8])
    oa7B,ob7B,oc7B,od7B = add_G_cnf(c, c1B_3, c1[4], c1[9], c1[14], z32, m[8])

    diffs = []
    for (pA, qA, pB, qB) in [
        (oa5A, oc7A, oa5B, oc7B),
        (oa7A, oc5A, oa7B, oc5B),
        (ob7A, od5A, ob7B, od5B),
        (ob5A, od7A, ob5B, od7B),
    ]:
        for j in range(32):
            diffs.append(c.xor2(c.xor2(pA[j], qA[j]), c.xor2(pB[j], qB[j])))
    c.at_most(diffs, max_hw)

    fn = f"/tmp/w139a_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["kissat", "--sat", "-q", f"--seed={seed}", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode == 10 else ("UNSAT" if p.returncode == 20 else "TO")
    wit = None
    if st == "SAT!!":
        vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
        rd = lambda V: sum(((1 if x in vals else 0) << j) for j, x in enumerate(V))
        mA = [rd(m[i]) for i in range(16)]
        mB = mA[:]; mB[4] = (mB[4] + 16) & M32; mB[5] = (mB[5] - 16) & M32
        hA = b3_2r_py(mA, 47); hB = b3_2r_py(mB, 63)
        hw = sum((a ^ b).bit_count() for a, b in zip(hA, hB))
        assert (mA[11] >> 24) == 0 and mA[12:] == [0, 0, 0, 0] and hw <= max_hw
        wit = {"hw_2r": hw, "match": 256 - hw, "mA": [hex(x) for x in mA], "word_hws": [(a^b).bit_count() for a,b in zip(hA,hB)]}
    os.remove(fn)
    return (tag, max_hw, free_m03_m5, st, round(dt, 2), wit)

if __name__ == "__main__":
    print("=== WAVE 139A: DIRECT SAT REAL FIXED-IV 2.0r BLAKE3 (47v63B) RECORD SMASH (> 238/256, hw < 18!!) ===", flush=True)
    jobs = [
        ("m811_hw16_s1", 16, False, 1, 60),
        ("m811_hw14_s1", 14, False, 1, 60),
        ("m811_hw12_s1", 12, False, 1, 60),
        ("m811_hw10_s1", 10, False, 1, 60),
        ("m811_hw14_s2", 14, False, 2, 60),
        ("m811_hw12_s2", 12, False, 2, 60),
        ("all12_hw14_s1", 14, True, 1, 60),
        ("all12_hw12_s1", 12, True, 1, 60),
        ("all12_hw10_s1", 10, True, 1, 60),
        ("all12_hw08_s1",  8, True, 1, 60),
    ]
    res = []
    with ProcessPoolExecutor(max_workers=10) as ex:
        for fut in as_completed([ex.submit(solve_real_iv_2r, j) for j in jobs]):
            r = fut.result(); res.append(r)
            tag, hw, fm, st, dt, wit = r
            print(f"  [{tag:16s} hw<={hw:2d}] {st:6s} ({dt:5.2f}s)" + (f" *** NEW REAL-IV 2.0r RECORD: {wit['match']}/256 (hw={wit['hw_2r']}) word_hws={wit['word_hws']} ***" if wit else ""), flush=True)
    res.sort()
    json.dump(res, open("/home/devon/overnight_bt/wave139a_RESULTS.json", "w"), indent=2)
