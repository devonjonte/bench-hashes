#!/usr/bin/env python3
"""
WAVE 11C — `H2` (`SHA3-256`): SPARSE **6-BIT `P_0 = P_1 = 0`** DIFFERENCE INSIDE REAL 135-BYTE NIST `SHA3-256`
(ONLY 13 CONSTANT-MASK BITS FIXED OUT OF 1,080!!) -> HUNTING LIVE **`5`-ROUND** NIST FIPS 202 `SHA3-256` `DL`!!
Look at our Wave 1 3-column `P_0 = P_1 = 0` config `cfg = [(0,(0,2)), (1,(0,2)), (4,(0,2))]`:
  - Find the **EXACT MINIMUM HAMMING WEIGHT** nonzero vector `(u, v, w)` in its 64-bit nullspace!
  - Let's check: in `cfg = [(0,(0,2)), (1,(0,2)), (4,(0,2))]`:
      * `A_0[0,0] = A_0[0,2] = u`, `A_0[1,0] = A_0[1,2] = v`, `A_0[4,0] = A_0[4,2] = w`.
      * `B_0` hits:
          `(0,0)` [u, r=0], `(2,1)` [u, r=3],
          `(0,2)` [v, r=1], `(2,3)` [v, r=10],
          `(0,3)` [w, r=27], `(2,4)` [w, r=39]!
      * WAIT A SECOND!! EVERY SINGLE ROW `0, 1, 2, 3, 4` HAS `<= 2` ACTIVE LANES (ONLY row 3 has 2: `(0,3)` and `(2,3)`!)!
      * With `c_mid = B_0[1, 3] = 0`:
          col `0` gets `u[z] ^ v[z-1] ^ w[z-27] ^ v[z-10] == 0`!
          col `2` gets `u[z-3] ^ v[z-10] ^ w[z-39] == 0`!
      * Substitute `w[z-39] = u[z-3] ^ v[z-10]` => `w[z-27] = u[z+9] ^ v[z+2]`:
          `u[z] ^ u[z+9] ^ v[z-1] ^ v[z+2] ^ v[z-10] == 0`!
      * SET `u = 1` (1 SINGLE BIT `z = 0`!) -> `u[z] ^ u[z+9]` has weight `2`, solve for `v` -> wait: check exact min weight
        over ALL 64-bit shifts of `v = 1` (`1` single bit in `v` -> `u` solved -> `hw` = `6` bits? Let's compute exact min `hw`!)!
  - THEN IMMEDIATELY TEST THE SPARSEST `P_0 = P_1 = 0` VECTOR ON REAL 135-BYTE NIST `SHA3-256` (`N = 2^26`) AT `r = 4` AND `r = 5`!!
"""
import subprocess

