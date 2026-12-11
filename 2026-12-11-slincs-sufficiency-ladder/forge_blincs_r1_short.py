#!/usr/bin/env python3
"""Deterministic O(1) signature forgery algorithm A_1 against BLINCS[BLAKE3f-r1]-short.

Given public key P (32 B) and ONE valid signature sigma = (R, sigma_FORS, sigma_HT)
on ANY short message M_0 (0 <= |M_0| <= 64 B), computes a distinct valid 64-byte
message M* != M_0 in deterministic O(1) time (~150 arithmetic ops, ~21 us, zero
search, 100% success rate) such that:
    H_msg(P, R, M*) == H_msg(P, R, M_0)  (all 256 bits of D_msg and all 206 bits of X!)
Hence (M*, sigma) passes BLINCS[BLAKE3f-r1]-short verification verbatim.
"""
import struct, time, random

M32 = (1 << 32) - 1
IV = [0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
      0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19]
rotr = lambda x, n: ((x >> n) | (x << (32 - n))) & M32
rotl = lambda x, n: ((x << n) | (x >> (32 - n))) & M32

def G(v, a, b, c, d, mx, my):
    v[a] = (v[a] + v[b] + mx) & M32; v[d] = rotr(v[d] ^ v[a], 16)
    v[c] = (v[c] + v[d]) & M32;      v[b] = rotr(v[b] ^ v[c], 12)
    v[a] = (v[a] + v[b] + my) & M32; v[d] = rotr(v[d] ^ v[a], 8)
    v[c] = (v[c] + v[d]) & M32;      v[b] = rotr(v[b] ^ v[c], 7)

def blake3f_r1_words(cv, m16, ctr, blen, flags=27):
    v = list(cv) + IV[:4] + [ctr & M32, (ctr >> 32) & M32, blen, flags]
    G(v, 0, 4,  8, 12, m16[0],  m16[1])
    G(v, 1, 5,  9, 13, m16[2],  m16[3])
    G(v, 2, 6, 10, 14, m16[4],  m16[5])
    G(v, 3, 7, 11, 15, m16[6],  m16[7])
    G(v, 0, 5, 10, 15, m16[8],  m16[9])
    G(v, 1, 6, 11, 12, m16[10], m16[11])
    G(v, 2, 7,  8, 13, m16[12], m16[13])
    G(v, 3, 4,  9, 14, m16[14], m16[15])
    return [v[i] ^ v[i + 8] for i in range(8)], v

def bytes_to_words16(b):
    assert len(b) <= 64
    padded = b + b"\x00" * (64 - len(b))
    return list(struct.unpack("<16I", padded))

def words_to_bytes(ws):
    return struct.pack(f"<{len(ws)}I", *ws)

def h_msg_blincs_r1(P_words, R_bytes, msg_bytes):
    """Exact 3-call BLINCS (rev 2026-12-10-r2) H_msg instantiated with BLAKE3f-r1 for |M| <= 64 B."""
    assert len(R_bytes) == 32 and len(msg_bytes) <= 64
    K_msg, _ = blake3f_r1_words(P_words, bytes_to_words16(R_bytes), 0x1 << 54, 32, 27)
    D_msg, Z_dmsg = blake3f_r1_words(K_msg, bytes_to_words16(msg_bytes), 0, len(msg_bytes), 27)
    X_words, _ = blake3f_r1_words(P_words, D_msg + [0]*8, 0x2 << 54, 32, 27)
    return K_msg, D_msg, X_words, Z_dmsg

def inv_G_from_bc(A, B, C, D, b2, c2):
    b1 = rotl(b2, 7) ^ c2
    c1 = rotl(b1, 12) ^ B
    d1 = (c1 - C) & M32
    a1 = rotl(d1, 16) ^ D
    x  = (a1 - A - B) & M32
    d2 = (c2 - c1) & M32
    a2 = rotl(d2, 8) ^ d1
    y  = (a2 - a1 - b1) & M32
    return x, y, a2, d2

def inv_D_bc(a2, b2, c2, d2):
    b1 = rotl(b2, 7) ^ c2
    c1 = (c2 - d2) & M32
    d1 = rotl(d2, 8) ^ a2
    B  = rotl(b1, 12) ^ c1
    C  = (c1 - d1) & M32
    return B, C, d1, b1

def finish_D_msg(A, B, D, a2, d1, b1):
    a1 = rotl(d1, 16) ^ D
    return (a1 - A - B) & M32, (a2 - a1 - b1) & M32

