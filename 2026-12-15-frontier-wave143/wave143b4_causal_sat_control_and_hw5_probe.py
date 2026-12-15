import sys, os, json, time
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from sha3_bilinear_connector import keccak_p, theta_rhopi, chi_iota, PROFILES, RHO
from sha3_w_inf_auditor import audit_a4_orbit, DDT, VALID_ROW0_DIG0

# Generate a REAL 2-round SHA3-256 colliding state pair (A4, B4) from a live 4-round SHA3-256 collision!
from sha3_bilinear_connector import build_3r_subspace, DEFAULT_CYC0
sub = build_3r_subspace(DEFAULT_CYC0, profile="sha3-256", seed=5, tlim=20, max_ddt2=42)
m1 = sub["bits_to_st"](sub["m_bits"], True)
m2 = sub["bits_to_st"](sub["m_bits"] ^ sub["dm_bits"], True)
a2_1, a2_2 = keccak_p(m1, 2), keccak_p(m2, 2)
a4_1, a4_2 = keccak_p(m1, 4), keccak_p(m2, 4)
assert [a4_1[x][0] for x in range(4)] == [a4_2[x][0] for x in range(4)], "Real 4r SHA3-256 collision sanity fail!"
pts = [(x, y, z) for x in range(5) for y in range(5) for z in range(64) if ((a2_1[x][y] ^ a2_2[x][y]) >> z) & 1]
spec = ";".join(f"{x},{y},{z}" for x, y, z in pts)
print(f"[CAUSAL REAL SHA3-256 2r COLLISION WITNESS] hw(ΔA_4) = {len(pts)} bits!", flush=True)
# Verify our exact (K, V) predicate returns FALSE (does NOT falsely kill a real colliding ΔA_4!)
M64 = (1 << 64) - 1
rol64 = lambda v, s: ((v << s) | (v >> (64 - s))) & M64 if s else v
K = [[a2_1[x][y] ^ a2_2[x][y] for y in range(5)] for x in range(5)]
CK = [K[x][0]^K[x][1]^K[x][2]^K[x][3]^K[x][4] for x in range(5)]
DK = [CK[(x-1)%5] ^ rol64(CK[(x+1)%5], 1) for x in range(5)]
gbK = [[0]*5 for _ in range(5)]
for x in range(5):
    for y in range(5): gbK[y][(2*x+3*y)%5] = rol64(K[x][y] ^ DK[x], RHO[x][y])
V1 = [[gbK[(x+1)%5][y] | gbK[(x+2)%5][y] for y in range(5)] for x in range(5)]
K1 = [[gbK[x][y] & (~V1[x][y] & M64) for y in range(5)] for x in range(5)]
CV = [V1[x][0]|V1[x][1]|V1[x][2]|V1[x][3]|V1[x][4] for x in range(5)]
CK1 = [K1[x][0]^K1[x][1]^K1[x][2]^K1[x][3]^K1[x][4] for x in range(5)]
DV = [CV[(x-1)%5] | rol64(CV[(x+1)%5], 1) for x in range(5)]
DK1 = [CK1[(x-1)%5] ^ rol64(CK1[(x+1)%5], 1) for x in range(5)]
rv = [rol64(V1[x][x] | DV[x], RHO[x][x]) for x in range(5)]
rk = [rol64(K1[x][x] ^ DK1[x], RHO[x][x]) for x in range(5)]
f1 = [rk[i] & (~rv[i] & M64) for i in range(5)]
f0 = [(~rk[i] & M64) & (~rv[i] & M64) for i in range(5)]
killed = (((f1[0]|f1[1]|f1[2]|f1[3]) & f0[4]) | (f1[4] & ((f1[0] & f0[2]) | (f1[1] & f0[3])))) != 0
assert not killed, "CAUSAL CONTROL FAILED: kv_kills_2r falsely killed a real 2r SHA3-256 collision!"
print("  [CAUSAL CONTROL 1 PASS] kv_kills_2r(real colliding ΔA_4) == False!!", flush=True)
st = audit_a4_orbit(spec, tlim=20)
assert st == "SAT", f"CAUSAL CONTROL 2 FAILED: audit_a4_orbit returned {st}"
print(f"  [CAUSAL CONTROL 2 PASS] audit_a4_orbit(real colliding ΔA_4) == {st}!!", flush=True)

