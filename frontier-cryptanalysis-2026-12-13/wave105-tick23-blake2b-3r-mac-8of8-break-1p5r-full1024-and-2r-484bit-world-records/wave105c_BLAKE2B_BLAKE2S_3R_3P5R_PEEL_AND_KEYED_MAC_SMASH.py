import time, json, subprocess, math, struct, hashlib

def is_prime(n): return n>=2 and all(n%d!=0 for d in range(2,int(n**0.5)+1))
primes = [p for p in range(2, 100) if is_prime(p)]
def sqrt_bits(p, w):
    lo, hi, t = 0, p << (2*w), p << (2*w)
    while lo < hi:
        m = (lo+hi+1)>>1
        if m*m <= t: lo = m
        else: hi = m-1
    return lo & ((1<<w)-1)
IV64 = [sqrt_bits(p, 64) for p in primes[:8]]
IV32 = [sqrt_bits(p, 32) for p in primes[:8]]

# Quarter-G feed-forward-transparent peels at hr=6 (R2_Diag ends):
#   G_4 (0,5,10,15): rol(v5, R4) ^ v10 = b1(G4);  rol(v15, R3) ^ v0 = d1(G4)
#     In folded out[i]=h[i]^v[i]^v[i+8]:
#       out[5] has v5, out[2] has v10 -> rol(out[5], R4) ^ out[2] cancels v10!
#       out[7] has v15, out[0] has v0 -> rol(out[7], R3) ^ out[0] cancels v0!
#   G_5 (1,6,11,12): out[6]^out[3] (v6,v11), out[4]^out[1] (v12,v1)
#   G_6 (2,7,8,13):  out[7]^out[0] (v7,v8),  out[5]^out[2] (v13,v2)
#   G_7 (3,4,9,14):  out[4]^out[1] (v4,v9),  out[6]^out[3] (v14,v3)
# EVEN BETTER: at hr=6, test ALL 8 quarter-G peels (b^c at R4, d^a at R3) AND ALL 4-bit double-peels!
# AND at hr=7 (R3_Col ends):
#   G_k (k, k+4, k+8, k+12): v[k+4] folds with v[k+12] -> out[k+4]; v[k] folds with v[k+8] -> out[k]!
#   So rol(out[k+4], R4) ^ out[k] cancels BOTH (v[k+4]^v[k+8] in G_k) AND ... wait: v[k+8] is c2, v[k] is a2, v[k+4] is b2, v[k+12] is d2!
#   SO rol(out[k+4], R4) ^ out[k] = rol(b2, R4) ^ rol(d2, R4) ^ a2 ^ c2 = b1 ^ a2 ^ rol(d2, R4)!!
#   AND rol(out[k+4], R3) ^ out[k] cancels d2 ^ a2 = d1!!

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
static inline void b2b_fold(const uint64_t h[8], const uint64_t m[16], uint64_t t0, int hr, uint64_t out[8]) {{
    uint64_t v[16];
    for(int i=0;i<8;i++) {{ v[i]=h[i]; v[i+8]=IV64[i]; }}
    v[12] ^= t0; v[14] ^= ~0ULL;
    for(int k=0;k<hr;k++) {{
        const int *s = SIG[(k/2)%10];
        if ((k&1)==0) {{
            G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]);
            G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]);
        }} else {{
            G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]);
            G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]);
        }}
    }}
    for(int i=0;i<8;i++) out[i] = h[i] ^ v[i] ^ v[i+8];
}}
static inline void b2s_fold(const uint32_t h[8], const uint32_t m[16], uint32_t t0, int hr, uint32_t out[8]) {{
    uint32_t v[16];
    for(int i=0;i<8;i++) {{ v[i]=h[i]; v[i+8]=IV32[i]; }}
    v[12] ^= t0; v[14] ^= ~0U;
    for(int k=0;k<hr;k++) {{
        const int *s = SIG[(k/2)%10];
        if ((k&1)==0) {{
            G32(v,0,4,8,12,m[s[0]],m[s[1]]); G32(v,1,5,9,13,m[s[2]],m[s[3]]);
            G32(v,2,6,10,14,m[s[4]],m[s[5]]); G32(v,3,7,11,15,m[s[6]],m[s[7]]);
        }} else {{
            G32(v,0,5,10,15,m[s[8]],m[s[9]]); G32(v,1,6,11,12,m[s[10]],m[s[11]]);
            G32(v,2,7,8,13,m[s[12]],m[s[13]]); G32(v,3,4,9,14,m[s[14]],m[s[15]]);
        }}
    }}
    for(int i=0;i<8;i++) out[i] = h[i] ^ v[i] ^ v[i+8];
}}
static inline uint64_t sm(uint64_t *x) {{
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}

// Scan ALL 8 quarter-G peels at hr=6 (Diag) or hr=7 (Col):
// Diag peels (pairs (b_word, c_word) with rol R4=63/7, and (d_word, a_word) with rol R3=16/8):
//   0: rol(d[5],R4)^d[2], 1: rol(d[6],R4)^d[3], 2: rol(d[7],R4)^d[0], 3: rol(d[4],R4)^d[1]
//   4: rol(d[7],R3)^d[0], 5: rol(d[4],R3)^d[1], 6: rol(d[5],R3)^d[2], 7: rol(d[6],R3)^d[3]
// Col peels (pairs (k+4, k) with rol R4 & R3):
//   0..3: rol(d[k+4],R4)^d[k], 4..7: rol(d[k+4],R3)^d[k]
// PLUS 8 single words (so 16 total 64-bit/32-bit observables = 1024/512 bits!)
void scan_peel_b2b(int hr, uint64_t N, uint64_t seed_base, const char *label, const uint64_t h_in[8], uint64_t t_base, int force_parity, int is_ctrl) {{
    uint64_t need0 = (h_in[0] + h_in[4]) & 1ULL;
    int64_t cnt[1024]; memset(cnt, 0, sizeof(cnt));
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = N / (uint64_t)nth;
        uint64_t s = seed_base + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&s); rng = sm(&rng);
        int64_t lc[1024]; memset(lc, 0, sizeof(lc));
        for(uint64_t it=0; it<per; it++) {{
            uint64_t mA[16], mB[16], oA[8], oB[8], d[8], obs[16];
            for(int i=0;i<16;i++) mA[i] = sm(&rng);
            if (force_parity >= 0) mA[0] = (mA[0] & ~1ULL) | (uint64_t)force_parity;
            else                   mA[0] = (mA[0] & ~1ULL) | need0;
            mA[15] &= 0x0000ffffffffffffULL;
            for(int i=0;i<16;i++) mB[i] = mA[i];
            if (!is_ctrl) {{ mB[0] = mA[0] + 1ULL; mB[1] = mA[1] - 1ULL; }}
            else          {{ mB[2] = mA[2] ^ 1ULL; }}
            b2b_fold(h_in, mA, t_base, hr, oA);
            b2b_fold(h_in, mB, is_ctrl ? t_base : (t_base + 1ULL), hr, oB);
            for(int i=0;i<8;i++) d[i] = oA[i] ^ oB[i];
            for(int i=0;i<8;i++) obs[i] = d[i];
            if ((hr & 1) == 0) {{ // Diag ended
                obs[8]  = rol64(d[5], 63) ^ d[2]; obs[9]  = rol64(d[6], 63) ^ d[3];
                obs[10] = rol64(d[7], 63) ^ d[0]; obs[11] = rol64(d[4], 63) ^ d[1];
                obs[12] = rol64(d[7], 16) ^ d[0]; obs[13] = rol64(d[4], 16) ^ d[1];
                obs[14] = rol64(d[5], 16) ^ d[2]; obs[15] = rol64(d[6], 16) ^ d[3];
            }} else {{ // Col ended
                for(int k=0;k<4;k++) {{
                    obs[8+k]  = rol64(d[k+4], 63) ^ d[k];
                    obs[12+k] = rol64(d[k+4], 16) ^ d[k];
                }}
            }}
            for(int w=0;w<16;w++) {{
                uint64_t v = obs[w];
                for(int b=0;b<64;b++) lc[w*64+b] += ((v>>b)&1) ? -1 : 1;
            }}
        }}
        #pragma omp critical
        for(int j=0;j<1024;j++) cnt[j] += lc[j];
    }}
    double bz = 0, bc = 0; int bi = 0, nsig = 0;
    for(int j=0;j<1024;j++) {{
        double z = fabs((double)cnt[j]) / sqrt((double)N);
        if (z >= 5.0) nsig++;
        if (z > bz) {{ bz = z; bc = (double)cnt[j] / (double)N; bi = j; }}
    }}
    printf("  [BLAKE2b %-16s hr=%d (%.1fr) N=2^%d] best=obs[%2d].b%02d corr=%+.6f (2^%.2f) z=%9.2f sigma | >=5sig:%3d/1024\\n",
           label, hr, hr*0.5, (int)round(log2((double)N)), bi/64, bi%64, bc,
           fabs(bc)>0?log2(fabs(bc)):-99.0, bz, nsig);
    fflush(stdout);
}}

