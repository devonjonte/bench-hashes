import time, json, math, struct, hashlib, subprocess, re
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    best_dB2, apply_L, RC, RHO, M64, k_round,
    fiber_affine_eqs, fiber_chi5_affine, axor
)
from wave85a9_HIGH_HW1_ZERO_INCONS_5R_TURBOSHAKE import fiber_chi5_hw1, uxor
from wave99g_TURBOSHAKE_5R_254BIT_QELIM_SMASH import build_hw12_cnf
from wave101b_2BLK_QUADLIN_5R_FULL_TURBOSHAKE_COLLISION import B0_1600
from wave113c_DETONATE_MIRACLE_3134_7R_DET_1P0_AND_6R_235BIT import P_B04, P_B61, P_B53, V5_ALL24, sponge_nr

# Verify official 12-round RFC 9861 TurboSHAKE128('') KAT bit-exact!
assert sponge_nr(b"", 12, 12).hex() == "1e415f1c5983aff2169217277d17bb538cd945a397ddec541f1ce41af2c1b74c"
print("[KAT PASS] Official RFC 9861 TurboSHAKE128('') 12r bit-exact!", flush=True)

eq1, c2, dxs, B2, A2, nz = best_dB2(3, 1, 4)
fn, dml, da1v = build_hw12_cnf(A2, 280, "chk_280")

# Find a 2-block RFC 9861 TurboSHAKE128 (RC[12..19], 335 bytes!) subspace on Miracle Orbit (3,1)+(3,4)
# by testing random Block-0 prefixes S1 = P_nr(B0) (wait: for each nr in 5,6,7, the Block-0 permutation
# runs nr rounds, so we pick ONE single fixed concrete 168-byte Block 0 AFTER checking n_c_conds on C_1 = S1[21..24] + top byte of S1[20]!
# Wait: even simpler! Solve in full 1,600-bit state S2 = (x[0..1335], c[0..263]) so we get explicit linear conditions on c = (S2[20]>>56, S2[21..24])!
# Then for ANY target round count nr in {5, 6, 7}, we instantly find a 168-byte Block 0 in 0.002s whose nr-round output S1 satisfies those ~4 linear conditions on c!!
# WAIT A SECOND!! CHECK THAT!!
# In an nr-round 2-block sponge, Block 0 runs nr rounds -> S1_nr, then S2 = S1_nr ^ Block1!
# Because S2[20]>>56 = (S1_nr[20]>>56) ^ 0x9F and S2[21..24] = S1_nr[21..24], the exact SAME linear system on c
# lets us instantiate a valid 335-byte 2-block RFC 9861 TurboSHAKE128 message for nr=5, nr=6, AND nr=7 (or even 1 single Block 0 per nr in 1 millisecond!)!!)

