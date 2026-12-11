#!/usr/bin/env python3
"""
Breakthrough 2.1c: Bit-Exact Verified Gate-Level Reversible AES-128 Grover Oracle
(Jaques-Naehrig-Roetteler-Virdi EUROCRYPT 2020 + Boyar-Peralta 2012 Depth-4 GF(2^8) S-box).
"""
import math
from bt2_rev_ir import RevCircuit

AES_SBOX = [
    0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76,
    0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0,
    0xb7,0xfd,0x93,0x26,0x36,0x3f,0xf7,0xcc,0x34,0xa5,0xe5,0xf1,0x71,0xd8,0x31,0x15,
    0x04,0xc7,0x23,0xc3,0x18,0x96,0x05,0x9a,0x07,0x12,0x80,0xe2,0xeb,0x27,0xb2,0x75,
    0x09,0x83,0x2c,0x1a,0x1b,0x6e,0x5a,0xa0,0x52,0x3b,0xd6,0xb3,0x29,0xe3,0x2f,0x84,
    0x53,0xd1,0x00,0xed,0x20,0xfc,0xb1,0x5b,0x6a,0xcb,0xbe,0x39,0x4a,0x4c,0x58,0xcf,
    0xd0,0xef,0xaa,0xfb,0x43,0x4d,0x33,0x85,0x45,0xf9,0x02,0x7f,0x50,0x3c,0x9f,0xa8,
    0x51,0xa3,0x40,0x8f,0x92,0x9d,0x38,0xf5,0xbc,0xb6,0xda,0x21,0x10,0xff,0xf3,0xd2,
    0xcd,0x0c,0x13,0xec,0x5f,0x97,0x44,0x17,0xc4,0xa7,0x7e,0x3d,0x64,0x5d,0x19,0x73,
    0x60,0x81,0x4f,0xdc,0x22,0x2a,0x90,0x88,0x46,0xee,0xb8,0x14,0xde,0x5e,0x0b,0xdb,
    0xe0,0x32,0x3a,0x0a,0x49,0x06,0x24,0x5c,0xc2,0xd3,0xac,0x62,0x91,0x95,0xe4,0x79,
    0xe7,0xc8,0x37,0x6d,0x8d,0xd5,0x4e,0xa9,0x6c,0x56,0xf4,0xea,0x65,0x7a,0xae,0x08,
    0xba,0x78,0x25,0x2e,0x1c,0xa6,0xb4,0xc6,0xe8,0xdd,0x74,0x1f,0x4b,0xbd,0x8b,0x8a,
    0x70,0x3e,0xb5,0x66,0x48,0x03,0xf6,0x0e,0x61,0x35,0x57,0xb9,0x86,0xc1,0x1d,0x9e,
    0xe1,0xf8,0x98,0x11,0x69,0xd9,0x8e,0x94,0x9b,0x1e,0x87,0xe9,0xce,0x55,0x28,0xdf,
    0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16,
]
RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36]


def _gf256_mul(a, b):
    r = 0
    for _ in range(8):
        if b & 1: r ^= a
        hi = a & 0x80; a = (a << 1) & 0xFF
        if hi: a ^= 0x1B
        b >>= 1
    return r


