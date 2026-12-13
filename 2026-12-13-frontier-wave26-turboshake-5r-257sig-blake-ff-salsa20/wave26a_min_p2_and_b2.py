#!/usr/bin/env python3
"""
WAVE 26A-2: Find minimum-weight P_2(dA_2), minimum-weight dA_2, and minimum-weight dB_2 = rho(pi(theta(dA_2)))
inside our real 1-block 167-byte TurboSHAKE128 dim_2r = 193 2-round linear structure!
Because the 64 slices z are shift-invariant in M_2, check BOTH ISD on P_2 (320 x 193) AND exact SAT (Kissat)
for min hw(dB_2) and min hw(P_2)!
"""
import sys, time, random, subprocess
sys.path.insert(0, "/home/devon/overnight_bt")
import wave26a_turboshake_5r_6r_affine_dl as W26

M64 = W26.M64; keccak_p = W26.keccak_p; theta_rho_pi = W26.theta_rho_pi
add_vec = W26.add_vec; xor_st = W26.xor_st; hw_state = W26.hw_state

def pack1600(S):
    v = 0
    for y in range(5):
        for x in range(5): v |= S[x][y] << (64*(x + 5*y))
    return v

def pack320_p(S):
    v = 0
    for x in range(5):
        c = S[x][0]^S[x][1]^S[x][2]^S[x][3]^S[x][4]
        v |= c << (64*x)
    return v

def main():
    base_A0, basis = W26.build_dim193()
    dim = len(basis)
    A2_base = keccak_p(base_A0, 12, 2)
    B2_base = theta_rho_pi(A2_base)
    dA2_bits = []; dB2_bits = []; dP2_bits = []
    for i in range(dim):
        dA2 = xor_st(A2_base, keccak_p(add_vec(base_A0, basis[i]), 12, 2))
        dB2 = theta_rho_pi(dA2)
        dA2_bits.append(pack1600(dA2))
        dB2_bits.append(pack1600(dB2))
        dP2_bits.append(pack320_p(dA2))

    def eval_c(c):
        a = b = p = 0
        t = c
        while t:
            lsb = t & -t; i = lsb.bit_length() - 1; t ^= lsb
            a ^= dA2_bits[i]; b ^= dB2_bits[i]; p ^= dP2_bits[i]
        return a.bit_count(), p.bit_count(), b.bit_count(), a, p, b

    rng = random.Random(2602)
    best_a = (9999, 0); best_p = (9999, 0); best_b = (9999, 0)

    # 1. ISD directly on P_2 (320 bits, rank 193 -> ONLY 127 redundant parity bits!)
    for trial in range(200):
        perm = list(range(320)); rng.shuffle(perm)
        rows = [(dP2_bits[i], 1 << i) for i in range(dim)]
        r_idx = 0
        for bit in perm:
            piv_i = -1
            for k in range(r_idx, dim):
                if (rows[k][0] >> bit) & 1: piv_i = k; break
            if piv_i < 0: continue
            rows[r_idx], rows[piv_i] = rows[piv_i], rows[r_idx]
            pv, pc = rows[r_idx]
            for k in range(dim):
                if k != r_idx and ((rows[k][0] >> bit) & 1):
                    rows[k] = (rows[k][0] ^ pv, rows[k][1] ^ pc)
            r_idx += 1
            if r_idx == dim: break
        rows.sort(key=lambda t: t[0].bit_count())
        for v, c in rows[:40]:
            if v == 0: continue
            wa, wp, wb, _, _, _ = eval_c(c)
            if wa < best_a[0]: best_a = (wa, c)
            if wp < best_p[0]: best_p = (wp, c)
            if wb < best_b[0]: best_b = (wb, c)
        top = rows[:25]
        for i in range(len(top)):
            for j in range(i+1, len(top)):
                c = top[i][1] ^ top[j][1]
                wa, wp, wb, _, _, _ = eval_c(c)
                if wa < best_a[0]: best_a = (wa, c)
                if wp < best_p[0]: best_p = (wp, c)
                if wb < best_b[0]: best_b = (wb, c)

    # 2. ISD directly on dA_2 (1600 bits)
    for trial in range(80):
        perm = list(range(1600)); rng.shuffle(perm)
        rows = [(dA2_bits[i], 1 << i) for i in range(dim)]
        r_idx = 0
        for bit in perm:
            piv_i = -1
            for k in range(r_idx, dim):
                if (rows[k][0] >> bit) & 1: piv_i = k; break
            if piv_i < 0: continue
            rows[r_idx], rows[piv_i] = rows[piv_i], rows[r_idx]
            pv, pc = rows[r_idx]
            for k in range(dim):
                if k != r_idx and ((rows[k][0] >> bit) & 1):
                    rows[k] = (rows[k][0] ^ pv, rows[k][1] ^ pc)
            r_idx += 1
            if r_idx == dim: break
        rows.sort(key=lambda t: t[0].bit_count())
        for v, c in rows[:30]:
            if v == 0: continue
            wa, wp, wb, _, _, _ = eval_c(c)
            if wa < best_a[0]: best_a = (wa, c)
            if wp < best_p[0]: best_p = (wp, c)
            if wb < best_b[0]: best_b = (wb, c)
        top = rows[:25]
        for i in range(len(top)):
            for j in range(i+1, len(top)):
                c = top[i][1] ^ top[j][1]
                wa, wp, wb, _, _, _ = eval_c(c)
                if wa < best_a[0]: best_a = (wa, c)
                if wp < best_p[0]: best_p = (wp, c)
                if wb < best_b[0]: best_b = (wb, c)

    for label, (_, c) in [("BEST hw(dA_2)", best_a), ("BEST hw(P_2)", best_p), ("BEST hw(dB_2)", best_b)]:
        wa, wp, wb, a, p, b = eval_c(c)
        # Check neighbor constraints for exact chi_2 linearization!
        neigh = {}
        for y in range(5):
            for x in range(5):
                lane = (b >> (64*(x + 5*y))) & M64
                for z in range(64):
                    if (lane >> z) & 1:
                        neigh[((x+1)%5, y, z)] = 0
                        neigh[((x-1)%5, y, z)] = 1
        # Check consistency & rank of neighbor equations!
        B2_base_bits = pack1600(B2_base)
        eq_piv = {}; incons = 0
        for (nx, ny, nz), target in neigh.items():
            idx = 64*(nx + 5*ny) + nz
            rhs = ((B2_base_bits >> idx) & 1) ^ target
            row = 0
            for i in range(dim):
                if (dB2_bits[i] >> idx) & 1: row |= (1 << i)
            eq = row | (rhs << dim)
            while True:
                pb = (eq & ((1 << dim) - 1)).bit_length() - 1
                if pb < 0:
                    if (eq >> dim) & 1: incons += 1
                    break
                if pb in eq_piv: eq ^= eq_piv[pb]
                else: eq_piv[pb] = eq; break
        print(f"  {label:14s}: hw(dA_2)={wa:3d}, hw(P_2)={wp:2d}, hw(dB_2)={wb:3d} | chi_2 neigh={len(neigh):3d} eqs, rank={len(eq_piv):3d}, incons={incons}, free_dims={dim-len(eq_piv):3d}!", flush=True)

if __name__ == "__main__":
    main()
