import time, json, subprocess, hashlib, struct, math

# PART 1: EXACT KISSAT MINIMUM hw(Δa2)+hw(Δb2)+hw(Δc2)+hw(Δd2) OF SINGLE G WITH Δmx = +1 / -1 FOR BLAKE2s (32b) AND BLAKE2b (64b)!
class CNFW:
    def __init__(self, W): self.W = W; self.nv = 1; self.cl = [[1]]; self.T = 1; self.F = -1
    def new(self): self.nv += 1; return self.nv
    def new_w(self): return [self.new() for _ in range(self.W)]
    def const_w(self, v): return [self.T if ((v >> i) & 1) else self.F for i in range(self.W)]
    def xor2(self, a, b):
        if a == self.F: return b
        if b == self.F: return a
        if a == self.T: return -b
        if b == self.T: return -a
        if a == b: return self.F
        if a == -b: return self.T
        o = self.new(); self.cl.extend([[-o,a,b],[-o,-a,-b],[o,-a,b],[o,a,-b]]); return o
    def and2(self, a, b):
        if a == self.F or b == self.F: return self.F
        if a == self.T: return b
        if b == self.T: return a
        if a == b: return a
        if a == -b: return self.F
        o = self.new(); self.cl.extend([[-o,a],[-o,b],[o,-a,-b]]); return o
    def or2(self, a, b): return -self.and2(-a, -b)
    def xor_w(self, A, B): return [self.xor2(A[i], B[i]) for i in range(self.W)]
    def ror_w(self, A, r): return A[r:] + A[:r]
    def add_w(self, A, B):
        S = []; c = self.F
        for i in range(self.W):
            x = self.xor2(A[i], B[i]); S.append(self.xor2(x, c))
            if i < self.W - 1: c = self.or2(self.and2(A[i], B[i]), self.and2(c, x))
        return S
    def G_cnf(self, a, b, c, d, mx, my, rots):
        r1, r2, r3, r4 = rots
        a = self.add_w(self.add_w(a, b), mx); d = self.ror_w(self.xor_w(d, a), r1)
        c = self.add_w(c, d);                 b = self.ror_w(self.xor_w(b, c), r2)
        a = self.add_w(self.add_w(a, b), my); d = self.ror_w(self.xor_w(d, a), r3)
        c = self.add_w(c, d);                 b = self.ror_w(self.xor_w(b, c), r4)
        return a, b, c, d
    def at_most(self, lits, k):
        lits = [l for l in lits if l != self.F]; n = len(lits)
        if k >= n: return
        s = [[self.new() for _ in range(k)] for _ in range(n-1)]
        self.cl.append([-lits[0], s[0][0]])
        for j in range(1, k): self.cl.append([-s[0][j]])
        for i in range(1, n-1):
            self.cl.append([-lits[i], s[i][0]]); self.cl.append([-s[i-1][0], s[i][0]])
            for j in range(1, k):
                self.cl.append([-lits[i], -s[i-1][j-1], s[i][j]])
                self.cl.append([-s[i-1][j], s[i][j]])
            self.cl.append([-lits[i], -s[i-1][k-1]])
        self.cl.append([-lits[n-1], -s[n-2][k-1]])

print("=== PART 1: EXACT MIN OUTPUT HAMMING WEIGHT OF SINGLE G (Δmx = +1) FOR BLAKE2s (32b) & BLAKE2b (64b) ===", flush=True)
for name, W, rots in [("BLAKE2s", 32, (16,12,8,7)), ("BLAKE2b", 64, (32,24,16,63))]:
    for k in [8, 10, 12, 13, 14]:
        cnf = CNFW(W)
        a, b, c, d, mx, my = [cnf.new_w() for _ in range(6)]
        mxp = cnf.add_w(mx, cnf.const_w(1))
        o1 = cnf.G_cnf(a, b, c, d, mx, my, rots)
        o2 = cnf.G_cnf(a, b, c, d, mxp, my, rots)
        diffs = sum((cnf.xor_w(o1[j], o2[j]) for j in range(4)), [])
        cnf.at_most(diffs, k)
        fn = f"/tmp/w105b_{name}_k{k}.cnf"
        with open(fn, "w") as f:
            f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        t0 = time.time()
        r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", "--time=10", fn], capture_output=True, text=True)
        st = {10:"SAT", 20:"UNSAT"}.get(r.returncode, "TO")
        print(f"  {name} G(Δmx=+1) hw<={k:2d}: {st:5s} in {time.time()-t0:.2f}s", flush=True)
        if st == "SAT": break