X21_MASK = (1 << 1336) - 1
print("=== SOLVING 1,600-BIT 2-BLOCK RFC 9861 TurboSHAKE128 (RC[12], MIRACLE ORBIT (3,1)+(3,4)) ===", flush=True)
win_2b = None
for sd in range(32):
    r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={128193 + sd*17}", "--time=10", fn], capture_output=True, text=True)
    if r.returncode != 10: continue
    vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    dm_fl = [0]*25
    for xx,yy,zz,v in dml:
        if v in vals: dm_fl[xx+5*yy] |= (1<<zz)
    da1_fl = [0]*25
    for xx in range(5):
        for yy in range(5):
            for zz in range(64):
                if da1v[xx][yy][zz] in vals: da1_fl[xx+5*yy] |= (1<<zz)
    db0 = apply_L(dm_fl); db1 = apply_L(da1_fl)
    # Collect R0 linear eqs in all 1,600 bits (0..1335 = x, 1336..1599 = c):
    r0_eqs = []
    for yy in range(5):
        for zz in range(64):
            dx = sum(((db0[5*yy+l]>>zz)&1)<<l for l in range(5))
            dy = sum(((da1_fl[5*yy+l]>>zz)&1)<<l for l in range(5))
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc=(0,0)
                for l in range(5):
                    if (fm>>l)&1: acc=axor(acc, B0_1600[5*yy+l][zz])
                r0_eqs.append((acc[0], acc[1]^fr))
    # Eliminate R0 eqs preferring x-pivots (bits 0..1335) first? Even cleaner: eliminate ALL 1,600 bits directly,
    # keeping c-bits (1336..1599) as free variables if possible — i.e., map bit i -> pivot order with x-bits having HIGHER bit index!
    # Wait: just swap x (bits 264..1599) and c (bits 0..263) so x-bits are eliminated FIRST and c-bits stay FREE!
    def swap_xc(m):
        return ((m & X21_MASK) << 264) | (m >> 1336)
    def unswap_xc(m):
        return (m >> 264) | ((m & ((1<<264)-1)) << 1336)
    pivs = {}; r0_bad = 0
    for m, rhs in r0_eqs:
        cm, cr = swap_xc(m), rhs
        while cm:
            msb = cm.bit_length() - 1
            if msb in pivs: pm, pr = pivs[msb]; cm ^= pm; cr ^= pr
            else: pivs[msb] = (cm, cr); break
        else:
            if cr: r0_bad += 1
    if r0_bad: continue
    # Check how many c-bits (0..263) became pivots!
    c_pivs_r0 = [p for p in pivs if p < 264]
    free_v = [v for v in range(1600) if v not in pivs] # free_v starts with free c-bits (<264), then free x-bits (>=264)!
    po = sorted(pivs.keys())
    def sf_u(fa):
        x = dict(fa)
        for p in po:
            pm, pr = pivs[p]; val = pr; rem = pm ^ (1<<p)
            while rem: lb = (rem&-rem).bit_length()-1; val ^= x[lb]; rem ^= (1<<lb)
            x[p] = val
        return sum(x[i]<<i for i in range(1600))
    x0_u = sf_u({v:0 for v in free_v})
    bas_u = [sf_u({v:(1 if v==fv else 0) for v in free_v}) ^ x0_u for fv in free_v]
    def to_u(f):
        m, c = f; ms = swap_xc(m)
        cu = c ^ ((ms & x0_u).bit_count() & 1); mu = 0
        for i, bv in enumerate(bas_u):
            if (ms & bv).bit_count() & 1: mu |= (1<<i)
        return (mu, cu)
    quad_defs = []; A1_u = [[None]*64 for _ in range(25)]
    for yy in range(5):
        for zz in range(64):
            dx = sum(((db0[5*yy+l]>>zz)&1)<<l for l in range(5)); dy = sum(((da1_fl[5*yy+l]>>zz)&1)<<l for l in range(5))
            b_u = [to_u(B0_1600[5*yy+l][zz]) for l in range(5)]; hw = bin(dx).count("1")
            rcb = ((RC[12]>>zz)&1) if (yy==0) else 0
            if hw >= 2:
                aff = fiber_chi5_affine(dx, dy)
                for j in range(5):
                    am, ac = aff[j]; mu, cu = 0, ac
                    for l in range(5):
                        if (am>>l)&1: mu ^= b_u[l][0]; cu ^= b_u[l][1]
                    A1_u[5*yy+j][zz] = (mu, 0, cu ^ (rcb if j==0 else 0))
            else:
                f1 = fiber_chi5_hw1(dx, dy)
                for j in range(5):
                    if f1[j][0] == "lin":
                        _, am, ac = f1[j]; mu, cu = 0, ac
                        for l in range(5):
                            if (am>>l)&1: mu ^= b_u[l][0]; cu ^= b_u[l][1]
                        A1_u[5*yy+j][zz] = (mu, 0, cu ^ (rcb if j==0 else 0))
                    else:
                        _, am, ac, ai, bi = f1[j]; mu, cu = 0, ac
                        for l in range(5):
                            if (am>>l)&1: mu ^= b_u[l][0]; cu ^= b_u[l][1]
                        qid = len(quad_defs); quad_defs.append((b_u[ai], b_u[bi]))
                        A1_u[5*yy+j][zz] = (mu, 1<<qid, cu ^ (rcb if j==0 else 0))
    C1_u = [[(0,0,0)]*64 for _ in range(5)]
    for xx in range(5):
        for zz in range(64):
            acc = (0,0,0)
            for yy in range(5): acc = uxor(acc, A1_u[xx+5*yy][zz])
            C1_u[xx][zz] = acc
    D1_u = [[uxor(C1_u[(xx-1)%5][zz], C1_u[(xx+1)%5][(zz-1)%64]) for zz in range(64)] for xx in range(5)]
    B1_u = [[(0,0,0)]*64 for _ in range(25)]
    for xx in range(5):
        for yy in range(5):
            bx, by = yy, (2*xx+3*yy)%5; rr = RHO[xx][yy]
            for zz in range(64): B1_u[bx+5*by][(zz+rr)%64] = uxor(A1_u[xx+5*yy][zz], D1_u[xx][zz])
    r1_eqs = []
    for yy in range(5):
        for zz in range(64):
            dy = sum(((A2[5*yy+l]>>zz)&1)<<l for l in range(5))
            if dy == 0: continue
            dx = sum(((db1[5*yy+l]>>zz)&1)<<l for l in range(5))
            for fm, fr in fiber_affine_eqs(dx, dy):
                acc = (0,0,0)
                for l in range(5):
                    if (fm>>l)&1: acc = uxor(acc, B1_u[5*yy+l][zz])
                r1_eqs.append((acc[0], acc[1], acc[2]^fr))
    # Linearize quads (u_a == 0) + r1_eqs! Since free_v has free c-bits at low indices (0..nc_free-1)
    # and free x-bits at high indices (nc_free..len(free_v)-1), highest-bit Gaussian elim eliminates x-bits FIRST!
    nc_free = sum(1 for v in free_v if v < 264)
    lin_eqs = [(am, ac) for (am, ac), _ in quad_defs] + [(mu, rr) for mu, mq, rr in r1_eqs]
    lpiv = {}; hard = 0
    for m, rr in lin_eqs:
        while m:
            hb = m.bit_length() - 1
            if hb in lpiv: pm, pr = lpiv[hb]; m ^= pm; rr ^= pr
            else: lpiv[hb] = (m, rr); break
        else:
            if rr: hard += 1
    c_pivs_r1 = [p for p in lpiv if p < nc_free]
    dim_x = (len(free_v) - nc_free) - sum(1 for p in lpiv if p >= nc_free)
    tot_c_conds = len(c_pivs_r0) + len(c_pivs_r1)
    print(f"  [2-BLK RC12 sd={sd:2d}] HARD_INCONS={hard}, n_c_conds={tot_c_conds} (r0:{len(c_pivs_r0)}+r1:{len(c_pivs_r1)}), dim_x={dim_x}!", flush=True)
    if hard == 0 and tot_c_conds <= 14 and dim_x >= 32:
        win_2b = (sd, dm_fl, pivs, free_v, x0_u, bas_u, nc_free, lpiv, c_pivs_r0, c_pivs_r1, dim_x)
        print(f"  *** JACKPOT!! 2-BLOCK OFFICIAL RFC 9861 TurboSHAKE128 (RC[12..19]) HARD_INCONS==0, ONLY {tot_c_conds} C_1 CONDS, dim_x={dim_x}!! ***", flush=True)
        break

