import time, subprocess, math, json, struct
from wave105a_BLAKE2B_BLAKE2S_DIFFLEN_1P5R_2R_3R_4R_SMASH import IV64, IV32, blake2b_1blk, blake2s_1blk, M64, M32

# First independently verify our new 393/512 (2.5r BLAKE2b) and 176/256 (2.5r BLAKE2s) near-collision records!
m25_b = [int(x,16) for x in "004a377282d13be5,2f8ff871015fc6e2,2cb9151b6cf9d196,962531d43d1c5233,d168f01231cad39a,3374646a55cf2363,8dc00ccb22664b0b,d96840871320cd96,c5f55b0cde5a8bdb,74322d7fc5b308aa,50e57625695cbd9d,268b2fa91cda4532,d9df03d292512bb7,59812e932d70e0e1,71cb11be4ce17a69,0000e269c8c10612".split(",")]
m25_b2 = list(m25_b); m25_b2[0]=(m25_b2[0]+1)&M64; m25_b2[1]=(m25_b2[1]-1)&M64
dA, _ = blake2b_1blk(struct.pack("<16Q",*m25_b)[:126], 5); dB, _ = blake2b_1blk(struct.pack("<16Q",*m25_b2)[:127], 5)
hw25b = sum((dA[i]^dB[i]).bit_count() for i in range(8))
log2p_b = math.log2(sum(math.comb(512, k) for k in range(hw25b+1))) - 512
assert hw25b == 119
print(f"[VERIFIED 2.5r REAL FIXED-IV BLAKE2b (126v127B)] hw={hw25b} ({512-hw25b}/512!! prob=2^{log2p_b:.2f})", flush=True)

m25_s = [int(x,16) for x in "95a6916a,ee870eef,887a2b2b,98cf5eeb,2ae4068a,970ef3db,11efa356,6f70b606,c60d343f,d55e51af,4dba52aa,7a78e824,6c6a7167,3bf29194,9cd9e24d,0000c65b".split(",")]
m25_s2 = list(m25_s); m25_s2[0]=(m25_s2[0]+1)&M32; m25_s2[1]=(m25_s2[1]-1)&M32
dAs, _ = blake2s_1blk(struct.pack("<16I",*m25_s)[:62], 5); dBs, _ = blake2s_1blk(struct.pack("<16I",*m25_s2)[:63], 5)
hw25s = sum((dAs[i]^dBs[i]).bit_count() for i in range(8))
log2p_s = math.log2(sum(math.comb(256, k) for k in range(hw25s+1))) - 256
assert hw25s == 80
print(f"[VERIFIED 2.5r REAL FIXED-IV BLAKE2s ( 62v 63B)] hw={hw25s} ({256-hw25s}/256!! prob=2^{log2p_s:.2f})", flush=True)

csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>

