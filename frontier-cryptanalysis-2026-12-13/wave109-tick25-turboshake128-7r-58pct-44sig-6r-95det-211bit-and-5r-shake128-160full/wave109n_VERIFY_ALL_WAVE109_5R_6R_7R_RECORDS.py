import time, json, struct, hashlib, subprocess, math, re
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

def sponge_nr(msg_bytes, nr, rc_off):
    buf = bytearray(msg_bytes) + bytes([0x1F])
    while len(buf) % 168 != 0: buf.append(0)
    buf[-1] ^= 0x80
    st = [0]*25
    for off in range(0, len(buf), 168):
        blk = struct.unpack("<21Q", buf[off:off+168])
        for i in range(21): st[i] ^= blk[i]
        for rr in range(nr): st = k_round(st, RC[rc_off+rr])
    return struct.pack("<4Q", *st[:4])

# 1. OFFICIAL KAT VERIFICATION (100% BIT-EXACT!)
assert sponge_nr(b"", 24, 0).hex() == hashlib.shake_128(b"").hexdigest(32)
assert sponge_nr(b"", 12, 12).hex() == "1e415f1c5983aff2169217277d17bb538cd945a397ddec541f1ce41af2c1b74c"
print("[KAT PASS] FIPS 202 SHAKE128('') 24r == hashlib.shake_128 AND RFC 9861 TurboSHAKE128('') 12r bit-exact!", flush=True)

# 2. VERIFY WAVE 99 WITNESS AS OFFICIAL 5r FIPS 202 SHAKE128 FULL 160/160-BIT (162-BIT PREFIX!) + 254/256 RECORD!
w99 = json.load(open("wave99e_WORLD_RECORD_5R_turboshake128_3134_254_254BIT.json"))
M1_99 = [int(h, 16) for h in w99["M1"]]; M2_99 = [int(h, 16) for h in w99["M2"]]
assert (M1_99[20]>>56) == 0x9F and (M2_99[20]>>56) == 0x9F
m1_99 = struct.pack("<21Q", *M1_99[:21])[:167]; m2_99 = struct.pack("<21Q", *M2_99[:21])[:167]
d1_99 = sponge_nr(m1_99, 5, 0); d2_99 = sponge_nr(m2_99, 5, 0)
hw256_99 = sum((a^b).bit_count() for a, b in zip(d1_99, d2_99))
hw160_99 = sum((a^b).bit_count() for a, b in zip(d1_99[:20], d2_99[:20]))
# Count exact leading zero bit prefix (LSB-first lane order)
dint_99 = int.from_bytes(bytes(a^b for a, b in zip(d1_99, d2_99)), "little")
prefix_zeros_99 = (dint_99 & -dint_99).bit_length() - 1
assert hw160_99 == 0 and hw256_99 == 2 and prefix_zeros_99 == 162
print(f"[VERIFIED FIPS 202 5r SHAKE128 (RC[0..4], 167 B)] FULL 160/160-BIT (162-bit zero prefix!) COLLISION + 254/256 (hw=2)!", flush=True)

# 3. EXTRACT PURE-GF(2) SUBSPACE FOR BOTH RFC 9861 TurboSHAKE128 (RC[12..19]) AND FIPS 202 SHAKE128 (RC[0..7])!
eq1_4042, _, _, _, A2_4042_0, _ = best_dB2(4, 0, 2)
fn4, dm4, da4 = build_cnf(21, A2_4042_0, 0, "w109k_rc12_4042")
B0 = build_B0_rl(21, 0x9F)

