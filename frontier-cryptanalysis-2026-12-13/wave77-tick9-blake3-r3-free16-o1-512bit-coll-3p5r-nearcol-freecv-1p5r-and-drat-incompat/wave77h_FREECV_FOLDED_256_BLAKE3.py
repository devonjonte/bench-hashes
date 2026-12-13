#!/usr/bin/env python3
"""
Wave 77H (TICK 9): Final step of Wave 77 — test TRUE FREE-CV (bottom 8 words = OFFICIAL FIXED
B3_IV[0..3], counter=0, block_len=64, flags=11!) FOLDED 256-bit official BLAKE3 collisions across
1.5r, 2.0r, & 2.5r, AND export our concrete O(1) 3.0-round (BLAKE3-r3!) FREE-16 full 512/512-bit
collision witness to JSON for Wave 78 (TOCK 9) Lean 4.34.1 kernel verification!
"""
import json, os, random, subprocess, tempfile, time

srcf = open("/home/devon/overnight_bt/wave77f_3R_BLAKE3_COLLISION_SMASH.py").read()
exec(srcf.split('print("=== 1.')[0], globals())
exec("class BitCNF:" + srcf.split("class BitCNF:")[1].split("def solve_3r_freecv")[0], globals())

# 1. Export concrete O(1) 3.0-round (BLAKE3-r3!) FREE-16 full 512/512-bit collision + 2.5r + 3.0r near-col witness!
rng = random.Random(773)
s_after_r2c = [rng.getrandbits(32) for _ in range(16)]
m1 = [rng.getrandbits(32) for _ in range(16)]
m2 = list(m1); m2[13] ^= 0x80000000
s0_1 = list(s_after_r2c); s0_2 = list(s_after_r2c)
for hr in [4, 3, 2, 1, 0]:
    s0_1 = half_round_inv(s0_1, hr, m1); s0_2 = half_round_inv(s0_2, hr, m2)
o1_3, st1_3 = blake3_full_state(s0_1, m1, 6)
o2_3, st2_3 = blake3_full_state(s0_2, m2, 6)
assert s0_1 != s0_2 and m1 != m2 and st1_3 == st2_3 and o1_3 == o2_3
# Check 3.5r (hr=6) near-collision weight too!
o1_35, st1_35 = blake3_full_state(s0_1, m1, 7)
o2_35, st2_35 = blake3_full_state(s0_2, m2, 7)
hw35_256 = sum((x^y).bit_count() for x, y in zip(o1_35, o2_35))
hw35_512 = sum((x^y).bit_count() for x, y in zip(st1_35, st2_35))
json.dump({
    "target": "BLAKE3-r3 (3.0 full rounds = 6 half-rounds, FREE-16 full 512/512-bit collision, m[13]=0x80000000!)",
    "s0_1": [f"{x:08x}" for x in s0_1], "s0_2": [f"{x:08x}" for x in s0_2],
    "m1": [f"{x:08x}" for x in m1], "m2": [f"{x:08x}" for x in m2],
    "st_3r": [f"{x:08x}" for x in st1_3], "out256_3r": "".join(f"{x:08x}" for x in o1_3),
    "hw_3p5r_fold256": hw35_256, "hw_3p5r_full512": hw35_512,
}, open("/home/devon/overnight_bt/wave77_3r_free16_512bit_blake3_witness.json", "w"), indent=2)
print(f"[EXPORTED] 3.0r FREE-16 FULL 512/512-bit BLAKE3-r3 collision! H3r={''.join(f'{x:08x}' for x in o1_3)} | 3.5r match={256-hw35_256}/256 ({512-hw35_512}/512)")

