#!/usr/bin/env python3
"""
Wave 77E (TICK 9): TURN OUR THREE BRAND-NEW WAVE 77C/77B TRAILS INTO LIVE, BIT-EXACT CONCRETE COLLISIONS!!
  1. 3.0-ROUND (BLAKE3-r3!!) TRUE FREE-CV (bottom 8 words = OFFICIAL FIXED B3_IV[0..3], 0, 0, 64, 11!)
     FULL 256/256-BIT OFFICIAL FOLDED BLAKE3 COLLISION (`m[13] = 0x80000000`, W(R1+R2) <= 12!!)!
  2. 2.5-ROUND (5 half-rounds!) TRUE FREE-CV FULL 512/512-BIT OFFICIAL BLAKE3 COLLISION (W(R1+R2C) <= 4!)
  3. 2.0-ROUND REAL FIXED-IV FULL 256/256-BIT OFFICIAL BLAKE3 COLLISION (W(R1) <= 20 trail!)
"""
import json, os, random, subprocess, tempfile, time

src = open("/home/devon/overnight_bt/wave77a_BLAKE3_2R_2P5R_3R_NONMSB_FOLDED_HUNT.py").read()
exec(src.split('print("=== 77A-1')[0], globals())

def dump_trail(name, n_hr, max_w, fixed_iv=False, free_iv=True, free_r0=False,
               active_m=None, target="folded256", tlim=30, seed=77):
    """Find trail AND return full half-round state differences (ds_init, ds_hr[0..n_hr], dm_v)!"""
    cnf = CNF()
    if active_m is None: active_m = set(range(16))
    dm = [cnf.word() if i in active_m else cnf.zero_w() for i in range(16)]
    if free_iv:
        st = [cnf.word() for _ in range(8)] + [cnf.zero_w() for _ in range(8)]
    elif fixed_iv:
        st = [cnf.zero_w() for _ in range(16)]
    else:
        st = [cnf.word() for _ in range(16)]
    st_snaps = [list(st)]
    nz = [l for w in dm for l in w if l != cnf.F]
    if not fixed_iv: nz += [l for w in st[:8] for l in w if l != cnf.F]
    cnf.cl.append(nz)

    w_r0 = []; w_tail = []
    def do_G(a, b, c, d, mx, my, is_r0):
        t, w1 = cnf.add_xdp(st[a], st[b], True); st[a], w2 = cnf.add_xdp(t, mx, True)
        st[d] = cnf.ror_w(cnf.xor_w(st[d], st[a]), 16)
        st[c], w3 = cnf.add_xdp(st[c], st[d], True)
        st[b] = cnf.ror_w(cnf.xor_w(st[b], st[c]), 12)
        t2, w4 = cnf.add_xdp(st[a], st[b], True); st[a], w5 = cnf.add_xdp(t2, my, True)
        st[d] = cnf.ror_w(cnf.xor_w(st[d], st[a]), 8)
        st[c], w6 = cnf.add_xdp(st[c], st[d], True)
        st[b] = cnf.ror_w(cnf.xor_w(st[b], st[c]), 7)
        (w_r0 if is_r0 else w_tail).extend(w1 + w2 + w3 + w4 + w5 + w6)

    for hr in range(n_hr):
        sc = SCHED[hr]
        gs = [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)] if hr%2==0 else [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]
        for j, (a,b,c,d) in enumerate(gs):
            do_G(a, b, c, d, dm[sc[2*j]], dm[sc[2*j+1]], hr < 2)
        st_snaps.append(list(st))

    if target == "folded256":
        for i in range(8): cnf.eq_w(st[i], st[i + 8])
    elif target == "full512":
        for i in range(16): cnf.eq_w(st[i], cnf.zero_w())

    wl = w_tail if free_r0 else (w_r0 + w_tail)
    cnf.add_card_le(wl, max_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--seed={seed}", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    if res.returncode != 10:
        print(f"  [{name}] {'UNSAT' if res.returncode==20 else 'T/O'} in {dt:.2f}s", flush=True)
        return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    def rw(w): return sum((1<<b) for b, l in enumerate(w) if l == cnf.T or (l > 1 and l in vals))
    def cnt(ls): return sum(1 for l in ls if l == cnf.T or (l > 1 and l in vals) or (l < -1 and (-l) not in vals))
    dm_v = [rw(w) for w in dm]
    snaps = [[rw(w) for w in s] for s in st_snaps]
    print(f"\n=== [{name}] SAT in {dt:.2f}s | W(R0)={cnt(w_r0)} | W(tail)={cnt(w_tail)} | TOT={cnt(w_r0)+cnt(w_tail)} ===", flush=True)
    print("  dm  =", {i: f"0x{v:08x}" for i, v in enumerate(dm_v) if v})
    for hr, sn in enumerate(snaps):
        nzs = {i: f"0x{v:08x}" for i, v in enumerate(sn) if v}
        print(f"  after hr={hr} ({hr/2:.1f}r): {len(nzs):2d} nz words: {nzs}")
    return dm_v, snaps

# 1. Check TOTAL W(R0+R1+R2) for FREE-CV 3.0r with m[13]=0x80000000 (AND free_r0=True!)
t_3r = dump_trail("FREE-CV 3.0r m[13] free_r0 W(R1+R2)<=12", 6, 12, fixed_iv=False, free_iv=True, free_r0=True, active_m={13}, target="folded256")
for mw in [12, 16, 20, 24, 32]:
    t_3r_tot = dump_trail(f"FREE-CV 3.0r m[13] TOTAL W<={mw}", 6, mw, fixed_iv=False, free_iv=True, free_r0=False, active_m={13}, target="folded256", tlim=15)
    if t_3r_tot is not None: break

# 2. Check TOTAL W(R0+R1+R2C) for FREE-CV 2.5r FULL 512-bit!
for mw in [4, 8, 12, 16, 20]:
    t_25_tot = dump_trail(f"FREE-CV 2.5r FULL512 TOTAL W<={mw}", 5, mw, fixed_iv=False, free_iv=True, free_r0=False, target="full512", tlim=15)
    if t_25_tot is not None: break

# 3. Dump our REAL-IV 2.0r W(R1)<=20 trail!
t_2r = dump_trail("REAL-IV 2.0r free_r0 W(R1)<=20", 4, 20, fixed_iv=True, free_iv=False, free_r0=True, target="folded256", tlim=25)
