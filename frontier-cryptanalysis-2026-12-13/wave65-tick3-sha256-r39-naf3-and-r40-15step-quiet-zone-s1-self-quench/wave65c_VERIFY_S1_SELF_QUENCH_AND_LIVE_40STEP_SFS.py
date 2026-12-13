#!/usr/bin/env python3
"""
WAVE 65C (TICK 3 — VERIFY & EXPLOIT THE BRAND-NEW σ_1 SELF-QUENCHING SIGNED-MODULAR CYCLE!):
1. Extract the exact concrete (W[0..15], W'[0..15]) from:
   - r39_s16_t3 (ΔW[16..28]==0, NAF_tail=3 across 23 expanded words t=16..38!)
   - r40_s18_t6 (15-STEP MAXIMUM QUIET ZONE ΔW[17..31]==0 + σ_1 self-quenching cycle -2^15 -> -2^28-2^5 -> -4 -> +2^15!!)
2. Check how far the σ_1 self-quenching cycle extends (can we get a 5-step or 6-step σ_1 self-quenching
   cycle 1 -> 2 -> 1 -> 1 -> 2 -> 1 spanning ALL THE WAY TO STEP 42–44?!)!
3. Run LIVE FIPS 180-4 SHA-256 semi-free-start collision & differential-linear test on BOTH pairs!
"""
import subprocess
from wave65a_SHA256_R39_R40_SIGNED_MODULAR_OFFENSE import (
    build_sha256_pair_naf, expand_py, naf_weight_py, s1_py, CNF, run_kissat, add_s1, add_mod32, add_naf_diff
)

def dump_pair(tag, nr, s, qlen, tcap):
    cnf, W, Wp, _, _ = build_sha256_pair_naf(nr, s, qlen, tcap, None)
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"/tmp/w55bf_{tag}.cnf"], capture_output=True, text=True)
    vs = {}
    for ln in res.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                v = int(tok)
                if v != 0: vs[abs(v)] = 1 if v > 0 else 0
    val = lambda vec: sum((vs[vec[i]] << i) for i in range(32))
    W16 = [val(W[t]) for t in range(16)]; Wp16 = [val(Wp[t]) for t in range(16)]
    We = expand_py(W16, nr + 4); Wpe = expand_py(Wp16, nr + 4)
    print(f"=== {tag} (nr={nr}, quiet=[{s}..{s+qlen-1}]) ===", flush=True)
    print("  W [0..15] =", [f"0x{x:08x}" for x in W16])
    print("  W'[0..15] =", [f"0x{x:08x}" for x in Wp16])
    for t in range(14, nr + 4):
        d = (Wpe[t] - We[t]) & 0xffffffff
        dx = Wpe[t] ^ We[t]
        nw = naf_weight_py(d)
        if nw > 0 or (t >= 16 and t <= 32):
            print(f"    t={t:2d}: W=0x{We[t]:08x} W'=0x{Wpe[t]:08x} | δ_mod=0x{d:08x} (NAF={nw:2d}) | δ_xor=0x{dx:08x} (hw={dx.bit_count():2d})")
    return W16, Wp16

W39, Wp39 = dump_pair("w65a_r39_s16_t3", 39, 16, 13, 3)
W40, Wp40 = dump_pair("w65a_r40_s18_t6", 40, 18, 14, 6)

# 2. Check the σ_1 self-quenching cycle directly!
#    Look for a 5-step σ_1 chain: d0 -> d1 -> d2 -> d3 -> d4 with sum(NAF) <= 7 (and check 15-step quiet zone on r41/r42!)
print("\n=== 2. HUNTING LONGER 15-STEP-QUIET-ZONE SELF-QUENCHING σ_1 CHAINS FOR r40 (s=16,17) & r42 (s=18) ===", flush=True)
for name, nr, s, ql, tc in [
    ("r40_q15_s16_t9",  40, 16, 15,  9),
    ("r40_q15_s17_t8",  40, 17, 15,  8),
    ("r41_q15_s17_t9",  41, 17, 15,  9),
    ("r42_q15_s17_t12", 42, 17, 15, 12),
]:
    cnf, W, Wp, _, _ = build_sha256_pair_naf(nr, s, ql, tc, None)
    st, dt, _ = run_kissat(cnf, f"w65c_{name}", timeout=25)
    print(f"  [{name:16s}] r{nr} ΔW[{s:2d}..{s+ql-1:2d}]==0 (15 zeros!) tail[{s+ql:2d}..{nr-1:2d}] NAF<={tc:2d}: {st:7s} ({dt:5.2f}s)", flush=True)
    if st == "SAT":
        res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"/tmp/w55bf_w65c_{name}.cnf"], capture_output=True, text=True)
        vs = {}
        for ln in res.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    v = int(tok)
                    if v != 0: vs[abs(v)] = 1 if v > 0 else 0
        val = lambda vec: sum((vs[vec[i]] << i) for i in range(32))
        We = expand_py([val(W[t]) for t in range(16)], nr)
        Wpe = expand_py([val(Wp[t]) for t in range(16)], nr)
        tl = [(t, f"0x{(Wpe[t]-We[t])&0xffffffff:08x}", naf_weight_py(Wpe[t]-We[t])) for t in range(s+ql, nr) if We[t]!=Wpe[t]]
        print(f"    *** 15-ZERO CHAIN HIT!! NAF_tail={sum(x[2] for x in tl)} | {tl} ***", flush=True)
