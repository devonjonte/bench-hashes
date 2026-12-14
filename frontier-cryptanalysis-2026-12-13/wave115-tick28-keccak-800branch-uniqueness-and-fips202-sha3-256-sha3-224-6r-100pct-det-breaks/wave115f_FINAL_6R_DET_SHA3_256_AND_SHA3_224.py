import time, json, math, struct, hashlib, subprocess, re
import sha3_bilinear_connector as sbc
from wave99e_DOUBLE_5R_254BIT_TURBO_AND_253BIT_SHA3_SMASH import RC, RHO, M64, k_round

def rol64(x, r): return ((x<<r)|(x>>(64-r))) & M64 if r else x
def rhopi(A):
    B = [0]*25
    for x in range(5):
        for y in range(5): B[y + 5*((2*x+3*y)%5)] = rol64(A[x+5*y], RHO[x][y])
    return B
def theta_exact(A):
    C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
    D = [C[(x-1)%5]^rol64(C[(x+1)%5], 1) for x in range(5)]
    return [A[x+5*y]^D[x] for y in range(5) for x in range(5)]
def theta_mask(M):
    C = [M[x]|M[x+5]|M[x+10]|M[x+15]|M[x+20] for x in range(5)]
    D = [C[(x-1)%5]|rol64(C[(x+1)%5], 1) for x in range(5)]
    return [M[x+5*y]|D[x] for y in range(5) for x in range(5)]
def chi_kv(K, V):
    K2, V2 = [0]*25, [0]*25
    for y in range(5):
        for x in range(5):
            q = (K[5*y+(x+1)%5] | V[5*y+(x+1)%5] | K[5*y+(x+2)%5] | V[5*y+(x+2)%5]) & M64
            V2[5*y+x] = (V[5*y+x] | q) & M64
            K2[5*y+x] = K[5*y+x] & (~V2[5*y+x] & M64)
    return K2, V2
def kv_step(K, V): return chi_kv(rhopi(theta_exact(K)), rhopi(theta_mask(V)))
def dig_det(K, V, out_bits=256):
    z = o = 0
    for q in range(out_bits):
        w, b = q//64, q%64
        if not ((V[w]>>b)&1):
            if (K[w]>>b)&1: o += 1
            else: z += 1
    return z, o, z+o

def sponge_nr(msg_bytes, rate_bytes, pad_sep, nr, rc_off, out_bytes=32):
    buf = bytearray(msg_bytes) + bytes([pad_sep])
    while len(buf) % rate_bytes != 0: buf.append(0)
    buf[-1] ^= 0x80
    st = [0]*25; rl = rate_bytes // 8
    for off in range(0, len(buf), rate_bytes):
        blk = struct.unpack(f"<{rl}Q", buf[off:off+rate_bytes])
        for i in range(rl): st[i] ^= blk[i]
        for rr in range(nr): st = k_round(st, RC[rc_off+rr])
    return struct.pack("<4Q", *st[:4])[:out_bytes]

assert sponge_nr(b"", 136, 0x06, 24, 0, 32).hex() == hashlib.sha3_256(b"").hexdigest()
assert sponge_nr(b"", 144, 0x06, 24, 0, 28).hex() == hashlib.sha3_224(b"").hexdigest()
print("[KAT PASS] Official FIPS 202 SHA3-256('') & SHA3-224('') bit-exact vs hashlib!", flush=True)

# 1. Exact (K, V) check of our newly discovered hw(ΔA_4) == 5 state on CYC7 (SHA3-256 135 B)!
CYC7 = [(2,0,0),(2,4,0),(3,0,34),(3,3,34),(4,3,47),(4,4,47)]
TA4_HW5_PTS = [(0,1,19),(1,1,17),(4,2,16),(0,3,24),(1,3,34)]
TA4_HW5 = [0]*25
for x,y,z in TA4_HW5_PTS: TA4_HW5[x+5*y] |= (1<<z)
K5_5, V5_5 = kv_step(TA4_HW5, [0]*25)
K6_5, V6_5 = kv_step(K5_5, V5_5)
print(f"[KV THEORY] CYC7 hw(ΔA_4)=5: hw(ΔB_4)={sum(v.bit_count() for v in rhopi(theta_exact(TA4_HW5)))}, "
      f"5r_det={dig_det(K5_5,V5_5)}, 6r_det={dig_det(K6_5,V6_5)} (!!)", flush=True)

