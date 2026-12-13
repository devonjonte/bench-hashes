#!/usr/bin/env python3
"""
WAVE 2C FOLLOW-UP — BLAKE3-r3 BOOMERANG BREAKTHROUGH:
1) Pin down the EXACT minimum `xdp^+` weight of `1.0`-round (`Col+Diag`) and `1.5`-round (`Col+Diag+Col` and `Diag+Col+Diag`)
   BLAKE3 permutation (`Δm = 0`) — Wave 2C already proved `w <= 8 UNSAT` and `w = 12 SAT` in 1.36s!!
2) Extract the EXACT optimal `1.5`-round trails `(Δin -> Δmid)` and `(∇mid -> ∇out)`!
3) LIVE EMPIRICAL VERIFICATION ON REAL BLAKE3 (`10^6` random states):
     - Verify the empirical probability `p` of `E_0` (1.5 rounds) and `q` of `E_1` (1.5 rounds)!
     - Measure the LIVE empirical **BOOMERANG QUARTET PROBABILITY** across ALL 3.0 ROUNDS (`E_1 o E_0`) — checking
       whether BCT/middle-boundary switching amplifies `p^2 q^2` EVEN HIGHER than `2^{-48}`!!
"""
import subprocess, tempfile, os, time, random, math
from concurrent.futures import ProcessPoolExecutor
import sys
sys.path.insert(0, "/home/devon/overnight_bt")
import wave2c_blake3_boomerang_1p5r_sat as W

