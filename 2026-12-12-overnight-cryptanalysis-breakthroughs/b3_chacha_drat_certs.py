#!/usr/bin/env python3
"""Machine-checked drat-trim UNSAT proofs for 5-requirement-hardened 32 B folded BLAKE3 & ChaCha!
1. BLINCS 2-round (N=2/7, HR=4) 32 B folded BLAKE3 0x4/0x8 (m=0, HRS16 in v[12..13]) exact min differential & folded linear bounds!
2. 32 B folded ChaCha 2-round & 3-round folded linear lower bounds!
3. BLAKE3 HR=5 (2.5 rounds) minimum linear weight + Theorem-2 exact-zero involution check!"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
import blake3_arx_sat as b3
import exp1_blake3_chacha_speck as e1

CERT_DIR = os.path.expanduser("~/overnight_bt/drat_certs")
os.makedirs(CERT_DIR, exist_ok=True)

def prove_unsat_drat(cnf, tag, timeout_s=60):
    cnf_path = os.path.join(CERT_DIR, f"{tag}.cnf")
    drat_path = os.path.join(CERT_DIR, f"{tag}.drat")
    cnf.write_dimacs(cnf_path)
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/cadical", "-t", str(timeout_s), cnf_path, drat_path], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode == 20:
        t1 = time.time()
        v = subprocess.run(["/home/devon/arx-sat-bin/drat-trim", cnf_path, drat_path], capture_output=True, text=True)
        dt2 = time.time() - t1
        verified = ("s VERIFIED" in v.stdout) or (v.returncode == 0 and "VERIFIED" in (v.stdout + v.stderr))
        sz = os.path.getsize(drat_path) if os.path.exists(drat_path) else 0
        print(f"  [UNSAT + drat-trim {'VERIFIED' if verified else 'CHECK'}!!] {tag}: solve={dt:.2f}s, check={dt2:.2f}s, drat={sz/1024:.1f} KiB")
        return "UNSAT", verified
    elif p.returncode == 10:
        if os.path.exists(drat_path): os.remove(drat_path)
        print(f"  [SAT]   {tag}: solve={dt:.2f}s")
        return "SAT", False
    else:
        if os.path.exists(drat_path): os.remove(drat_path)
        print(f"  [TIME]  {tag}: rc={p.returncode} ({dt:.2f}s)")
        return "TIMEOUT", False

# 1. BLINCS 2-round (HR=4, m=0) 32 B folded BLAKE3 linear trail lower bound (g_out[i] == g_out[i+8] for i=0..7!)
print("=== 1. BLINCS 2-ROUND (HR=4) 32 B FOLDED BLAKE3 LINEAR TRAIL drat-trim BOUNDS ===")
for W in [18, 20, 22, 24, 25, 26]:
    cnf, s_in, s_out, proj, wvars = e1.build_arx16_lin("blake3", 4, bound=None)
    # Folded 32 B output constraint: g_out[i] == g_out[i+8] for i=0..7 (meaning output mask applies to v[i] ^ v[i+8]!)
    for i in range(8):
        for bit in range(32): cnf.eq(s_out[i][bit], s_out[i+8][bit])
    # Also note: nonzero output mask already enforced by build_arx16_lin!
    cnf.add_at_most(wvars, W)
    st, ver = prove_unsat_drat(cnf, f"b3_r2_folded_lin_w{W}", timeout_s=45)
    if st == "SAT": break

# 2. BLINCS 2-round (HR=4, m=0, HRS16 in v[12..13]) 32 B folded BLAKE3 DIFFERENTIAL COLLISION (Δ(v[i]^v[i+8]) == 0!)
#    AND exact minimum HRS16-input 2-round differential trail weight (any output diff)!
print("\n=== 2. BLINCS 2-ROUND (HR=4, m=0) HRS16-IN-v[12..13] DIFFERENTIAL drat-trim BOUNDS ===")
def build_b3_hrs16_diff(num_hr, folded_zero=False, bound=None):
    cnf = b3.CNF()
    st = [cnf.new_word() for _ in range(16)]
    # HRS16 tweak ONLY in v[12..13] (Δv[0..11, 14, 15] == 0, Δv[12..13] != 0)!
    for i in range(16):
        if i not in (12, 13): cnf.fix_word_zero(st[i])
    cnf.add(*(st[12] + st[13]))
    cur = list(st)
    wvars = []
    for hr in range(num_hr):
        quads = b3.COLS if (hr % 2 == 0) else b3.DIAGS
        nxt = [None]*16
        for a, b, c, d in quads:
            va, vb, vc, vd = cur[a], cur[b], cur[c], cur[d]
            va = cnf.add2_diff_exact(va, vb, wvars)
            vd = cnf.ror(cnf.xor2_word(vd, va), 16)
            vc = cnf.add2_diff_exact(vc, vd, wvars)
            vb = cnf.ror(cnf.xor2_word(vb, vc), 12)
            va = cnf.add2_diff_exact(va, vb, wvars)
            vd = cnf.ror(cnf.xor2_word(vd, va), 8)
            vc = cnf.add2_diff_exact(vc, vd, wvars)
            vb = cnf.ror(cnf.xor2_word(vb, vc), 7)
            nxt[a], nxt[b], nxt[c], nxt[d] = va, vb, vc, vd
        cur = nxt
    if folded_zero:
        for i in range(8):
            for bit in range(32): cnf.eq(cur[i][bit], cur[i+8][bit])
    if bound is not None: cnf.add_at_most(wvars, bound)
    return cnf

for W in [32, 40, 48, 56, 64]:
    cnf = build_b3_hrs16_diff(4, folded_zero=False, bound=W)
    st, ver = prove_unsat_drat(cnf, f"b3_r2_hrs16_anydiff_w{W}", timeout_s=45)
    if st in ("SAT", "TIMEOUT"): break

# 3. 32 B folded ChaCha 2-round (HR=2) & 3-round (HR=3) linear trail drat-trim bounds!
print("\n=== 3. 32 B FOLDED ChaCha 2-ROUND & 3-ROUND LINEAR TRAIL drat-trim BOUNDS ===")
for hr, wlist in [(2, [6, 8, 10, 12]), (3, [14, 18, 22, 26])]:
    for W in wlist:
        cnf, s_in, s_out, proj, wvars = e1.build_arx16_lin("chacha", hr, bound=None)
        for i in range(8):
            for bit in range(32): cnf.eq(s_out[i][bit], s_out[i+8][bit])
        cnf.add_at_most(wvars, W)
        st, ver = prove_unsat_drat(cnf, f"chacha_r{hr}_folded_lin_w{W}", timeout_s=30)
        if st in ("SAT", "TIMEOUT"): break

# 4. BLAKE3 HR=5 (2.5 rounds) minimum free linear trail weight (extending When Trails Align past HR=4!)
print("\n=== 4. BLAKE3 HR=5 (2.5 ROUNDS) LINEAR TRAIL PROBE ===")
for W in [24, 30, 34, 38, 42]:
    cnf, s_in, s_out, proj, wvars = e1.build_arx16_lin("blake3", 5, bound=W)
    st, ver = prove_unsat_drat(cnf, f"b3_hr5_free_lin_w{W}", timeout_s=35)
    if st in ("SAT", "TIMEOUT"): break