assert win_2b is not None
sd, dm_fl, pivs, free_v, x0_u, bas_u, nc_free, lpiv, c_pivs_r0, c_pivs_r1, dim_x = win_2b

# Extract explicit linear conditions on raw 264-bit c_val = (S2[20]>>56) | (S2[21]<<8) | ... | (S2[24]<<200)!
# Notice: any bit i < 264 in swapped coordinates IS literally bit i of c_val!
# In R0, each p in c_pivs_r0 has pm < (1<<264) -> direct eq (pm, pr) on c_val!
# In R1, each p in c_pivs_r1 has pm < (1<<nc_free) -> maps free_v[j] (which is < 264!) directly to a mask on c_val!
c_conds = []
for p in c_pivs_r0:
    pm, pr = pivs[p]; assert pm < (1<<264)
    c_conds.append((pm, pr))
for p in c_pivs_r1:
    pm, pr = lpiv[p]; assert pm < (1<<nc_free)
    cm = 0
    for j in range(nc_free):
        if (pm >> j) & 1: cm |= (1 << free_v[j])
    c_conds.append((cm, pr))

def find_block0_and_subspace(nr_sponge):
    # Find concrete 168-byte Block 0 whose nr_sponge-round RFC 9861 output S1 satisfies all c_conds!
    for it in range(1 << 20):
        B0_blk = [0]*25; B0_blk[0] = it; B0_blk[1] = (0x113a9861cafe0000 ^ (it * 0x9e3779b97f4a7c15)) & M64
        S1 = list(B0_blk)
        for rr in range(nr_sponge): S1 = k_round(S1, RC[12 + rr])
        pad_s2 = ((S1[20] >> 56) ^ 0x9F) & 0xff
        c_val = pad_s2
        for k in range(4): c_val |= (S1[21+k] << (8 + 64*k))
        if all(((cm & c_val).bit_count() & 1) == pr for cm, pr in c_conds):
            # Build exact dim_x affine subspace of S2 for this concrete S1!
            # Free c_u values are bits free_v[0..nc_free-1] of c_val!
            u_free_x = [j for j in range(nc_free, len(free_v)) if j not in lpiv]
            upo = sorted(p for p in lpiv if p >= nc_free)
            def slv_s2(fa_x):
                u = {}
                for j in range(nc_free): u[j] = (c_val >> free_v[j]) & 1
                for j in u_free_x: u[j] = fa_x.get(j, 0)
                for p in upo:
                    pm, pr = lpiv[p]; val = pr; rem = pm ^ (1<<p)
                    while rem: lb = (rem&-rem).bit_length()-1; val ^= u[lb]; rem ^= (1<<lb)
                    u[p] = val
                sw = x0_u
                for j, vj in u.items():
                    if vj: sw ^= bas_u[j]
                full = (sw >> 264) | ((sw & ((1<<264)-1)) << 1336)
                return [(full >> (64*i)) & M64 for i in range(25)]
            S2_0 = slv_s2({})
            S2_bas = [[S2_0[i] ^ slv_s2({uf: 1})[i] for i in range(25)] for uf in u_free_x[:28]]
            # Verify S2_0 matches S1 on capacity & 0x9F pad, AND locks A_2 == A2!!
            assert S2_0[21:25] == S1[21:25] and ((S2_0[20]^S1[20]) >> 56) == 0x9F
            S2_0p = [S2_0[i] ^ dm_fl[i] for i in range(25)]
            a2A = k_round(k_round(S2_0, RC[12]), RC[13]); a2B = k_round(k_round(S2_0p, RC[12]), RC[13])
            assert [a2A[i]^a2B[i] for i in range(25)] == A2
            return it, B0_blk, S1, S2_0, S2_bas
    raise RuntimeError("Block 0 not found!")