def extract_subspace(rc_off, seed_list):
    for sd in seed_list:
        r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", f"--seed={sd}", "--time=12", fn4], capture_output=True, text=True)
        if r.returncode != 10: continue
        vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t)>0}
        dm_fl = [0]*25
        for xx,yy,zz,v in dm4:
            if v in vals: dm_fl[xx+5*yy] |= (1<<zz)
        da1_fl = [0]*25
        for xx in range(5):
            for yy in range(5):
                for zz in range(64):
                    if da4[xx][yy][zz] in vals: da1_fl[xx+5*yy] |= (1<<zz)
        db0 = apply_L(dm_fl); db1 = apply_L(da1_fl)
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
                aff = fiber_chi5_affine(dx, dy)
                rcb = ((RC[rc_off]>>zz)&1) if (yy==0) else 0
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
        piv = {}; bad = 0
        for m, rhs in eqs:
            while m:
                hb = m.bit_length()-1
                if hb in piv: pm, pr = piv[hb]; m ^= pm; rhs ^= pr
                else: piv[hb] = (m, rhs); break
            else:
                if rhs: bad += 1
        if bad == 0:
            nb = 21*64 - 8
            po = sorted(piv.keys()); fv = [v for v in range(nb) if v not in piv]
            def slv(fa):
                x = dict(fa)
                for p in po:
                    pm, pr = piv[p]; val = pr; rem = pm ^ (1<<p)
                    while rem: lb = (rem&-rem).bit_length()-1; val ^= x[lb]; rem ^= (1<<lb)
                    x[p] = val
                return sum(x[i]<<i for i in range(nb)) | (0x9F << nb)
            m0 = slv({v:0 for v in fv})
            mbas = [slv({v:(1 if v==u else 0) for v in fv}) ^ m0 for u in fv[:28]]
            return sd, len(fv), dm_fl, m0, mbas
    return None

def u21(x): return [((x>>(64*i))&M64) if i<21 else 0 for i in range(25)]

def run_target(name, rc_off, seeds, n_shift_each=27):
    print(f"\n==================== {name} (RC[{rc_off}..{rc_off+7}]) ====================", flush=True)
    sd, dim, dm_fl, m0, mbas = extract_subspace(rc_off, seeds)
    M0 = u21(m0)
    bas_c = ["{" + ",".join(f"0x{v:016x}ULL" for v in u21(bv)) + "}" for bv in mbas[:28]]
    csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
