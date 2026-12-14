import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1
from wave121g_SHA256_R40_W39_NZ_LC_AND_R39_EIGEN_MODULAR_LIFT import K256
from wave129b_SHA256_R39_B31_SIGNED_BIT_CHARACTERISTIC_SOLVER import (
    build_sha256_signed_cnf, fix_sd_bit, fix_sd_word_zero
)
from wave129f_SHA256_R39_B31_CONCRETE_PAIR_LIFT_AND_REAL_PROB import add_const_vec, ror_v, constrain_concrete_pair_to_sd

M = M32
rotl = lambda x, n: ((x << n) | (x >> (32 - n))) & M
rotr = lambda x, n: ((x >> n) | (x << (32 - n))) & M
S1 = lambda x: rotr(x, 6) ^ rotr(x, 11) ^ rotr(x, 25)
S0 = lambda x: rotr(x, 2) ^ rotr(x, 13) ^ rotr(x, 22)
ch = lambda x, y, z: (x & y) ^ ((~x & M) & z)
maj = lambda x, y, z: (x & y) ^ (x & z) ^ (y & z)

# K_31 flip-b0 exact target words at Steps 14..17!
H = 1 << 31; Y = 0x00100040; Z = 0x06020000
A14, B14 = rotl(0xbd4f5653, 1), rotl(0xfd4b5673, 1)
A15, B15 = rotl(0x269f8f4f, 1), rotl(0x36998e6f, 1)
A16, B16 = rotl(0xcc8fd4cb, 1), rotl(0xc98ed4cb, 1)
A17, B17 = rotl(0xce7b54b4, 1), rotl(0xce7b54b4, 1)
E15, F15 = rotl(0xd2c3ec33, 1), rotl(0xc2c3ec33, 1)
E16, F16 = rotl(0x9776869e, 1), rotl(0x9776879e, 1)
E17, F17 = rotl(0x771adf7e, 1) ^ 1, rotl(0xf798437f, 1) ^ 1
E14 = 0; F14 = (E14 - (B14 - A14) - (S1(F17) - S1(E17)) - (ch(F17, F16, F15) - ch(E17, E16, E15))) & M

def pair_to_sd(x, y):
    return [((y>>j)&1) - ((x>>j)&1) for j in range(32)]

# Concrete GOOD-CLASS b=31 modular ΔW[8..17] from wave131i!
# Find exact ΔW[8..17] once (remember W[8], W[10], W[17]=2^31, W[12]=-0x00205000, W[9]=W[16], W[11])!
import random
rng = random.Random(13199)
for _ in range(50000):
    c8 = rng.getrandbits(32); c8p = c8 ^ H
    dw9 = (s0(c8) - s0(c8p)) & M
    need_one = (~s0(c8)) & 0x11002000
    c16 = (rng.getrandbits(32) & (~0x11002000 & M)) | need_one
    if ((s0((c16 + dw9)&M) - s0(c16)) & M) == ((-Z)&M):
        w8, w8p, dw9_good, w16, w16p = c8, c8p, dw9, c16, (c16+dw9)&M; break
for _ in range(50000):
    c12 = rng.getrandbits(32) | 0x00205000; c12p = (c12 - 0x00205000) & M
    dw11 = (s0(c12) - s0(c12p)) & M
    need_one = (~s0(c12)) & 0x14044aa8
    c11 = (rng.getrandbits(32) & (~0x14044aa8 & M)) | need_one
    if ((s0((c11 + dw11)&M) - s0(c11)) & M) == ((-0x40018341)&M):
        w12, w12p, dw11_good, w11, w11p = c12, c12p, dw11, c11, (c11+dw11)&M; break

dw_map = {8: H, 9: dw9_good, 10: H, 11: dw11_good, 12: (-0x00205000)&M, 13: 0, 14: 0, 15: 0, 16: dw9_good, 17: H}
print("b=31 GOOD-CLASS ΔW[8..17]:", {k: hex(v) for k, v in dw_map.items()}, flush=True)