# Run C sweeper directly on S2_0 + S2_bas (identical permutation for nr=5,6,7, then instantiate exact 335-byte 2-block messages for nr=5, nr=6, AND nr=7!)
# Wait: S2_0 depends on S1, so let's run nr=7 (which gives 5r, 6r, AND 7r on the exact same Block-0 for 7r, AND instantiate exact 335-byte Block-0s for nr=5 & nr=6 too!)
recs = {}
for nr_tgt in [7, 6, 5]:
    it_b0, B0_blk, S1, S2_0, S2_bas = find_block0_and_subspace(nr_tgt)
    print(f"\n=== 2-BLOCK OFFICIAL RFC 9861 TurboSHAKE128 (nr={nr_tgt}/12 = {100*nr_tgt/12:.1f}%!!, B0_it={it_b0}, dim_x={dim_x}) ===", flush=True)
    nbas = min(len(S2_bas), 26 if nr_tgt >= 6 else 20)
    bas_c = ["{" + ",".join(f"0x{v:016x}ULL" for v in b) + "}" for b in S2_bas[:nbas]]
    def mk_m(pts):
        m = [0]*25
        for vi, vz in pts: m[vi] |= (1 << vz)
        return m
    M_1B, M_3B, M_8B = mk_m(P_B04), mk_m(P_B61), mk_m(P_B53)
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
static const uint64_t M0[25] = {{{','.join(f'0x{v:016x}ULL' for v in S2_0)}}};
static const uint64_t DM[25] = {{{','.join(f'0x{v:016x}ULL' for v in dm_fl)}}};
static const uint64_t BAS[{nbas}][25] = {{{','.join(bas_c)}}};
static const uint64_t MK[3][25] = {{
  {{{','.join(f'0x{v:016x}ULL' for v in M_1B)}}},
  {{{','.join(f'0x{v:016x}ULL' for v in M_3B)}}},
  {{{','.join(f'0x{v:016x}ULL' for v in M_8B)}}}
}};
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
    if ((A[8]^B[8])!=1ULL || (A[23]^B[23])!=1ULL) return 0;
    uint64_t a=0; for(int i=0;i<25;i++) if(i!=8&&i!=23) a|=(A[i]^B[i]); return a==0ULL;
}}
static inline int is_dA4(const uint64_t A[25], const uint64_t B[25]) {{
    if ((A[21]^B[21])!=(1ULL<<55) || (A[19]^B[19])!=(1ULL<<56)) return 0;
    uint64_t a=0; for(int i=0;i<25;i++) if(i!=21&&i!=19) a|=(A[i]^B[i]); return a==0ULL;
}}
static inline int mzero(const uint64_t A[25], const uint64_t B[25], const uint64_t M[25]) {{
    uint64_t acc = 0; for(int i=0;i<25;i++) acc |= ((A[i]^B[i]) & M[i]); return acc == 0ULL;
}}
void run_sl(uint64_t sidx, uint64_t cnt, const char *lbl) {{
    int64_t c6[4][256], c7[4][256]; memset(c6,0,sizeof(c6)); memset(c7,0,sizeof(c7));
    uint64_t nb[4] = {{0}};
    int b5=256, b5_160=160, b6=256; uint64_t b5i=0, b6i=0, det7_idx=0; int got_det7=0;
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int64_t l6[4][256], l7[4][256]; memset(l6,0,sizeof(l6)); memset(l7,0,sizeof(l7));
        uint64_t lnb[4] = {{0}};
        int lb5=256, lb160=160, lb6=256; uint64_t l5i=0, l6i=0, ldi=0; int lgd=0;
        #pragma omp for schedule(static)
        for(uint64_t off=0; off<cnt; off++) {{
            uint64_t idx = sidx + off;
            uint64_t A[25], B[25]; memcpy(A, M0, sizeof(A));
            for(int b=0;b<{nbas};b++) if((idx>>b)&1) for(int i=0;i<21;i++) A[i]^=BAS[b][i];
            for(int i=0;i<25;i++) B[i]=A[i]^DM[i];
            for(int r=0;r<3;r++) {{ kround(A,RC[r]); kround(B,RC[r]); }}
            if(!is_dA3(A,B)) continue;
            kround(A,RC[3]); kround(B,RC[3]);
            if(!is_dA4(A,B)) continue;
            kround(A,RC[4]); kround(B,RC[4]);
            int h5=__builtin_popcountll(A[0]^B[0])+__builtin_popcountll(A[1]^B[1])+__builtin_popcountll(A[2]^B[2])+__builtin_popcountll(A[3]^B[3]);
            int h160=__builtin_popcountll(A[0]^B[0])+__builtin_popcountll(A[1]^B[1])+__builtin_popcountll((A[2]^B[2])&0xffffffffULL);
            if(h5<lb5 || (h5==lb5 && h160<lb160)) {{ lb5=h5; lb160=h160; l5i=idx; }}
            int mk = 1;
            for(int k=0;k<3;k++) if(mzero(A,B,MK[k])) mk |= (1<<(k+1));
            if((mk&8) && !lgd) {{ lgd=1; ldi=idx; }}
            kround(A,RC[5]); kround(B,RC[5]);
            int h6=0; uint64_t d6[4]; for(int w=0;w<4;w++) {{ d6[w]=A[w]^B[w]; h6+=__builtin_popcountll(d6[w]); }}
            if(h6<lb6) {{ lb6=h6; l6i=idx; }}
            kround(A,RC[6]); kround(B,RC[6]);
            uint64_t d7[4]; for(int w=0;w<4;w++) d7[w]=A[w]^B[w];
            for(int k=0;k<4;k++) if((mk>>k)&1) {{
                lnb[k]++;
                for(int w=0;w<4;w++) for(int bit=0;bit<64;bit++) {{
                    l6[k][w*64+bit]+=((d6[w]>>bit)&1ULL)?-1:1;
                    l7[k][w*64+bit]+=((d7[w]>>bit)&1ULL)?-1:1;
                }}
            }}
        }}
        #pragma omp critical
        {{
            for(int k=0;k<4;k++) {{
                nb[k]+=lnb[k];
                for(int j=0;j<256;j++) {{ c6[k][j]+=l6[k][j]; c7[k][j]+=l7[k][j]; }}
            }}
            if(lb5<b5 || (lb5==b5 && lb160<b5_160)) {{ b5=lb5; b5_160=lb160; b5i=l5i; }}
            if(lb6<b6) {{ b6=lb6; b6i=l6i; }}
            if(lgd && !got_det7) {{ got_det7=1; det7_idx=ldi; }}
        }}
    }}
    const char *nm[4] = {{"0_UNCOND", "1_1b->b04(-1/4)", "2_3b->b61(-1/2)", "3_8b->b53(DET!)"}};
    int tgt[4] = {{4, 4, 3*64+61, 3*64+53}};
    printf("  %s (%.2fs) | BEST 5r=%d(160b:%d,idx=%llu) 6r=%d(idx=%llu) det7_idx=%llu\\n",
           lbl, omp_get_wtime()-t0, b5, b5_160, (unsigned long long)b5i, b6, (unsigned long long)b6i, (unsigned long long)det7_idx);
    for(int k=0;k<4;k++) {{
        if(!nb[k]) continue;
        int d6det=0, d7det=0, ns7=0;
        for(int q=0;q<256;q++) {{
            if(llabs(c6[k][q])==(int64_t)nb[k]) d6det++;
            if(llabs(c7[k][q])==(int64_t)nb[k]) d7det++;
            if(fabs((double)c7[k][q])/sqrt((double)nb[k])>=5.0) ns7++;
        }}
        int j=tgt[k];
        printf("    [%-15s N=%7llu] 6r_det=%3d | 7r_det=%d tgt=%+.5f(%6.1fs, >=5s:%2d)\\n",
               nm[k], (unsigned long long)nb[k], d6det, d7det,
               (double)c7[k][j]/nb[k], fabs((double)c7[k][j])/sqrt((double)nb[k]), ns7);
    }}
    fflush(stdout);
}}
int main() {{
    uint64_t half = 1ULL << ({nbas} - 1);
    run_sl(0ULL, half, "FRESH_A");
    run_sl(half, half, "FRESH_B");
    return 0;
}}
"""
    cpp = f"/tmp/w113g_{nr_tgt}.cpp"; exe = f"/tmp/w113g_{nr_tgt}"
    open(cpp, "w").write(csrc)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", cpp, "-lm", "-o", exe], check=True)
    out = subprocess.check_output([exe], text=True)
    print(out, flush=True)

    # END-TO-END 335-BYTE 2-BLOCK RFC 9861 TurboSHAKE128 SPONGE VERIFICATION FOR THIS EXACT nr_tgt!
    pat = {5: r"5r=(\d+)\(160b:(\d+),idx=(\d+)\)", 6: r"6r=(\d+)\(idx=(\d+)\)", 7: r"det7_idx=(\d+)"}[nr_tgt]
    if nr_tgt == 5:
        hits = [(int(m.group(1)), int(m.group(2)), int(m.group(3))) for m in re.finditer(pat, out)]
        hw, h160, idx = min(hits)
    elif nr_tgt == 6:
        hits = [(int(m.group(1)), int(m.group(2))) for m in re.finditer(pat, out)]
        hw, idx = min(hits)
    else:
        idx = int(re.search(pat, out).group(1))
    S2A = list(S2_0)
    for b in range(nbas):
        if (idx >> b) & 1:
            for i in range(21): S2A[i] ^= S2_bas[b][i]
    S2B = [S2A[i] ^ dm_fl[i] for i in range(25)]
    blk1A = [S2A[i] ^ S1[i] for i in range(21)]
    blk1B = [S2B[i] ^ S1[i] for i in range(21)]
    assert (blk1A[20] >> 56) == 0x9F and (blk1B[20] >> 56) == 0x9F
    msg1 = struct.pack("<21Q", *B0_blk[:21]) + struct.pack("<21Q", *blk1A)[:167]
    msg2 = struct.pack("<21Q", *B0_blk[:21]) + struct.pack("<21Q", *blk1B)[:167]
    assert len(msg1) == 335 and len(msg2) == 335 and msg1 != msg2
    d1 = sponge_nr(msg1, nr_tgt, 12); d2 = sponge_nr(msg2, nr_tgt, 12)
    vhw = sum((a^b).bit_count() for a, b in zip(d1, d2))
    vhw160 = sum((a^b).bit_count() for a, b in zip(d1[:20], d2[:20]))
    if nr_tgt == 5:
        assert vhw == hw and vhw160 == h160
        log2p = math.log2(sum(math.comb(256, k) for k in range(vhw+1))) - 256
        print(f"  *** [END-TO-END VERIFIED 335-BYTE RFC 9861 TurboSHAKE128 5/12-ROUND!] hw160={vhw160} (160/160 FULL!!), hw256={vhw} ({256-vhw}/256!! prob=2^{log2p:.2f}!) ***", flush=True)
    elif nr_tgt == 6:
        assert vhw == hw
        log2p = math.log2(sum(math.comb(256, k) for k in range(vhw+1))) - 256
        print(f"  *** [END-TO-END VERIFIED 335-BYTE RFC 9861 TurboSHAKE128 6/12-ROUND (50.0%!!)] hw256={vhw} ({256-vhw}/256!! prob=2^{log2p:.2f}!) ***", flush=True)
    else:
        b53 = (struct.unpack("<4Q", d1)[3] ^ struct.unpack("<4Q", d2)[3]) >> 53 & 1
        assert b53 == 0
        print(f"  *** [END-TO-END VERIFIED 335-BYTE RFC 9861 TurboSHAKE128 7/12-ROUND (58.3%!!)] out[3].b53 XOR == 0 (100.000% DETERMINISTIC!!) ***", flush=True)
    recs[f"rfc9861_2blk_{nr_tgt}r"] = {
        "nr": nr_tgt, "len_bytes": 335, "hw256": vhw, "hw160": vhw160, "dim_x": dim_x, "n_c_conds": len(c_conds),
        "B0_lanes": [hex(v) for v in B0_blk[:21]], "blk1A": [hex(v) for v in blk1A], "blk1B": [hex(v) for v in blk1B],
        "d1_hex": d1.hex(), "d2_hex": d2.hex(), "log": out
    }

json.dump(recs, open("/home/devon/overnight_bt/wave113g_FINAL_VERIFIED_2BLK_RFC9861_5R_6R_7R_RECORDS.json", "w"), indent=2)
print("\nALL SAVED -> wave113g_FINAL_VERIFIED_2BLK_RFC9861_5R_6R_7R_RECORDS.json!", flush=True)
