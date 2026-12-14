import time, subprocess, json

RHO = [
    [0, 36, 3, 41, 18],
    [1, 44, 10, 45, 2],
    [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56],
    [27, 20, 39, 8, 14],
]
M64 = (1 << 64) - 1
def rol64(x, r): r %= 64; return ((x << r) | (x >> (64 - r))) & M64 if r else x

def chi5(x):
    o = 0
    for i in range(5):
        o |= (((x>>i)&1) ^ ((1^((x>>((i+1)%5))&1)) & ((x>>((i+2)%5))&1))) << i
    return o

DDT = [[0]*32 for _ in range(32)]
for dx in range(32):
    for x in range(32):
        DDT[dx][chi5(x) ^ chi5(x ^ dx)] += 1

# Exact 1,600-bit L^{-1} (on 320-bit col-parity matrix M_320)!
M = [0]*320
for x in range(5):
    for z in range(64):
        M[x*64 + z] = (1 << (x*64 + z)) | (1 << (((x-1)%5)*64 + z)) | (1 << (((x+1)%5)*64 + ((z-1)%64)))
aug = [M[i] | (1 << (320 + i)) for i in range(320)]
for col in range(320):
    piv = next(r for r in range(col, 320) if (aug[r] >> col) & 1)
    aug[col], aug[piv] = aug[piv], aug[col]
    for r in range(320):
        if r != col and ((aug[r] >> col) & 1): aug[r] ^= aug[col]
Minv = [aug[i] >> 320 for i in range(320)]

def apply_L_inv_64(B):
    T = [0]*25
    for x in range(5):
        for y in range(5):
            bx, by = y, (2*x + 3*y) % 5
            T[x + 5*y] = rol64(B[bx + 5*by], -RHO[x][y])
    Cp = [T[x]^T[x+5]^T[x+10]^T[x+15]^T[x+20] for x in range(5)]
    cp_vec = 0
    for x in range(5): cp_vec |= Cp[x] << (64*x)
    C = [0]*5
    for x in range(5):
        w = 0
        for z in range(64):
            if (Minv[x*64 + z] & cp_vec).bit_count() & 1: w |= (1 << z)
        C[x] = w
    D = [C[(x-1)%5] ^ rol64(C[(x+1)%5], 1) for x in range(5)]
    return [T[x + 5*y] ^ D[x] for y in range(5) for x in range(5)]

# Target ΔA_3 = cyc[0] (6 bits, 6 distinct rows!):
# [(2, 0, 0), (2, 4, 0), (3, 0, 34), (3, 3, 34), (4, 3, 47), (4, 4, 47)]
CYC0_PTS = [(2, 0, 0), (2, 4, 0), (3, 0, 34), (3, 3, 34), (4, 3, 47), (4, 4, 47)]
# Note: each (x, y, z) is a single bit dy = 1<<x on row (y, z)! All 6 (y, z) are DISTINCT!
assert len({(y, z) for _, y, z in CYC0_PTS}) == 6

MIN_COST = [0 if dy == 0 else min(5 - (DDT[dx][dy].bit_length() - 1) for dx in range(1, 32) if DDT[dx][dy] > 0) for dy in range(32)]
print("MIN_COST table (0..31):", MIN_COST)

# Precompute for each of the 6 rows (x_bit, y, z) the 9 valid dx values and their 25x64-bit L^{-1} vectors + B3 cost!
row_opts = []
for x_bit, y, z in CYC0_PTS:
    dy = 1 << x_bit
    opts = []
    for dx in range(1, 32):
        if DDT[dx][dy] > 0:
            B = [0]*25
            for l in range(5):
                if (dx >> l) & 1: B[5*y + l] = 1 << z
            A = apply_L_inv_64(B)
            c_b3 = 5 - (DDT[dx][dy].bit_length() - 1)
            opts.append((dx, c_b3, A))
    assert len(opts) == 9
    row_opts.append(opts)

# Export a 1-second 64-core C program to search ALL 9^6 = 531,441 ΔB_3 preimages of cyc[0] EXHAUSTIVELY!!
csrc = [
    "#include <cstdint>", "#include <cstdio>", "#include <omp.h>",
    "static const int MC[32] = {" + ",".join(map(str, MIN_COST)) + "};",
    "static const int DX[6][9] = {" + ",".join("{" + ",".join(str(o[0]) for o in ro) + "}" for ro in row_opts) + "};",
    "static const int CB3[6][9] = {" + ",".join("{" + ",".join(str(o[1]) for o in ro) + "}" for ro in row_opts) + "};",
    "static const uint64_t VEC[6][9][25] = {"
]
for ro in row_opts:
    csrc.append("  {" + ",".join("{" + ",".join(f"0x{w:016x}ULL" for w in o[2]) + "}" for o in ro) + "},")
