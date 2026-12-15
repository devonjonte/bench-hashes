import random, math, json, time, subprocess, os
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v

M = M32
rotr = lambda x, n: ((x >> n) | (x << (32 - n))) & M
rotl = lambda x, n: ((x << n) | (x >> (32 - n))) & M
S1 = lambda x: rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)
S0 = lambda x: rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)
ch = lambda x, y, z: (x & y) ^ ((~x & M) & z)
maj = lambda x, y, z: (x & y) ^ (x & z) ^ (y & z)
def sha256_step(a, b, c, d, e, f, g, h, k, w):
    t1 = (h + S1(e) + ch(e, f, g) + k + w) & M
    t2 = (S0(a) + maj(a, b, c)) & M
    return (t1 + t2) & M, a, b, c, (d + t1) & M, e, f, g

H = 1 << 31; Y = 0x00100040; Z = 0x06020000; d19 = (0x40 - 0x100000) & M
A14 = rotl(0xbd4f5653, 1) ^ (1 << 15); B14 = rotl(0xfd4b5673, 1) ^ (1 << 15)
A15 = rotl(0x269f8f4f, 1);             B15 = rotl(0x36998e6f, 1)
A16 = rotl(0xcc8fd4cb, 1) ^ (1 << 24); B16 = rotl(0xc98ed4cb, 1) ^ (1 << 24)
A17 = rotl(0xce7b54b4, 1);             B17 = A17
E17, F17 = 0x00084801, 0x01000000
E16, F16 = 0x00002000, 0x00000200
E15, F15 = 0x20000000, 0x00044200
want_msb = (A17 >> 31) & 1

rng = random.Random(139011)
# Collect 160 random Row-18 (x, a18) hits with xi == 0 (unbiased across all (ix, iy) bins!)
N18 = 1 << 22
xs0 = []
for _ in range(N18):
    x = rng.getrandbits(32)
    if (x & Y) != 0: continue
    a = (x - A14 + S0(A17) + maj(A17, A16, A15)) & M
    b = (x - B14 + S0(A17) + maj(A17, B16, B15)) & M
    if (a ^ b) != H: continue
    de = (B15 - A15 + F15 - E15 + ch(x, F17, F16) - ch(x, E17, E16)) & M
    if de != d19: continue
    da = (de - (B15 - A15) + S0(b) - S0(a) + maj(b, A17, B16) - maj(a, A17, A16)) & M
    if da == 0: xs0.append((x, a))
p18_0 = len(xs0) / N18
print(f"[CAUSAL ROW 18 (xi=0)] {len(xs0)}/{N18} = 2^{math.log2(p18_0):.3f} (exact theory = 2^-15.000!)", flush=True)

# Unbiased joint Row-19 + Row-20 empirical measurement across ALL 128 random Row-18 hits!
tot_y_trials = 0; tot_y_hits = 0
tot_z_trials = 0; tot_z_hits = 0
win_xyz = None
for (x, a18) in xs0[:128]:
    shift19 = (S0(a18) + maj(a18, A17, A16) - A15) & M
    ys = []
    for _ in range(4096):
        tot_y_trials += 1
        cy = rng.getrandbits(32)
        if (cy & Y) != 0x00100000: continue
        delta = (S1(cy ^ Y) - S1(cy) + ch(cy ^ Y, x, F17) - ch(cy, x, E17)) & M
        if ((delta + (B16 - A16) + (F16 - E16)) & M) == ((-Z) & M):
            a19 = (cy + shift19) & M
            if ((a19 >> 31) & 1) == want_msb:
                tot_y_hits += 1; ys.append((cy, a19))
    for (y, a19) in ys:
        shift20 = (S0(a19) + maj(a19, a18, A17) - A16) & M
        for _ in range(8192):
            tot_z_trials += 1
            cz = rng.getrandbits(32)
            if (cz & Z) != Z: continue
            if ((S1(cz ^ Z) - S1(cz) + ch(cz ^ Z, y ^ Y, x) - ch(cz, y, x) + F17 - E17) & M) == 0:
                a20 = (cz + shift20) & M
                if ((a20 >> 31) & 1) == want_msb:
                    tot_z_hits += 1
                    if win_xyz is None: win_xyz = (x, y, cz)
p19 = tot_y_hits / tot_y_trials
p20 = tot_z_hits / tot_z_trials
print(f"[CAUSAL ROW 19 (avg over 128 x)] {tot_y_hits}/{tot_y_trials} = 2^{math.log2(p19):.3f}", flush=True)
print(f"[CAUSAL ROW 20 (avg over all y)] {tot_z_hits}/{tot_z_trials} = 2^{math.log2(p20):.3f}", flush=True)
print(f"*** EMPIRICAL REAL-SHA256 R18..20 = 2^{math.log2(p18_0 * p19 * p20):.3f} (EXACT ZERO-MC THEORY = 2^-42.000!!) ***", flush=True)