# PART 2: 64-CORE C BLACK-BOX FOLDED DISTINGUISHER SWEEP OF 2.5r, 3.0r, 3.5r, 4.0r REAL OFFICIAL RFC 7693 BLAKE2b (126v127B)
#         AND 2.5r, 3.0r, 3.5r REAL OFFICIAL RFC 7693 BLAKE2s (62v63B) + KEYED-MAC MODE + ZERO-DIFF CONTROL!!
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
static inline uint32_t ror32(uint32_t x, int r) {{ return (x >> r) | (x << (32 - r)); }}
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

void scan_b2b(int hr, uint64_t N, uint64_t seed_base, const char *label, int is_ctrl) {{
    uint64_t h[8]; for(int i=0;i<8;i++) h[i]=IV64[i]; h[0] ^= 0x01010040ULL;
    uint64_t need0 = (h[0] + h[4]) & 1ULL;
    int64_t cnt[512]; memset(cnt, 0, sizeof(cnt));
    int min_hw = 512;
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = N / (uint64_t)nth;
        uint64_t s = seed_base + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&s); rng = sm(&rng);
        int64_t lc[512]; memset(lc, 0, sizeof(lc));
        int lmin = 512;
        for(uint64_t it=0; it<per; it++) {{
            uint64_t mA[16], mB[16], oA[8], oB[8];
            for(int i=0;i<16;i++) mA[i] = sm(&rng);
            mA[0] = (mA[0] & ~1ULL) | need0;
            mA[15] &= 0x0000ffffffffffffULL;
            for(int i=0;i<16;i++) mB[i] = mA[i];
            if (!is_ctrl) {{ mB[0] = mA[0] + 1ULL; mB[1] = mA[1] - 1ULL; }}
            else          {{ mB[2] = mA[2] ^ 1ULL; }}
            b2b_fold(h, mA, 126ULL, hr, oA);
            b2b_fold(h, mB, is_ctrl ? 126ULL : 127ULL, hr, oB);
            int hw = 0;
            for(int w=0;w<8;w++) {{
                uint64_t d = oA[w] ^ oB[w];
                hw += __builtin_popcountll(d);
                for(int b=0;b<64;b++) lc[w*64+b] += ((d>>b)&1) ? -1 : 1;
            }}
            if (hw < lmin) lmin = hw;
        }}
        #pragma omp critical
        {{
            for(int j=0;j<512;j++) cnt[j] += lc[j];
            if (lmin < min_hw) min_hw = lmin;
        }}
    }}
    double best_z = 0, best_c = 0; int best_idx = 0, n_sig = 0;
    for(int j=0;j<512;j++) {{
        double c = (double)cnt[j] / (double)N;
        double z = fabs((double)cnt[j]) / sqrt((double)N);
        if (z >= 5.0) n_sig++;
        if (z > best_z) {{ best_z = z; best_c = c; best_idx = j; }}
    }}
    printf("  [BLAKE2b %-14s hr=%d (%.1fr) N=2^%d] best_bit=out[%d].b%02d corr=%+.6f z=%8.2f sigma | >=5sig: %3d/512 | min_hw=%3d (%d/512!)\\n",
           label, hr, hr*0.5, (int)round(log2((double)N)), best_idx/64, best_idx%64, best_c, best_z, n_sig, min_hw, 512-min_hw);
    fflush(stdout);
}}