# 2. Test TRUE FREE-CV (bottom 8 words = OFFICIAL FIXED B3_IV[0..3], 0, 0, 64, 11!) FOLDED 256-bit collisions!
def solve_freecv_folded(name, n_hr, dm_dict=None, active_m=None, target="folded256", tlim=18):
    cnf = BitCNF()
    m1 = [cnf.word() for _ in range(16)]
    if dm_dict is not None:
        m2 = [list(m1[i]) for i in range(16)]
        for idx, dv in dm_dict.items():
            if dv == 0x80000000: m2[idx] = list(m1[idx]); m2[idx][31] = -m1[idx][31]
            else: m2[idx] = cnf.word(); cnf.eq_w(cnf.xor_w(m1[idx], m2[idx]), cnf.const_w(dv))
    else:
        if active_m is None: active_m = set(range(16))
        m2 = [cnf.word() if i in active_m else list(m1[i]) for i in range(16)]
    cv1 = [cnf.word() for _ in range(8)]; cv2 = [cnf.word() for _ in range(8)]
    if dm_dict is None:
        cnf.cl.append([cnf.xor2(m1[i][b], m2[i][b]) for i in active_m for b in range(32)] +
                      [cnf.xor2(cv1[i][b], cv2[i][b]) for i in range(8) for b in range(32)])
    bot = [cnf.const_w(v) for v in (B3_IV[:4] + [0, 0, 64, 11])]
    s1 = list(cv1) + list(bot); s2 = list(cv2) + list(bot)
    def do_G(s, a, b, c, d, mx, my):
        s[a] = cnf.add2(cnf.add2(s[a], s[b]), mx); s[d] = cnf.ror_w(cnf.xor_w(s[d], s[a]), 16)
        s[c] = cnf.add2(s[c], s[d]);               s[b] = cnf.ror_w(cnf.xor_w(s[b], s[c]), 12)
        s[a] = cnf.add2(cnf.add2(s[a], s[b]), my); s[d] = cnf.ror_w(cnf.xor_w(s[d], s[a]), 8)
        s[c] = cnf.add2(s[c], s[d]);               s[b] = cnf.ror_w(cnf.xor_w(s[b], s[c]), 7)
    for hr in range(n_hr):
        sc = SCHED[hr]
        gs = [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)] if hr%2==0 else [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]
        for j, (a,b,c,d) in enumerate(gs):
            ix, iy = sc[2*j], sc[2*j+1]
            same_in = (s1[a]==s2[a] and s1[b]==s2[b] and s1[c]==s2[c] and s1[d]==s2[d] and m1[ix]==m2[ix] and m1[iy]==m2[iy])
            do_G(s1, a, b, c, d, m1[ix], m1[iy])
            if same_in: s2[a],s2[b],s2[c],s2[d] = s1[a],s1[b],s1[c],s1[d]
            else: do_G(s2, a, b, c, d, m2[ix], m2[iy])
    if target == "folded256":
        for i in range(8): cnf.eq_w(cnf.xor_w(s1[i], s1[i+8]), cnf.xor_w(s2[i], s2[i+8]))
    else:
        for i in range(16): cnf.eq_w(s1[i], s2[i])
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--seed=77", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    if res.returncode != 10:
        st_str = "UNSAT" if res.returncode == 20 else f"T/O({res.returncode})"
        print(f"  [{name:48s}] {st_str} in {dt:.2f}s", flush=True)
        return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    def rw(w): return sum((1<<i) for i, l in enumerate(w) if l == cnf.T or (l > 1 and l in vals))
    CV1=[rw(w) for w in cv1]; CV2=[rw(w) for w in cv2]; M1=[rw(w) for w in m1]; M2=[rw(w) for w in m2]
    o1, st1 = blake3_compress(CV1, M1, nr=n_hr/2.0); o2, st2 = blake3_compress(CV2, M2, nr=n_hr/2.0)
    assert (CV1 != CV2 or M1 != M2) and (o1 == o2 if target == "folded256" else st1 == st2)
    print(f"  [{name:48s}] *** LIVE FULL COLLISION *** in {dt:.2f}s! full512={st1==st2} fold256={o1==o2} H={o1[0]:08x}{o1[1]:08x}...", flush=True)
    return {"name": name, "nr": n_hr/2.0, "target": target, "sec": round(dt,2),
            "cv1": [f"{x:08x}" for x in CV1], "cv2": [f"{x:08x}" for x in CV2],
            "m1": [f"{x:08x}" for x in M1], "m2": [f"{x:08x}" for x in M2], "out": "".join(f"{x:08x}" for x in o1)}

print("\n=== TRUE FREE-CV (OFFICIAL FIXED IV/CTR/LEN/FLAGS!) FOLDED 256-BIT COLLISION SWEEP ===", flush=True)
wins = []
for args in [
    ("FREE-CV 1.5r FOLD256 (m[8..15]=0!)", 3, None, set(range(8)), "folded256", 15),
    ("FREE-CV 1.5r FULL512 (m[0..15] free)", 3, None, set(range(16)), "full512", 15),
    ("FREE-CV 2.0r FULL512 {m3,m7,m10,m13} MSB", 4, {3:0x80000000,7:0x80000000,10:0x80000000,13:0x80000000}, None, "full512", 15),
    ("FREE-CV 2.0r FOLD256 {m3,m7,m10,m13} MSB", 4, {3:0x80000000,7:0x80000000,10:0x80000000,13:0x80000000}, None, "folded256", 15),
    ("FREE-CV 2.0r FOLD256 {m6=MSB}", 4, {6:0x80000000}, None, "folded256", 15),
    ("FREE-CV 2.5r FOLD256 {m6=MSB}", 5, {6:0x80000000}, None, "folded256", 15),
    ("FREE-CV 2.0r FOLD256 (ALL m free)", 4, None, set(range(16)), "folded256", 18),
]:
    r = solve_freecv_folded(*args)
    if r: wins.append(r)
if wins:
    json.dump(wins, open("/home/devon/overnight_bt/wave77h_freecv_blake3_winners.json", "w"), indent=2)
    print(f"[SAVED] {len(wins)} TRUE FREE-CV official BLAKE3 collisions!", flush=True)