# 2. Fast exact Z0..Z3 disjoint borrow-fiber union on K_31-NAF5 (hw(Zk) <= 4 -> takes 0.4s!):
from sha2_tail_auditor import Y0, Z0, D19, S1, ch, rol
import math
D_naf5 = 0x00f7b7ff
def exact_r21_25(Yk, y_fval, Zk, z_fval):
    if (Yk & Zk) or ((1<<31) & (Yk | Zk)): return 0.0
    e19, e19p = y_fval, (y_fval + D19) & 0xFFFFFFFF
    e20, e20p = z_fval, (z_fval - Z0) & 0xFFFFFFFF
    if (e19 ^ e19p) != Yk or (e20 ^ e20p) != Zk: return 0.0
    yz = Yk | Zk; yzb = [b for b in range(32) if (yz >> b) & 1]
    c21 = sum(1 for m in range(1<<len(yzb)) if ch(sum((1<<yzb[j]) for j in range(len(yzb)) if (m>>j)&1), e20p, e19p) == ch(sum((1<<yzb[j]) for j in range(len(yzb)) if (m>>j)&1), e20, e19))
    if not c21: return 0.0
    H = 1 << 31
    e22m = (rol(S1(H),6) | rol(S1(H),11) | rol(S1(H),25) | Zk | H) & 0xFFFFFFFF
    e22b = [b for b in range(32) if (e22m >> b) & 1]
    c22 = 0
    for m in range(1<<len(e22b)):
        e22 = sum((1<<e22b[j]) for j in range(len(e22b)) if (m>>j)&1)
        ds1 = (S1(e22 ^ H) - S1(e22)) & 0xFFFFFFFF
        for b21 in (0,1):
            for b20 in (0,1):
                if ((D19 + ds1 + ch(e22^H, H if b21 else 0, e20p|(H if b20 else 0)) - ch(e22, H if b21 else 0, e20|(H if b20 else 0))) & 0xFFFFFFFF) == 0: c22 += 1
    return (c21 / (1<<len(yzb))) * (c22 / ((1<<len(e22b))*4)) * 0.25

zcars = [
    ("Z0", 0x06020000, 0x06020000, 0x06020000),
    ("Z1", 0x0a020000, 0x08020000, 0x0e020000),
    ("Z2", 0x0e020000, 0x0c020000, 0x0e020000), # 6-3=3 -> 6^3=5? Check: (0x0c020000 - 0x06020000)=0x06000000 -> xor=0x0a020000! Wait: 4-3=1 (xor 5=0xa), 5-3=2 (xor 7=0xe), 6-3=3 (xor 5=0xa)!
    ("Z2_5", 0x0e020000, 0x0a020000, 0x0e020000),
    ("Z3", 0x06060000, 0x06040000, 0x06060000),
]
tot_c = 0.0; z0_c = 0.0; z_out = []
for nm, Zk, zfv, fm in zcars:
    if ((zfv ^ ((zfv - Z0) & 0xFFFFFFFF)) & 0xFFFFFFFF) != Zk: continue
    p21 = exact_r21_25(Y0, 0x00100000, Zk, zfv)
    if p21 == 0.0: continue
    zr = (rol(S1(Zk),6) | rol(S1(Zk),11) | rol(S1(Zk),25) | Y0) & ~fm & 0xFFFFFFFF
    zrb = [b for b in range(32) if (zr >> b) & 1]
    zp  = [b for b in range(32) if (Zk >> b) & 1]
    zl = [(zfv | sum((1<<zrb[j]) for j in range(len(zrb)) if (m>>j)&1)) for m in range(1<<len(zrb))]
    zl = [(z, (S1(z^Zk)-S1(z))&0xFFFFFFFF) for z in zl]
    h = 0
    for ix in range(1<<len(zp)):
        x = sum((1<<zp[j]) for j in range(len(zp)) if (ix>>j)&1)
        for iy in range(1<<len(zp)):
            y = 0x00100000 | sum((1<<zp[j]) for j in range(len(zp)) if (iy>>j)&1)
            yp = y ^ Y0
            for z, ds in zl:
                if ((ds + ch(z^Zk, yp, x) - ch(z, y, x) + D_naf5) & 0xFFFFFFFF) == 0: h += 1
    if h > 0:
        p20 = (h / (1 << (len(zrb) + 2*len(zp) + fm.bit_count()))) * 0.5
        c = p20 * p21; tot_c += c
        if nm == "Z0": z0_c = c
        z_out.append((nm, Zk, p20, p21, c))
        print(f"  [{nm:4s} Z=0x{Zk:08x}] R20=2^{math.log2(p20):.3f} | R21..25=2^{math.log2(p21):.3f} | +{100*c/z0_c:.2f}% of Z0", flush=True)
gb = math.log2(tot_c / z0_c)
print(f"*** K_31-NAF5 DISJOINT Z-UNION GAIN: +{gb:.6f}b -> BEST R18..38 = 2^{-67.771181 + gb:.6f} (+{-67.771181 + gb + 74.317351:.4f}b = {2**(-67.771181+gb+74.317351):.1f}x faster than 36-carrier K_P!) ***", flush=True)
json.dump({"causal_sat_control": "PASS", "causal_real_hw_a4": len(pts),
           "z_union_gain_bits": round(gb, 6), "k31_naf5_z_union_best": round(-67.771181 + gb, 6),
           "k31_naf5_z_union_mean": round(-68.610906 + gb, 6)}, open("wave143_CAUSAL_AND_ZUNION.json", "w"), indent=2)