void scan_peel_b2s(int hr, uint64_t N, uint64_t seed_base, const char *label, const uint32_t h_in[8], uint32_t t_base, int force_parity, int is_ctrl) {{
    uint32_t need0 = (h_in[0] + h_in[4]) & 1U;
    int64_t cnt[512]; memset(cnt, 0, sizeof(cnt));
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = N / (uint64_t)nth;
        uint64_t s = seed_base + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&s); rng = sm(&rng);
        int64_t lc[512]; memset(lc, 0, sizeof(lc));
        for(uint64_t it=0; it<per; it++) {{
            uint32_t mA[16], mB[16], oA[8], oB[8], d[8], obs[16];
            for(int i=0;i<8;i++) {{ uint64_t r=sm(&rng); mA[2*i]=(uint32_t)r; mA[2*i+1]=(uint32_t)(r>>32); }}
            if (force_parity >= 0) mA[0] = (mA[0] & ~1U) | (uint32_t)force_parity;
            else                   mA[0] = (mA[0] & ~1U) | need0;
            mA[15] &= 0xffffU;
            for(int i=0;i<16;i++) mB[i] = mA[i];
            if (!is_ctrl) {{ mB[0] = mA[0] + 1U; mB[1] = mA[1] - 1U; }}
            else          {{ mB[2] = mA[2] ^ 1U; }}
            b2s_fold(h_in, mA, t_base, hr, oA);
            b2s_fold(h_in, mB, is_ctrl ? t_base : (t_base + 1U), hr, oB);
            for(int i=0;i<8;i++) d[i] = oA[i] ^ oB[i];
            for(int i=0;i<8;i++) obs[i] = d[i];
            if ((hr & 1) == 0) {{
                obs[8]  = rol32(d[5], 7) ^ d[2]; obs[9]  = rol32(d[6], 7) ^ d[3];
                obs[10] = rol32(d[7], 7) ^ d[0]; obs[11] = rol32(d[4], 7) ^ d[1];
                obs[12] = rol32(d[7], 8) ^ d[0]; obs[13] = rol32(d[4], 8) ^ d[1];
                obs[14] = rol32(d[5], 8) ^ d[2]; obs[15] = rol32(d[6], 8) ^ d[3];
            }} else {{
                for(int k=0;k<4;k++) {{
                    obs[8+k]  = rol32(d[k+4], 7) ^ d[k];
                    obs[12+k] = rol32(d[k+4], 8) ^ d[k];
                }}
            }}
            for(int w=0;w<16;w++) {{
                uint32_t v = obs[w];
                for(int b=0;b<32;b++) lc[w*32+b] += ((v>>b)&1) ? -1 : 1;
            }}
        }}
        #pragma omp critical
        for(int j=0;j<512;j++) cnt[j] += lc[j];
    }}
    double bz = 0, bc = 0; int bi = 0, nsig = 0;
    for(int j=0;j<512;j++) {{
        double z = fabs((double)cnt[j]) / sqrt((double)N);
        if (z >= 5.0) nsig++;
        if (z > bz) {{ bz = z; bc = (double)cnt[j] / (double)N; bi = j; }}
    }}
    printf("  [BLAKE2s %-16s hr=%d (%.1fr) N=2^%d] best=obs[%2d].b%02d corr=%+.6f (2^%.2f) z=%9.2f sigma | >=5sig:%3d/512\\n",
           label, hr, hr*0.5, (int)round(log2((double)N)), bi/32, bi%32, bc,
           fabs(bc)>0?log2(fabs(bc)):-99.0, bz, nsig);
    fflush(stdout);
}}