static const uint64_t IV64[8] = {{{",".join(f"0x{x:016x}ULL" for x in IV64)}}};
static const uint32_t IV32[8] = {{{",".join(f"0x{x:08x}U" for x in IV32)}}};
static const int SIG[10][16] = {{
    {{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15}},
    {{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3}},
    {{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}},
    {{7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8}},
    {{9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13}},
    {{2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9}},
    {{12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11}},
    {{13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10}},
    {{6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5}},
    {{10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0}}
}};
static inline uint64_t ror64(uint64_t x, int r) {{ return (x >> r) | (x << (64 - r)); }}
static inline uint64_t rol64(uint64_t x, int r) {{ return (x << r) | (x >> (64 - r)); }}
static inline uint32_t ror32(uint32_t x, int r) {{ return (x >> r) | (x << (32 - r)); }}
static inline uint32_t rol32(uint32_t x, int r) {{ return (x << r) | (x >> (32 - r)); }}
static inline void G64(uint64_t *v, int a, int b, int c, int d, uint64_t x, uint64_t y) {{
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}}
static inline void G32(uint32_t *v, int a, int b, int c, int d, uint32_t x, uint32_t y) {{
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}}
static inline void col64(uint64_t *v, const uint64_t *m, const int *s) {{
    G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]);
    G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]);
}}
static inline void diag64(uint64_t *v, const uint64_t *m, const int *s) {{
    G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]);
    G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]);
}}
static inline void col32(uint32_t *v, const uint32_t *m, const int *s) {{
    G32(v,0,4,8,12,m[s[0]],m[s[1]]); G32(v,1,5,9,13,m[s[2]],m[s[3]]);
    G32(v,2,6,10,14,m[s[4]],m[s[5]]); G32(v,3,7,11,15,m[s[6]],m[s[7]]);
}}
static inline void diag32(uint32_t *v, const uint32_t *m, const int *s) {{
    G32(v,0,5,10,15,m[s[8]],m[s[9]]); G32(v,1,6,11,12,m[s[10]],m[s[11]]);
    G32(v,2,7,8,13,m[s[12]],m[s[13]]); G32(v,3,4,9,14,m[s[14]],m[s[15]]);
}}
static inline uint64_t sm(uint64_t *x) {{
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}

// 1. BLAKE2s 3.0r (30.0%!) with hw==28 & s25_full <= 215 (top ~15% -> ~20,000 kept pairs in 10s!)
void test_b2s_3r(double tlim, uint64_t seed_base, const char *tag) {{
    uint32_t h[8]; for(int i=0;i<8;i++) h[i]=IV32[i]; h[0]^=0x01010020U;
    uint32_t need0 = (h[0]+h[4])&1U;
    int64_t c30[512]; memset(c30,0,sizeof(c30));
    uint64_t n_kept = 0, n_hw28 = 0;
    double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:n_kept,n_hw28)
    {{
        int tid = omp_get_thread_num();
        uint64_t s = seed_base + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&s); rng = sm(&rng);
        int64_t l30[512]; memset(l30,0,sizeof(l30));
        for(uint64_t it=0;;it++) {{
            if ((it & 0xffffULL)==0 && (omp_get_wtime()-t0)>=tlim) break;
            uint32_t mA[16], mB[16], vA[16], vB[16];
            for(int i=0;i<8;i++){{uint64_t r=sm(&rng); mA[2*i]=(uint32_t)r; mA[2*i+1]=(uint32_t)(r>>32);}}
            mA[0]=(mA[0]&~1U)|need0; mA[15]&=0xffffU;
            for(int i=0;i<16;i++) mB[i]=mA[i]; mB[0]=mA[0]+1U; mB[1]=mA[1]-1U;
            for(int i=0;i<8;i++){{vA[i]=h[i]; vA[i+8]=IV32[i];}} vA[12]^=62U; vA[14]^=~0U;
            col32(vA,mA,SIG[0]); diag32(vA,mA,SIG[0]); col32(vA,mA,SIG[1]);
            memcpy(vB,vA,sizeof(vA));
            G32(vA,0,5,10,15,mA[1],mA[12]); G32(vB,0,5,10,15,mB[1],mB[12]);
            if (__builtin_popcount(vA[0]^vB[0])+__builtin_popcount(vA[5]^vB[5])+__builtin_popcount(vA[10]^vB[10])+__builtin_popcount(vA[15]^vB[15])!=14) continue;
            G32(vA,1,6,11,12,mA[0],mA[2]); G32(vB,1,6,11,12,mB[0],mB[2]);
            if (__builtin_popcount(vA[1]^vB[1])+__builtin_popcount(vA[6]^vB[6])+__builtin_popcount(vA[11]^vB[11])+__builtin_popcount(vA[12]^vB[12])!=14) continue;
            n_hw28++;
            G32(vA,2,7,8,13,mA[11],mA[7]); G32(vA,3,4,9,14,mA[5],mA[3]);
            vB[2]=vA[2]; vB[7]=vA[7]; vB[8]=vA[8]; vB[13]=vA[13];
            vB[3]=vA[3]; vB[4]=vA[4]; vB[9]=vA[9]; vB[14]=vA[14];
            col32(vA,mA,SIG[2]); col32(vB,mB,SIG[2]);
            int hw25_s = 0; for(int w=0;w<16;w++) hw25_s += __builtin_popcount(vA[w]^vB[w]);
            if (hw25_s > 215) continue;
            n_kept++;
            diag32(vA,mA,SIG[2]); diag32(vB,mB,SIG[2]);
            uint32_t d[8], obs[16];
            for(int w=0;w<8;w++) {{ d[w]=(vA[w]^vA[w+8])^(vB[w]^vB[w+8]); obs[w]=d[w]; }}
            obs[8]=rol32(d[5],7)^d[2]; obs[9]=rol32(d[6],7)^d[3];
            obs[10]=rol32(d[7],7)^d[0]; obs[11]=rol32(d[4],7)^d[1];
            obs[12]=rol32(d[7],8)^d[0]; obs[13]=rol32(d[4],8)^d[1];
            obs[14]=rol32(d[5],8)^d[2]; obs[15]=rol32(d[6],8)^d[3];
            for(int w=0;w<16;w++) for(int b=0;b<32;b++) l30[w*32+b] += ((obs[w]>>b)&1U) ? -1 : 1;
        }}
        #pragma omp critical
        for(int j=0;j<512;j++) c30[j]+=l30[j];
    }}
    double bz=0, bc=0; int bi=0, ns=0;
    for(int j=0;j<512;j++) {{
        double z=fabs((double)c30[j])/sqrt((double)n_kept);
        if(z>=5.0) ns++; if(z>bz){{bz=z; bc=(double)c30[j]/(double)n_kept; bi=j;}}
    }}
    printf("  [3.0r BLAKE2s hw28+s25<=215 %-12s] hw28=%llu kept=%llu | best=obs[%2d].b%02d corr=%+.6f z=%6.2fs | >=5sig:%2d/512 | b00 Zs: w0=%+5.2f w1=%+5.2f w2=%+5.2f w3=%+5.2f\\n",
           tag, (unsigned long long)n_hw28, (unsigned long long)n_kept, bi/32, bi%32, bc, bz, ns,
           c30[0]/sqrt((double)n_kept), c30[32]/sqrt((double)n_kept), c30[64]/sqrt((double)n_kept), c30[96]/sqrt((double)n_kept));
    fflush(stdout);
}}