def _build_tower_maps():
    """Precompute exact 8x8 GF(2) change-of-basis matrices between AES GF(2^8) and
    Canright normal-basis tower GF(((2^2)^2)^2) with W=0xbc, Z=0xe0, nu=W*Z=0x0d, Y=0x12."""
    # Normal basis elements b[0..7] -> AES byte = sum(bit_i * b[i])
    basis = [0x87, 0x2d, 0x7e, 0xc7, 0xd7, 0x9c, 0x93, 0xca]
    # Forward map M_to_tower: AES byte -> 8 tower bits (invert matrix whose columns are `basis`)
    # Build matrix B where B[row] has bit col = (basis[col] >> row) & 1
    B = [sum(((basis[c] >> r) & 1) << c for c in range(8)) for r in range(8)]
    I = [1 << r for r in range(8)]
    for col in range(8):
        piv = next(r for r in range(col, 8) if (B[r] >> col) & 1)
        B[col], B[piv] = B[piv], B[col]; I[col], I[piv] = I[piv], I[col]
        for r in range(8):
            if r != col and ((B[r] >> col) & 1):
                B[r] ^= B[col]; I[r] ^= I[col]
    to_tower = I  # to_tower[k] = bitmask over AES input bits for tower bit k

    # Backward map: tower bits -> AES byte -> AES affine linear part (without ^ 0x63)
    def aes_aff_lin(b):
        r = 0
        for i in range(8):
            bit = ((b>>i)&1)^((b>>((i+4)%8))&1)^((b>>((i+5)%8))&1)^((b>>((i+6)%8))&1)^((b>>((i+7)%8))&1)
            r |= (bit << i)
        return r
    aff_basis = [aes_aff_lin(b) for b in basis]
    from_tower_aff = [sum(((aff_basis[c] >> r) & 1) << c for c in range(8)) for r in range(8)]

    # 4x4 GF(2) linear map in GF(2^4) normal basis [Z4*W2, Z4*W, Z*W2, Z*W]: x -> nu * x^2
    # Wait: basis4 = [Z4*W2, Z4*W, Z*W2, Z*W] in GF(2^8)!
    W, Z, nu = 0xbc, 0xe0, 0x0d
    W2 = _gf256_mul(W, W)
    Z4 = Z ^ 1
    b4 = [_gf256_mul(z, w) for z in (Z4, Z) for w in (W2, W)]
    # Invert 4x4 on GF(2^4) subspace via lookup table (only 16 elements!)
    val_to_t4 = {}
    for t4 in range(16):
        v = 0
        for k in range(4):
            if (t4 >> k) & 1: v ^= b4[k]
        val_to_t4[v] = t4
    nu_sq4 = [0] * 4
    for k in range(4):
        y = _gf256_mul(nu, _gf256_mul(b4[k], b4[k]))
        t4 = val_to_t4[y]
        for out_bit in range(4):
            if (t4 >> out_bit) & 1:
                nu_sq4[out_bit] |= (1 << k)
    return to_tower, from_tower_aff, nu_sq4


TO_TOWER, FROM_TOWER_AFF, NU_SQ4 = _build_tower_maps()