# === [1] STEP 1: SIGNED-BIT FRONT BRIDGE Steps 8..17 LOCKED TO K_31 flip-b0 AT Steps 14..17! ===
def solve_signed_front(args):
    tag, max_act, tmax = args
    c, A, E, dW, _ = build_sha256_signed_cnf(dw_map, 8, 17, zero_in=True, zero_out=False, max_act=None)
    # Lock Steps 14..17 to K_31 flip-b0 signed bits!
    for t, (x, y) in [(14,(A14,B14)), (15,(A15,B15)), (16,(A16,B16)), (17,(A17,B17))]:
        for j, d in enumerate(pair_to_sd(x, y)): fix_sd_bit(c, A[t][j], d)
    for t, (x, y) in [(15,(E15,F15)), (16,(E16,F16)), (17,(E17,F17))]:
        for j, d in enumerate(pair_to_sd(x, y)): fix_sd_bit(c, E[t][j], d)
    # Also fix ΔE14 modularly via sum? Wait: E14 only needs ΔE14 + ΔS1(E17) + ΔCh(E17,E16,E15) == -ΔA14!
    # Fix E[14] modularly to (F14 - E14) & M!
    from wave129b_SHA256_R39_B31_SIGNED_BIT_CHARACTERISTIC_SOLVER import fix_sd_word_mod
    fix_sd_word_mod(c, E[14], (F14 - E14) & M)

    if max_act is not None:
        w_vars = []
        for t in range(8, 14):
            for W in (A[t], E[t]):
                for p, n in W:
                    v = c.new(); c.cl.extend([[-p,v],[-n,v],[-v,p,n]]); w_vars.append(v)
        c.at_most(w_vars, max_act)
    fn = f"/tmp/w131l_{tag}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {c.nv} {len(c.cl)}\n")
        for cl in c.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    st = "SAT!!" if p.returncode==10 else ("UNSAT" if p.returncode==20 else "TO")
    if st != "SAT!!": return (tag, st, dt, None)
    vals = {int(t) for ln in p.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
    rd = lambda W: [(1 if p in vals else (-1 if n in vals else 0)) for p, n in W]
    rows = {t: (rd(A[t]), rd(E[t]), rd(dW[t])) for t in range(8, 18)}
    tot8_13 = sum(sum(1 for x in rows[t][0] if x)+sum(1 for x in rows[t][1] if x) for t in range(8, 14))
    return (tag, st, dt, {"tot8_13": tot8_13, "rows": rows})

if __name__ == "__main__":
    print("\n=== [1] SIGNED-BIT FRONT BRIDGE Steps 8..17 -> K_31 flip-b0!! ===", flush=True)
    s_tasks = [("free", None, 20), ("a180", 180, 20), ("a140", 140, 20), ("a110", 110, 20),
               ("a90", 90, 25), ("a75", 75, 25), ("a60", 60, 25), ("a48", 48, 25)]
    best_front = None
    with ProcessPoolExecutor(max_workers=8) as ex:
        for tag, st, dt, info in ex.map(solve_signed_front, s_tasks):
            print(f"  [SIGNED {tag:6s}] {st:6s} ({dt:5.2f}s)" + (f" act(8..13)={info['tot8_13']}" if info else ""), flush=True)
            if info and (best_front is None or info["tot8_13"] < best_front["tot8_13"]):
                best_front = info
    if best_front:
        fmt = lambda sd: "".join("+" if x==1 else ("-" if x==-1 else ".") for x in reversed(sd))
        print(f"\n  BEST SIGNED FRONT BRIDGE (act8..13 = {best_front['tot8_13']}):", flush=True)
        for t in range(8, 18):
            sa, se, sw = best_front["rows"][t]
            print(f"    t={t:2d} | A({sum(x!=0 for x in sa):2d})={fmt(sa)} | E({sum(x!=0 for x in se):2d})={fmt(se)}", flush=True)