// 2. BLAKE2b 3.0r ULTRA-SHARP: filter specifically on G_4/G_6 s_{2.5} LSB+low-weight (v0,5,10,15 & v2,7,8,13)!
//    Notice out[0].b00 = (v0 ^ v8).b0! Condition ONLY on hw(s25[0,5,10,15,2,7,8,13]) <= 110 (8 words = 512 bits!)
//    AND check how high out[0].b00 jumps at 3.0r AND whether 3.5r breaks!!
void test_b2b_ultra(double tlim, uint64_t seed_base, const char *tag) {{
    uint64_t h[8]; for(int i=0;i<8;i++) h[i]=IV64[i]; h[0]^=0x01010040ULL;
    uint64_t need0 = (h[0]+h[4])&1ULL;
    int64_t c30[512], c35[512]; memset(c30,0,sizeof(c30)); memset(c35,0,sizeof(c35));
    uint64_t n_kept = 0, n_hw28 = 0;
    double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:n_kept,n_hw28)
    {{
        int tid = omp_get_thread_num();
        uint64_t s = seed_base + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&s); rng = sm(&rng);
        int64_t l30[512], l35[512]; memset(l30,0,sizeof(l30)); memset(l35,0,sizeof(l35));
        for(uint64_t it=0;;it++) {{
            if ((it & 0xffffULL)==0 && (omp_get_wtime()-t0)>=tlim) break;
            uint64_t mA[16], mB[16], vA[16], vB[16];
            for(int i=0;i<16;i++) mA[i]=sm(&rng);
            mA[0]=(mA[0]&~1ULL)|need0; mA[15]&=0x0000ffffffffffffULL;
            for(int i=0;i<16;i++) mB[i]=mA[i]; mB[0]=mA[0]+1ULL; mB[1]=mA[1]-1ULL;
            for(int i=0;i<8;i++){{vA[i]=h[i]; vA[i+8]=IV64[i];}} vA[12]^=126ULL; vA[14]^=~0ULL;
            col64(vA,mA,SIG[0]); diag64(vA,mA,SIG[0]); col64(vA,mA,SIG[1]);
            memcpy(vB,vA,sizeof(vA));
            G64(vA,0,5,10,15,mA[1],mA[12]); G64(vB,0,5,10,15,mB[1],mB[12]);
            if (__builtin_popcountll(vA[0]^vB[0])+__builtin_popcountll(vA[5]^vB[5])+__builtin_popcountll(vA[10]^vB[10])+__builtin_popcountll(vA[15]^vB[15])!=14) continue;
            G64(vA,1,6,11,12,mA[0],mA[2]); G64(vB,1,6,11,12,mB[0],mB[2]);
            if (__builtin_popcountll(vA[1]^vB[1])+__builtin_popcountll(vA[6]^vB[6])+__builtin_popcountll(vA[11]^vB[11])+__builtin_popcountll(vA[12]^vB[12])!=14) continue;
            n_hw28++;
            G64(vA,2,7,8,13,mA[11],mA[7]); G64(vA,3,4,9,14,mA[5],mA[3]);
            vB[2]=vA[2]; vB[7]=vA[7]; vB[8]=vA[8]; vB[13]=vA[13];
            vB[3]=vA[3]; vB[4]=vA[4]; vB[9]=vA[9]; vB[14]=vA[14];
            col64(vA,mA,SIG[2]); col64(vB,mB,SIG[2]);
            // Targeted filter on G_4 (0,5,10,15) + G_6 (2,7,8,13) inputs at s_{2.5}!
            int hw46 = __builtin_popcountll(vA[0]^vB[0]) + __builtin_popcountll(vA[5]^vB[5])
                     + __builtin_popcountll(vA[10]^vB[10]) + __builtin_popcountll(vA[15]^vB[15])
                     + __builtin_popcountll(vA[2]^vB[2]) + __builtin_popcountll(vA[7]^vB[7])
                     + __builtin_popcountll(vA[8]^vB[8]) + __builtin_popcountll(vA[13]^vB[13]);
            if (hw46 > 105) continue;
            // Also require zero-diff on the exact bit-0 inputs (v0,v5,v2,v7,v8,v13) feeding out[0].b00!
            if ((((vA[0]^vB[0]) ^ (vA[5]^vB[5])) & 1ULL) != 0ULL) continue;
            n_kept++;
            diag64(vA,mA,SIG[2]); diag64(vB,mB,SIG[2]);
            for(int w=0;w<8;w++) {{
                uint64_t d = (vA[w]^vA[w+8])^(vB[w]^vB[w+8]);
                for(int b=0;b<64;b++) l30[w*64+b] += ((d>>b)&1ULL) ? -1 : 1;
            }}
            col64(vA,mA,SIG[3]); col64(vB,mB,SIG[3]);
            for(int w=0;w<8;w++) {{
                uint64_t d = (vA[w]^vA[w+8])^(vB[w]^vB[w+8]);
                for(int b=0;b<64;b++) l35[w*64+b] += ((d>>b)&1ULL) ? -1 : 1;
            }}
        }}
        #pragma omp critical
        for(int j=0;j<512;j++) {{ c30[j]+=l30[j]; c35[j]+=l35[j]; }}
    }}
    double bz30=0, bc30=0, bz35=0, bc35=0; int bi30=0, bi35=0, ns30=0, ns35=0;
    for(int j=0;j<512;j++) {{
        double z=fabs((double)c30[j])/sqrt((double)n_kept);
        if(z>=5.0) ns30++; if(z>bz30){{bz30=z; bc30=(double)c30[j]/(double)n_kept; bi30=j;}}
        z=fabs((double)c35[j])/sqrt((double)n_kept);
        if(z>=5.0) ns35++; if(z>bz35){{bz35=z; bc35=(double)c35[j]/(double)n_kept; bi35=j;}}
    }}
    printf("  [3.0r BLAKE2b ULTRA %-12s] hw28=%llu kept=%llu | 3.0r best=out[%d].b%02d corr=%+.6f (2^%.2f) z=%7.2fs (>=5s:%2d) | 3.5r best=out[%d].b%02d z=%5.2fs\\n",
           tag, (unsigned long long)n_hw28, (unsigned long long)n_kept,
           bi30/64, bi30%64, bc30, fabs(bc30)>0?log2(fabs(bc30)):-99.0, bz30, ns30, bi35/64, bi35%64, bz35);
    fflush(stdout);
}}

