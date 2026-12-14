import time, subprocess, json
from wave81a3_ALGEBRAIC_SYM_A2_FAMILY import (
    RC, RHO, rol64, rol32, k_round, asym32_word, full_asym32, dig_asym32,
    chi5, DDT, FIBER, fiber_affine_eqs, apply_L_inv_32, apply_L_32
)

class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def new(self): self.nv += 1; return self.nv
    def fix(self, v, val): self.cl.append([v if val else -v])
    def eq(self, a, b): self.cl.append([-a, b]); self.cl.append([a, -b])
    def neq(self, a, b): self.cl.append([a, b]); self.cl.append([-a, -b])
    def xor2(self, a, b):
        c = self.new()
        self.cl.append([-a,-b,-c]); self.cl.append([a,b,-c])
        self.cl.append([a,-b,c]);   self.cl.append([-a,b,c])
        return c
    def xor_list(self, vs):
        cur = vs[0]
        for v in vs[1:]: cur = self.xor2(cur, v)
        return cur
    def chi_bit(self, b0, b1, b2):
        t = self.new()
        self.cl.append([-t, -b1]); self.cl.append([-t, b2]); self.cl.append([b1, -b2, t])
        return self.xor2(b0, t)

def encode_L64(cnf, A):
    C = [[cnf.xor_list([A[x+5*y][z] for y in range(5)]) for z in range(64)] for x in range(5)]
    D = [[cnf.xor2(C[(x-1)%5][z], C[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
    B = [[0]*64 for _ in range(25)]
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5
            r = RHO[x][y]
            for z in range(64):
                B[bx + 5*by][(z + r) % 64] = cnf.xor2(A[x + 5*y][z], D[x][z])
    return B

def encode_chi_iota64(cnf, B, rc):
    out = [[0]*64 for _ in range(25)]
    for y in range(5):
        for x in range(5):
            for z in range(64):
                v = cnf.chi_bit(B[x+5*y][z], B[(x+1)%5+5*y][z], B[(x+2)%5+5*y][z])
                if x == 0 and y == 0 and ((rc >> z) & 1): v = -v
                out[x+5*y][z] = v
    return out

def solve_linv_peeled(profile, target_r, dxs_blast, solver="kissat", timeout_s=60, fix_B_last_slices=True):
    # Pre-invert L_{target_r - 1} algebraically!
    # Target: A_{target_r - 1} ^ rol32(A_{target_r - 1}) == dA_prev := L^{-1}(dB_last)
    # PLUS on the few asymmetric slices of RC[target_r - 1], Row 0 of B_last = L(A_{target_r - 1}) lies in FIBER[dx][1]!
    rc_last_bits = [b for b in range(32) if (asym32_word(RC[target_r - 1]) >> b) & 1]
    assert len(dxs_blast) == len(rc_last_bits)
    dB_last = [0]*25
    for iz, z in enumerate(rc_last_bits):
        dx = dxs_blast[iz]
        for l in range(5):
            if (dx >> l) & 1: dB_last[l] |= (1 << z)
    dA_prev = apply_L_inv_32(dB_last)

    cnf = CNF()
    rate_lanes, pad_lane, pad_byte = (17, 16, 0x86) if profile == "sha3-256" else (21, 20, 0x9F)
    A0 = [[cnf.new() for _ in range(64)] for _ in range(25)]
    for lane in range(rate_lanes, 25):
        for z in range(64): cnf.fix(A0[lane][z], 0)
    for b in range(8):
        cnf.fix(A0[pad_lane][56 + b], (pad_byte >> b) & 1)

    A = A0
    for ir in range(target_r - 1):
        B = encode_L64(cnf, A)
        A = encode_chi_iota64(cnf, B, RC[ir])
    # Now A is A_{target_r - 1} (ONLY target_r - 1 chi layers encoded!!)!
    # Enforce exact asymmetry dA_prev on A!
    for lane in range(25):
        for z in range(32):
            if (dA_prev[lane] >> z) & 1:
                cnf.neq(A[lane][z], A[lane][z + 32])
            else:
                cnf.eq(A[lane][z], A[lane][z + 32])

    # Enforce ONLY the ~9-13 fiber linear bits on Row 0 of B_last = L(A) at slices rc_last_bits!
    # Notice Row 0 of B_last ONLY needs the 5 main-diagonal lanes of (A ^ D), i.e., C and D at 5 slices!
    if fix_B_last_slices:
        # Compute only the needed C/D/B_last[0..4][z] bits for z in rc_last_bits
        # Wait: encoding full L64 for Row 0 only at slices z in rc_last_bits is tiny (only ~5*5*2 = 50 XORs per slice!)
        # Actually B_last[bx, 0][z] = (A[ax, ay] ^ D[ax])[(z - RHO[ax][ay]) % 64] where ax = bx, ay = bx (main diagonal!)
        needed_C = {}
        def get_C(x, z):
            z %= 64
            if (x, z) not in needed_C:
                needed_C[(x, z)] = cnf.xor_list([A[x + 5*y][z] for y in range(5)])
            return needed_C[(x, z)]
        for iz, z in enumerate(rc_last_bits):
            dx = dxs_blast[iz]
            b_row = []
            for bx in range(5):
                ax, ay = bx, bx  # pi(x, x) = (x, (2x+3x)%5) = (x, 0)!
                zr = (z - RHO[ax][ay]) % 64
                dx_bit = cnf.xor2(get_C((ax - 1) % 5, zr), get_C((ax + 1) % 5, (zr - 1) % 64))
                b_row.append(cnf.xor2(A[ax + 5*ay][zr], dx_bit))
            for fm, fr in fiber_affine_eqs(dx, 1):
                vs = [b_row[l] for l in range(5) if (fm >> l) & 1]
                xv = cnf.xor_list(vs)
                cnf.fix(xv, fr)

    fn = f"/tmp/w81a5_{profile}_A{target_r}_{solver}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")

    bin_path = "/home/devon/arx-sat-bin/kissat" if solver == "kissat" else "/home/devon/arx-sat-bin/cadical"
    t0 = time.time()
    try:
        res = subprocess.run([bin_path, "-q", fn], capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        print(f"  [{profile} A_{target_r} {solver} dxs={dxs_blast}] TIMEOUT {timeout_s}s (nv={cnf.nv}, ncl={len(cnf.cl)})")
        return None
    dt = time.time() - t0
    if res.returncode == 20:
        print(f"  [{profile} A_{target_r} {solver} dxs={dxs_blast}] UNSAT in {dt:.2f}s (nv={cnf.nv})")
        return "UNSAT"
    elif res.returncode == 10:
        vals = {}
        for line in res.stdout.splitlines():
            if line.startswith("v "):
                for tok in line.split()[1:]:
                    v = int(tok)
                    if v != 0: vals[abs(v)] = 1 if v > 0 else 0
        A_msg = [sum((vals.get(A0[l][z], 0) << z) for z in range(64)) for l in range(25)]
        cur = list(A_msg); fh = []; dh = []
        for r in range(1, 7):
            cur = k_round(cur, RC[r-1]); fh.append(full_asym32(cur)); dh.append(dig_asym32(cur))
        assert fh[target_r - 1] == 0, f"VERIFY FAIL! fh={fh}"
        print(f"  *** [{profile.upper()} A_{target_r} {solver} dxs={dxs_blast}] SAT in {dt:.2f}s!! *** (nv={cnf.nv})")
        print(f"      full_asym(R=1..6) = {fh}")
        print(f"      dig_asym(R=1..6)  = {dh}")
        return A_msg
    return None

if __name__ == "__main__":
    print("=== 1. L_1^{-1}-PEELED 1-BLOCK FIPS 202 SHA3-256 100%-SYM A_2 ===")
    m1 = solve_linv_peeled("sha3-256", 2, (9, 17, 17), solver="kissat", timeout_s=30)
    if m1 and m1 != "UNSAT":
        json.dump({"profile": "sha3-256", "target_r": 2, "dxs": [9,17,17], "A0": m1},
                  open("/home/devon/overnight_bt/wave81a5_sha3_256_sym_a2.json", "w"), indent=2)

    print("\n=== 2. L_2^{-1}-PEELED 1-BLOCK TURBOSHAKE128 100%-SYM A_3 (RC[3] WT-1 JACKPOT!!) ===")
    m2 = solve_linv_peeled("turboshake128", 3, (1, 1, 9, 27, 1), solver="kissat", timeout_s=60)
    if not m2 or m2 == "UNSAT":
        m2 = solve_linv_peeled("turboshake128", 3, (1, 1, 9, 27, 1), solver="cadical", timeout_s=60)
    if m2 and m2 != "UNSAT":
        json.dump({"profile": "turboshake128", "target_r": 3, "dxs": [1,1,9,27,1], "A0": m2},
                  open("/home/devon/overnight_bt/wave81a5_turboshake_sym_a3.json", "w"), indent=2)

    print("\n=== 3. L_2^{-1}-PEELED 1-BLOCK FIPS 202 SHA3-256 100%-SYM A_3 ===")
    m3 = solve_linv_peeled("sha3-256", 3, (1, 1, 9, 27, 1), solver="kissat", timeout_s=60)
    if m3 and m3 != "UNSAT":
        json.dump({"profile": "sha3-256", "target_r": 3, "dxs": [1,1,9,27,1], "A0": m3},
                  open("/home/devon/overnight_bt/wave81a5_sha3_256_sym_a3.json", "w"), indent=2)