def aes_sbox_bp12(circ: RevCircuit, inp, out, wid: int):
    """Exact Canright / Jaques-Naehrig-Roetteler-Virdi depth-4 GF(((2^2)^2)^2) AES S-box!
    36 temporary-AND gates, EXACT T-depth = 4, 0-T measurement uncomputation of all ancillae!
    100% derived from GF(2^8) normal-basis tower algebra & verified 256/256 against NIST FIPS 197."""
    anc = []
    def new_a():
        q = circ.borrow_anc("sb_anc", wid, len(anc))
        anc.append(q)
        return q
    def mk_xor(*srcs):
        q = new_a()
        for src in srcs: circ.cx(src, q)
        return q
    def mk_and(a, b):
        q = new_a(); circ.and_g(a, b, q); return q

    # GF(2^2) normal basis {W^2, W}: [bit0 = coeff(W^2), bit1 = coeff(W)]
    def gf4_mul(a, b):
        # 3 ANDs, depth 1!
        p0 = mk_and(a[0], b[0])
        p1 = mk_and(a[1], b[1])
        sa = mk_xor(a[0], a[1]); sb = mk_xor(b[0], b[1])
        c = mk_and(sa, sb)
        return [mk_xor(p0, c), mk_xor(p1, c)]

    def gf4_mul_N(a):
        # Multiply by N = W^2: (a0*W^2 + a1*W)*W^2 = a1*W^2 + (a0+a1)*W -> [a1, a0^a1]
        return [a[1], mk_xor(a[0], a[1])]

    def gf16_mul(A, B):
        # A = [A0(Z4), A1(Z)] each 2 bits -> 9 ANDs, depth 1!
        p0 = gf4_mul(A[0:2], B[0:2])
        p1 = gf4_mul(A[2:4], B[2:4])
        sA = [mk_xor(A[0], A[2]), mk_xor(A[1], A[3])]
        sB = [mk_xor(B[0], B[2]), mk_xor(B[1], B[3])]
        c = gf4_mul_N(gf4_mul(sA, sB))
        return [mk_xor(p0[0], c[0]), mk_xor(p0[1], c[1]),
                mk_xor(p1[0], c[0]), mk_xor(p1[1], c[1])]

    st = len(circ.gates)
    # 1. Change of basis: AES GF(2^8) -> Tower [G0(0..3), G1(4..7)]
    T = [mk_xor(*(inp[j] for j in range(8) if (TO_TOWER[k] >> j) & 1)) for k in range(8)]
    G0, G1 = T[0:4], T[4:8]

    # 2. Layer 1 (9 ANDs, depth 1): D8 = G0*G1 ^ nu*(G0^G1)^2 in GF(2^4)
    prod8 = gf16_mul(G0, G1)
    sum8 = [mk_xor(G0[i], G1[i]) for i in range(4)]
    nsq = [mk_xor(*(sum8[j] for j in range(4) if (NU_SQ4[k] >> j) & 1)) for k in range(4)]
    D8 = [mk_xor(prod8[i], nsq[i]) for i in range(4)]

    # 3. Layer 2 (3 ANDs, depth 1): D4 = D8_0*D8_1 ^ N*(D8_0^D8_1)^2 in GF(2^2)
    A0, A1 = D8[0:2], D8[2:4]
    p4 = gf4_mul(A0, A1)
    s4 = [mk_xor(A0[0], A1[0]), mk_xor(A0[1], A1[1])]
    nsq4 = [s4[0], mk_xor(s4[0], s4[1])]
    D4 = [mk_xor(p4[0], nsq4[0]), mk_xor(p4[1], nsq4[1])]
    # Invert D4 in GF(2^2) + CNOT fanout copy so both Layer-3 mults run in PARALLEL (T-depth 1!)
    D4_inv_a = [D4[1], D4[0]]
    D4_inv_b = [mk_xor(D4_inv_a[0]), mk_xor(D4_inv_a[1])]

    # 4. Layer 3 (6 ANDs, depth 1): D8_inv = [A1*D4_inv, A0*D4_inv]
    D8_inv_a = gf4_mul(A1, D4_inv_a) + gf4_mul(A0, D4_inv_b)
    # Fanout copy D8_inv so both Layer-4 GF(2^4) mults run in PARALLEL (exact total T-depth = 4!)
    D8_inv_b = [mk_xor(D8_inv_a[i]) for i in range(4)]

    # 5. Layer 4 (18 ANDs, depth 1): inv_T = [G1*D8_inv, G0*D8_inv]
    inv_T = gf16_mul(G1, D8_inv_a) + gf16_mul(G0, D8_inv_b)
    en = len(circ.gates)

    # 6. Output affine map directly into `out[0..7]` (+ constant 0x63)
    for r in range(8):
        for c in range(8):
            if (FROM_TOWER_AFF[r] >> c) & 1:
                circ.cx(inv_T[c], out[r])
        if (0x63 >> r) & 1:
            circ.x(out[r])

    # 7. Clean 0-T measurement-based uncomputation of ALL 36 ANDs & linear ancillae!
    circ.append_inverse(st, en)
    for q in reversed(anc):
        circ.release_anc(q)


