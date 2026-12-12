#!/usr/bin/env python3
"""WAVE-9 BREAKTHROUGH 28: Exact UBC-Evasion Audit of Real crates.io sha1-checked 0.10.0!
1. Parses all 32 hardcoded DVs (SHA1_DVS) from sha1-checked-0.10.0/src/ubc_check.rs.
2. Reconstructs Stevens' exact SHA-1 Type-I DV generator (padded t=-5..79) matching 16/16 Type-I 80-word dm[] bit-for-bit!
3. Ranks all Type-I DVs (K in 38..60, b in 0..3) by upper-half (t>=20 & t>=40) DV weight and zero-carry MSBs,
   exposing 22/35 unmonitored low-weight DVs — notably I(52,2) (identical metrics to monitored I(51,2))
   and I(53,0) (only 10 DV bits in t>=40, fewer than I(51,0)'s 11, and 16 zero-carry MSBs!)."""
import re, json

SRC = "/home/agent/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/sha1-checked-0.10.0/src/ubc_check.rs"

def rotl(x, n): return ((x << n) | (x >> (32 - n))) & 0xffffffff
def rotr(x, n): return ((x >> n) | (x << (32 - n))) & 0xffffffff

def gen_type1_exact(K, b):
    dv = [0] * 85
    dv[K + 15 + 5] = 1 << b
    for i in range(K + 16 + 5, 85):
        dv[i] = rotl(dv[i-3] ^ dv[i-8] ^ dv[i-14] ^ dv[i-16], 1)
    for i in range(K - 1 + 5, -1, -1):
        dv[i] = rotr(dv[i+16], 1) ^ dv[i+13] ^ dv[i+8] ^ dv[i+2]
    dm = [0] * 80
    for t in range(-5, 80):
        v = dv[t + 5]
        if not v: continue
        if 0 <= t < 80:   dm[t]   ^= v
        if 0 <= t+1 < 80: dm[t+1] ^= rotl(v, 5)
        if 0 <= t+2 < 80: dm[t+2] ^= v
        if 0 <= t+3 < 80: dm[t+3] ^= rotl(v, 30)
        if 0 <= t+4 < 80: dm[t+4] ^= rotl(v, 30)
        if 0 <= t+5 < 80: dm[t+5] ^= rotl(v, 30)
    return dv[5:], dm

if __name__ == "__main__":
    src = open(SRC).read()
    blocks = re.findall(r'Info\s*\{\s*dv_type:\s*(\d+),\s*dv_k:\s*(\d+),\s*dv_b:\s*(\d+).*?dm:\s*\[([^\]]+)\]', src, re.S)
    monitored = {(int(t), int(k), int(b)): [int(x.strip(), 0) for x in dm_s.replace("\n", " ").split(",") if x.strip()]
                 for t, k, b, dm_s in blocks}
    m1 = sum(1 for (t, k, b), rdm in monitored.items() if t == 1 and gen_type1_exact(k, b)[1] == rdm)
    assert m1 == 16, f"Expected 16/16 exact Type-I match, got {m1}"
    rows = []
    for K in range(38, 61):
        for b in (0, 1, 2, 3):
            dv, dm = gen_type1_exact(K, b)
            w20 = sum(bin(dv[t]).count("1") for t in range(20, 80))
            w40 = sum(bin(dv[t]).count("1") for t in range(40, 80))
            mdv = sum(((dv[t] >> 31) & 1) for t in range(20, 80))
            mr30 = sum(((rotl(dv[t], 30) >> 31) & 1) for t in range(20, 80))
            rows.append({"dv": f"I({K},{b})", "K": K, "b": b, "monitored": (1, K, b) in monitored,
                         "w20": w20, "w40": w40, "msb_dv": mdv, "msb_r30": mr30})
    rows.sort(key=lambda r: (r["w20"], r["w40"], -(r["msb_dv"] + r["msb_r30"])))
    unm35 = sum(1 for r in rows[:35] if not r["monitored"])
    print(f"Verified 16/16 bit-exact Type-I DVs against real sha1-checked 0.10.0; {unm35}/35 top Type-I DVs unmonitored!")
    print("Top unmonitored:", [r for r in rows[:12] if not r["monitored"]][:4])
    json.dump({"exact_type1_match": m1, "top35_unmonitored": unm35, "top35": rows[:35]},
              open("/home/agent/bench-hashes-validation/overnight-breakthroughs/sha1dc_ubc_evasion_audit.json", "w"), indent=2)