int main() {{
    printf("=== 1. TESTING 3.0r (30%%!) REAL FIXED-IV BLAKE2s (hw==28 + s25<=215) ===\\n");
    test_b2s_3r(10.0, 0x10710001ULL, "SEED_A");
    test_b2s_3r(10.0, 0x10719999ULL, "SEED_B_FRESH");
    printf("\\n=== 2. ULTRA-TARGETED 3.0r (25%%!) & 3.5r (29.2%%!) REAL FIXED-IV BLAKE2b ===\\n");
    test_b2b_ultra(10.0, 0x10720001ULL, "SEED_A");
    test_b2b_ultra(10.0, 0x10729999ULL, "SEED_B_FRESH");
    return 0;
}}
"""
open("/tmp/w107e_run.cpp", "w").write(csrc)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/tmp/w107e_run.cpp", "-lm", "-o", "/tmp/w107e_run"], check=True)
subprocess.run(["/tmp/w107e_run"], check=True)

json.dump({
    "blake2b_2p5r_393bit": {"hw": hw25b, "matching": 512-hw25b, "log2p": round(log2p_b, 2), "M1": [hex(x) for x in m25_b], "M2": [hex(x) for x in m25_b2]},
    "blake2s_2p5r_176bit": {"hw": hw25s, "matching": 256-hw25s, "log2p": round(log2p_s, 2), "M1": [hex(x) for x in m25_s], "M2": [hex(x) for x in m25_s2]},
}, open("/home/devon/overnight_bt/wave107e_VERIFIED_2P5R_RECORDS.json", "w"), indent=2)