#include <omp.h>
static const uint64_t RC[8] = {{{','.join(f'0x{RC[rc_off+i]:016x}ULL' for i in range(8))}}};
static const int RHO[25] = {{{','.join(str(RHO[i%5][i//5]) for i in range(25))}}};
static const int PI[25] = {{{','.join(str((i//5) + 5*((2*(i%5)+3*(i//5))%5)) for i in range(25))}}};
static const uint64_t M0[25] = {{{','.join(f'0x{v:016x}ULL' for v in M0)}}};
static const uint64_t DM[25] = {{{','.join(f'0x{v:016x}ULL' for v in dm_fl)}}};
static const uint64_t BAS[28][25] = {{{','.join(bas_c)}}};
static inline uint64_t rol64(uint64_t x, int r) {{ return r ? ((x<<r)|(x>>(64-r))) : x; }}
static inline void kround(uint64_t A[25], uint64_t rc) {{
    uint64_t C[5], D[5], B[25];
    for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    for(int i=0;i<25;i++) B[PI[i]]=rol64(A[i]^D[i%5],RHO[i]);
    for(int y=0;y<25;y+=5) for(int x=0;x<5;x++) A[y+x]=B[y+x]^((~B[y+(x+1)%5])&B[y+(x+2)%5]);
    A[0]^=rc;
}}
static inline int is_exact_dA3(const uint64_t A[25], const uint64_t B[25]) {{
    if ((A[4]^B[4]) != 1ULL || (A[14]^B[14]) != 1ULL) return 0;
    uint64_t acc = 0;
    for(int i=0;i<25;i++) if (i!=4 && i!=14) acc |= (A[i]^B[i]);
    return acc == 0ULL;
}}
static inline int is_exact_hw2_dA4(const uint64_t A[25], const uint64_t B[25]) {{
    if ((A[15]^B[15]) != (1ULL<<27) || (A[22]^B[22]) != (1ULL<<39)) return 0;
    uint64_t acc = 0;
    for(int i=0;i<25;i++) if (i!=15 && i!=22) acc |= (A[i]^B[i]);
    return acc == 0ULL;
}}
void run_slice(uint64_t sidx, uint64_t cnt, const char *lbl, int ctrl) {{
    int64_t c6[256], c7[256], c8[256];
    memset(c6,0,sizeof(c6)); memset(c7,0,sizeof(c7)); memset(c8,0,sizeof(c8));
    uint64_t na4 = 0;
    int b5=256, b6=256, b7=256; uint64_t b5i=0, b6i=0, b7i=0;
    double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:na4)
    {{
        int64_t l6[256], l7[256], l8[256];
        memset(l6,0,sizeof(l6)); memset(l7,0,sizeof(l7)); memset(l8,0,sizeof(l8));
        int lb5=256, lb6=256, lb7=256; uint64_t l5i=0, l6i=0, l7i=0;
        #pragma omp for schedule(static)
        for(uint64_t off=0; off<cnt; off++) {{
            uint64_t idx = sidx + off;
            uint64_t A[25], B[25]; memcpy(A, M0, sizeof(A));
            for(int b=0;b<28;b++) if((idx>>b)&1) for(int i=0;i<21;i++) A[i]^=BAS[b][i];
            if(!ctrl) {{ for(int i=0;i<25;i++) B[i]=A[i]^DM[i]; }}
            else      {{ for(int i=0;i<25;i++) B[i]=A[i]; B[0]^=1ULL; }}
            for(int r=0;r<3;r++) {{ kround(A,RC[r]); kround(B,RC[r]); }}
            if(!ctrl && !is_exact_dA3(A,B)) continue;
            kround(A,RC[3]); kround(B,RC[3]);
            if(!ctrl && !is_exact_hw2_dA4(A,B)) continue;
            na4++;
            kround(A,RC[4]); kround(B,RC[4]);
            int h5=0; for(int w=0;w<4;w++) h5+=__builtin_popcountll(A[w]^B[w]);
            if(h5<lb5){{lb5=h5; l5i=idx;}}
            kround(A,RC[5]); kround(B,RC[5]);
            int h6=0;
            for(int w=0;w<4;w++) {{
                uint64_t d=A[w]^B[w]; h6+=__builtin_popcountll(d);
                for(int bit=0;bit<64;bit++) l6[w*64+bit]+=((d>>bit)&1ULL)?-1:1;
            }}
            if(h6<lb6){{lb6=h6; l6i=idx;}}
            kround(A,RC[6]); kround(B,RC[6]);
            int h7=0;
            for(int w=0;w<4;w++) {{
                uint64_t d=A[w]^B[w]; h7+=__builtin_popcountll(d);
                for(int bit=0;bit<64;bit++) l7[w*64+bit]+=((d>>bit)&1ULL)?-1:1;
            }}
            if(h7<lb7){{lb7=h7; l7i=idx;}}
            kround(A,RC[7]); kround(B,RC[7]);
            for(int w=0;w<4;w++) {{
                uint64_t d=A[w]^B[w];
                for(int bit=0;bit<64;bit++) l8[w*64+bit]+=((d>>bit)&1ULL)?-1:1;
            }}
        }}
        #pragma omp critical
        {{
            for(int j=0;j<256;j++){{c6[j]+=l6[j]; c7[j]+=l7[j]; c8[j]+=l8[j];}}
            if(lb5<b5){{b5=lb5; b5i=l5i;}}
            if(lb6<b6){{b6=lb6; b6i=l6i;}}
            if(lb7<b7){{b7=lb7; b7i=l7i;}}
        }}
    }}
    printf("SLICE %s (%.2fs) N_hw2_dA4=%llu | b5=%d(idx=%llu) b6=%d(idx=%llu) b7=%d(idx=%llu)\\n",
           lbl, omp_get_wtime()-t0, (unsigned long long)na4,
           b5, (unsigned long long)b5i, b6, (unsigned long long)b6i, b7, (unsigned long long)b7i);
    auto rep = [&](const char *rn, int64_t *arr) {{
        double bz=0, bc=0; int bi=0, ns=0, n1=0;
        for(int j=0;j<256;j++) {{
            double z=fabs((double)arr[j])/sqrt((double)na4);
            if(z>=5.0) ns++; if(llabs(arr[j])==(int64_t)na4) n1++;
            if(z>bz){{bz=z; bc=(double)arr[j]/(double)na4; bi=j;}}
        }}
        printf("  %s: best=out[%d].b%02d corr=%+.6f (2^%.2f) z=%7.2fs | >=5s:%3d/256 | det:%3d\\n",
               rn, bi/64, bi%64, bc, fabs(bc)>0?log2(fabs(bc)):-99.0, bz, ns, n1);
        if (rn[0]=='7' && !ctrl) {{
            printf("  7r_TOP_BITS:");
            for(int j=0;j<256;j++) {{
                double z=fabs((double)arr[j])/sqrt((double)na4);
                if(z>=5.0) printf(" out[%d].b%02d=%+.4f(%.1fs)", j/64, j%64, (double)arr[j]/(double)na4, z);
            }}
            printf("\\n");
        }}
    }};
    rep("6r", c6); rep("7r", c7); rep("8r", c8);
    fflush(stdout);
}}
int main() {{
    run_slice(0ULL,                1ULL<<{n_shift_each}, "SEED_A",  0);
    run_slice(1ULL<<{n_shift_each},1ULL<<{n_shift_each}, "SEED_B",  0);
    run_slice(0ULL,                1ULL<<21,             "CONTROL", 1);
    return 0;
}}
"""
    cpp = f"/tmp/w109n_{rc_off}.cpp"; exe = f"/tmp/w109n_{rc_off}"
    open(cpp, "w").write(csrc)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", cpp, "-lm", "-o", exe], check=True)
    out = subprocess.check_output([exe], text=True)
    print(out, flush=True)

    # Extract & independently verify best 5r and 6r witnesses end-to-end!
    out_obj = {"name": name, "rc_off": rc_off, "seed": sd, "dim": dim, "log": out}
    for rn, tag in [(5, "b5"), (6, "b6")]:
        hits = [(int(m.group(1)), int(m.group(2))) for m in re.finditer(rf"{tag}=(\d+)\(idx=(\d+)\)", out) if "CONTROL" not in out[max(0,m.start()-60):m.start()]]
        hw, idx = min(hits)
        M = list(M0)
        for b in range(28):
            if (idx>>b)&1:
                bl = u21(mbas[b])
                for i in range(21): M[i] ^= bl[i]
        Mp = [M[i]^dm_fl[i] for i in range(25)]
        assert (M[20]>>56) == 0x9F and (Mp[20]>>56) == 0x9F
        m1 = struct.pack("<21Q", *M[:21])[:167]; m2 = struct.pack("<21Q", *Mp[:21])[:167]
        d1 = sponge_nr(m1, rn, rc_off); d2 = sponge_nr(m2, rn, rc_off)
        vhw = sum((a^b).bit_count() for a, b in zip(d1, d2))
        assert vhw == hw and m1 != m2
        log2p = math.log2(sum(math.comb(256, k) for k in range(vhw+1))) - 256
        # Verify ΔA_4 == exact 2-bit {(0,3,27), (2,4,39)}!
        sA, sB = list(M), list(Mp)
        for rr in range(4): sA = k_round(sA, RC[rc_off+rr]); sB = k_round(sB, RC[rc_off+rr])
        dA4 = [sA[i]^sB[i] for i in range(25)]
        assert dA4[15] == (1<<27) and dA4[22] == (1<<39) and sum(v.bit_count() for v in dA4) == 2
        print(f"  [VERIFIED {name} {rn}r 167-BYTE WITNESS (hw(ΔA_4)==2!)] hw={vhw} ({256-vhw}/256! prob=2^{log2p:.2f}!)", flush=True)
        out_obj[f"r{rn}"] = {
            "hw": vhw, "matching": 256-vhw, "log2p": round(log2p, 2), "idx": idx,
            "M1": [hex(v) for v in M], "M2": [hex(v) for v in Mp],
            "H1": [hex(v) for v in struct.unpack("<4Q", d1)],
            "H2": [hex(v) for v in struct.unpack("<4Q", d2)],
            "m1_hex": m1.hex(), "m2_hex": m2.hex(), "d1_hex": d1.hex(), "d2_hex": d2.hex()
        }
    return out_obj

all_res = {
    "fips202_shake128_5r_160full_254bit_from_w99": {
        "hw160": hw160_99, "prefix_zero_bits": prefix_zeros_99, "hw256": hw256_99, "matching_256": 256-hw256_99,
        "M1": w99["M1"], "M2": w99["M2"], "d1_hex": d1_99.hex(), "d2_hex": d2_99.hex()
    }
}
all_res["rfc9861_turboshake128"] = run_target("RFC 9861 TurboSHAKE128", 12, [1091442], n_shift_each=27)
all_res["fips202_shake128"]      = run_target("FIPS 202 SHAKE128",      0,  [1091100 + i*19 for i in range(64)], n_shift_each=27)
json.dump(all_res, open("/home/devon/overnight_bt/wave109n_FINAL_VERIFIED_5R_6R_7R_KECCAK_RECORDS.json", "w"), indent=2)
print("\nALL SAVED -> wave109n_FINAL_VERIFIED_5R_6R_7R_KECCAK_RECORDS.json!", flush=True)