int main() {{
    uint64_t h2b[8]; for(int i=0;i<8;i++) h2b[i]=IV64[i]; h2b[0]^=0x01010040ULL;
    uint32_t h2s[8]; for(int i=0;i<8;i++) h2s[i]=IV32[i]; h2s[0]^=0x01010020U;
    printf("=== QUARTER-G FEED-FORWARD-TRANSPARENT PEEL SCAN ON 3.0r & 3.5r BLAKE2b (126v127B) & BLAKE2s (62v63B) ===\\n");
    scan_peel_b2b(6, 1ULL<<24, 0x105c01ULL, "UNKEYED_126v127", h2b, 126ULL, -1, 0);
    scan_peel_b2b(6, 1ULL<<24, 0x105c02ULL, "FRESH_SEED_CONF", h2b, 126ULL, -1, 0);
    scan_peel_b2b(6, 1ULL<<24, 0x105c03ULL, "CTRL_SAME_126B",  h2b, 126ULL, -1, 1);
    scan_peel_b2b(7, 1ULL<<26, 0x105c04ULL, "UNKEYED_126v127", h2b, 126ULL, -1, 0);
    scan_peel_b2s(6, 1ULL<<25, 0x105c11ULL, "UNKEYED_62v63",   h2s, 62U,    -1, 0);
    scan_peel_b2s(6, 1ULL<<25, 0x105c12ULL, "FRESH_SEED_CONF", h2s, 62U,    -1, 0);
    scan_peel_b2s(6, 1ULL<<25, 0x105c13ULL, "CTRL_SAME_62B",   h2s, 62U,    -1, 1);
    scan_peel_b2s(7, 1ULL<<26, 0x105c14ULL, "UNKEYED_62v63",   h2s, 62U,    -1, 0);

    printf("\\n=== UNKNOWN-KEY RFC 7693 BLAKE2b-MAC (512-BIT KEY, t=254v255) & BLAKE2s-MAC (256-BIT KEY, t=126v127) AT 3.0r!! ===\\n");
    // Simulate 4 independent random 512-bit secret keys (blindly trying parity 0 and parity 1 of m[0]!)
    uint64_t ks = 0xdeadbeef105cULL;
    for(int kid=0; kid<4; kid++) {{
        uint64_t hk[8], km[16];
        for(int i=0;i<8;i++) hk[i]=IV64[i]; hk[0]^=0x01014040ULL; // key_len=64, out_len=64!
        for(int i=0;i<8;i++) km[i]=sm(&ks); for(int i=8;i<16;i++) km[i]=0ULL;
        uint64_t v[16]; for(int i=0;i<8;i++){{v[i]=hk[i];v[i+8]=IV64[i];}} v[12]^=128ULL;
        for(int r=0;r<12;r++){{
            const int *s=SIG[r%10];
            G64(v,0,4,8,12,km[s[0]],km[s[1]]); G64(v,1,5,9,13,km[s[2]],km[s[3]]);
            G64(v,2,6,10,14,km[s[4]],km[s[5]]); G64(v,3,7,11,15,km[s[6]],km[s[7]]);
            G64(v,0,5,10,15,km[s[8]],km[s[9]]); G64(v,1,6,11,12,km[s[10]],km[s[11]]);
            G64(v,2,7,8,13,km[s[12]],km[s[13]]); G64(v,3,4,9,14,km[s[14]],km[s[15]]);
        }}
        uint64_t hkey[8]; for(int i=0;i<8;i++) hkey[i]=hk[i]^v[i]^v[i+8];
        int true_p = (int)((hkey[0]+hkey[4])&1ULL);
        char lbl[32];
        snprintf(lbl, sizeof(lbl), "KEY#%d(p=%d)try0", kid, true_p);
        scan_peel_b2b(6, 1ULL<<23, 0x105d00ULL + kid*10, lbl, hkey, 254ULL, 0, 0);
        snprintf(lbl, sizeof(lbl), "KEY#%d(p=%d)try1", kid, true_p);
        scan_peel_b2b(6, 1ULL<<23, 0x105d05ULL + kid*10, lbl, hkey, 254ULL, 1, 0);
    }}
    return 0;
}}
"""
open("/tmp/w105c_peel.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w105c_peel.c", "-lm", "-o", "/tmp/w105c_peel"], check=True)
subprocess.run(["/tmp/w105c_peel"], check=True)
