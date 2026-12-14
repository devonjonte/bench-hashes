import time, json, math, struct, subprocess, re
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import (
    best_dB2, build_cnf, apply_L, RC, RHO, M64, k_round,
    fiber_affine_eqs, fiber_chi5_affine, axor
)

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
mbas = [slv({v:(1 if v==u else 0) for v in fv}) ^ m0 for u in fv[:34]]
def u21(x): return [((x>>(64*i))&M64) if i<21 else 0 for i in range(25)]
M0 = u21(m0)
bas_c = ["{" + ",".join(f"0x{v:016x}ULL" for v in u21(bv)) + "}" for bv in mbas[:33]]

def mk_mask(pts):
    m = [0]*25
    for vi, vz in pts: m[vi] |= (1<<vz)
    return m

# Exact analytically proved V_5 masks from wave111k:
M_B13_Q = mk_mask([(11, 36), (17, 31)])                                                                  # 2 bits -> +1/4 (16 pairs!) on out[2].b13
M_B14_Q = mk_mask([(4, 7), (7, 8), (11, 36), (24, 30)])                                                  # 4 bits -> +1/4 (16 pairs!) on out[1].b14
M_B59_Q = mk_mask([(1, 60), (4, 20), (11, 0), (11, 36)])                                                 # 4 bits -> -1/4 (16 pairs!) on out[3].b59
M_B52_H = mk_mask([(1,60),(4,20),(7,36),(8,3),(11,0),(11,36),(12,36),(14,28),(15,37),(15,50),(16,37),(16,50),(18,31),(20,3),(24,30)]) # 15 bits -> -1/2 (4 PAIRS!!) on out[3].b52!!
# Load Greedy-dig 12 bits from wave111i for 6r near-col hunt!
z_dig = json.load(open("wave111i_TARGETED_V5_TURBOSHAKE128_RECORDS.json"))["greedy_dig_24"]
M_DIG12 = mk_mask(z_dig[:12])

csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
#include <omp.h>
static const uint64_t RC[7] = {{{','.join(f'0x{RC[12+i]:016x}ULL' for i in range(7))}}};
static const int RHO[25] = {{{','.join(str(RHO[i%5][i//5]) for i in range(25))}}};
static const int PI[25] = {{{','.join(str((i//5) + 5*((2*(i%5)+3*(i//5))%5)) for i in range(25))}}};
static const uint64_t M0[25] = {{{','.join(f'0x{v:016x}ULL' for v in M0)}}};
static const uint64_t DM[25] = {{{','.join(f'0x{v:016x}ULL' for v in dm_fl)}}};
static const uint64_t BAS[33][25] = {{{','.join(bas_c)}}};
static const uint64_t MK[5][25] = {{
  {{{','.join(f'0x{v:016x}ULL' for v in M_B13_Q)}}},
  {{{','.join(f'0x{v:016x}ULL' for v in M_B14_Q)}}},
  {{{','.join(f'0x{v:016x}ULL' for v in M_B59_Q)}}},
  {{{','.join(f'0x{v:016x}ULL' for v in M_B52_H)}}},
  {{{','.join(f'0x{v:016x}ULL' for v in M_DIG12)}}}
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
    if ((A[4]^B[4])!=1ULL || (A[14]^B[14])!=1ULL) return 0;
    uint64_t a=0; for(int i=0;i<25;i++) if(i!=4&&i!=14) a|=(A[i]^B[i]); return a==0ULL;
}}
static inline int is_dA4(const uint64_t A[25], const uint64_t B[25]) {{
    if ((A[15]^B[15])!=(1ULL<<27) || (A[22]^B[22])!=(1ULL<<39)) return 0;
    uint64_t a=0; for(int i=0;i<25;i++) if(i!=15&&i!=22) a|=(A[i]^B[i]); return a==0ULL;
}}
static inline int mzero(const uint64_t A[25], const uint64_t B[25], const uint64_t M[25]) {{
    uint64_t acc = 0; for(int i=0;i<25;i++) acc |= ((A[i]^B[i]) & M[i]); return acc == 0ULL;
}}

void run_slice(uint64_t sidx, uint64_t cnt, const char *lbl) {{
    int64_t c7[5][256]; memset(c7,0,sizeof(c7));
    uint64_t nb[5] = {{0}};
    int b6=256; uint64_t b6i=0;
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {{
        int64_t l7[5][256]; memset(l7,0,sizeof(l7));
        uint64_t lnb[5] = {{0}};
        int lb6=256; uint64_t l6i=0;
        #pragma omp for schedule(static)
        for(uint64_t off=0; off<cnt; off++) {{
            uint64_t idx = sidx + off;
            uint64_t A[25], B[25]; memcpy(A, M0, sizeof(A));
            for(int b=0;b<33;b++) if((idx>>b)&1) for(int i=0;i<21;i++) A[i]^=BAS[b][i];
            for(int i=0;i<25;i++) B[i]=A[i]^DM[i];
            for(int r=0;r<3;r++) {{ kround(A,RC[r]); kround(B,RC[r]); }}
            if(!is_dA3(A,B)) continue;
            kround(A,RC[3]); kround(B,RC[3]);
            if(!is_dA4(A,B)) continue;
            kround(A,RC[4]); kround(B,RC[4]);
            int mk = 0;
            for(int k=0;k<5;k++) if(mzero(A,B,MK[k])) mk |= (1<<k);
            if (!mk) continue;
            kround(A,RC[5]); kround(B,RC[5]);
            int h6=0; for(int w=0;w<4;w++) h6+=__builtin_popcountll(A[w]^B[w]);
            if(h6<lb6) {{ lb6=h6; l6i=idx; }}
            kround(A,RC[6]); kround(B,RC[6]);
            uint64_t d7[4]; for(int w=0;w<4;w++) d7[w]=A[w]^B[w];
            for(int k=0;k<5;k++) if((mk>>k)&1) {{
                lnb[k]++;
                for(int w=0;w<4;w++) for(int bit=0;bit<64;bit++)
                    l7[k][w*64+bit] += ((d7[w]>>bit)&1ULL)?-1:1;
            }}
        }}
        #pragma omp critical
        {{
            for(int k=0;k<5;k++) {{
                nb[k]+=lnb[k];
                for(int j=0;j<256;j++) c7[k][j]+=l7[k][j];
            }}
            if(lb6<b6){{b6=lb6; b6i=l6i;}}
        }}
    }}
    const char *nm[5] = {{"2b->out[2].b13(+1/4)", "4b->out[1].b14(+1/4)", "4b->out[3].b59(-1/4)", "15b->out[3].b52(-1/2!!)", "12b->6r_DIG12"}};
    int tgt[5] = {{2*64+13, 1*64+14, 3*64+59, 3*64+52, 2*64+13}};
    printf("\\n=== %s (%.2fs | BEST 6r hw=%d (%d/256! idx=%llu)) ===\\n", lbl, omp_get_wtime()-t0, b6, 256-b6, (unsigned long long)b6i);
    for(int k=0;k<5;k++) {{
        if(!nb[k]) continue;
        int j = tgt[k];
        double ct = (double)c7[k][j]/nb[k], zt = fabs((double)c7[k][j])/sqrt((double)nb[k]);
        double bz=0, bc=0; int bi=0, ns=0;
        for(int q=0;q<256;q++) {{
            double z=fabs((double)c7[k][q])/sqrt((double)nb[k]); if(z>=5)ns++;
            if(z>bz){{bz=z; bc=(double)c7[k][q]/nb[k]; bi=q;}}
        }}
        printf("  [%-23s N=%7llu] target=%+.5f (%6.1fs) | best=out[%d].b%02d=%+.5f (%6.1fs, >=5s:%d)\\n",
               nm[k], (unsigned long long)nb[k], ct, zt, bi/64, bi%64, bc, bz, ns);
    }}
    fflush(stdout);
}}
int main() {{
    run_slice(0ULL,        1ULL<<30, "FRESH_A (0..2^30)");
    run_slice(1ULL<<30,    1ULL<<30, "FRESH_B (2^30..2^31)");
    return 0;
}}
"""
open("/tmp/w111l_half.cpp", "w").write(csrc)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/tmp/w111l_half.cpp", "-lm", "-o", "/tmp/w111l_half"], check=True)
out = subprocess.check_output(["/tmp/w111l_half"], text=True)
print(out, flush=True)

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
hw6, idx6 = min(hits6)
M = list(M0)
for b in range(33):
    if (idx6 >> b) & 1:
        bl = u21(mbas[b])
        for i in range(21): M[i] ^= bl[i]
Mp = [M[i]^dm_fl[i] for i in range(25)]
m1 = struct.pack("<21Q", *M[:21])[:167]; m2 = struct.pack("<21Q", *Mp[:21])[:167]
d1, d2 = turboshake128_nr(m1, 6), turboshake128_nr(m2, 6)
vhw6 = sum((a^b).bit_count() for a, b in zip(d1, d2))
assert vhw6 == hw6 and m1 != m2
log2p6 = math.log2(sum(math.comb(256, k) for k in range(vhw6+1))) - 256
print(f"\n[END-TO-END VERIFIED 6/12-ROUND (50.0%!!) RFC 9861 TurboSHAKE128 NEAR-COLLISION] hw6={vhw6} ({256-vhw6}/256!! prob=2^{log2p6:.2f}!)")
json.dump({"hw6": vhw6, "matching_6r": 256-vhw6, "log2p_6r": round(log2p6, 2), "idx": idx6,
           "M1": [hex(v) for v in M], "M2": [hex(v) for v in Mp],
           "d1_hex": d1.hex(), "d2_hex": d2.hex(), "log": out},
          open("/home/devon/overnight_bt/wave111l_FINAL_VERIFIED_7R_HALF_AND_6R_RECORD.json", "w"), indent=2)