# Also check CYC0_18 exact valid min-hw ΔA_4 (check via χ_5 DDT on B_3 = rhopi(rhopi(CYC0_18))!)
CYC0_18 = [(0, 0, 0), (0, 1, 0), (1, 0, 63), (1, 2, 63), (2, 1, 30), (2, 2, 30)]
A2_c0 = [0]*25
for x,y,z in CYC0_18: A2_c0[x+5*y] |= (1<<z)
B3_c0 = rhopi(rhopi(A2_c0))
print("  CYC0_18 B3 pts:", [(i%5, i//5, z) for i in range(25) for z in range(64) if (B3_c0[i]>>z)&1], flush=True)
K5_c0, V5_c0 = kv_step(B3_c0, [0]*25); K6_c0, V6_c0 = kv_step(K5_c0, V5_c0)
print(f"[KV THEORY] CYC0_18 hw(ΔA_4)=6: 5r_det={dig_det(K5_c0,V5_c0,224)}/224, 6r_det={dig_det(K6_c0,V6_c0,224)}/224 ({dig_det(K6_c0,V6_c0,256)}/256)!", flush=True)

def run_live(tag, profile, rl, out_bits, cyc_pts, ta4_st, ddt2_val, seeds, n_sweep_bits):
    print(f"\n==================== {tag} ({profile}, {rl*8-1}B={rl*8//8-1}B, out={out_bits}b) ====================", flush=True)
    def b2l(b, pad=False):
        L = [(b >> (64*i)) & M64 for i in range(rl)] + [0]*(25-rl)
        if pad: L[rl-1] = (L[rl-1] & ((1<<56)-1)) | (0x86 << 56)
        return L
    best = None
    for sd in seeds:
        try:
            info = sbc.build_3r_subspace(
                cyc_pts, profile=profile, seed=sd, tlim=12,
                solver="/home/devon/arx-sat-bin/kissat", max_dim=32,
                ddt4=(ddt2_val == 0), max_ddt2=(None if ddt2_val == 0 else ddt2_val),
            )
        except Exception: continue
        dim = len(info["iso_msgs"])
        print(f"  [{tag} sd={sd}] 3r-LOCKED dim={dim}!", flush=True)
        res = {"M0": b2l(info["m_bits"], pad=True), "dM": b2l(info["dm_bits"], pad=False),
               "basis": [b2l(v, pad=False) for v in info["iso_msgs"]]}
        if best is None or dim > len(best["basis"]): best = res
        if dim >= n_sweep_bits: break
    assert best is not None
    M0, DM = best["M0"], best["dM"]
    nbas = min(len(best["basis"]), n_sweep_bits)
    BAS = best["basis"][:nbas]
    bas_c = ["{" + ",".join(f"0x{v:016x}ULL" for v in b) + "}" for b in BAS]
    w3mask = "0xffffffffffffffffULL" if out_bits == 256 else "0xffffffffULL"
    csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
#include <omp.h>
static const uint64_t RC[7] = {{{','.join(f'0x{RC[i]:016x}ULL' for i in range(7))}}};
static const int RHO[25] = {{{','.join(str(RHO[i%5][i//5]) for i in range(25))}}};
static const int PI[25] = {{{','.join(str((i//5) + 5*((2*(i%5)+3*(i//5))%5)) for i in range(25))}}};
static const uint64_t M0[25]  = {{{','.join(f'0x{v:016x}ULL' for v in M0)}}};
static const uint64_t DM[25]  = {{{','.join(f'0x{v:016x}ULL' for v in DM)}}};
static const uint64_t TA4[25] = {{{','.join(f'0x{v:016x}ULL' for v in ta4_st)}}};
static const uint64_t BAS[{nbas}][25] = {{{','.join(bas_c)}}};
static inline uint64_t rol64(uint64_t x, int r) {{ return r ? ((x<<r)|(x>>(64-r))) : x; }}
static inline void kround(uint64_t A[25], uint64_t rc) {{
    uint64_t C[5], D[5], B[25];
    for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
    for(int i=0;i<25;i++) B[PI[i]]=rol64(A[i]^D[i%5],RHO[i]);
    for(int y=0;y<25;y+=5) for(int x=0;x<5;x++) A[y+x]=B[y+x]^((~B[y+(x+1)%5])&B[y+(x+2)%5]);
    A[0]^=rc;
}}
static inline int eq_diff(const uint64_t A[25], const uint64_t B[25], const uint64_t T[25]) {{
    uint64_t acc = 0; for(int i=0;i<25;i++) acc |= ((A[i]^B[i]) ^ T[i]); return acc == 0ULL;
}}
void run_sl(uint64_t sidx, uint64_t cnt, const char *lbl, int is_ctrl) {{
    int64_t c6[256], c7[256]; memset(c6,0,sizeof(c6)); memset(c7,0,sizeof(c7));
    uint64_t na4 = 0; int b5=256, b6=256; uint64_t b5i=0, b6i=0;
    double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:na4)
    {{
        int64_t l6[256], l7[256]; memset(l6,0,sizeof(l6)); memset(l7,0,sizeof(l7));
        int lb5=256, lb6=256; uint64_t l5i=0, l6i=0;
        #pragma omp for schedule(static)
        for(uint64_t off=0; off<cnt; off++) {{
            uint64_t idx = sidx + off;
            uint64_t A[25], B[25]; memcpy(A, M0, sizeof(A));
            for(int b=0;b<{nbas};b++) if((idx>>b)&1) for(int i=0;i<{rl};i++) A[i]^=BAS[b][i];
            if(!is_ctrl) {{ for(int i=0;i<25;i++) B[i]=A[i]^DM[i]; }}
            else         {{ for(int i=0;i<25;i++) B[i]=A[i]; B[0]^=1ULL; }}
            for(int r=0;r<4;r++) {{ kround(A,RC[r]); kround(B,RC[r]); }}
            if(!is_ctrl && !eq_diff(A, B, TA4)) continue;
            na4++;
            kround(A,RC[4]); kround(B,RC[4]);
            int h5 = __builtin_popcountll(A[0]^B[0])+__builtin_popcountll(A[1]^B[1])+__builtin_popcountll(A[2]^B[2])+__builtin_popcountll((A[3]^B[3])&{w3mask});
            if(h5<lb5) {{ lb5=h5; l5i=idx; }}
            kround(A,RC[5]); kround(B,RC[5]);
            int h6 = 0; uint64_t d6[4];
            for(int w=0;w<4;w++) {{ d6[w]=A[w]^B[w]; h6 += __builtin_popcountll(w==3 ? (d6[w]&{w3mask}) : d6[w]); }}
            if(h6<lb6) {{ lb6=h6; l6i=idx; }}
            kround(A,RC[6]); kround(B,RC[6]);
            uint64_t d7[4]; for(int w=0;w<4;w++) d7[w]=A[w]^B[w];
            for(int w=0;w<4;w++) for(int bit=0;bit<64;bit++) {{
                l6[w*64+bit]+=((d6[w]>>bit)&1ULL)?-1:1;
                l7[w*64+bit]+=((d7[w]>>bit)&1ULL)?-1:1;
            }}
        }}
        #pragma omp critical
        {{
            for(int j=0;j<256;j++) {{ c6[j]+=l6[j]; c7[j]+=l7[j]; }}
            if(lb5<b5){{b5=lb5; b5i=l5i;}} if(lb6<b6){{b6=lb6; b6i=l6i;}}
        }}
    }}
    int d6=0, d6z=0, d6o=0, ns6=0, ns7=0, bi7=0; double bz7=0, bc7=0;
    for(int q=0;q<{out_bits};q++) {{
        if(c6[q]==(int64_t)na4) {{ d6++; d6z++; }}
        else if(c6[q]==-(int64_t)na4) {{ d6++; d6o++; }}
        if(fabs((double)c6[q])/sqrt((double)na4)>=5.0) ns6++;
        double z=fabs((double)c7[q])/sqrt((double)na4); if(z>=5.0) ns7++;
        if(z>bz7){{bz7=z; bc7=(double)c7[q]/na4; bi7=q;}}
    }}
    printf("  %-8s (%.2fs) N_a4=%7llu | 6r_DET=%2d/{out_bits} (%dz+%do, >=5s:%3d) BEST 5r=%d(idx=%llu) 6r=%d(%d/{out_bits}! idx=%llu) | 7r: out[%d].b%02d=%+.5f(%.1fs,ns=%d)\\n",
           lbl, omp_get_wtime()-t0, (unsigned long long)na4, d6, d6z, d6o, ns6,
           b5, (unsigned long long)b5i, b6, {out_bits}-b6, (unsigned long long)b6i, bi7/64, bi7%64, bc7, bz7, ns7);
    fflush(stdout);
}}
int main() {{
    uint64_t half = 1ULL << ({nbas} - 1);
    run_sl(0ULL, half, "FRESH_A", 0);
    run_sl(half, half, "FRESH_B", 0);
    run_sl(0ULL, 1ULL<<18, "CONTROL", 1);
    return 0;
}}
"""
    cpp = f"/tmp/w115e_{tag}.cpp"; exe = f"/tmp/w115e_{tag}"
    open(cpp, "w").write(csrc)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", cpp, "-lm", "-o", exe], check=True)
    out = subprocess.check_output([exe], text=True)
    print(out, flush=True)

    hits = [(int(m.group(1)), int(m.group(2))) for m in re.finditer(r"6r=(\d+)\(\d+/\d+! idx=(\d+)\)", out) if "CONTROL" not in out[max(0,m.start()-110):m.start()]]
    hw6, idx6 = min(hits)
    M = list(M0)
    for b in range(nbas):
        if (idx6>>b)&1:
            for i in range(rl): M[i] ^= BAS[b][i]
    Mp = [M[i]^DM[i] for i in range(25)]
    m1 = struct.pack(f"<{rl}Q", *M[:rl])[:rl*8-1]; m2 = struct.pack(f"<{rl}Q", *Mp[:rl])[:rl*8-1]
    d1 = sponge_nr(m1, rl*8, 0x06, 6, 0, out_bits//8); d2 = sponge_nr(m2, rl*8, 0x06, 6, 0, out_bits//8)
    vhw6 = sum((a^b).bit_count() for a, b in zip(d1, d2))
    assert vhw6 == hw6 and m1 != m2 and len(m1) == rl*8 - 1
    log2p = math.log2(sum(math.comb(out_bits, k) for k in range(vhw6+1))) - out_bits
    print(f"  *** [END-TO-END VERIFIED {tag} ({len(m1)}-BYTE) 6/24-ROUND (25.0%!!)] hw={vhw6} ({out_bits-vhw6}/{out_bits}!! prob=2^{log2p:.2f}!) ***", flush=True)
    return {"tag": tag, "len_bytes": len(m1), "dim_3r": len(best["basis"]), "hw6": vhw6, "matching_6r": out_bits-vhw6,
            "log2p_6r": round(log2p, 2), "M1": [hex(v) for v in M], "M2": [hex(v) for v in Mp],
            "d1_hex": d1.hex(), "d2_hex": d2.hex(), "log": out}

recs = {}
recs["fips202_sha3_256_6r"]  = run_live("FIPS202_SHA3_256_hw5", "sha3-256", 17, 256, CYC7,    TA4_HW5, 42, [19, 23, 29, 31, 37, 41, 43, 5], 26)
recs["fips202_sha3_224_hw5"] = run_live("FIPS202_SHA3_224_hw5", "sha3-224", 18, 224, CYC7,    TA4_HW5, 0,  [1, 2],    27)
pass
json.dump(recs, open("/home/devon/overnight_bt/wave115e_FINAL_VERIFIED_6R_SHA3_256_AND_SHA3_224.json", "w"), indent=2)
print("\nALL SAVED -> wave115e_FINAL_VERIFIED_6R_SHA3_256_AND_SHA3_224.json!", flush=True)