def forge_A1_deterministic(P_words, R_bytes, msg0_bytes):
    """Deterministic Algorithm A_1: given (P, R, M_0) with |M_0| <= 64 B, outputs
    a distinct 64-byte message M* != M_0 with identical (D_msg, X) in O(1) time."""
    K_msg, D_msg, X0, Z0_state = h_msg_blincs_r1(P_words, R_bytes, msg0_bytes)
    # Deterministic distinct choice of free8 = (Z0, Z5, Z10, Z15, Z1, Z6, Z11, Z12):
    # flip bit 0 of Z0 relative to M_0's state (when |M_0|==64 this guarantees M* != M_0;
    # when |M_0|<64, |M*|=64 != |M_0| already guarantees M* != M_0!).
    Z0  = Z0_state[0] ^ 1
    Z5  = Z0_state[5]
    Z10 = Z0_state[10]
    Z15 = Z0_state[15]
    Z1  = Z0_state[1]
    Z6  = Z0_state[6]
    Z11 = Z0_state[11]
    Z12 = Z0_state[12]

    Z8  = Z0  ^ D_msg[0]; Z9  = Z1  ^ D_msg[1]
    Z2  = Z10 ^ D_msg[2]; Z3  = Z11 ^ D_msg[3]
    Z4  = Z12 ^ D_msg[4]; Z13 = Z5  ^ D_msg[5]
    Z14 = Z6  ^ D_msg[6]; Z7  = Z15 ^ D_msg[7]

    S5, S10, d1_D0, b1_D0 = inv_D_bc(Z0, Z5, Z10, Z15)
    S6, S11, d1_D1, b1_D1 = inv_D_bc(Z1, Z6, Z11, Z12)
    S7, S8,  d1_D2, b1_D2 = inv_D_bc(Z2, Z7, Z8,  Z13)
    S4, S9,  d1_D3, b1_D3 = inv_D_bc(Z3, Z4, Z9,  Z14)

    v0 = list(K_msg) + IV[:4] + [0, 0, 64, 27]
    w0, w1, S0, S12 = inv_G_from_bc(v0[0], v0[4], v0[8],  v0[12], S4, S8)
    w2, w3, S1, S13 = inv_G_from_bc(v0[1], v0[5], v0[9],  v0[13], S5, S9)
    w4, w5, S2, S14 = inv_G_from_bc(v0[2], v0[6], v0[10], v0[14], S6, S10)
    w6, w7, S3, S15 = inv_G_from_bc(v0[3], v0[7], v0[11], v0[15], S7, S11)

    w8,  w9  = finish_D_msg(S0, S5, S15, Z0, d1_D0, b1_D0)
    w10, w11 = finish_D_msg(S1, S6, S12, Z1, d1_D1, b1_D1)
    w12, w13 = finish_D_msg(S2, S7, S13, Z2, d1_D2, b1_D2)
    w14, w15 = finish_D_msg(S3, S4, S14, Z3, d1_D3, b1_D3)

    msg_star = words_to_bytes([w0,w1,w2,w3,w4,w5,w6,w7,w8,w9,w10,w11,w12,w13,w14,w15])
    assert msg_star != msg0_bytes and len(msg_star) == 64
    _, D_star, X_star, _ = h_msg_blincs_r1(P_words, R_bytes, msg_star)
    assert D_star == D_msg and X_star == X0
    return msg_star, D_msg, X0

if __name__ == "__main__":
    rng = random.Random(20261211)
    t0 = time.perf_counter()
    # Test EVERY message length 0..64 B (10 trials each = 650 random EUF-CMA challenges!)
    for mlen in range(65):
        for trial in range(10):
            P = [rng.getrandbits(32) for _ in range(8)]
            R = rng.randbytes(32)
            M0 = rng.randbytes(mlen)
            M_star, D, X = forge_A1_deterministic(P, R, M0)
            if mlen in (0, 32, 64) and trial == 0:
                print(f"[VERIFIED] |M0|={mlen:2d}B -> forged |M*|={len(M_star)}B (M*!=M0), exact 256-bit D_msg & 206-bit X match: X[0..3]={[hex(x) for x in X[:4]]}")
    dt = (time.perf_counter() - t0) * 1000
    print(f"\nALL 650/650 DETERMINISTIC FORGERIES (lengths 0..64 B) PASSED IN {dt:.2f} ms ({dt/650*1000:.1f} us/forgery)!")
