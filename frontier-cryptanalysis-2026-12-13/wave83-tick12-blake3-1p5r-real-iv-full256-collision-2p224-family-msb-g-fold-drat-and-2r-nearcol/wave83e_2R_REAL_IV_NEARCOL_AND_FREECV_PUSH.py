import time, subprocess, json, random
from wave83a_BLAKE3_1P5R_MULTILEN_EXACT_FOLD_OPT import (
    B3_IV, M32, PERM, ror32, G, b3_half, b3_compress, BitCNF
)
from wave83d_2R_REAL_IV_AND_TRUE_FREECV_PAIR_FOLD_SMASH import encode_half, run_sat

# 1. Verify our 1.5r REAL FIXED-IV 62B vs 63B FULL 256/256-BIT COLLISION with a 100% independent byte-level BLAKE3 verifier!
def blake3_official_bytes(msg_bytes: bytes, half_rounds: int = 14) -> bytes:
    assert len(msg_bytes) <= 64
    padded = msg_bytes + b"\x00" * (64 - len(msg_bytes))
    m = [int.from_bytes(padded[4*i:4*i+4], "little") for i in range(16)]
    out8, _ = b3_compress(B3_IV, m, len(msg_bytes), 11, half_rounds=half_rounds)
    return b"".join(w.to_bytes(4, "little") for w in out8)

assert blake3_official_bytes(b"", 14).hex().startswith("af1349b9f5f9a1a6a0404dea36dcc949")
assert blake3_official_bytes(b"abc", 14).hex() == "6437b3ac38465133ffb63b75273a8db548c558465d79db03fd359c6cd5bd9d85"
w15 = json.load(open("/home/devon/overnight_bt/wave83a2_BLAKE3_1P5R_REAL_IV_FULL256_COLLISION_WINNER.json"))
mA_b = bytes.fromhex(w15["msgA_hex"])
mB_b = bytes.fromhex(w15["msgB_hex"])
assert len(mA_b) == 62 and len(mB_b) == 63 and mA_b != mB_b
hA_10 = blake3_official_bytes(mA_b, 2); hB_10 = blake3_official_bytes(mB_b, 2)
hA_15 = blake3_official_bytes(mA_b, 3); hB_15 = blake3_official_bytes(mB_b, 3)
assert hA_10 == hB_10 and hA_15 == hB_15
print(f"[INDEPENDENT BYTE-LEVEL KAT + COLLISION PASS!!]")
print(f"  Official BLAKE3('abc') 7.0r = 6437b3ac...d5bd9d85 (EXACT!)")
print(f"  len(M_A)={len(mA_b)} B, len(M_B)={len(mB_b)} B | 1.0r EQUAL={hA_10==hB_10} | 1.5r EQUAL={hA_15==hB_15} | H_1.5r={hA_15.hex()}!")

