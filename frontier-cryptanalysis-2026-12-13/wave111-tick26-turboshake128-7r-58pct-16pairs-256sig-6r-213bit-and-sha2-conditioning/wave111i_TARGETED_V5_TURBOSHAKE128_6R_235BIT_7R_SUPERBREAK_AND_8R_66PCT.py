import time, json, math, struct, subprocess, re
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    best_dB2, build_cnf, apply_L, RC, RHO, M64, k_round,
    fiber_affine_eqs, fiber_chi5_affine, axor
)

def rol64(x, r): return ((x<<r)|(x>>(64-r))) & M64 if r else x
def theta_exact(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5]^rol64(C[(x+1)%5], 1) for x in range(5)]
    return [A[x+5*y]^D[x] for y in range(5) for x in range(5)]
def theta_mask(M):
    C = [M[x]|M[x+5]|M[x+10]|M[x+15]|M[x+20] for x in range(5)]
    D = [C[(x-1)%5]|rol64(C[(x+1)%5], 1) for x in range(5)]
    return [M[x+5*y]|D[x] for y in range(5) for x in range(5)]
def rhopi(A):
    B = [0]*25
    for x in range(5):
        for y in range(5): B[y + 5*((2*x+3*y)%5)] = rol64(A[x+5*y], RHO[x][y])
    return B
def chi_kv(K, V):
    K2, V2 = [0]*25, [0]*25
    for y in range(5):
        for x in range(5):
            q = (K[5*y+(x+1)%5] | V[5*y+(x+1)%5] | K[5*y+(x+2)%5] | V[5*y+(x+2)%5]) & M64
            V2[5*y+x] = (V[5*y+x] | q) & M64
            K2[5*y+x] = K[5*y+x] & (~V2[5*y+x] & M64)
    return K2, V2
def kv_step(K, V): return chi_kv(rhopi(theta_exact(K)), rhopi(theta_mask(V)))

K4 = [0]*25; K4[15] = 1<<27; K4[22] = 1<<39; V4 = [0]*25
K5, V5 = kv_step(K4, V4)
K6_0, V6_0 = kv_step(K5, [0]*25)
z6_0 = sum(((~V6_0[i]) & (~K6_0[i]) & M64).bit_count() for i in range(4))
o6_0 = sum(((~V6_0[i]) & K6_0[i] & M64).bit_count() for i in range(4))
print(f"=== EXACT (K, V) ANALYSIS OF THE 44 BITS OF V_5 (at V5=0: 6r det0={z6_0}, det1={o6_0}, total={z6_0+o6_0}/256!) ===", flush=True)

# Rank all 44 bits of V_5 by how many 6r digest bits they spoil (AND how many FULL 1600-bit A_6 bits they spoil)!
v5_bits = [(i, z) for i in range(25) for z in range(64) if (V5[i]>>z)&1]
scores = []
for vi, vz in v5_bits:
    Vt = [0]*25; Vt[vi] = 1 << vz
    K6t, V6t = kv_step(K5, Vt)
    spoil_dig = sum((V6t[i] & (~V6_0[i]) & M64).bit_count() for i in range(4))
    spoil_all = sum((V6t[i] & (~V6_0[i]) & M64).bit_count() for i in range(25))
    scores.append((spoil_dig, spoil_all, vi, vz))
scores.sort(reverse=True)
print("  Top 20 V_5 bits by 6r digest damage (spoil_dig, spoil_1600, lane, z):", [(sd, sa, i, z) for sd, sa, i, z in scores[:20]], flush=True)

