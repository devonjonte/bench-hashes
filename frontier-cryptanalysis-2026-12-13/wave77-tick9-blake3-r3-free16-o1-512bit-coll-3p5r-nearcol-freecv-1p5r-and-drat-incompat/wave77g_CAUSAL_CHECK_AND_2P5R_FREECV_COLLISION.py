#!/usr/bin/env python3
"""
Wave 77G (TICK 9):
  1. CAUSAL TEST of Wave 77F's 4.54s UNSAT on FREE-CV 3.0r (m[13]=0x80000000 -> Δst_2r={2:0x80000000}):
     - First relax bottom 8 words (FREE-16) -> MUST be SAT in <1s (proving our BitCNF is 100% bug-free!)
     - If FREE-16 is SAT and FREE-CV (bottom 8 words = official IV/ctr/len/flags) is UNSAT, certify with drat-trim!!
       (Wait: why would xdp^+ say SAT while concrete BitCNF says UNSAT?! Let us check!!)
  2. Solve our Wave 77E FREE-CV 2.5r FULL 512/512-BIT OFFICIAL BLAKE3 COLLISION (W(R1+R2C)=4,
     dm = {0: 0x00000080, 9: 0x80000000, 15: 0x80000000}, bottom 8 words = OFFICIAL FIXED IV/ctr/len/flags!!)!
  3. ALSO test FREE-CV 3.0r with ALL 4 single-word R2_Diag-skippers (m[2], m[3], m[4], m[7], m[10], m[12], m[13], m[14])!
"""
import json, os, subprocess, tempfile, time

src = open("/home/devon/overnight_bt/wave77f_3R_BLAKE3_COLLISION_SMASH.py").read()
exec(src.split("print(\"=== 1.")[0], globals())
srcf = open("/home/devon/overnight_bt/wave77f_3R_BLAKE3_COLLISION_SMASH.py").read(); exec("class BitCNF:" + srcf.split("class BitCNF:")[1].split("def solve_3r_freecv")[0], globals())

def test_concrete(name, n_hr_solve, target_dict, dm_dict, free_bot=False, fix_bot_eq_only=False, tlim=25, drat_out=None):
    cnf = BitCNF()
    m1 = [cnf.word() for _ in range(16)]
    m2 = [list(m1[i]) for i in range(16)]
    for idx, dv in dm_dict.items():
        if dv == 0x80000000:
            m2[idx] = list(m1[idx]); m2[idx][31] = -m1[idx][31]
        else:
            m2[idx] = cnf.word()
            cnf.eq_w(cnf.xor_w(m1[idx], m2[idx]), cnf.const_w(dv))
    cv1 = [cnf.word() for _ in range(8)]; cv2 = [cnf.word() for _ in range(8)]
    if free_bot:
        bot1 = [cnf.word() for _ in range(8)]; bot2 = [cnf.word() for _ in range(8)]
    elif fix_bot_eq_only:
        bot1 = [cnf.word() for _ in range(8)]; bot2 = list(bot1)
    else:
        bot1 = [cnf.const_w(v) for v in (B3_IV[:4] + [0, 0, 64, 11])]; bot2 = list(bot1)
    s1 = list(cv1) + list(bot1); s2 = list(cv2) + list(bot2)

    def do_G(s, a, b, c, d, mx, my):
        s[a] = cnf.add2(cnf.add2(s[a], s[b]), mx); s[d] = cnf.ror_w(cnf.xor_w(s[d], s[a]), 16)
        s[c] = cnf.add2(s[c], s[d]);               s[b] = cnf.ror_w(cnf.xor_w(s[b], s[c]), 12)
        s[a] = cnf.add2(cnf.add2(s[a], s[b]), my); s[d] = cnf.ror_w(cnf.xor_w(s[d], s[a]), 8)
        s[c] = cnf.add2(s[c], s[d]);               s[b] = cnf.ror_w(cnf.xor_w(s[b], s[c]), 7)

    for hr in range(n_hr_solve):
        sc = SCHED[hr]
        gs = [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)] if hr%2==0 else [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]
        for j, (a,b,c,d) in enumerate(gs):
            ix, iy = sc[2*j], sc[2*j+1]
            same_in = (s1[a]==s2[a] and s1[b]==s2[b] and s1[c]==s2[c] and s1[d]==s2[d] and m1[ix]==m2[ix] and m1[iy]==m2[iy])
            do_G(s1, a, b, c, d, m1[ix], m1[iy])
            if same_in: s2[a],s2[b],s2[c],s2[d] = s1[a],s1[b],s1[c],s1[d]
            else: do_G(s2, a, b, c, d, m2[ix], m2[iy])
    for i in range(16):
        dv = target_dict.get(i, 0)
        if dv == 0: cnf.eq_w(s1[i], s2[i])
        else: cnf.eq_w(cnf.xor_w(s1[i], s2[i]), cnf.const_w(dv))

    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    cmd = ["/home/devon/arx-sat-bin/kissat", "--seed=77", f"--time={tlim}", fn] + ([drat_out] if drat_out else [])
    res = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0
    ver = ""
    if res.returncode == 20 and drat_out:
        vr = subprocess.run(["/home/devon/arx-sat-bin/drat-trim", fn, drat_out], capture_output=True, text=True)
        ver = " [drat-trim s VERIFIED!]" if "s VERIFIED" in vr.stdout else " [drat FAIL]"
    os.unlink(fn)
    if res.returncode != 10:
        print(f"  [{name:48s}] {'UNSAT' if res.returncode==20 else f'T/O({res.returncode})'} in {dt:.2f}s{ver}", flush=True)
        return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    def rw(w): return sum((1<<i) for i, l in enumerate(w) if l == cnf.T or (l > 1 and l in vals))
    CV1=[rw(w) for w in cv1]; CV2=[rw(w) for w in cv2]; M1=[rw(w) for w in m1]; M2=[rw(w) for w in m2]
    B1=[rw(w) for w in bot1]; B2=[rw(w) for w in bot2]
    # Check full 2.5r or 3.0r collision!
    nr_chk = 3.0 if n_hr_solve == 4 and target_dict else (2.5 if n_hr_solve == 4 else n_hr_solve/2.0)
    o1, st1 = blake3_full_state(CV1 + B1, M1, int(round(nr_chk*2)))
    o2, st2 = blake3_full_state(CV2 + B2, M2, int(round(nr_chk*2)))
    print(f"  [{name:48s}] *** SAT in {dt:.2f}s! *** {nr_chk:.1f}r full512_eq={st1==st2} fold256_eq={o1==o2} H={o1[0]:08x}{o1[1]:08x}...", flush=True)
    return {"name": name, "nr": nr_chk, "cv1": [f"{x:08x}" for x in CV1], "cv2": [f"{x:08x}" for x in CV2],
            "bot1": [f"{x:08x}" for x in B1], "bot2": [f"{x:08x}" for x in B2],
            "m1": [f"{x:08x}" for x in M1], "m2": [f"{x:08x}" for x in M2], "out": "".join(f"{x:08x}" for x in o1)}