csrc.append("};")
csrc.append(r"""
static inline void eval_A(const uint64_t A[25], int &eq1, int &nz) {
    eq1 = 0; nz = 0;
    for (int y = 0; y < 5; y++) {
        uint64_t w0=A[5*y], w1=A[5*y+1], w2=A[5*y+2], w3=A[5*y+3], w4=A[5*y+4];
        uint64_t m = w0 | w1 | w2 | w3 | w4;
        while (m) {
            int z = __builtin_ctzll(m);
            m &= m - 1;
            int dy = ((w0>>z)&1) | (((w1>>z)&1)<<1) | (((w2>>z)&1)<<2) | (((w3>>z)&1)<<3) | (((w4>>z)&1)<<4);
            eq1 += MC[dy];
            nz++;
        }
    }
}
int main() {
    // Baseline dx = (4,4,8,8,16,16) (identity ΔB_3 = cyc[0]!):
    uint64_t Ab[25] = {0};
    int base_idx[6];
    int base_cb3 = 0;
    const int tgt[6] = {4, 4, 8, 8, 16, 16};
    for (int r = 0; r < 6; r++) {
        for (int k = 0; k < 9; k++) if (DX[r][k] == tgt[r]) { base_idx[r] = k; base_cb3 += CB3[r][k]; }
        for (int i = 0; i < 25; i++) Ab[i] ^= VEC[r][base_idx[r]][i];
    }
    int b_eq1, b_nz; eval_A(Ab, b_eq1, b_nz);
    printf("BASELINE (ΔB_3 == cyc[0]): eq1=%d, c_b3=%d, total=%d, nz_rows=%d/320\n", b_eq1, base_cb3, b_eq1+base_cb3, b_nz);

    int best_tot = 999999, best_eq1 = 0, best_cb3 = 0, best_nz = 0;
    int best_k[6] = {0};
    double t0 = omp_get_wtime();

    #pragma omp parallel for schedule(dynamic)
    for (int outer = 0; outer < 81; outer++) {
        int k0 = outer / 9, k1 = outer % 9;
        uint64_t A1[25];
        for (int i = 0; i < 25; i++) A1[i] = VEC[0][k0][i] ^ VEC[1][k1][i];
        int c01 = CB3[0][k0] + CB3[1][k1];
        int lb_tot = 999999, lb_eq1 = 0, lb_cb3 = 0, lb_nz = 0, lb_k[6] = {0};
        for (int k2 = 0; k2 < 9; k2++) {
            uint64_t A2[25];
            for (int i = 0; i < 25; i++) A2[i] = A1[i] ^ VEC[2][k2][i];
            int c012 = c01 + CB3[2][k2];
            for (int k3 = 0; k3 < 9; k3++) {
                uint64_t A3[25];
                for (int i = 0; i < 25; i++) A3[i] = A2[i] ^ VEC[3][k3][i];
                int c0123 = c012 + CB3[3][k3];
                for (int k4 = 0; k4 < 9; k4++) {
                    uint64_t A4[25];
                    for (int i = 0; i < 25; i++) A4[i] = A3[i] ^ VEC[4][k4][i];
                    int c01234 = c0123 + CB3[4][k4];
                    for (int k5 = 0; k5 < 9; k5++) {
                        uint64_t A5[25];
                        for (int i = 0; i < 25; i++) A5[i] = A4[i] ^ VEC[5][k5][i];
                        int cb3 = c01234 + CB3[5][k5];
                        int eq1, nz; eval_A(A5, eq1, nz);
                        if (eq1 + cb3 < lb_tot) {
                            lb_tot = eq1 + cb3; lb_eq1 = eq1; lb_cb3 = cb3; lb_nz = nz;
                            lb_k[0]=k0; lb_k[1]=k1; lb_k[2]=k2; lb_k[3]=k3; lb_k[4]=k4; lb_k[5]=k5;
                        }
                    }
                }
            }
        }
        #pragma omp critical
        {
            if (lb_tot < best_tot) {
                best_tot = lb_tot; best_eq1 = lb_eq1; best_cb3 = lb_cb3; best_nz = lb_nz;
                for (int r = 0; r < 6; r++) best_k[r] = lb_k[r];
            }
        }
    }
    printf("EXHAUSTIVE 531,441 SEARCH DONE in %.2fs!\n", omp_get_wtime() - t0);
    printf("*** GLOBAL OPTIMUM ΔB_3 FOR cyc[0]: eq1=%d, c_b3=%d, total(eq1+c_b3)=%d, nz_rows=%d/320 | dxs=[",
           best_eq1, best_cb3, best_tot, best_nz);
    for (int r = 0; r < 6; r++) printf("%d%s", DX[r][best_k[r]], r<5?", ":"] ***\n");
    return 0;
}
""")
open("/tmp/w85a4.cpp", "w").write("\n".join(csrc))
subprocess.run(["g++", "-O3", "-fopenmp", "/tmp/w85a4.cpp", "-o", "/tmp/w85a4"], check=True)
res = subprocess.run(["/tmp/w85a4"], capture_output=True, text=True, check=True)
print(res.stdout.strip())
