#!/usr/bin/env python3
"""
Wave 78A (TOCK 9):
  1. Pinpoint the EXACT algebraic reason Wave 77G proved FREE-CV 3.0r m[13]=MSB (W_xdp=12) and
     FREE-CV 2.5r FULL512 {m6,m9,m15,m0,m8,m11} strictly UNSAT!
     Test: how many words of bottom-8 (st[8..15]) must be equal for UNSAT to trigger?!
  2. Test ALL 16/16 single-word MSB differences on 2.0r FULL512 TRUE FREE-CV (Δst_0[8..15]==0)
     AND test ARBITRARY 32-bit single-word Δm[k] != 0 on 2.5r FULL512 TRUE FREE-CV!
"""
import os, subprocess, tempfile, time

srcf = open("/home/devon/overnight_bt/wave77f_3R_BLAKE3_COLLISION_SMASH.py").read()
exec(srcf.split('print("=== 1.')[0], globals())
exec("class BitCNF:" + srcf.split("class BitCNF:")[1].split("def solve_3r_freecv")[0], globals())

def run_test(name, n_hr, target_dict, dm_dict=None, single_free_m=None, n_bot_eq=8, official_iv=True, tlim=12, drat_out=None):
    cnf = BitCNF()
    m1 = [cnf.word() for _ in range(16)]
    m2 = [list(m1[i]) for i in range(16)]
    if dm_dict is not None:
        for idx, dv in dm_dict.items():
            if dv == 0x80000000: m2[idx] = list(m1[idx]); m2[idx][31] = -m1[idx][31]
            else: m2[idx] = cnf.word(); cnf.eq_w(cnf.xor_w(m1[idx], m2[idx]), cnf.const_w(dv))
    elif single_free_m is not None:
        m2[single_free_m] = cnf.word()
        cnf.cl.append([cnf.xor2(m1[single_free_m][b], m2[single_free_m][b]) for b in range(32)])
    cv1 = [cnf.word() for _ in range(8)]; cv2 = [cnf.word() for _ in range(8)]
    bot_vals = B3_IV[:4] + [0, 0, 64, 11]
    bot1 = [cnf.const_w(bot_vals[i]) if (official_iv and i < n_bot_eq) else cnf.word() for i in range(8)]
    bot2 = [bot1[i] if i < n_bot_eq else cnf.word() for i in range(8)]
    s1 = list(cv1) + list(bot1); s2 = list(cv2) + list(bot2)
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
    for i in range(16):
        dv = target_dict.get(i, 0)
        if dv == 0: cnf.eq_w(s1[i], s2[i])
        else: cnf.eq_w(cnf.xor_w(s1[i], s2[i]), cnf.const_w(dv))
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    cmd = ["/home/devon/arx-sat-bin/kissat", "--seed=78", f"--time={tlim}", fn] + ([drat_out] if drat_out else [])
    res = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0
    ver = ""
    if res.returncode == 20 and drat_out:
        vr = subprocess.run(["/home/devon/arx-sat-bin/drat-trim", fn, drat_out], capture_output=True, text=True)
        ver = " [drat-trim s VERIFIED!]" if "s VERIFIED" in vr.stdout else " [drat FAIL]"
    os.unlink(fn)
    st = "SAT" if res.returncode == 10 else ("UNSAT" if res.returncode == 20 else f"T/O({res.returncode})")
    print(f"  [{name:46s}] {st:5s} in {dt:5.2f}s{ver}", flush=True)
    return st

print("=== 1. PHASE BOUNDARY: HOW MANY EQUAL BOTTOM WORDS (st[8..8+k-1]) FORCE UNSAT ON 3.0r m[13]=MSB? ===")
for k in [0, 1, 2, 3, 4, 5, 6, 7, 8]:
    run_test(f"3.0r m[13]=MSB n_bot_eq={k}/8", 4, {2:0x80000000}, {13:0x80000000}, n_bot_eq=k, official_iv=False, tlim=12)

print("\n=== 2. ALL 16/16 SINGLE-WORD MSB CENSUS ON TRUE FREE-CV 2.0r FULL512 (OFFICIAL IV!) ===")
res16 = {}
for w in range(16):
    st = run_test(f"FREE-CV 2.0r FULL512 {{m{w:2d}=MSB}}", 4, {}, {w:0x80000000}, n_bot_eq=8, official_iv=True, tlim=12)
    res16[w] = st
print("Summary 2.0r FREE-CV single-word MSB:", {s: sum(1 for v in res16.values() if v == s) for s in set(res16.values())})

print("\n=== 3. ARBITRARY 32-BIT SINGLE-WORD Δm[k]!=0 ON TRUE FREE-CV 2.0r FULL512 (R2_Col-skippers!) ===")
for w in [0, 1, 5, 6, 8, 9, 11, 15]:
    run_test(f"FREE-CV 2.0r FULL512 {{m{w:2d}=ANY32!}} [DRAT]", 4, {}, single_free_m=w, n_bot_eq=8, official_iv=True, tlim=15,
             drat_out=f"/tmp/w78_freecv_2r_m{w}.drat")
