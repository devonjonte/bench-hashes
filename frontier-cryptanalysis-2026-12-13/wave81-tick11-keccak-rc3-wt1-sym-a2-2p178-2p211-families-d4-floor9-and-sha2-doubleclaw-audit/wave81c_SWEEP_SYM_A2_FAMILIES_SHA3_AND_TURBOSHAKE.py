import time, json, subprocess, os
from wave81a3_ALGEBRAIC_SYM_A2_FAMILY import (
    RC, RHO, rol64, k_round, asym32_word, full_asym32, dig_asym32,
    DDT, fiber_affine_eqs, apply_L_inv_32, apply_L_32, build_linear_family_A2, x_to_A0
)
from wave81a4_SHA3_A2_AND_A3_LINEAR_JACKPOT import solve_dA0_A2_ddt4

def axor(p, q): return (p[0]^q[0], p[1]^q[1])

# Export C header for a 64-core OpenMP sweeper of an affine subspace (x0, basis[:64], sol_dA0)
def build_and_sweep(profile, sol_dA0, x0, basis, n_trials_log2=24, require_a2_sym_check=False):
    rate_lanes, pad_lane, pad_byte = (17, 16, 0x86) if profile == "sha3-256" else (21, 20, 0x9F)
    nb = min(len(basis), 64)
    A0_base = x_to_A0(x0, sol_dA0, rate_lanes)
    # Each basis vector flips symmetric bit-pairs (lo | (lo << 32))!
    B_lanes = []
    for k in range(nb):
        bv = basis[k]
        lanes = []
        for l in range(rate_lanes):
            lo = (bv >> (l*32)) & 0xFFFFFFFF
            lanes.append(lo | (lo << 32))
        B_lanes.append(lanes)

    hpath = f"/tmp/w81c_{profile}_sub.h"
    with open(hpath, "w") as f:
        f.write(f"#define RATE_LANES {rate_lanes}\n#define NB {nb}\n")
        f.write("static const uint64_t A0_BASE[25] = {" + ",".join(f"0x{w:016x}ULL" for w in A0_base) + "};\n")
        f.write("static const uint64_t BAS[NB][RATE_LANES] = {\n")
        for k in range(nb):
            f.write("  {" + ",".join(f"0x{w:016x}ULL" for w in B_lanes[k]) + "},\n")
        f.write("};\n")

    cpath = "/tmp/w81c_sweeper.c"
    csrc = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#include SUBH