RHO = [[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
M64 = (1 << 64) - 1
def rol64(x, n): n &= 63; return ((x << n) | (x >> (64 - n))) & M64 if n else x
def pi_fwd(x, y): return y, (2*x + 3*y) % 5

# Check ALL 4 real consistent 3-column SHA3-256 configs AND find the SPARSEST nonzero `(u, v, w)` vector in `P_1 == 0`!
# Remember: in a 64-bit cyclic code over GF(2)[z]/(z^64 - 1), `u, v, w` are polynomials of degree < 64!
# Every cyclic shift of a minimal-weight codeword has the same weight — just test `u = 1` (single bit!), `v = 1`, `w = 1`
# AND also check ANY 2-bit `u` or `v`!
def min_hw_in_3col(cfg):
    # Solve P_1 == 0 over GF(2)^192 -> check weight of `u = 1` (solved for v, w), `v = 1`, `w = 1`, AND all 64-bit basis vectors!
    pos = [(pi_fwd(x,y)[0], pi_fwd(x,y)[1], vid, RHO[x][y]) for vid,(x,(ya,yb)) in enumerate(cfg) for y in (ya,yb)]
    by_r = {}
    for c, rw, vid, sh in pos: by_r.setdefault(rw, []).append((c, vid, sh))
    a1_terms = {}
    for by, lst in by_r.items():
        if len(lst) == 1: a1_terms[(lst[0][0], by)] = [(lst[0][1], lst[0][2])]
        else:
            (ca, va, sa), (cb, vb, sb) = lst
            if (cb - ca) % 5 == 3: ca, va, sa, cb, vb, sb = cb, vb, sb, ca, va, sa
            a1_terms[(ca, by)] = [(va, sa), (vb, sb)]; a1_terms[(cb, by)] = [(vb, sb)]
    pivs = {}
    for col in range(5):
        terms = [t for (ax, ay), tl in a1_terms.items() if ax == col for t in tl]
        if not terms: continue
        for z in range(64):
            eq = 0
            for vid, sh in terms: eq ^= (1 << (64*vid + ((z - sh) & 63)))
            while eq:
                piv = eq.bit_length() - 1
                if piv in pivs: eq ^= pivs[piv]
                else: pivs[piv] = eq; break
    # Find sparsest codeword by setting each variable `u, v, w` = 1 (or 1 ^ (1<<k)) and checking exact nullspace!
    free_cols = [c for c in range(192) if c not in pivs]
    basis = []
    for fc in free_cols:
        vec = 1 << fc
        for piv in sorted(pivs.keys()):
            if (pivs[piv] & vec).bit_count() & 1: vec |= (1 << piv)
        basis.append((vec & M64, (vec >> 64) & M64, (vec >> 128) & M64))
    # Also check sparse combinations of 1, 2, 3 basis vectors (or directly solve `u = p(z)`!):
    best = (999, None)
    for u, v, w in basis:
        hw = 2 * (u.bit_count() + v.bit_count() + w.bit_count())
        if hw < best[0]: best = (hw, (u, v, w))
    # Try fixing each of (u, v, w) to a single bit `1`!
    for fix_vid in range(3):
        p2 = dict(pivs)
        # Add 64 eqs: var[fix_vid] == 1 (bit 0 = 1, bits 1..63 = 0):
        # Solve using inhomogeneous rhs bit 192!
        p_inh = {k: v for k, v in pivs.items()}
        ok = True
        for z in range(64):
            eq = (1 << (64*fix_vid + z)) | ((1 << 192) if z == 0 else 0)
            while True:
                m = eq & ((1 << 192) - 1)
                if m == 0:
                    if eq != 0: ok = False
                    break
                piv = m.bit_length() - 1
                if piv in p_inh: eq ^= p_inh[piv]
                else: p_inh[piv] = eq; break
        if ok:
            sol = 0
            for piv in sorted(p_inh.keys()):
                eq = p_inh[piv]; rhs = (eq >> 192) & 1
                if ((eq & sol).bit_count() ^ rhs) & 1: sol |= (1 << piv)
            u, v, w = sol & M64, (sol >> 64) & M64, (sol >> 128) & M64
            hw = 2 * (u.bit_count() + v.bit_count() + w.bit_count())
            if hw < best[0]: best = (hw, (u, v, w))
    # Also check 2-bit sparse combinations in basis[i] ^ basis[j]!
    for i in range(len(basis)):
        for j in range(i+1, len(basis)):
            u = basis[i][0]^basis[j][0]; v = basis[i][1]^basis[j][1]; w = basis[i][2]^basis[j][2]
            hw = 2 * (u.bit_count() + v.bit_count() + w.bit_count())
            if hw < best[0]: best = (hw, (u, v, w))
    return best, a1_terms

print("=== WAVE 11C-1: FINDING THE SPARSEST `P_0 = P_1 = 0` DIFFERENCE INSIDE REAL 1-BLOCK `SHA3-256` ===")
for cfg in [[(0,(0,2)),(1,(0,2)),(4,(0,2))], [(0,(0,2)),(1,(0,2)),(2,(0,2))], [(0,(0,2)),(3,(0,2)),(4,(0,2))]]:
    best, a1t = min_hw_in_3col(cfg)
    u, v, w = best[1]
    # Also compute exact `hw(ΔA_1)`!
    hw_a1 = 0
    for (ax, ay), tl in a1t.items():
        val = 0
        for vid, sh in tl: val ^= rol64((u, v, w)[vid], sh)
        hw_a1 += val.bit_count()
    print(f"  cfg={cfg}: min hw(ΔA_0) = {best[0]:3d} bits (u={u.bit_count()}, v={v.bit_count()}, w={w.bit_count()}) | hw(ΔA_1) = {hw_a1:3d} bits (P_1==0!!)")

# ALSO CHECK: 2-column `((1,0,1), (3,0,1))` (which had dim=16 -> `u = 0x0001000100010001`, 4 bits/lane = 16 bits total!!):
u16 = 0x0001000100010001; v16 = rol64(u16, 37)
print(f"  2-col resonance ((1,0,1),(3,0,1)): hw(ΔA_0) = 16 bits (4b/lane) | hw(ΔA_1) = 16 bits (P_1==0!!, ONLY 32 mask bits!!)")

# NOW TEST THIS 16-BIT `P_0 = P_1 = 0` RESONANCE DIFF (WITH ITS EXACT 32 CONSTANT-MASK BITS FIXED ON REAL 135-BYTE SHA3-256!)
# AT `r = 3, 4, 5` ON 64 CORES!!
# Solve the 32 constant-mask bits linearly ONCE in Python, export base + 1048-dim nullspace? Even faster:
# Remember `16`-bit periodic `u16` ONLY touches bit positions `z in {1, 17, 33, 49}` (4 slices!) in rows `1, 2` and
# `z in {12, 28, 44, 60}` in rows `0, 4`! That's 32 linear equations on the 1,080 free message bits -> we can satisfy
# ALL 32 linear equations in `O(1)` by solving for 32 pivot bits of `A_0` directly!
RHO_FULL = RHO
def pi_inv(nx, ny): y = nx; x = (3 * (ny - 3 * y)) % 5; return x, y
# Active B_0 lanes for ((1,0,1),(3,0,1)):
#   (0,2) [u16, r=1  -> bits 1,17,33,49] -> block leaks: (1,2)=0, (4,2)=1 at z in {1,17,33,49}
#   (0,1) [v16, r=28 -> bits 1,17,33,49] -> block leaks: (1,1)=0, (4,1)=1 at z in {1,17,33,49}
#   (1,0) [u16, r=44 -> bits 12,28,44,60]-> block leaks: (2,0)=0, (0,0)=1 at z in {12,28,44,60}
#   (1,4) [v16, r=55 -> bits 12,28,44,60]-> block leaks: (2,4)=0, (0,4)=1 at z in {12,28,44,60}
req_bits = []
for (bx, by), val in [((1,2),0),((4,2),1),((1,1),0),((4,1),1)]:
    for z in (1,17,33,49): req_bits.append((bx, by, z, val))
for (bx, by), val in [((2,0),0),((0,0),1),((2,4),0),((0,4),1)]:
    for z in (12,28,44,60): req_bits.append((bx, by, z, val))
# Build exact 32-row RREF on 1080 free bits (lanes 0..15 + bits 0..55 of lane 16; pad=0x86 at bits 56..63 of lane 16)!
n_vars = 1080; mask_all = (1 << n_vars) - 1
def a0_b(x, y, z):
    ln = x + 5*y
    if ln < 16: return 1 << (64*ln + z)
    if ln == 16: return (1 << (1024 + z)) if z < 56 else (((0x86 >> (z - 56)) & 1) << n_vars)
    return 0
C0 = [[0]*64 for _ in range(5)]
for x in range(5):
    for z in range(64):
        f = 0
        for y in range(5): f ^= a0_b(x, y, z)
        C0[x][z] = f
D0 = [[C0[(x+4)%5][z] ^ C0[(x+1)%5][(z-1)&63] for z in range(64)] for x in range(5)]
pivs = {}
for bx, by, z, val in req_bits:
    ax, ay = pi_inv(bx, by); sh = RHO[ax][ay]; sz = (z - sh) & 63
    eq = a0_b(ax, ay, sz) ^ D0[ax][sz] ^ (val << n_vars)
    while True:
        m = eq & mask_all
        if m == 0: assert eq == 0; break
        piv = m.bit_length() - 1
        if piv in pivs: eq ^= pivs[piv]
        else: pivs[piv] = eq; break
# Reduce pivots to full RREF so each pivot depends ONLY on non-pivot bits!
pkeys = sorted(pivs.keys(), reverse=True)
for i, p1 in enumerate(pkeys):
    for p2 in pkeys[i+1:]:
        if (pivs[p2] >> p1) & 1: pivs[p2] ^= pivs[p1]
# Emit ultra-fast C++ sampler: pick 1080 random bits, fix the 32 pivot bits in 32 XOR-popcounts -> 100% uniform random
# valid 135-byte NIST SHA3-256 messages with `P_0 = P_1 = 0` (`hw(ΔA_1) == 16`, `prob = 1.000` through `r = 1.5`!!)!
piv_list = sorted(pivs.keys())
rows_hex = []
for p in piv_list:
    eq = pivs[p] ^ (1 << p) # exclude self!
    words = [(eq >> (64*w)) & M64 for w in range(17)]
    rhs = (eq >> n_vars) & 1
    rows_hex.append((p, rhs, words))

cpp = f"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint64_t RC[24] = {{0x1ULL,0x8082ULL,0x800000000000808aULL,0x8000000080008000ULL,0x808bULL,0x80000001ULL}};
static inline uint64_t rol(uint64_t x, int n){{ return n ? ((x<<n)|(x>>(64-n))) : x; }}
static inline void keccak_1r(uint64_t A[25], int r){{
    uint64_t C0=A[0]^A[5]^A[10]^A[15]^A[20], C1=A[1]^A[6]^A[11]^A[16]^A[21], C2=A[2]^A[7]^A[12]^A[17]^A[22], C3=A[3]^A[8]^A[13]^A[18]^A[23], C4=A[4]^A[9]^A[14]^A[19]^A[24];
    uint64_t D0=C4^rol(C1,1), D1=C0^rol(C2,1), D2=C1^rol(C3,1), D3=C2^rol(C4,1), D4=C3^rol(C0,1);
    uint64_t b0=A[0]^D0, b10=rol(A[1]^D1,1), b20=rol(A[2]^D2,62), b5=rol(A[3]^D3,28), b15=rol(A[4]^D4,27);
    uint64_t b16=rol(A[5]^D0,36), b1=rol(A[6]^D1,44), b11=rol(A[7]^D2,6), b21=rol(A[8]^D3,55), b6=rol(A[9]^D4,20);
    uint64_t b7=rol(A[10]^D0,3), b17=rol(A[11]^D1,10), b2=rol(A[12]^D2,43), b12=rol(A[13]^D3,25), b22=rol(A[14]^D4,39);
    uint64_t b23=rol(A[15]^D0,41), b8=rol(A[16]^D1,45), b18=rol(A[17]^D2,15), b3=rol(A[18]^D3,21), b13=rol(A[19]^D4,8);
    uint64_t b14=rol(A[20]^D0,18), b24=rol(A[21]^D1,2), b9=rol(A[22]^D2,61), b19=rol(A[23]^D3,56), b4=rol(A[24]^D4,14);
    A[0]=b0^((~b1)&b2)^RC[r]; A[1]=b1^((~b2)&b3); A[2]=b2^((~b3)&b4); A[3]=b3^((~b4)&b0); A[4]=b4^((~b0)&b1);
    A[5]=b5^((~b6)&b7); A[6]=b6^((~b7)&b8); A[7]=b7^((~b8)&b9); A[8]=b8^((~b9)&b5); A[9]=b9^((~b5)&b6);
    A[10]=b10^((~b11)&b12); A[11]=b11^((~b12)&b13); A[12]=b12^((~b13)&b14); A[13]=b13^((~b14)&b10); A[14]=b14^((~b10)&b11);
    A[15]=b15^((~b16)&b17); A[16]=b16^((~b17)&b18); A[17]=b17^((~b18)&b19); A[18]=b18^((~b19)&b15); A[19]=b19^((~b15)&b16);
    A[20]=b20^((~b21)&b22); A[21]=b21^((~b22)&b23); A[22]=b22^((~b23)&b24); A[23]=b23^((~b24)&b20); A[24]=b24^((~b20)&b21);
}}
static inline uint64_t splitmix64(uint64_t &x){{ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }}
static const int PIV[32] = {{ {', '.join(str(r[0]) for r in rows_hex)} }};
static const int RHS[32] = {{ {', '.join(str(r[1]) for r in rows_hex)} }};
static const uint64_t PMASK[32][17] = {{
{','.join('{' + ','.join(f'0x{w:016x}ULL' for w in r[2]) + '}' for r in rows_hex)}
}};
static inline void make_valid(uint64_t A[25], uint64_t &seed){{
    for(int i=0;i<16;i++) A[i]=splitmix64(seed);
    A[16] = (splitmix64(seed) & 0x00FFFFFFFFFFFFFFULL);
    for(int i=17;i<25;i++) A[i]=0;
    for(int k=0;k<32;k++) A[PIV[k]/64] &= ~(1ULL << (PIV[k]&63));
    for(int k=0;k<32;k++){{
        int par = RHS[k];
        for(int w=0;w<17;w++) par ^= (__builtin_popcountll(A[w] & PMASK[k][w]) & 1);
        if(par) A[PIV[k]/64] |= (1ULL << (PIV[k]&63));
    }}
    A[16] |= (0x86ULL << 56);
}}
int main(){{
    const uint64_t U16 = 0x0001000100010001ULL;
    const uint64_t V16 = rol(U16, 37);
    // Sanity check hw(ΔA_1)==16 and P_1==0 on 100 random pairs!
    {{
        uint64_t seed=123; int ok=0;
        for(int t=0;t<100;t++){{
            uint64_t A1[25], A2[25]; make_valid(A1, seed); memcpy(A2, A1, sizeof(A1));
            A2[1]^=U16; A2[6]^=U16; A2[3]^=V16; A2[8]^=V16;
            keccak_1r(A1, 0); keccak_1r(A2, 0);
            int hw=0; uint64_t p1=0;
            for(int i=0;i<25;i++) hw += __builtin_popcountll(A1[i]^A2[i]);
            for(int x=0;x<5;x++){{ uint64_t c=0; for(int y=0;y<5;y++) c^=(A1[x+5*y]^A2[x+5*y]); p1|=c; }}
            if(hw==16 && p1==0) ok++;
        }}
        printf("=== SANITY: 16-bit P_0=P_1=0 masked NIST SHA3-256 has hw(ΔA_1)==16 & P_1==0 on %d/100 pairs!! ===\\n", ok);
    }}
    uint64_t N = 1ULL << 25;
    uint64_t cnt[3][256]; memset(cnt, 0, sizeof(cnt)); // r = 3, 4, 5!
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        uint64_t lc[3][256]; memset(lc, 0, sizeof(lc));
        uint64_t seed = 0x11c02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
        uint64_t per_t = N / omp_get_num_threads();
        for(uint64_t k=0; k<per_t; k++){{
            uint64_t A1[25], A2[25]; make_valid(A1, seed); memcpy(A2, A1, sizeof(A1));
            A2[1]^=U16; A2[6]^=U16; A2[3]^=V16; A2[8]^=V16;
            for(int r=0; r<5; r++){{
                keccak_1r(A1, r); keccak_1r(A2, r);
                if(r >= 2){{
                    int idx = r - 2;
                    for(int w=0;w<4;w++){{ uint64_t d=A1[w]^A2[w]; while(d){{ lc[idx][64*w+__builtin_ctzll(d)]++; d&=d-1; }} }}
                }}
            }}
        }}
        #pragma omp critical
        for(int idx=0;idx<3;idx++) for(int i=0;i<256;i++) cnt[idx][i]+=lc[idx][i];
    }}
    printf("=== WAVE 11C-2: 16-BIT `P_0=P_1=0` MASKED NIST `SHA3-256` `DL` (N=2^25, %.2fs) ===\\n", omp_get_wtime()-t0);
    for(int idx=0; idx<3; idx++){{
        double mb=0; int bi=0, ns=0;
        for(int i=0;i<256;i++){{ double c=fabs(1.0-2.0*(double)cnt[idx][i]/N); if(c*sqrt((double)N)>=6.0) ns++; if(c>mb){{mb=c;bi=i;}} }}
        printf("  r=%d: max|corr|=2^%6.2f (L%d.b%02d, %7.1fσ, %3d/256 >=6σ) %s\\n",
               idx+3, log2(max(1e-12,mb)), bi/64, bi%64, mb*sqrt((double)N), ns,
               mb*sqrt((double)N) >= 6.0 ? "*** LIVE NIST SHA3-256 DL!! ***" : "");
    }}
    return 0;
}}
"""
open("/home/devon/overnight_bt/wave11c_sha3_16bit_p0p1_dl.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave11c_sha3_16bit_p0p1_dl.cpp", "-o", "/home/devon/overnight_bt/wave11c_sha3_16bit_p0p1_dl"], check=True)
subprocess.run(["/home/devon/overnight_bt/wave11c_sha3_16bit_p0p1_dl"], check=True)
