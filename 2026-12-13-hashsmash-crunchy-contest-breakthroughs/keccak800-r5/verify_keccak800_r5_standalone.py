#!/usr/bin/env python3
"""
100% standalone pure-Python verifier (zero external dependencies) for our concrete
256-bit ordinary collision on 5-round Keccak[800] (r=544, c=256, legacy 0x01 pad10*1,
prefix rounds 0..4, 256-bit digest — HashSmash profile `keccak800-r5-prefix-v1`).
"""
M32 = 0xFFFFFFFF
RC = [0x00000001, 0x00008082, 0x0000808A, 0x80008000, 0x0000808B]
RHO = [
    [0, 36, 3, 41, 18],
    [1, 44, 10, 45, 2],
    [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56],
    [27, 20, 39, 8, 14],
]

def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x

def keccak_f800(state, rounds=5):
    A = [list(state[x::5]) for x in range(5)]  # A[x][y]
    for r in range(rounds):
        C = [A[x][0] ^ A[x][1] ^ A[x][2] ^ A[x][3] ^ A[x][4] for x in range(5)]
        D = [C[(x - 1) % 5] ^ rol32(C[(x + 1) % 5], 1) for x in range(5)]
        B = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                B[y][(2 * x + 3 * y) % 5] = rol32(A[x][y] ^ D[x], RHO[x][y])
        for x in range(5):
            for y in range(5):
                A[x][y] = B[x][y] ^ ((~B[(x + 1) % 5][y] & M32) & B[(x + 2) % 5][y])
        A[0][0] ^= RC[r]
    return [A[x][y] for y in range(5) for x in range(5)]

def keccak800_r5(msg: bytes) -> bytes:
    rate = 68  # 544 bits
    padded = bytearray(msg)
    rem = rate - (len(padded) % rate)
    if rem == 1:
        padded.append(0x81)
    else:
        padded.append(0x01)
        padded.extend(b"\x00" * (rem - 2))
        padded.append(0x80)
    S = [0] * 25
    for off in range(0, len(padded), rate):
        for i in range(rate // 4):
            S[i] ^= int.from_bytes(padded[off + 4 * i : off + 4 * i + 4], "little")
        S = keccak_f800(S, 5)
    return b"".join(S[i].to_bytes(4, "little") for i in range(8))

M1 = bytes.fromhex("bc0d17c80d262c21a13a63e19f482eeb718ccba8f79c47690561c72d7bcde8a7f646dc94d3071e7401b7714c5910269efa312b37b1fd048533dda2c59b4f014c861963")
M2 = bytes.fromhex("eba8a6c9cd65feab2375abb04c51bfa952b3e01574a22f63c5f21d99d0761dbe7c5f73d3422e85350530c8af51772602dd3b6da1c3c90ad8273e6b58deec3c081ecfcb")
EXP = "2f268fce2e42982ea8542f992a2ece793b6884534b1390cd50c8c56e291a48a6"

h1 = keccak800_r5(M1).hex()
h2 = keccak800_r5(M2).hex()
assert len(M1) == 67 and len(M2) == 67 and M1 != M2
assert h1 == h2 == EXP
print("STANDALONE PASS: Keccak[800] (r=544, c=256, 5 rounds) 256-bit collision verified!")
print("  M1:", M1.hex())
print("  M2:", M2.hex())
print("  H :", h1)