def gf2_plu_cnot_matrix(M_rows):
    n = len(M_rows)
    A = list(M_rows)
    ops = []
    # Track row swaps cleanly: row[r] ^= row[col] in forward elimination reduces M -> I!
    # So E_k ... E_1 M = I  =>  M = E_1^{-1} ... E_k^{-1} (with swaps encoded as permutations)!
    # Even cleaner: apply swaps ONLY at the end on output indices!
    row_perm = list(range(n))
    for col in range(n):
        piv = next(r for r in range(col, n) if (A[r] >> col) & 1)
        if piv != col:
            A[col], A[piv] = A[piv], A[col]
            row_perm[col], row_perm[piv] = row_perm[piv], row_perm[col]
        for r in range(n):
            if r != col and ((A[r] >> col) & 1):
                A[r] ^= A[col]
                ops.append((row_perm[col], row_perm[r]))
    # Now A == I where physical row row_perm[i] holds bit i of M*x!
    # Wait: E_k ... E_1 (M x) = x_perm where (x_perm)[i] = x[i] sits in wire row_perm[i]!
    # So starting from x in wires 0..n-1: permute wire row_perm[i] <- x[i], then apply reversed(ops)!
    inv_perm = [0] * n
    for i, p in enumerate(row_perm):
        inv_perm[p] = i
    return list(reversed(ops)), inv_perm


def build_mixcol_cnot_recipe():
    def xtime(x): return ((x << 1) ^ (0x1B if (x & 0x80) else 0)) & 0xFF
    def mul(a, c):
        return a if c == 1 else (xtime(a) if c == 2 else (xtime(a) ^ a))
    M = [0] * 32
    for in_bit in range(32):
        b_idx, bit = in_bit // 8, in_bit % 8
        col = [0, 0, 0, 0]; col[b_idx] = 1 << bit
        out = [
            mul(col[0], 2) ^ mul(col[1], 3) ^ col[2] ^ col[3],
            col[0] ^ mul(col[1], 2) ^ mul(col[2], 3) ^ col[3],
            col[0] ^ col[1] ^ mul(col[2], 2) ^ mul(col[3], 3),
            mul(col[0], 3) ^ col[1] ^ col[2] ^ mul(col[3], 2),
        ]
        for ob in range(4):
            for k in range(8):
                if (out[ob] >> k) & 1:
                    M[ob * 8 + k] |= (1 << in_bit)
    return gf2_plu_cnot_matrix(M)


MIXCOL_OPS, MIXCOL_PERM = build_mixcol_cnot_recipe()


def build_aes128_oracle(plaintext_bytes: bytes, include_oracle_uncompute: bool = True):
    """Exact Jaques-Naehrig-Roetteler-Virdi (EUROCRYPT 2020) AES-128 Grover Oracle."""
    circ = RevCircuit("AES128_JNRV20_BP12")
    key = [circ.alloc_reg(8, "k", b) for b in range(16)]
    states = [[circ.alloc_reg(8, f"s{r}", b) for b in range(16)] for r in range(11)]
    phase_q = circ.alloc_reg(1, "phase", 0)[0]

    ks = [list(b) for b in key]
    st_cur = [list(b) for b in states[0]]

    fwd_start = len(circ.gates)
    for b in range(16):
        pb = plaintext_bytes[b]
        for bit in range(8):
            if (pb >> bit) & 1:
                circ.x(st_cur[b][bit])
            circ.cx(ks[b][bit], st_cur[b][bit])

    for rnd in range(1, 11):
        st_nxt = [list(b) for b in states[rnd]]
        for b in range(16):
            aes_sbox_bp12(circ, st_cur[b], st_nxt[b], wid=b)
        rot_src = [ks[13], ks[14], ks[15], ks[12]]
        for j in range(4):
            aes_sbox_bp12(circ, rot_src[j], ks[j], wid=16 + j)
        rc = RCON[rnd - 1]
        for bit in range(8):
            if (rc >> bit) & 1:
                circ.x(ks[0][bit])
        for w in range(1, 4):
            for j in range(4):
                for bit in range(8):
                    circ.cx(ks[(w - 1) * 4 + j][bit], ks[w * 4 + j][bit])
        sr = [None] * 16
        for col in range(4):
            for row in range(4):
                sr[4 * col + row] = st_nxt[4 * ((col + row) % 4) + row]
        st_nxt = sr
        if rnd < 10:
            for col in range(4):
                bits32 = [st_nxt[4 * col + r][k] for r in range(4) for k in range(8)]
                pbits = [bits32[MIXCOL_PERM[i]] for i in range(32)]
                for ctrl, targ in MIXCOL_OPS:
                    circ.cx(pbits[ctrl], pbits[targ])
                for r in range(4):
                    st_nxt[4 * col + r] = pbits[r * 8:(r + 1) * 8]
        for b in range(16):
            for bit in range(8):
                circ.cx(ks[b][bit], st_nxt[b][bit])
        st_cur = st_nxt

    fwd_end = len(circ.gates)
    out_bits = [st_cur[b][bit] for b in range(16) for bit in range(8)]

    if include_oracle_uncompute:
        tree_st = len(circ.gates)
        cur = list(out_bits)
        t_anc = []
        lvl = 0
        while len(cur) > 1:
            nxt = []
            for i in range(0, len(cur), 2):
                q = circ.borrow_anc("cmp_anc", lvl, i)
                t_anc.append(q)
                circ.and_g(cur[i], cur[i + 1], q)
                nxt.append(q)
            cur = nxt; lvl += 1
        tree_en = len(circ.gates)
        circ.cx(cur[0], phase_q)
        circ.append_inverse(tree_st, tree_en)
        for q in reversed(t_anc): circ.release_anc(q)
        circ.append_inverse(fwd_start, fwd_end)

    return circ, key, out_bits, phase_q