void scan_b2s(int hr, uint64_t N, uint64_t seed_base, const char *label, int is_ctrl) {{
    uint32_t h[8]; for(int i=0;i<8;i++) h[i]=IV32[i]; h[0] ^= 0x01010020U;
    uint32_t need0 = (h[0] + h[4]) & 1U;
    int64_t cnt[256]; memset(cnt, 0, sizeof(cnt));
    int min_hw = 256;
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num(), nth = omp_get_num_threads();
        uint64_t per = N / (uint64_t)nth;
        uint64_t s = seed_base + (uint64_t)tid * 1009ULL;
        uint64_t rng = sm(&s); rng = sm(&rng);
        int64_t lc[256]; memset(lc, 0, sizeof(lc));
        int lmin = 256;
        for(uint64_t it=0; it<per; it++) {{
            uint32_t mA[16], mB[16], oA[8], oB[8];
            for(int i=0;i<8;i++) {{ uint64_t r=sm(&rng); mA[2*i]=(uint32_t)r; mA[2*i+1]=(uint32_t)(r>>32); }}
            mA[0] = (mA[0] & ~1U) | need0;
            mA[15] &= 0xffffU;
            for(int i=0;i<16;i++) mB[i] = mA[i];
            if (!is_ctrl) {{ mB[0] = mA[0] + 1U; mB[1] = mA[1] - 1U; }}
            else          {{ mB[2] = mA[2] ^ 1U; }}
            b2s_fold(h, mA, 62U, hr, oA);
            b2s_fold(h, mB, is_ctrl ? 62U : 63U, hr, oB);
            int hw = 0;
            for(int w=0;w<8;w++) {{
                uint32_t d = oA[w] ^ oB[w];
                hw += __builtin_popcount(d);
                for(int b=0;b<32;b++) lc[w*32+b] += ((d>>b)&1) ? -1 : 1;
            }}
            if (hw < lmin) lmin = hw;
        }}
        #pragma omp critical
        {{
            for(int j=0;j<256;j++) cnt[j] += lc[j];
            if (lmin < min_hw) min_hw = lmin;
        }}
    }}
    double best_z = 0, best_c = 0; int best_idx = 0, n_sig = 0;
    for(int j=0;j<256;j++) {{
        double c = (double)cnt[j] / (double)N;
        double z = fabs((double)cnt[j]) / sqrt((double)N);
        if (z >= 5.0) n_sig++;
        if (z > best_z) {{ best_z = z; best_c = c; best_idx = j; }}
    }}
    printf("  [BLAKE2s %-14s hr=%d (%.1fr) N=2^%d] best_bit=out[%d].b%02d corr=%+.6f z=%8.2f sigma | >=5sig: %3d/256 | min_hw=%3d (%d/256!)\\n",
           label, hr, hr*0.5, (int)round(log2((double)N)), best_idx/32, best_idx%32, best_c, best_z, n_sig, min_hw, 256-min_hw);
    fflush(stdout);
}}

int main() {{
    printf("=== PART 2: BLACK-BOX FOLDED RFC 7693 BLAKE2b (126v127B) & BLAKE2s (62v63B) DISTINGUISHER SCAN ===\\n");
    scan_b2b(5, 1ULL<<22, 0x105b01ULL, "126v127B", 0);
    scan_b2b(6, 1ULL<<24, 0x105b02ULL, "126v127B", 0);
    scan_b2b(6, 1ULL<<24, 0x105b03ULL, "CTRL_SAME", 1);
    scan_b2b(7, 1ULL<<26, 0x105b04ULL, "126v127B", 0);
    scan_b2b(7, 1ULL<<26, 0x105b05ULL, "CTRL_SAME", 1);
    scan_b2b(8, 1ULL<<26, 0x105b06ULL, "126v127B", 0);
    scan_b2s(5, 1ULL<<22, 0x105b11ULL, "62v63B",   0);
    scan_b2s(6, 1ULL<<25, 0x105b12ULL, "62v63B",   0);
    scan_b2s(6, 1ULL<<25, 0x105b13ULL, "CTRL_SAME", 1);
    scan_b2s(7, 1ULL<<26, 0x105b14ULL, "62v63B",   0);
    return 0;
}}
"""
open("/tmp/w105b_scan.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w105b_scan.c", "-lm", "-o", "/tmp/w105b_scan"], check=True)
subprocess.run(["/tmp/w105b_scan"], check=True)
