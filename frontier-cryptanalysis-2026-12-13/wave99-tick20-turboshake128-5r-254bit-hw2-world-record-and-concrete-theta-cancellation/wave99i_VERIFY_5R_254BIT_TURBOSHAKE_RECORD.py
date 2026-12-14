import json, math

M64 = (1<<64)-1
def rol64(x, r): r %= 64; return ((x<<r)|(x>>(64-r)))&M64 if r else x
RHO = [0]*25
x, y = 1, 0
for t in range(24):
    RHO[x + 5*y] = ((t+1)*(t+2)//2) % 64
    x, y = y, (2*x + 3*y) % 5
RC = []
r = 1
for _ in range(24):
    c = 0
    for j in range(7):
        if r & 1: c ^= 1 << ((1 << j) - 1)
        r = ((r << 1) ^ (0x71 if (r & 0x80) else 0)) & 0xFF
    RC.append(c)

def k_round(A, rc):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    B = [0]*25
    for xx in range(5):
        for yy in range(5):
            B[yy + 5*((2*xx+3*yy)%5)] = rol64(A[xx+5*yy] ^ D[xx], RHO[xx+5*yy])
    out = [0]*25
    for yy in range(5):
        for xx in range(5):
            out[xx+5*yy] = B[xx+5*yy] ^ (((~B[(xx+1)%5+5*yy]) & M64) & B[(xx+2)%5+5*yy])
    out[0] ^= rc
    return out

# 1. Verify official 12-round RFC 9861 TurboSHAKE128("") (uses RC[12..23]!) AND 24-round FIPS 202 SHA3-256("")!
st = [0]*25; st[0] = 0x1F; st[20] = 0x80 << 56
for ir in range(12, 24): st = k_round(st, RC[ir])
ts_kat = st[0].to_bytes(8, "little").hex()
assert ts_kat == "1e415f1c5983aff2", f"TS KAT fail: {ts_kat}"

st2 = [0]*25; st2[0] = 0x06; st2[16] = 0x80 << 56
for ir in range(24): st2 = k_round(st2, RC[ir])
s3_kat = st2[0].to_bytes(8, "little").hex()
assert s3_kat == "a7ffc6f8bf1ed766", f"SHA3 KAT fail: {s3_kat}"
print(f"[INDEPENDENT KAT PASS] TurboSHAKE128('')={ts_kat} | SHA3-256('')={s3_kat}")

# 2. Verify BOTH Wave 99 world records (254/256 hw=2 AND 253/256 hw=3) bit-exact!
for fn, exp_hw in [
    ("/home/devon/overnight_bt/wave99e_WORLD_RECORD_5R_turboshake128_3134_254_254BIT.json", 2),
    ("/home/devon/overnight_bt/wave99e_WORLD_RECORD_5R_ts_4042_253_253BIT.json", 3),
]:
    d = json.load(open(fn))
    m1 = [int(v, 16) for v in d["M1"]]; m2 = [int(v, 16) for v in d["M2"]]
    assert m1 != m2
    assert m1[20] >> 56 == 0x9F and m2[20] >> 56 == 0x9F
    assert all(m1[k] == 0 and m2[k] == 0 for k in range(21, 25))
    a1, a2 = list(m1), list(m2)
    hws = []
    for rr in range(5):
        a1 = k_round(a1, RC[rr]); a2 = k_round(a2, RC[rr])
        hws.append((sum((a1[i]^a2[i]).bit_count() for i in range(25)),
                    sum((a1[i]^a2[i]).bit_count() for i in range(4))))
    hw5 = hws[4][1]
    assert hw5 == exp_hw
    p_log2 = math.log2(sum(math.comb(256, k) for k in range(hw5 + 1))) - 256
    diff_bits = [(i, z) for i in range(4) for z in range(64) if ((a1[i]^a2[i])>>z)&1]
    print(f"[INDEPENDENT VERIFY PASS] {d['tag']}: 5r {256-hw5}/256 (hw={hw5}, prob=2^{p_log2:.2f}) | "
          f"A3_hw={hws[2][0]}, A4_hw={hws[3][0]}, A5_dig_diff_bits={diff_bits}")