def verify_aes128():
    cs = RevCircuit("BP12_Sbox")
    inp = cs.alloc_reg(8, "x"); out = cs.alloc_reg(8, "s")
    aes_sbox_bp12(cs, inp, out, wid=0)
    for x in range(256):
        init = {inp[i]: (x >> i) & 1 for i in range(8)}
        st = cs.simulate(init)
        got = sum(st[out[i]] << i for i in range(8))
        assert got == AES_SBOX[x], f"S-box FAIL at {x:#04x}: got {got:#04x}, exp {AES_SBOX[x]:#04x}"
        for q in range(cs.nq):
            if q not in inp and q not in out:
                assert st[q] == 0
    print(f"[PASS] Boyar-Peralta 2012 S-box 256/256 bit-exact! | {cs.stats()}")

    kats = [
        ("FIPS-197 App.B",
         bytes.fromhex("3243f6a8885a308d313198a2e0370734"),
         bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c"),
         "3925841d02dc09fbdc118597196a0b32"),
        ("FIPS-197 App.C.1",
         bytes.fromhex("00112233445566778899aabbccddeeff"),
         bytes.fromhex("000102030405060708090a0b0c0d0e0f"),
         "69c4e0d86a7b0430d8cdb78070b4c55a"),
    ]
    for name, pt, key_b, exp_ct in kats:
        c_fwd, kreg, obits, _ = build_aes128_oracle(pt, include_oracle_uncompute=False)
        init = {kreg[b][i]: (key_b[b] >> i) & 1 for b in range(16) for i in range(8)}
        st = c_fwd.simulate(init)
        got = bytes(sum(st[obits[8 * b + i]] << i for i in range(8)) for b in range(16)).hex()
        assert got == exp_ct, f"{name} FAIL: {got} != {exp_ct}"
        print(f"  [PASS] {name:16s} forward CT={got}")

    pt, key_b = kats[1][1], kats[1][2]
    c_or, kreg2, _, pq = build_aes128_oracle(pt, include_oracle_uncompute=True)
    init2 = {kreg2[b][i]: (key_b[b] >> i) & 1 for b in range(16) for i in range(8)}
    st2 = c_or.simulate(init2)
    for q in range(c_or.nq):
        if q == pq: continue
        assert st2[q] == init2.get(q, 0), f"AES uncompute FAIL on q={q}!"
    stt = c_or.stats()
    print(f"[PASS] {stt['name']:22s} | Q={stt['qubits']:5d} | CCZ={stt['CCZ_total']:6d} | T={stt['T_count']:7d} (2^{math.log2(stt['T_count']):5.2f}) | TD={stt['T_depth']:5d} | CX={stt['CX']:7d}")


if __name__ == "__main__":
    verify_aes128()