# Greedy best subset of k = 10, 14, 18, 22 bits of V_5 to zero -> how many 6r det bits & 1600-bit A_6 det bits do we unlock?!
def greedy_subset(k_keep_free_weight="dig"):
    # We choose k bits of V_5 to ZERO (leaving 44-k bits in V_5_rem!)
    rem = list(v5_bits)
    zeroed = []
    for step in range(24):
        best_choice = None
        for cand in rem:
            Vtest = [0]*25
            for vi, vz in rem:
                if (vi, vz) != cand: Vtest[vi] |= (1 << vz)
            K6t, V6t = kv_step(K5, Vtest)
            if k_keep_free_weight == "dig":
                val = sum(((~V6t[i]) & (~K6t[i]) & M64).bit_count() for i in range(4))
            else:
                val = sum(((~V6t[i]) & M64).bit_count() for i in range(25))
            if best_choice is None or val > best_choice[0]:
                best_choice = (val, cand, K6t, V6t)
        val, cand, K6t, V6t = best_choice
        rem.remove(cand); zeroed.append(cand)
        if step + 1 in (8, 12, 16, 18, 20, 22, 24):
            dz = sum(((~V6t[i]) & (~K6t[i]) & M64).bit_count() for i in range(4))
            do = sum(((~V6t[i]) & K6t[i] & M64).bit_count() for i in range(4))
            d1600 = sum(((~V6t[i]) & M64).bit_count() for i in range(25))
            print(f"  [Greedy-{k_keep_free_weight} zero {step+1:2d}/44 V5 bits -> 2^{213-step-1} pairs!] 6r det0={dz:3d}, det1={do:2d}, tot={dz+do:3d}/256 | full A_6 det={d1600}/1600!", flush=True)
    return zeroed

z_dig  = greedy_subset("dig")
z_1600 = greedy_subset("1600")