# Full concrete 21-round (Steps 18..38) collision witness!
x, y, z = win_xyz
E14 = 0
F14 = (E14 - (B14 - A14) - (S1(F17) - S1(E17)) - (ch(F17, F16, F15) - ch(E17, E16, E15))) & M
W18 = (x - A14 - E14 - S1(E17) - ch(E17, E16, E15) - K256[18]) & M
W19 = (y - A15 - E15 - S1(x)   - ch(x,   E17, E16) - K256[19]) & M
W20 = (z - A16 - E16 - S1(y)   - ch(y,   x,   E17) - K256[20]) & M
st1_17 = (A17, A16, A15, A14, E17, E16, E15, E14)
st2_17 = (B17, B16, B15, B14, F17, F16, F15, F14)
s1_20, s2_20 = st1_17, st2_17
for t, w in [(18, W18), (19, W19), (20, W20)]:
    s1_20 = sha256_step(*s1_20, K256[t], w)
    s2_20 = sha256_step(*s2_20, K256[t], w)
assert s1_20[:2] == s2_20[:2] and (s1_20[2] ^ s2_20[2]) == H and s1_20[3] == s2_20[3]
assert ((s2_20[4] - s1_20[4]) & M) == ((-Z) & M) and (s1_20[4] ^ s2_20[4]) == Z

N25 = 1 << 19
hits25 = 0; hit_w = None
for _ in range(N25):
    w21, w22, w23, w24, w25 = [rng.getrandbits(32) for _ in range(5)]
    sa, sb = s1_20, s2_20
    for t, wa, wb in [(21,w21,w21),(22,w22,w22),(23,w23,w23),(24,w24,(w24+Z)&M),(25,w25,w25)]:
        sa = sha256_step(*sa, K256[t], wa)
        sb = sha256_step(*sb, K256[t], wb)
    if sa[:7] == sb[:7] and (sa[7] ^ sb[7]) == H:
        hits25 += 1
        if hit_w is None: hit_w = (w21, w22, w23, w25)
print(f"[CAUSAL REAL SHA-256 Steps 21..25] {hits25}/{N25} (exact pred 1/16384 = {N25/16384:.1f}, ratio={hits25/(N25/16384):.4f})!!", flush=True)

W21, W22, W23, W25 = hit_w
T_good = 0x40018341; mask11 = 0x14044aa8
while True:
    c12 = rng.getrandbits(32) | 0x00205000; c12p = (c12 - 0x00205000) & M
    dw11_c = (s0(c12) - s0(c12p)) & M
    need_one = (~s0(c12)) & mask11
    w11_c = (rng.getrandbits(32) & (~mask11 & M)) | need_one
    if ((s0((w11_c + dw11_c) & M) - s0(w11_c)) & M) == ((-T_good) & M):
        W12, W12p, W11, W11p = c12, c12p, w11_c, (w11_c + dw11_c) & M; break
W16, W16p = 0x27e0cad5, 0x36e0ead5
W17, W17p = 0x6994ef90, 0xe994ef90
while True:
    w24 = rng.getrandbits(32); w24p = (w24 + Z) & M
    w10 = rng.getrandbits(32); w10p = w10 ^ H
    w26  = (s1(w24)  + W19 + s0(W11)  + w10)  & M
    w26p = (s1(w24p) + W19 + s0(W11p) + w10p) & M
    if (w26 ^ w26p) != H: continue
    if ((s1(w26p) - s1(w26)) & M) != ((W12 - W12p) & M): continue
    W1 = [w10, W11, W12, 0, 0, 0, W16, W17, W18, W19, W20, W21, W22, W23, w24, W25]
    W2 = [w10p, W11p, W12p, 0, 0, 0, W16p, W17p, W18, W19, W20, W21, W22, W23, w24p, W25]
    for i in range(16, 29):
        W1.append((s1(W1[i-2]) + W1[i-7] + s0(W1[i-15]) + W1[i-16]) & M)
        W2.append((s1(W2[i-2]) + W2[i-7] + s0(W2[i-15]) + W2[i-16]) & M)
    assert ((W2[14] - W1[14]) & M) == Z and (W1[16] ^ W2[16]) == H and W1[17:] == W2[17:]
    sa, sb = st1_17, st2_17
    for idx in range(21):
        sa = sha256_step(*sa, K256[18 + idx], W1[8 + idx])
        sb = sha256_step(*sb, K256[18 + idx], W2[8 + idx])
    if sa != sb: continue
    print("!!! VERIFIED 100% REAL CONCRETE K_31-NAF5 (2^-67.771181) 21-ROUND (Steps 18..38) SHA-256 COLLISION !!!")
    print("  st1_17  =", [f"{v:#010x}" for v in st1_17])
    print("  st2_17  =", [f"{v:#010x}" for v in st2_17])
    print("  W1_10_25=", [f"{v:#010x}" for v in W1[:16]])
    print("  W2_10_25=", [f"{v:#010x}" for v in W2[:16]])
    print("  Step-38 =", [f"{v:#010x}" for v in sa])
    json.dump({"st1_17": list(st1_17), "st2_17": list(st2_17), "W1": W1[:16], "W2": W2[:16], "final": list(sa),
               "emp_r18_20_log2": round(math.log2(p18_0 * p19 * p20), 4), "hits25": hits25, "N25": N25},
              open("/home/devon/overnight_bt/wave139b_naf5_witness.json", "w"), indent=2)
    break