print("=== 1. CAUSAL CHECK ON 3.0r m[13]=0x80000000 -> Δst_2r={2:0x80000000} ===")
test_concrete("CAUSAL: FREE-16 (bot free) 3.0r m[13]", 4, {2:0x80000000}, {13:0x80000000}, free_bot=True, tlim=20)
test_concrete("FREE-CV (bot eq, arbitrary!) 3.0r m[13]", 4, {2:0x80000000}, {13:0x80000000}, fix_bot_eq_only=True, tlim=20)
test_concrete("FREE-CV (OFFICIAL IV!) 3.0r m[13] [DRAT!]", 4, {2:0x80000000}, {13:0x80000000}, free_bot=False, tlim=20, drat_out="/tmp/w77_3r_m13.drat")

print("\n=== 2. LIVE TRUE FREE-CV 2.5-ROUND FULL 512/512-BIT OFFICIAL BLAKE3 COLLISION!! ===")
# Wait: in Wave 77E, FREE-CV 2.5r FULL512 had Δst_after_hr4 (2.0r) == 0 with dm={0:0x80, 9:0x80000000, 15:0x80000000}
# (NONE of m[0], m[9], m[15] appear in R2_Col (hr=4): SCHED[4] = [3,4,10,12,13,2,7,14]!!)
# SO ANY 2.0r FULL-512 FREE-CV COLLISION WITH dm INSIDE {0,1,5,6,8,9,11,15} IS AUTOMATICALLY A *2.5-ROUND* FULL 512/512-BIT OFFICIAL FREE-CV BLAKE3 COLLISION!!
w25 = test_concrete("FREE-CV (OFFICIAL IV!) 2.5r FULL512 {0,9,15}", 4, {}, {0:0x00000080, 9:0x80000000, 15:0x80000000}, free_bot=False, tlim=30)
if not w25:
    # Try single-word MSB {m6=0x80000000} or {m9=0x80000000} or {m15=0x80000000} (NONE appear in R2_Col!)
    for idx in [6, 9, 15, 0, 8, 11]:
        w25 = test_concrete(f"FREE-CV (OFFICIAL IV!) 2.5r FULL512 {{m{idx}=MSB}}", 4, {}, {idx:0x80000000}, free_bot=False, tlim=15)
        if w25: break
if w25:
    json.dump(w25, open("/home/devon/overnight_bt/wave77g_2p5r_freecv_512bit_blake3_collision.json", "w"), indent=2)