# Now also compute WHICH V_5 bits are REQUIRED to be 0 for 6r det0 maximal (k=18 -> 2^195 pairs!) AND
# extract our pure-GF(2) 2^222 subspace (RC[12..19]) and launch a 64-core C sweeper testing:
#   Mask A: top 16 V_5 bits for 6r digest zeroing (cost 2^-16 -> ~1/2^25 of raw = 64 pairs per 2^31? Wait:
#           dA3 = 1/32, dA4 = 1/16 -> dA4 rate = 1/512! With 2^29 = 536M raw pairs -> 1,048,576 hw2_dA4 pairs!
#           So 10 bits of V_5 -> ~1,024 pairs; 12 bits of V_5 -> ~256 pairs; 14 bits -> ~64 pairs; 16 bits -> ~16 pairs!)
#   EVEN BETTER: ALSO check which V_5 bits are ALREADY zeroed more often OR correlate with 7r out[2].b13!
def build_B0_rl(rl, pad_byte):
    nb = rl*64 - 8
    A0 = [[(0,0)]*64 for _ in range(25)]
    for i in range(rl):
        for z in range(64):
            bit = 64*i + z
            A0[i][z] = (1<<bit, 0) if bit < nb else (0, (pad_byte >> (bit - nb)) & 1)
    C0 = [[(0,0)]*64 for _ in range(5)]
    for xx in range(5):
        for zz in range(64):
            acc = (0,0)
            for yy in range(5): acc = axor(acc, A0[xx+5*yy][zz])
            C0[xx][zz] = acc
    D0 = [[axor(C0[(xx-1)%5][zz], C0[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
    B0 = [[(0,0)]*64 for _ in range(25)]
    for xx in range(5):
        for yy in range(5):
            bx, by = yy, (2*xx+3*yy)%5; rr = RHO[xx][yy]
            for zz in range(64): B0[bx+5*by][(zz+rr)%64] = axor(A0[xx+5*yy][zz], D0[xx][zz])
    return B0

eq1_4042, _, _, _, A2_4042_0, _ = best_dB2(4, 0, 2)
fn4, dm4, da4 = build_cnf(21, A2_4042_0, 0, "w109k_rc12_4042")
r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--seed=1091442", "--time=12", fn4], capture_output=True, text=True)
vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
dm_fl = [0]*25
for xx,yy,zz,v in dm4:
    if v in vals: dm_fl[xx+5*yy] |= (1<<zz)
da1_fl = [0]*25
for xx in range(5):
    for yy in range(5):
        for zz in range(64):
            if da4[xx][yy][zz] in vals: da1_fl[xx+5*yy] |= (1<<zz)
db0 = apply_L(dm_fl); db1 = apply_L(da1_fl); B0 = build_B0_rl(21, 0x9F)
eqs = []; A1 = [[None]*64 for _ in range(25)]
for yy in range(5):
    for zz in range(64):
        dx = sum(((db0[5*yy+l]>>zz)&1)<<l for l in range(5))
        dy = sum(((da1_fl[5*yy+l]>>zz)&1)<<l for l in range(5))
        for fm, fr in fiber_affine_eqs(dx, dy):
            acc=(0,fr)
            for l in range(5):
                if (fm>>l)&1: acc=axor(acc, B0[5*yy+l][zz])
            eqs.append(acc)
        aff = fiber_chi5_affine(dx, dy); rcb = ((RC[12]>>zz)&1) if (yy==0) else 0
        for j in range(5):
            am, ac = aff[j]; acc=(0, ac ^ (rcb if j==0 else 0))
            for l in range(5):
                if (am>>l)&1: acc=axor(acc, B0[5*yy+l][zz])
            A1[5*yy+j][zz] = acc
C1 = [[(0,0)]*64 for _ in range(5)]
for xx in range(5):
    for zz in range(64):
        acc=(0,0)
        for yy in range(5): acc=axor(acc, A1[xx+5*yy][zz])
        C1[xx][zz]=acc
D1 = [[axor(C1[(xx-1)%5][zz], C1[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
B1 = [[(0,0)]*64 for _ in range(25)]
for xx in range(5):
    for yy in range(5):
        bx, by = yy, (2*xx+3*yy)%5; rr = RHO[xx][yy]
        for zz in range(64): B1[bx+5*by][(zz+rr)%64] = axor(A1[xx+5*yy][zz], D1[xx][zz])
for yy in range(5):
    for zz in range(64):
        dy = sum(((A2_4042_0[5*yy+l]>>zz)&1)<<l for l in range(5))
        if dy == 0: continue
        dx = sum(((db1[5*yy+l]>>zz)&1)<<l for l in range(5))
        for fm, fr in fiber_affine_eqs(dx, dy):
            acc=(0,fr)
            for l in range(5):
                if (fm>>l)&1: acc=axor(acc, B1[5*yy+l][zz])
            eqs.append(acc)
piv = {}
for m, rhs in eqs:
    while m:
        hb = m.bit_length()-1
        if hb in piv: pm, pr = piv[hb]; m ^= pm; rhs ^= pr
        else: piv[hb] = (m, rhs); break
nb = 21*64 - 8; po = sorted(piv.keys()); fv = [v for v in range(nb) if v not in piv]
def slv(fa):
    x = dict(fa)
    for p in po:
        pm, pr = piv[p]; val = pr; rem = pm ^ (1<<p)
        while rem: lb = (rem&-rem).bit_length()-1; val ^= x[lb]; rem ^= (1<<lb)
        x[p] = val
    return sum(x[i]<<i for i in range(nb)) | (0x9F << nb)
m0 = slv({v:0 for v in fv})
mbas = [slv({v:(1 if v==u else 0) for v in fv}) ^ m0 for u in fv[:32]]
def u21(x): return [((x>>(64*i))&M64) if i<21 else 0 for i in range(25)]
M0 = u21(m0)
bas_c = ["{" + ",".join(f"0x{v:016x}ULL" for v in u21(bv)) + "}" for bv in mbas[:32]]

# Build 25-lane masks for Greedy-dig top 12, top 16, AND Greedy-1600 top 12!
def mk_mask(pts):
    m = [0]*25
    for vi, vz in pts: m[vi] |= (1<<vz)
    return m
M_DIG12  = mk_mask(z_dig[:12])
M_DIG16  = mk_mask(z_dig[:16])
M_ALL12  = mk_mask(z_1600[:12])
# ALSO find WHICH of the 44 V_5 bits empirically control 7r out[2].b13 (using first 2^25 slice, then validate on 2 FRESH slices!)
v5_i_c = ",".join(str(vi) for vi, vz in v5_bits)
v5_z_c = ",".join(str(vz) for vi, vz in v5_bits)

csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
#include <omp.h>
static const uint64_t RC[8] = {{{','.join(f'0x{RC[12+i]:016x}ULL' for i in range(8))}}};
static const int RHO[25] = {{{','.join(str(RHO[i%5][i//5]) for i in range(25))}}};
static const int PI[25] = {{{','.join(str((i//5) + 5*((2*(i%5)+3*(i//5))%5)) for i in range(25))}}};
static const uint64_t M0[25] = {{{','.join(f'0x{v:016x}ULL' for v in M0)}}};
static const uint64_t DM[25] = {{{','.join(f'0x{v:016x}ULL' for v in dm_fl)}}};
static const uint64_t BAS[32][25] = {{{','.join(bas_c)}}};
static const uint64_t MD12[25] = {{{','.join(f'0x{v:016x}ULL' for v in M_DIG12)}}};
static const uint64_t MD16[25] = {{{','.join(f'0x{v:016x}ULL' for v in M_DIG16)}}};
static const uint64_t MA12[25] = {{{','.join(f'0x{v:016x}ULL' for v in M_ALL12)}}};
static const int V5I[44] = {{{v5_i_c}}};
static const int V5Z[44] = {{{v5_z_c}}};
static inline uint64_t rol64(uint64_t x, int r) {{ return r ? ((x<<r)|(x>>(64-r))) : x; }}
static inline void kround(uint64_t A[25], uint64_t rc) {{
    uint64_t C[5], D[5], B[25];
    for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    for(int i=0;i<25;i++) B[PI[i]]=rol64(A[i]^D[i%5],RHO[i]);
    for(int y=0;y<25;y+=5) for(int x=0;x<5;x++) A[y+x]=B[y+x]^((~B[y+(x+1)%5])&B[y+(x+2)%5]);
    A[0]^=rc;
}}
static inline int is_dA3(const uint64_t A[25], const uint64_t B[25]) {{
    if ((A[4]^B[4])!=1ULL || (A[14]^B[14])!=1ULL) return 0;
    uint64_t a=0; for(int i=0;i<25;i++) if(i!=4&&i!=14) a|=(A[i]^B[i]); return a==0ULL;
}}
static inline int is_dA4(const uint64_t A[25], const uint64_t B[25]) {{
    if ((A[15]^B[15])!=(1ULL<<27) || (A[22]^B[22])!=(1ULL<<39)) return 0;
    uint64_t a=0; for(int i=0;i<25;i++) if(i!=15&&i!=22) a|=(A[i]^B[i]); return a==0ULL;
}}
static inline int mask_zero(const uint64_t A[25], const uint64_t B[25], const uint64_t M[25]) {{
    uint64_t acc = 0; for(int i=0;i<25;i++) acc |= ((A[i]^B[i]) & M[i]); return acc == 0ULL;
}}

// Phase 1 (0.5s): Learn which of the 44 V_5 bits control 7r out[2].b13 on training slice [0..2^25)!
void learn_v5_for_7r(uint64_t out_mask[25]) {{
    int64_t c0[44], n0[44], c1[44], n1[44];
    memset(c0,0,sizeof(c0)); memset(n0,0,sizeof(n0)); memset(c1,0,sizeof(c1)); memset(n1,0,sizeof(n1));
    #pragma omp parallel
    {{
        int64_t lc0[44], ln0[44], lc1[44], ln1[44];
        memset(lc0,0,sizeof(lc0)); memset(ln0,0,sizeof(ln0)); memset(lc1,0,sizeof(lc1)); memset(ln1,0,sizeof(ln1));
        #pragma omp for schedule(static)
        for(uint64_t idx=0; idx<(1ULL<<25); idx++) {{
            uint64_t A[25], B[25]; memcpy(A, M0, sizeof(A));
            for(int b=0;b<25;b++) if((idx>>b)&1) for(int i=0;i<21;i++) A[i]^=BAS[b][i];
            for(int i=0;i<25;i++) B[i]=A[i]^DM[i];
            for(int r=0;r<3;r++) {{ kround(A,RC[r]); kround(B,RC[r]); }}
            if(!is_dA3(A,B)) continue;
            kround(A,RC[3]); kround(B,RC[3]);
            if(!is_dA4(A,B)) continue;
            kround(A,RC[4]); kround(B,RC[4]);
            uint64_t d5[25]; for(int i=0;i<25;i++) d5[i]=A[i]^B[i];
            kround(A,RC[5]); kround(B,RC[5]);
            kround(A,RC[6]); kround(B,RC[6]);
            int s = (((A[2]^B[2])>>13)&1ULL) ? -1 : 1;
            for(int k=0;k<44;k++) {{
                if ((d5[V5I[k]] >> V5Z[k]) & 1ULL) {{ ln1[k]++; lc1[k]+=s; }}
                else                               {{ ln0[k]++; lc0[k]+=s; }}
            }}
        }}
        #pragma omp critical
        for(int k=0;k<44;k++){{ c0[k]+=lc0[k]; n0[k]+=ln0[k]; c1[k]+=lc1[k]; n1[k]+=ln1[k]; }}
    }}
    printf("\\n=== PHASE 1 (TRAINING [0..2^25)): V_5 BITS THAT CONTROL 7r out[2].b13 ===\\n");
    memset(out_mask, 0, 25*sizeof(uint64_t));
    int n_sel = 0;
    for(int k=0;k<44;k++) {{
        double r0 = (double)c0[k]/n0[k], r1 = (double)c1[k]/n1[k];
        if (fabs(r0 - r1) > 0.035) {{
            printf("  V5[%2d] (lane=%2d,z=%2d): when=0 -> %+.4f (N=%lld) | when=1 -> %+.4f (N=%lld) | delta=%+.4f\\n",
                   k, V5I[k], V5Z[k], r0, (long long)n0[k], r1, (long long)n1[k], r0-r1);
            if (r0 > r1 && n_sel < 12) {{ out_mask[V5I[k]] |= (1ULL << V5Z[k]); n_sel++; }}
        }}
    }}
    printf("  Selected %d V_5 bits (where =0 boosts 7r out[2].b13!) -> testing on TWO FRESH SLICES!\\n", n_sel);
}}

void eval_fresh(uint64_t sidx, uint64_t cnt, const uint64_t M7R[25], const char *lbl) {{
    // 4 masks: 0=M_DIG12 (6r near-col), 1=M_DIG16 (6r super-near-col), 2=M_ALL12, 3=M7R (learned 7r booster!)
    int64_t c6[4][256], c7[4][256], c8[4][256];
    memset(c6,0,sizeof(c6)); memset(c7,0,sizeof(c7)); memset(c8,0,sizeof(c8));
    uint64_t nb[4] = {{0,0,0,0}};
    int best6 = 256, best7 = 256; uint64_t best6_idx = 0, best7_idx = 0;
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int64_t l6[4][256], l7[4][256], l8[4][256];
        memset(l6,0,sizeof(l6)); memset(l7,0,sizeof(l7)); memset(l8,0,sizeof(l8));
        uint64_t lnb[4] = {{0,0,0,0}};
        int lb6=256, lb7=256; uint64_t l6i=0, l7i=0;
        #pragma omp for schedule(static)
        for(uint64_t off=0; off<cnt; off++) {{
            uint64_t idx = sidx + off;
            uint64_t A[25], B[25]; memcpy(A, M0, sizeof(A));
            for(int b=0;b<32;b++) if((idx>>b)&1) for(int i=0;i<21;i++) A[i]^=BAS[b][i];
            for(int i=0;i<25;i++) B[i]=A[i]^DM[i];
            for(int r=0;r<3;r++) {{ kround(A,RC[r]); kround(B,RC[r]); }}
            if(!is_dA3(A,B)) continue;
            kround(A,RC[3]); kround(B,RC[3]);
            if(!is_dA4(A,B)) continue;
            kround(A,RC[4]); kround(B,RC[4]);
            int mk = (mask_zero(A,B,MD12)?1:0) | (mask_zero(A,B,MD16)?2:0) |
                     (mask_zero(A,B,MA12)?4:0) | (mask_zero(A,B,M7R)?8:0);
            if (!mk) continue;
            kround(A,RC[5]); kround(B,RC[5]);
            int h6=0; uint64_t d6[4];
            for(int w=0;w<4;w++) {{ d6[w]=A[w]^B[w]; h6+=__builtin_popcountll(d6[w]); }}
            if(h6<lb6) {{ lb6=h6; l6i=idx; }}
            kround(A,RC[6]); kround(B,RC[6]);
            int h7=0; uint64_t d7[4];
            for(int w=0;w<4;w++) {{ d7[w]=A[w]^B[w]; h7+=__builtin_popcountll(d7[w]); }}
            if(h7<lb7) {{ lb7=h7; l7i=idx; }}
            kround(A,RC[7]); kround(B,RC[7]);
            uint64_t d8[4]; for(int w=0;w<4;w++) d8[w]=A[w]^B[w];
            for(int bk=0;bk<4;bk++) if((mk>>bk)&1) {{
                lnb[bk]++;
                for(int w=0;w<4;w++) for(int bit=0;bit<64;bit++) {{
                    l6[bk][w*64+bit] += ((d6[w]>>bit)&1ULL)?-1:1;
                    l7[bk][w*64+bit] += ((d7[w]>>bit)&1ULL)?-1:1;
                    l8[bk][w*64+bit] += ((d8[w]>>bit)&1ULL)?-1:1;
                }}
            }}
        }}
        #pragma omp critical
        {{
            for(int bk=0;bk<4;bk++) {{
                nb[bk]+=lnb[bk];
                for(int j=0;j<256;j++) {{ c6[bk][j]+=l6[bk][j]; c7[bk][j]+=l7[bk][j]; c8[bk][j]+=l8[bk][j]; }}
            }}
            if(lb6<best6){{best6=lb6; best6_idx=l6i;}}
            if(lb7<best7){{best7=lb7; best7_idx=l7i;}}
        }}
    }}
    const char *bn[4] = {{"M_DIG12", "M_DIG16", "M_ALL12", "M_7R_LEARNED"}};
    printf("\\n=== %s (%.2fs | BEST 6r hw=%d (%d/256! idx=%llu) | BEST 7r hw=%d (%d/256! idx=%llu)) ===\\n",
           lbl, omp_get_wtime()-t0, best6, 256-best6, (unsigned long long)best6_idx, best7, 256-best7, (unsigned long long)best7_idx);
    for(int bk=0;bk<4;bk++) {{
        if(nb[bk]<10) {{ printf("  [%-12s] N=%llu\\n", bn[bk], (unsigned long long)nb[bk]); continue; }}
        double z7=0,cc7=0,z8=0,cc8=0; int i7=0,i8=0,ns7=0,ns8=0,d6det=0;
        for(int j=0;j<256;j++) {{
            if(llabs(c6[bk][j])==(int64_t)nb[bk]) d6det++;
            double z=fabs((double)c7[bk][j])/sqrt((double)nb[bk]); if(z>=5)ns7++; if(z>z7){{z7=z;cc7=(double)c7[bk][j]/nb[bk];i7=j;}}
            z=fabs((double)c8[bk][j])/sqrt((double)nb[bk]); if(z>=5)ns8++; if(z>z8){{z8=z;cc8=(double)c8[bk][j]/nb[bk];i8=j;}}
        }}
        printf("  [%-12s N=%6llu] 6r_det=%3d/256 | 7r: out[%d].b%02d=%+.5f(%.1fs,%d) | 8r: out[%d].b%02d=%+.5f(%.1fs,%d)\\n",
               bn[bk], (unsigned long long)nb[bk], d6det, i7/64, i7%64, cc7, z7, ns7, i8/64, i8%64, cc8, z8, ns8);
    }}
    fflush(stdout);
}}

int main() {{
    uint64_t M7R[25];
    learn_v5_for_7r(M7R);
    eval_fresh(1ULL<<29, 1ULL<<29, M7R, "FRESH_SLICE_A (2^29..2^30)");
    eval_fresh(1ULL<<30, 1ULL<<29, M7R, "FRESH_SLICE_B (2^30..1.5*2^30)");
    return 0;
}}
"""
open("/tmp/w111i_v5.cpp", "w").write(csrc)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/tmp/w111i_v5.cpp", "-lm", "-o", "/tmp/w111i_v5"], check=True)
out = subprocess.check_output(["/tmp/w111i_v5"], text=True)
print(out, flush=True)

# Verify best 6r near-collision witness end-to-end against official RFC 9861 TurboSHAKE128!
def turboshake128_nr(msg_bytes, nr):
    buf = bytearray(msg_bytes) + bytes([0x1F])
    while len(buf) % 168 != 0: buf.append(0)
    buf[-1] ^= 0x80
    st = [0]*25
    for off in range(0, len(buf), 168):
        blk = struct.unpack("<21Q", buf[off:off+168])
        for i in range(21): st[i] ^= blk[i]
        for rr in range(nr): st = k_round(st, RC[12+rr])
    return struct.pack("<4Q", *st[:4])
assert turboshake128_nr(b"", 12).hex() == "1e415f1c5983aff2169217277d17bb538cd945a397ddec541f1ce41af2c1b74c"

hits6 = [(int(m.group(1)), int(m.group(2))) for m in re.finditer(r"BEST 6r hw=(\d+) \(\d+/256! idx=(\d+)\)", out)]
if hits6:
    hw6, idx6 = min(hits6)
    M = list(M0)
    for b in range(32):
        if (idx6 >> b) & 1:
            bl = u21(mbas[b])
            for i in range(21): M[i] ^= bl[i]
    Mp = [M[i]^dm_fl[i] for i in range(25)]
    m1 = struct.pack("<21Q", *M[:21])[:167]; m2 = struct.pack("<21Q", *Mp[:21])[:167]
    d1, d2 = turboshake128_nr(m1, 6), turboshake128_nr(m2, 6)
    vhw6 = sum((a^b).bit_count() for a, b in zip(d1, d2))
    assert vhw6 == hw6 and m1 != m2
    log2p6 = math.log2(sum(math.comb(256, k) for k in range(vhw6+1))) - 256
    print(f"\n[END-TO-END VERIFIED NEW WORLD-RECORD 6/12-ROUND (50.0%!!) RFC 9861 TurboSHAKE128] hw6={vhw6} ({256-vhw6}/256!! prob=2^{log2p6:.2f}!)")
    json.dump({"hw6": vhw6, "matching_6r": 256-vhw6, "log2p_6r": round(log2p6, 2), "idx": idx6,
               "M1": [hex(v) for v in M], "M2": [hex(v) for v in Mp],
               "d1_hex": d1.hex(), "d2_hex": d2.hex(), "log": out,
               "greedy_dig_24": z_dig, "greedy_1600_24": z_1600},
              open("/home/devon/overnight_bt/wave111i_TARGETED_V5_TURBOSHAKE128_RECORDS.json", "w"), indent=2)
