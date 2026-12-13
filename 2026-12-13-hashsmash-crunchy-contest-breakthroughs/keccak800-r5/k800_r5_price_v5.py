#!/usr/bin/env python3
"""
Standalone counted 256-bit word-RAM cost verifier for our HashSmash `keccak800-r5`
39-level disjoint-coset attack under `collision-frontier-v5` (C = 1355 ops/compression,
scalar policy `hashsmash-scalar-tm-v1`: score = time_log2 + max(0, memory_log2_bytes - 20)).
"""
import math, os, re

class W256:
    ops = 0
    __slots__ = ("v",)
    def __init__(self, v): self.v = v & ((1 << 256) - 1)
    def __xor__(self, o): W256.ops += 1; return W256(self.v ^ o.v)
    def __and__(self, o): W256.ops += 1; return W256(self.v & o.v)
    def __or__(self, o):  W256.ops += 1; return W256(self.v | o.v)
    def __invert__(self): W256.ops += 1; return W256(~self.v)
    def __lshift__(self, n): W256.ops += 1; return W256(self.v << n)
    def __rshift__(self, n): W256.ops += 1; return W256(self.v >> n)

MASK_LO = [W256(sum((((1 << (32 - r)) - 1) << (32 * k)) for k in range(8))) for r in range(32)]
MASK_HI = [W256(sum((((1 << r) - 1) << (32 * k)) for k in range(8))) for r in range(32)]
def rotl32_x8(w, r):
    r &= 31
    return w if r == 0 else (((w & MASK_LO[r]) << r) | ((w >> (32 - r)) & MASK_HI[r]))

RHO5 = [0,1,30,28,27, 4,12,6,23,20, 3,10,11,25,7, 9,13,15,21,8, 18,2,29,24,14]
PI_DST = [0,10,20,5,15, 16,1,11,21,6, 7,17,2,12,22, 23,8,18,3,13, 14,24,9,19,4]
RC5 = [W256(sum((rc << (32*k)) for k in range(8))) for rc in (0x00000001, 0x00008082, 0x0000808a, 0x80008000, 0x0000808b)]

hdr = open(os.path.join(os.path.dirname(__file__), "k800_r5_live_data.h")).read()
m = re.search(r"R2_EQS\[N_R2_EQS\] = \{(.*?)\};", hdr, re.S)
R2_EQS = [tuple(map(int, t)) for t in re.findall(r"\{(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\}", m.group(1))]
R2_BIT = [W256(sum(((1 << z) << (32*k)) for k in range(8))) for _, z, _, _ in R2_EQS]

def eval_8states_r2_filter(A_in):
    A = list(A_in); B = [None]*25
    for r in range(2):
        C = [A[x] ^ A[x+5] ^ A[x+10] ^ A[x+15] ^ A[x+20] for x in range(5)]
        D = [C[(x+4)%5] ^ rotl32_x8(C[(x+1)%5], 1) for x in range(5)]
        for i in range(25): B[PI_DST[i]] = rotl32_x8(A[i] ^ D[i%5], RHO5[i])
        for y in range(5):
            o = 5*y
            for x in range(5): A[o+x] = B[o+x] ^ ((~B[o+(x+1)%5]) & B[o+(x+2)%5])
        A[0] = A[0] ^ RC5[r]
    C = [A[x] ^ A[x+5] ^ A[x+10] ^ A[x+15] ^ A[x+20] for x in range(5)]
    D = [C[(x+4)%5] ^ rotl32_x8(C[(x+1)%5], 1) for x in range(5)]
    for i in range(25):
        dst = PI_DST[i]
        if dst >= 5: B[dst] = rotl32_x8(A[i] ^ D[i%5], RHO5[i])
    acc = None
    for idx, (y, z, m5, rhs) in enumerate(R2_EQS):
        o = 5*y; v = None
        for x in range(5):
            if (m5 >> x) & 1: v = B[o+x] if v is None else (v ^ B[o+x])
        if rhs: v = v ^ R2_BIT[idx]
        t = v & R2_BIT[idx]
        acc = t if acc is None else (acc | t)
    return acc

m1 = bytes.fromhex("bc0d17c80d262c21a13a63e19f482eeb718ccba8f79c47690561c72d7bcde8a7f646dc94d3071e7401b7714c5910269efa312b37b1fd048533dda2c59b4f014c861963")
padded = m1 + bytes([0x81]) + bytes(32)
lanes0 = [int.from_bytes(padded[4*i:4*i+4], "little") for i in range(25)]
A_pack = [W256(lanes0[i] | sum(((lanes0[i] ^ (0x12345*k if i < 16 else 0)) << (32*k)) for k in range(1, 8))) for i in range(25)]
W256.ops = 0
acc = eval_8states_r2_filter(A_pack)
assert (acc.v & 0xFFFFFFFF) == 0 and sum(1 for k in range(1, 8) if ((acc.v >> (32*k)) & 0xFFFFFFFF) != 0) == 7
ops_per_pair = (W256.ops + 25) / 8.0
tc_per_pair = ops_per_pair / 1355.0
for ps in (0.40, 0.50):
    n_pairs = math.log(1.0 / (1.0 - ps)) * (2.0 ** 38.68)
    tlog2 = math.log2(n_pairs * tc_per_pair * 1.05)
    print(f"p={ps:.2f}: {ops_per_pair:.2f} ops/pair ({tc_per_pair:.4f} TC/pair) => time_log2={tlog2:.4f}, mem<=2^17 B => scalar={tlog2:.4f}")