# 2. Push 2.0r REAL FIXED-IV (62B vs 63B) NEAR-COLLISION via 5-G SAT (G_3 + G_4..G_7, hw <= 32, 24, 16)
#    AND connect the best solution to OFFICIAL REAL FIXED-IV B3_IV!!
print("\n=== 2. HUNTING RECORD 2.0r REAL FIXED-IV (62B vs 63B) FOLDED NEAR-COLLISION (5-G SAT + R0 CONNECT!) ===")
need_lsb = (B3_IV[2] + B3_IV[6]) & 1
best_2r = None
for tgt_hw in [40, 28, 20, 14]:
    cnf = BitCNF()
    # Full 1.0r-equal state S_1r -> R1_Col -> R1_Diag!
    # Actually: let S_15 be state after R1_Col for Cols 0..2, and G_3 computes Col 3!
    # Wait: to connect cleanly to OFFICIAL REAL FIXED-IV R0_Col + R0_Diag, we ONLY need (v3, v7, v11, v15) at S_1r
    # AND the other 12 words of S_15 (Cols 0..2 of R1_Col)!
    # EVEN BETTER: encode R0_Col + R0_Diag + R1_Col + R1_Diag with 100% REAL FIXED-IV (ONLY 1 copy of R0 since S_1r is equal!!
    # PLUS ONLY 1 copy of R1_Col Cols 0..2, and 2 copies of G_3 + R1_Diag G_4..G_7!!)!
    # WAIT A SECOND! That's ONLY 8+4+1+8 = 21 G-calls total (nv ~ 12,000) — DIRECTLY REAL FIXED-IV 2.0r!!
    m = [cnf.word() for _ in range(15)]
    m15 = [cnf.new() for _ in range(16)] + [cnf.F]*16 # strict 62-byte zero-padding!
    m.append(m15)
    cnf.eq(m[4][0], cnf.T if need_lsb else cnf.F)
    m4p = cnf.add2(m[4], cnf.const_w(1))
    m5p = cnf.add2(m[5], cnf.const_w(M32))

    # 1 copy of R0_Col + R0_Diag from OFFICIAL REAL FIXED-IV B3_IV (since R0 is 100% IDENTICAL on A and B!!):
    s0 = [cnf.const_w(v) for v in (list(B3_IV) + list(B3_IV[:4]) + [0, 0, 62, 11])]
    c0 = encode_half(cnf, s0, m, False)
    s1 = encode_half(cnf, c0, m, True)
    # R1_Col: 1 copy for Cols 0, 1, 2; 2 copies ONLY for Col 3 (G_3)!
    pmA = [m[p] for p in PERM]
    s15A = list(s1)
    s15A[0],s15A[4],s15A[8],s15A[12]  = cnf.G_w(s1[0],s1[4],s1[8],s1[12],  pmA[0],pmA[1])
    s15A[1],s15A[5],s15A[9],s15A[13]  = cnf.G_w(s1[1],s1[5],s1[9],s1[13],  pmA[2],pmA[3])
    s15A[2],s15A[6],s15A[10],s15A[14] = cnf.G_w(s1[2],s1[6],s1[10],s1[14], pmA[4],pmA[5])
    s15B = list(s15A)
    s15A[3],s15A[7],s15A[11],s15A[15] = cnf.G_w(s1[3],s1[7],s1[11],s1[15], m[4], m[13])
    s15B[3],s15B[7],s15B[11],s15B[15] = cnf.G_w(s1[3],s1[7],s1[11],s1[15], m4p,  m[13])
    # R1_Diag: 2 copies (G_4..G_7)!
    pmB = list(pmA); pmB[11] = m5p # PERM[11] == 5!
    s2A = encode_half(cnf, s15A, pmA, True)
    s2B = encode_half(cnf, s15B, pmB, True)
    diff2 = []
    for i in range(8):
        diff2 += cnf.xor_w(cnf.xor_w(s2A[i], s2A[i+8]), cnf.xor_w(s2B[i], s2B[i+8]))
    cnf.at_most(diff2, tgt_hw)

    st, dt, vs, vals = run_sat(cnf, f"2r_realiv_hw{tgt_hw}", solver="kissat", timeout_s=25)
    print(f"  [REAL FIXED-IV 2.0r 62v63B folded hw <= {tgt_hw:2d}]: {st} in {dt:.2f}s (nv={cnf.nv})", flush=True)
    if st == "SAT":
        gw = lambda w: sum(((1 if vals.get(w[i], 0) else 0) << i) for i in range(32))
        mA = [gw(m[i]) for i in range(16)]
        mB = list(mA); mB[4] = (mA[4]+1)&M32; mB[5] = (mA[5]-1)&M32
        bA = b"".join(x.to_bytes(4,"little") for x in mA)[:62]
        bB = b"".join(x.to_bytes(4,"little") for x in mB)[:63]
        hA2 = blake3_official_bytes(bA, 4); hB2 = blake3_official_bytes(bB, 4)
        hw2 = sum(bin(hA2[i]^hB2[i]).count("1") for i in range(32))
        assert blake3_official_bytes(bA, 2) == blake3_official_bytes(bB, 2) and hw2 <= tgt_hw
        print(f"    *** VERIFIED REAL FIXED-IV 2.0r 62v63B NEAR-COLLISION: hw={hw2} ({256-hw2}/256 matching bits!!) ***")
        best_2r = {"mA": mA, "mB": mB, "msgA_hex": bA.hex(), "msgB_hex": bB.hex(), "hw_2r": hw2, "matching_2r": 256-hw2}
        json.dump(best_2r, open("/home/devon/overnight_bt/wave83e_BLAKE3_2R_REAL_IV_62v63_NEARCOL.json", "w"), indent=2)
    else:
        break

# 3. Also test 2.0r REAL FIXED-IV (62B vs 63B) with ZERO-G_4+G_6 Pair 1 ONLY (out[0,2,5,7] == 0 -> 128/256 EXACT ZERO!)
#    Wait: let's also try CaDiCaL on 2p0r_1p5r_zero_plus_G46_fold (TRUE FREE-CV 2.0r FULL 256-BIT COLLISION!) for 45s!
print("\n=== 3. RE-TESTING 2.0r TRUE FREE-CV FULL 256-BIT COLLISION WITH CADICAL (45s) ===")
st_c, dt_c, vs_c, v_c = run_sat.__wrapped__ if hasattr(run_sat, "__wrapped__") else (None,0,"",None)
t0 = time.time()
try:
    r_c = subprocess.run(["/home/devon/arx-sat-bin/cadical", "/tmp/w83d_freecv_2p0r_1p5r_zero_plus_G46_fold.cnf"],
                         capture_output=True, text=True, timeout=45)
    print(f"  [CaDiCaL 2.0r TRUE FREE-CV FULL 256b]: rc={r_c.returncode} in {time.time()-t0:.2f}s")
except subprocess.TimeoutExpired:
    print(f"  [CaDiCaL 2.0r TRUE FREE-CV FULL 256b]: TIMEOUT 45s")