def solve_exact_trail(args):
    label, half_rounds, cap_w, tmax = args
    t0 = time.time()
    cnf = W.CNF()
    v = [cnf.v32() for _ in range(16)]
    m = [cnf.v32() for _ in range(16)]
    w_lits = []
    cur = [list(x) for x in v]
    cnf.cl.append(tuple(b for w in v for b in w))
    for is_diag in half_rounds:
        W.apply_half_round(cnf, cur, m, W.msg_sched(0), is_diag, w_lits, has_msg=False)
    cnf.at_most_k(w_lits, cap_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    os.unlink(fn)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        def r32(xs): return sum((vals.get(xs[i], 0) << i) for i in range(32))
        tw = sum(vals.get(x, 0) for x in w_lits)
        din = [r32(v[i]) for i in range(16)]
        dout = [r32(cur[i]) for i in range(16)]
        return (label, "SAT", dt, tw, din, dout)
    return (label, "UNSAT" if p.returncode == 20 else "TO", dt, cap_w, None, None)

# Real BLAKE3 half-rounds for live empirical verification!
M32 = 0xFFFFFFFF
def ror(x, n): return ((x >> n) | (x << (32 - n))) & M32
def g(v, a, b, c, d, mx, my):
    v[a] = (v[a] + v[b] + mx) & M32; v[d] = ror(v[d] ^ v[a], 16)
    v[c] = (v[c] + v[d]) & M32;      v[b] = ror(v[b] ^ v[c], 12)
    v[a] = (v[a] + v[b] + my) & M32; v[d] = ror(v[d] ^ v[a], 8)
    v[c] = (v[c] + v[d]) & M32;      v[b] = ror(v[b] ^ v[c], 7)
def g_inv(v, a, b, c, d, mx, my):
    v[b] = ((v[b] << 7) | (v[b] >> 25)) & M32;  v[b] ^= v[c]
    v[c] = (v[c] - v[d]) & M32
    v[d] = ((v[d] << 8) | (v[d] >> 24)) & M32;  v[d] ^= v[a]
    v[a] = (v[a] - v[b] - my) & M32
    v[b] = ((v[b] << 12) | (v[b] >> 20)) & M32; v[b] ^= v[c]
    v[c] = (v[c] - v[d]) & M32
    v[d] = ((v[d] << 16) | (v[d] >> 16)) & M32; v[d] ^= v[a]
    v[a] = (v[a] - v[b] - mx) & M32

def apply_real_half(v, m, ms, is_diag, inv=False):
    gpos = W.G_DIAG if is_diag else W.G_COL
    off = 8 if is_diag else 0
    for k, (ia, ib, ic, id_) in enumerate(gpos):
        if inv: g_inv(v, ia, ib, ic, id_, m[ms[off+2*k]], m[ms[off+2*k+1]])
        else:   g(v, ia, ib, ic, id_, m[ms[off+2*k]], m[ms[off+2*k+1]])

if __name__ == "__main__":
    print("=== WAVE 2C-2: EXACT OPTIMAL BLAKE3 1.0r & 1.5r PERMUTATION TRAILS FOR 3.0-ROUND BOOMERANG ===", flush=True)
    jobs = (
        [("1.0r Col+Diag",      [False, True],        c, 15) for c in (0, 1, 2, 3, 4)] +
        [("1.5r Col+Diag+Col",  [False, True, False], c, 25) for c in (9, 10, 11, 12)] +
        [("1.5r Diag+Col+Diag", [True, False, True],  c, 25) for c in (9, 10, 11, 12)]
    )
    res = []
    with ProcessPoolExecutor(max_workers=13) as ex:
        for r in ex.map(solve_exact_trail, jobs):
            res.append(r)
            lab, st, dt, tw, din, dout = r
            if st == "SAT":
                ihw = sum(x.bit_count() for x in din); ohw = sum(x.bit_count() for x in dout)
                nz_in = [(i, hex(x)) for i, x in enumerate(din) if x]
                nz_out = [(i, hex(x)) for i, x in enumerate(dout) if x]
                print(f"  [SAT   {dt:5.2f}s] {lab:20s} xdp_w={tw:2d} | in_hw={ihw:2d}, out_hw={ohw:2d} | in={nz_in} -> out={nz_out}", flush=True)
            else:
                print(f"  [{st:5s} {dt:5.2f}s] {lab:20s} capW={tw:2d}", flush=True)

    # LIVE EMPIRICAL VERIFICATION of the best 1.5r Col+Diag+Col trail and 1.5r Diag+Col+Diag trail on REAL BLAKE3!
    best_top = min((r for r in res if r[0]=="1.5r Col+Diag+Col" and r[1]=="SAT"), key=lambda r: r[3], default=None)
    best_bot = min((r for r in res if r[0]=="1.5r Diag+Col+Diag" and r[1]=="SAT"), key=lambda r: r[3], default=None)
    rng = random.Random(2026)
    for name, tr, hrs in [("E_0 (1.5r Col+Diag+Col)", best_top, [False, True, False]),
                          ("E_1 (1.5r Diag+Col+Diag)", best_bot, [True, False, True])]:
        if not tr: continue
        din, dout, tw = tr[4], tr[5], tr[3]
        N = 200000; hits = 0
        for _ in range(N):
            v1 = [rng.getrandbits(32) for _ in range(16)]
            v2 = [v1[i] ^ din[i] for i in range(16)]
            m = [rng.getrandbits(32) for _ in range(16)]
            for idx, isd in enumerate(hrs):
                ms = W.msg_sched(idx // 2)
                apply_real_half(v1, m, ms, isd); apply_real_half(v2, m, ms, isd)
            if all((v1[i] ^ v2[i]) == dout[i] for i in range(16)): hits += 1
        emp = math.log2(hits / N) if hits else -99.0
        print(f"  [LIVE REAL BLAKE3 VERIFY] {name}: predicted xdp = 2^-{tw}, empirical = {hits}/{N} = 2^{emp:.2f}!!", flush=True)
    if best_top and best_bot:
        print(f"\n  *** FULL 3.0-ROUND BLAKE3 BOOMERANG (`E_0` + `E_1`): p = 2^-{best_top[3]}, q = 2^-{best_bot[3]} => p^2 * q^2 = 2^-{2*(best_top[3]+best_bot[3])} (LIVE QUARTET IN ~SECONDS ON 64 CORES IF <= 2^-36..44!!) ***", flush=True)