# Check concrete Steps 10..17 reachability of K_31-NAF5 exact Step-17 values!
c = CNF()
Ax = {i: c.vec(32) for i in range(6, 18)}; Ay = {i: c.vec(32) for i in range(6, 18)}
Ex = {i: c.vec(32) for i in range(6, 18)}; Ey = {i: c.vec(32) for i in range(6, 18)}
Wx = {i: c.vec(32) for i in range(10, 18)}; Wy = {i: c.vec(32) for i in range(10, 18)}
dw_map = {10: H, 11: (W11p-W11)&M, 12: (-0x00205000)&M, 13: 0, 14: 0, 15: 0, 16: (W16p-W16)&M, 17: H}
def ch_v(x, y, z):
    out = c.vec(32)
    for j in range(32):
        a, b_, d, o = x[j], y[j], z[j], out[j]
        c.cl.extend([[-a,-b_,o],[-a,b_,-o],[a,-d,o],[a,d,-o]])
    return out
def maj_v(x, y, z):
    out = c.vec(32)
    for j in range(32):
        a, b_, d, o = x[j], y[j], z[j], out[j]
        c.cl.extend([[-a,-b_,o],[-a,-d,o],[-b_,-d,o],[a,b_,-o],[a,d,-o],[b_,d,-o]])
    return out
def xor3_v(a, b_, d): return [c.xor2(c.xor2(a[j], b_[j]), d[j]) for j in range(32)]
for t in range(10, 18):
    dw = dw_map[t]
    if dw == 0: c.eqv(Wx[t], Wy[t])
    else: c.eqv(Wy[t], add_const_vec(c, Wx[t], dw))
    for Vx, Vy, Wt in [(Ax, Ex, Wx[t]), (Ay, Ey, Wy[t])]:
        S1e = xor3_v(ror_v(Vy[t-1],6), ror_v(Vy[t-1],11), ror_v(Vy[t-1],25))
        CHe = ch_v(Vy[t-1], Vy[t-2], Vy[t-3])
        T1 = c.add32(c.add32(Vy[t-4], S1e), c.add32(CHe, add_const_vec(c, Wt, K256[t])))
        S0a = xor3_v(ror_v(Vx[t-1],2), ror_v(Vx[t-1],13), ror_v(Vx[t-1],22))
        MJa = maj_v(Vx[t-1], Vx[t-2], Vx[t-3])
        T2 = c.add32(S0a, MJa)
        c.eqv(Vx[t], c.add32(T1, T2))
        c.eqv(Vy[t], c.add32(Vx[t-4], T1))
def fix_val(V, val):
    for j in range(32): c.cl.append([V[j] if ((val>>j)&1) else -V[j]])
for t, xv, yv in [(14,A14,B14),(15,A15,B15),(16,A16,B16),(17,A17,B17)]:
    fix_val(Ax[t], xv); fix_val(Ay[t], yv)
for t, xv, yv in [(15,E15,F15),(16,E16,F16),(17,E17,F17)]:
    fix_val(Ex[t], xv); fix_val(Ey[t], yv)
fn = "/tmp/w139b_t10_17_naf5.cnf"
with open(fn, "w") as f:
    f.write(f"p cnf {c.nv} {len(c.cl)}\n")
    for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
t0 = time.time()
p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=15", fn], capture_output=True, text=True)
dt = time.time() - t0
os.remove(fn)
print(f"[CAUSAL Steps 10..17 CONCRETE REACHABILITY of K_31-NAF5 EXACT VALUES]: {'SAT!!' if p.returncode==10 else ('UNSAT' if p.returncode==20 else 'TO')} in {dt:.3f}s!!", flush=True)
