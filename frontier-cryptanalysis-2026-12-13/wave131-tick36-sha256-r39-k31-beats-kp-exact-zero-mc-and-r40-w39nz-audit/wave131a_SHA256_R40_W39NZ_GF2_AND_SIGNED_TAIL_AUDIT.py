import time, json, subprocess
from concurrent.futures import ProcessPoolExecutor
from wave121a_SHA256_R40_TRAILING_ZERO_FULL_COLLISION_SCHEDULES import CNF, M32, s0, s1, naf_w
from wave129b_SHA256_R39_B31_SIGNED_BIT_CHARACTERISTIC_SOLVER import build_sha256_signed_cnf

def ror(x, r): return ((x >> r) | (x << (32 - r))) & M32

print("=== [1] SHA256-r40 GF(2) NULLSPACE AUDIT WITH ΔW[39] != 0 ALLOWED (ΔE[35] = -ΔW[39] FINAL-STEP CANCEL!) ===", flush=True)
# Basis for R=40 GF(2) message schedule
basis = []
for wi in range(16):
    for b in range(32):
        W = [0]*40; W[wi] = 1 << b
        for i in range(16, 40):
            s0v = ror(W[i-15], 7) ^ ror(W[i-15], 18) ^ (W[i-15] >> 3)
            s1v = ror(W[i-2], 17) ^ ror(W[i-2], 19) ^ (W[i-2] >> 10)
            W[i] = s1v ^ W[i-7] ^ s0v ^ W[i-16]
        basis.append(W)

def nullspace(zero_idx, extra_eqs=None):
    piv = {}
    def add_row(row):
        while row:
            hb = row.bit_length() - 1
            if hb in piv: row ^= piv[hb]
            else: piv[hb] = row; break
    for wi in zero_idx:
        for b in range(32):
            row = 0
            for k in range(512):
                if (basis[k][wi] >> b) & 1: row |= (1 << k)
            add_row(row)
    if extra_eqs:
        for wi, mask in extra_eqs:
            for b in range(32):
                if (mask >> b) & 1:
                    row = 0
                    for k in range(512):
                        if (basis[k][wi] >> b) & 1: row |= (1 << k)
                    add_row(row)
    for c in sorted(piv):
        for c2 in list(piv):
            if c2 != c and ((piv[c2] >> c) & 1): piv[c2] ^= piv[c]
    vecs = []
    for fc in [k for k in range(512) if k not in piv]:
        v = 1 << fc
        for pc, prow in piv.items():
            if (prow >> fc) & 1: v |= (1 << pc)
        W = [0]*40
        for k in range(512):
            if (v >> k) & 1:
                for i in range(40): W[i] ^= basis[k][i]
        vecs.append(W)
    return vecs

# Test ALL two-claw / final-step-cancel zero patterns on R=40!
# Pattern A: ΔW[0..L-1]==0, ΔW[q_start..q_end]==0 (quiet zone), AND ΔW[39] != 0 (last claw on 31..39 or 35..39!)
# Wait: for ΔE[35] = -ΔW[39] with ΔA[36..39]=ΔE[36..39]=0, we need ΔW[36]=ΔW[37]=ΔW[38]=0 and ΔW[35] != 0 (or ΔE[35] from ΔW[31..35]!)
for label, zeros in [
    ("R40_L8_z27_38 (append t=39 to r39!)", list(range(8)) + list(range(27, 39))),
    ("R40_L8_z27_34_36_38 (W35,W39 free!)", list(range(8)) + list(range(27, 35)) + [36, 37, 38]),
    ("R40_L7_z26_34_36_38 (W35,W39 free!)", list(range(7)) + list(range(26, 35)) + [36, 37, 38]),
    ("R40_L7_z26_38 (13 zeros!)",           list(range(7)) + list(range(26, 39))),
    ("R40_L6_z25_38 (14 zeros!)",           list(range(6)) + list(range(25, 39))),
    ("R40_L8_z18_30_36_38 (2-claw q=13!)",  list(range(8)) + list(range(18, 31)) + [36, 37, 38]),
    ("R40_L7_z18_30_36_38 (2-claw q=13!)",  list(range(7)) + list(range(18, 31)) + [36, 37, 38]),
    ("R40_L6_z18_30_36_38 (2-claw q=13!)",  list(range(6)) + list(range(18, 31)) + [36, 37, 38]),
    ("R40_L7_z19_30_36_38 (2-claw q=12!)",  list(range(7)) + list(range(19, 31)) + [36, 37, 38]),
    ("R40_L6_z19_30_36_38 (2-claw q=12!)",  list(range(6)) + list(range(19, 31)) + [36, 37, 38]),
    ("R40_L5_z19_30_36_38 (2-claw q=12!)",  list(range(5)) + list(range(19, 31)) + [36, 37, 38]),
    ("R40_L4_z19_30_36_38 (2-claw q=12!)",  list(range(4)) + list(range(19, 31)) + [36, 37, 38]),
    ("R40_L8_z19_30_33_34_36_38",           list(range(8)) + list(range(19, 31)) + [33, 34, 36, 37, 38]),
    ("R40_L0_z19_30_33_34_36_38 (16z)",     list(range(19, 31)) + [33, 34, 36, 37, 38]),
    ("R40_L0_z18_30_33_34_36_38 (17z)",     list(range(18, 31)) + [33, 34, 36, 37, 38]),
]:
    vs = nullspace(zeros)
    min_hw = min((sum(x.bit_count() for x in W) for W in vs), default=None)
    min_tail = min((sum(W[i].bit_count() for i in range(18, 40)) for W in vs), default=None)
    print(f"  [{label:36s}] dim={len(vs):3d} | min_basis_tot={min_hw} | min_basis_tail18_39={min_tail}", flush=True)
    if vs and (min_hw <= 60 or (min_tail is not None and min_tail <= 16)):
        best = min(vs, key=lambda W: (sum(W[i].bit_count() for i in range(18, 40)), sum(x.bit_count() for x in W)))
        nz = [(i, hex(best[i]), best[i].bit_count()) for i in range(40) if best[i]]
        print(f"      BEST BASIS VEC ({len(nz)} nz words, tot={sum(x.bit_count() for x in best)}, tail18={sum(best[i].bit_count() for i in range(18,40))}): {nz}", flush=True)

print("\n=== [2] CHECKING CONCRETE SIGNED-BIT CLOSING ON SHA256-r40 TWO-CLAW TAIL (Steps 30..39, ΔW[39]!=0!) ===", flush=True)
# Recall Wave 121G:
#  q19_31 (s=19, q=12, W[19..30]=0): NAF=4 witness! Let's check wave121g_RESULTS.json!
g121 = json.load(open("/home/devon/overnight_bt/wave121g_RESULTS.json"))
print("  wave121g keys:", list(g121.keys()), flush=True)
for k, v in g121.items():
    if "r40" in k or "q1" in k or "18" in k or "19" in k:
        print(f"    {k}: {str(v)[:240]}", flush=True)
