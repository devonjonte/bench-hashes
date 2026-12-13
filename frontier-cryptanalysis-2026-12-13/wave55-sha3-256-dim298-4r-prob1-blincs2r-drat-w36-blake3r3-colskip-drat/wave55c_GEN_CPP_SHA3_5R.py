#!/usr/bin/env python3
"""
Export BOTH exact 298-dim (cyc#0, dz=7) AND 296-dim (Wave 28A, dz=0) REAL 1-BLOCK NIST SHA3-256
(135B, exact 0x86 FIPS 202 pad, c=512 ZERO capacity, ΔA_2==B_2 prob 1.000!) affine subspaces to C++
and measure LIVE 4-round & 5-round REAL NIST SHA3-256 at N = 2^23 (8.39M pairs in 2 seconds on 64 threads!!)!
"""
from wave55c_SHA3_256_EXACT_SOLVE_5R_AND_6R import good_choices, solve_exact

# Find cyc#0 dz=7
cyc0 = None
for dim, choice, free_list in good_choices:
    r = solve_exact("cyc#0", (0,1,3), (1,3,2), choice, free_list, dz_shift=7)
    if r is not None: cyc0 = r; break
w28 = solve_exact("Wave 28A", (0,1,2), (1,0,2), good_choices[0][1], good_choices[0][2], dz_shift=0)

def dump_header(name, res):
    fdim, ok100, sol, basis, K, var_of, DA0 = res
    assert ok100 == 100
    # Convert sol and first 64 basis vectors directly into 17-lane uint64_t state vectors!
    def to_lanes(vm, base_K):
        S = list(base_K)
        for (l, b), vid in var_of.items():
            if (vm >> vid) & 1: S[l] ^= (1 << b)
        return S
    M0 = to_lanes(sol, K)
    BVs = [to_lanes(bv, [0]*25)[:17] for bv in basis[:64]]
    out = [f"// {name}: free_dim={fdim}, verify={ok100}/100"]
    out.append(f"static const uint64_t {name}_M0[17] = {{" + ",".join(f"0x{x:016x}ULL" for x in M0[:17]) + "};")
    out.append(f"static const uint64_t {name}_DA0[17] = {{" + ",".join(f"0x{x:016x}ULL" for x in DA0[:17]) + "};")
    out.append(f"static const uint64_t {name}_BV[64][17] = {{")
    for bv in BVs:
        out.append("  {" + ",".join(f"0x{x:016x}ULL" for x in bv) + "},")
    out.append("};")
    return "\n".join(out)

open("/home/devon/overnight_bt/wave55c_sha3_subspaces.h", "w").write(
    dump_header("CYC0", cyc0) + "\n\n" + dump_header("W28A", w28) + "\n"
)
print("Exported wave55c_sha3_subspaces.h OK! (CYC0 dim=", cyc0[0], ", W28A dim=", w28[0], ")", flush=True)