static uint64_t RC[24];
static const int RHO[25] = {
    0, 1, 62, 28, 27,
    36, 44, 6, 55, 20,
    3, 10, 43, 25, 39,
    41, 45, 15, 21, 8,
    18, 2, 61, 56, 14
};
static const int PI[25] = {
    0, 10, 20, 5, 15,
    16, 1, 11, 21, 6,
    7, 17, 2, 12, 22,
    23, 8, 18, 3, 13,
    14, 24, 9, 19, 4
};
static void init_rc(void) {
    uint8_t r = 1;
    for (int i = 0; i < 24; i++) {
        uint64_t c = 0;
        for (int j = 0; j < 7; j++) {
            if (r & 1) c ^= (1ULL << ((1 << j) - 1));
            r = (uint8_t)((r << 1) ^ ((r & 0x80) ? 0x71 : 0));
        }
        RC[i] = c;
    }
}
static inline uint64_t rol64(uint64_t x, int r) { return r ? ((x << r) | (x >> (64 - r))) : x; }
static inline void k_round(uint64_t A[25], uint64_t rc) {
    uint64_t C[5], D[5], B[25];
    for (int x = 0; x < 5; x++) C[x] = A[x] ^ A[x+5] ^ A[x+10] ^ A[x+15] ^ A[x+20];
    for (int x = 0; x < 5; x++) D[x] = C[(x+4)%5] ^ rol64(C[(x+1)%5], 1);
    for (int i = 0; i < 25; i++) B[PI[i]] = rol64(A[i] ^ D[i % 5], RHO[i]);
    for (int y = 0; y < 25; y += 5) {
        uint64_t b0=B[y], b1=B[y+1], b2=B[y+2], b3=B[y+3], b4=B[y+4];
        A[y+0] = b0 ^ ((~b1) & b2);
        A[y+1] = b1 ^ ((~b2) & b3);
        A[y+2] = b2 ^ ((~b3) & b4);
        A[y+3] = b3 ^ ((~b4) & b0);
        A[y+4] = b4 ^ ((~b0) & b1);
    }
    A[0] ^= rc;
}
static inline int dig_asym(const uint64_t A[25]) {
    int s = 0;
    for (int i = 0; i < 4; i++) s += __builtin_popcount((uint32_t)(A[i] ^ rol64(A[i], 32)));
    return s;
}
static inline int full_asym(const uint64_t A[25]) {
    int s = 0;
    for (int i = 0; i < 25; i++) s += __builtin_popcount((uint32_t)(A[i] ^ rol64(A[i], 32)));
    return s;
}
static inline uint64_t sm(uint64_t *x) {
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
int main(int argc, char **argv) {
    init_rc();
    uint64_t total = 1ULL << atoi(argv[1]);
    int chk_a2 = atoi(argv[2]);
    // KAT check SHA3-256("")
    uint64_t kat[25] = {0}; kat[0] = 0x06; kat[16] = 0x80ULL << 56;
    for (int r = 0; r < 24; r++) k_round(kat, RC[r]);
    if (kat[0] != 0x66d71ebff8c6ffa7ULL) { fprintf(stderr, "KAT FAIL %016llx\n", (unsigned long long)kat[0]); return 1; }

    int best_d4 = 999, best_d5 = 999, best_d6 = 999;
    uint64_t cnt_a2 = 0, cnt_d4_9 = 0;
    uint64_t win_d4[25] = {0}, win_d5[25] = {0}, win_d6[25] = {0};
    double t0 = omp_get_wtime();

    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        int nth = omp_get_num_threads();
        uint64_t per = total / (uint64_t)nth;
        uint64_t seed = 0x81c0202612140000ULL + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&seed); rng = sm(&rng);
        int l_b4 = 999, l_b5 = 999, l_b6 = 999;
        uint64_t l_a2 = 0, l_d4_9 = 0;
        uint64_t lw4[25]={0}, lw5[25]={0}, lw6[25]={0};

        // Gray-code sweep over low 20 bits + random high bits -> ONLY 1 XOR per step!
        uint64_t cur[25];
        memcpy(cur, A0_BASE, sizeof(cur));
        uint64_t hi_mask = sm(&rng);
        for (int b = 20; b < NB; b++) if ((hi_mask >> (b & 63)) & 1)
            for (int l = 0; l < RATE_LANES; l++) cur[l] ^= BAS[b][l];
        uint64_t g_prev = 0;

        for (uint64_t it = 0; it < per; it++) {
            uint64_t low = it & ((1ULL << 20) - 1);
            if (it > 0 && low == 0) {
                memcpy(cur, A0_BASE, sizeof(cur));
                hi_mask = sm(&rng);
                for (int b = 20; b < NB; b++) if ((hi_mask >> (b & 63)) & 1)
                    for (int l = 0; l < RATE_LANES; l++) cur[l] ^= BAS[b][l];
                g_prev = 0;
            } else if (low > 0) {
                uint64_t g = low ^ (low >> 1);
                int bit = __builtin_ctzll(g ^ g_prev);
                g_prev = g;
                for (int l = 0; l < RATE_LANES; l++) cur[l] ^= BAS[bit][l];
            }
            uint64_t A[25];
            memcpy(A, cur, sizeof(A));
            k_round(A, RC[0]);
            k_round(A, RC[1]);
            if (chk_a2 && full_asym(A) != 0) continue;
            l_a2++;
            k_round(A, RC[2]);
            k_round(A, RC[3]);
            int d4 = dig_asym(A);
            if (d4 == 9) l_d4_9++;
            if (d4 < l_b4) { l_b4 = d4; memcpy(lw4, cur, sizeof(cur)); }
            k_round(A, RC[4]);
            int d5 = dig_asym(A);
            if (d5 < l_b5) { l_b5 = d5; memcpy(lw5, cur, sizeof(cur)); }
            k_round(A, RC[5]);
            int d6 = dig_asym(A);
            if (d6 < l_b6) { l_b6 = d6; memcpy(lw6, cur, sizeof(cur)); }
        }
        #pragma omp critical
        {
            cnt_a2 += l_a2; cnt_d4_9 += l_d4_9;
            if (l_b4 < best_d4) { best_d4 = l_b4; memcpy(win_d4, lw4, sizeof(lw4)); }
            if (l_b5 < best_d5) { best_d5 = l_b5; memcpy(win_d5, lw5, sizeof(lw5)); }
            if (l_b6 < best_d6) { best_d6 = l_b6; memcpy(win_d6, lw6, sizeof(lw6)); }
        }
    }
    double dt = omp_get_wtime() - t0;
    printf("SWEEP DONE in %.2fs: total=%llu | a2_sym=%llu | d4==9(THEORETICAL_FLOOR!)=%llu | best_d4=%d best_d5=%d best_d6=%d\n",
           dt, (unsigned long long)total, (unsigned long long)cnt_a2, (unsigned long long)cnt_d4_9,
           best_d4, best_d5, best_d6);
    printf("WIN_D4: "); for (int i=0;i<25;i++) printf("%016llx%s", (unsigned long long)win_d4[i], i<24?" ":"\n");
    printf("WIN_D5: "); for (int i=0;i<25;i++) printf("%016llx%s", (unsigned long long)win_d5[i], i<24?" ":"\n");
    printf("WIN_D6: "); for (int i=0;i<25;i++) printf("%016llx%s", (unsigned long long)win_d6[i], i<24?" ":"\n");
    return 0;
}
"""
    open(cpath, "w").write(csrc)
    binp = f"/tmp/w81c_{profile}_bin"
    subprocess.run(["gcc", "-O3", "-fopenmp", f'-DSUBH="{hpath}"', cpath, "-o", binp], check=True)
    res = subprocess.run([binp, str(n_trials_log2), "1" if require_a2_sym_check else "0"], capture_output=True, text=True, check=True)
    print(f"--- [{profile.upper()}] 2^{n_trials_log2} Gray-code sweep ---")
    print(res.stdout.strip())
    # Independent Python verify of WIN_D4!
    for line in res.stdout.splitlines():
        if line.startswith("WIN_D4: "):
            A = [int(x, 16) for x in line.split()[1:]]
            assert (A[pad_lane] >> 56) == pad_byte and all(A[l] == 0 for l in range(rate_lanes, 25))
            cur = list(A); dh = []; fh = []
            for r in range(1, 7):
                cur = k_round(cur, RC[r-1]); fh.append(full_asym32(cur)); dh.append(dig_asym32(cur))
            assert fh[1] == 0
            print(f"  [PY VERIFIED WIN_D4] full_asym(1..6)={fh} | dig_asym(1..6)={dh} (119/128 sym if d4==9!)")
            json.dump({"profile": profile, "dim": len(basis), "A0": A, "full_asym": fh, "dig_asym": dh},
                      open(f"/home/devon/overnight_bt/wave81c_{profile}_win_d4.json", "w"), indent=2)

# 1. TurboSHAKE128 exact 178-dim 100%-sym A_2 affine family!
sol_dA0_ts, dt_ts, dA1_ts, _ = solve_dA0_A2_ddt4("turboshake128", (1, 1, 1), min_ddt=4)
(x0_ts, bas_ts), dim_ts, rank_ts, _ = build_linear_family_A2("turboshake128", sol_dA0_ts, dA1_ts, (1, 1, 1))
print(f"TurboSHAKE128 exact 100%-sym A_2 family: dim={dim_ts} (2^{dim_ts}!)")
build_and_sweep("turboshake128", sol_dA0_ts, x0_ts, bas_ts, n_trials_log2=24, require_a2_sym_check=False)

# 2. FIPS 202 SHA3-256 220-dim R_0 family -> ~2^211 100%-sym A_2 messages!
w_s3 = json.load(open("/home/devon/overnight_bt/wave81a5_sha3_256_sym_a2.json"))
A0_s3 = w_s3["A0"]; dA0_s3 = [asym32_word(w) for w in A0_s3]; dB1_s3 = apply_L_32(dA0_s3)
A1_s3 = k_round(A0_s3, RC[0]); dA1_chi = [asym32_word(w) for w in A1_s3]; dA1_chi[0] ^= asym32_word(RC[0])
nvars = 17*32
A0_64 = [[(1<<(l*32+z),0) for z in range(32)]+[(1<<(l*32+z),(dA0_s3[l]>>z)&1) for z in range(32)] if l<17 else [(0,0)]*64 for l in range(25)]
C64 = [[(0,0)]*64 for _ in range(5)]
for x in range(5):
    for z in range(64):
        acc=(0,0)
        for y in range(5): acc=axor(acc,A0_64[x+5*y][z])
        C64[x][z]=acc
D64 = [[axor(C64[(x-1)%5][z],C64[(x+1)%5][(z-1)%64]) for z in range(64)] for x in range(5)]
B1_64 = [[(0,0)]*64 for _ in range(25)]
for x in range(5):
    for y in range(5):
        bx,by=y,(2*x+3*y)%5; r=RHO[x][y]
        for z in range(64): B1_64[bx+5*by][(z+r)%64]=axor(A0_64[x+5*y][z],D64[x][z])
eqs = [(A0_64[16][56+b][0], A0_64[16][56+b][1]^((0x86>>b)&1)) for b in range(8)]
for y in range(5):
    for z in range(32):
        dx=sum(((dB1_s3[5*y+l]>>z)&1)<<l for l in range(5))
        dy=sum(((dA1_chi[5*y+l]>>z)&1)<<l for l in range(5))
        for fm,fr in fiber_affine_eqs(dx,dy):
            acc=(0,0)
            for l in range(5):
                if (fm>>l)&1: acc=axor(acc,B1_64[5*y+l][z])
            eqs.append((acc[0], acc[1]^fr))
pivs={}
for m,rhs in eqs:
    cm,cr=m,rhs
    while cm:
        msb=cm.bit_length()-1
        if msb in pivs: pm,pr=pivs[msb]; cm^=pm; cr^=pr
        else: pivs[msb]=(cm,cr); break
free_v=[v for v in range(nvars) if v not in pivs]; po=sorted(pivs.keys())
def sf(fa):
    x=dict(fa)
    for p in po:
        pm,pr=pivs[p]; val=pr; rem=pm^(1<<p)
        while rem: lb=(rem&-rem).bit_length()-1; val^=x[lb]; rem^=(1<<lb)
        x[p]=val
    return sum(x[i]<<i for i in range(nvars))
x0_s3 = sf({v:0 for v in free_v})
bas_s3 = [sf({v:(1 if v==fv else 0) for v in free_v})^x0_s3 for fv in free_v]
print(f"\nFIPS 202 SHA3-256 R_0 family: dim={len(bas_s3)} (~2^{len(bas_s3)-9} 100%-sym A_2 msgs!)")
build_and_sweep("sha3-256", dA0_s3, x0_s3, bas_s3, n_trials_log2=27, require_a2_sym_check=True)
