import time, json, math, subprocess
import sha2_domino_solver as sds
M32 = sds.M32

# Check what S0Solver32 needs for our W[3..11] 24-step SHA-256 domino!
# Recall exact W[3..11] 24-step domino conditions (dW[16..23]==0):
#   W[0..2], W[9..10], W[12..15] identical -> dW[16]=0, dW[17]=0, dW[25]=0 AUTOMATICALLY!
#   dW[18] = d_s0(W[3]) + dW[2] = 0  -> Wait: dW[18] = d_s1(W[16]) + dW[11] + d_s0(W[3]) + dW[2] = dW[11] + d_s0(W[3]) = 0!
#   So d_s0(W[3]) == -dW[11] == +D3!!  THAT'S THE S0 FIXED POINT: s0(w3 + D3) - s0(w3) == +D3 (or -D3)!
#   WAIT A SECOND!! Let's verify exact sign from SHA256_24_M1 / M2!
m1, m2 = sds.SHA256_24_M1, sds.SHA256_24_M2
D3 = (m1[3] - m2[3]) & M32
print(f"Existing 24-step SHA-256: D3 = 0x{D3:08x}, dW[11] = 0x{(m1[11]-m2[11])&M32:08x}, s0(m1[3])-s0(m2[3]) = 0x{(sds.s0_32(m1[3])-sds.s0_32(m2[3]))&M32:08x}")
# Check ALL 7 nonzero steps t=3..8,11!
#   dW[18] = dW[11] + d_s0(W[3]) = 0  => d_s0(W[3]) = D3! (Exact s0 fixed point: s0(w+D) - s0(w) = D!)
#   Wait: earlier we PROVED in Lean 4 (sha256_s0_fixed_point_no_tz_ge_18) that NO s0 fixed point has tz >= 18!
#   SO D3 CANNOT BE 0x80000000 (tz=31 >= 18)! THAT'S WHY OUR LEAN 4 THEOREM MATTERS SO MUCH!!
#   NOW CHECK: WHAT IS THE *SMALLEST-WEIGHT* `dW[8]` (`= dW[24]`) POSSIBLE AMONG ALL `24`-STEP `SHA-256` DOMINO COLLISIONS?!
#   AND WAIT A SECOND: CAN `dW[8]` BE `0x80000000` EVEN WHEN `D3` HAS `tz <= 17`?!
#   LOOK AT STEP 8 AGAIN:
#     dW[8] = -(Δe[5] + ΔCh(e[8], e[7], e[6])) = ΔT2[4] - ΔCh(e[8], e[7], e[6])!
#     `ΔT2[4] = ΔΣ_0(a[4]) + ΔMaj(a[4], b[4], c[4])` ONLY DEPENDS ON `(a[4], D3, b[4], c[4])`!
#     `Δe[6] = -ΔMaj(a[5], a[4], b[4])` AND `Δe[7] = -ΔMaj(a[6], a[5], a[4])`!
#     AND LOOK AT `a[4]`: `a[4]` IS COMPLETELY FREE VIA `W[3]` (Wait: `W[3]` fixes `a[4] = t1[3] + t2[3]`, which shifts freely with `W[0..2]`!!)!
#     EVEN BETTER: FOR ANY FIXED `D3` (ANY `s0` FIXED POINT WITH `tz(D3) <= 17` — E.G. `hw(D3) == 2` OR `3`!!),
#     LET'S FIRST ENUMERATE ALL LOW-WEIGHT `s0_32` FIXED POINTS (`hw(D3) <= 4`) AND CHECK THE MINIMUM `NAF(ΔT2[4])`!!

# 1. Enumerate ALL low-weight s0_32 fixed points (hw(D3) <= 4, or NAF(D3) <= 3)!
# Wait: for a fixed point s0(w + D) - s0(w) == D, we need at least a valid XOR diff X compatible with D & s0(X) compatible with D!
# Remember: when D has no adjacent carries (e.g. w & D == 0), s0(w+D) - s0(w) = s0(w ^ D) - s0(w).
# Even better: check our exact wave93/95 s0 fixed points OR scan all hw(D) <= 3 (5488 candidates) in 0.5s with S0Solver32!
t0 = time.time()
fps = []
# Check all 1-bit (32), 2-bit (496), and 3-bit (4960) unsigned D3 + signed ±2^a ± 2^b!
cands = set()
for a in range(18): # tz(D3) <= 17 by our Lean 4 theorem!
    cands.add(1 << a)
    cands.add((- (1 << a)) & M32)
    for b in range(a+1, 32):
        for sa in (1, -1):
            for sb in (1, -1):
                cands.add((sa*(1<<a) + sb*(1<<b)) & M32)
print(f"Scanning {len(cands)} NAF<=2 D3 candidates for exact s0_32 fixed points...", flush=True)
for D in sorted(cands):
    if D == 0: continue
    sols = sds.solve_s0_32_carry_gf2(D, D, max_sols=2, max_nodes=4000)
    if sols:
        fps.append((D, sols[0]))
print(f"  Found {len(fps)} exact NAF<=2 s0_32 fixed points in {time.time()-t0:.2f}s! First 10: {[(hex(d), hex(w)) for d,w in fps[:10]]}", flush=True)

# 2. If NAF<=2 is empty (check!), also scan NAF==3 with tz<=17 (just sample or check D3 = -0x02880100 etc.) AND
#    check existing wave93 SHA-256 24-step witnesses on disk!
import glob
for fn in sorted(glob.glob("wave93*.py") + glob.glob("wave94*.py")):
    print("  disk script:", fn)

# 3. ALSO TEST RIGHT NOW IN C (2 seconds!): What is the EXACT 34/64 (53.1%!) & 35/64 (54.7%!) bias of SHA-256
#    for dW[24] = 0x80000000 (NAF=1), 2-bit, 3-bit, 4-bit, 5-bit dW[24] (with dW[25]=dW[26]=0)?!
c_ora = f"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <omp.h>
static const uint32_t IV[8] = {{{','.join(f'0x{v:08x}U' for v in sds.H0_32)}}};
static const uint32_t K[64] = {{{','.join(f'0x{v:08x}U' for v in sds.K32)}}};
static inline uint32_t ror32(uint32_t x, int r) {{ return (x>>r)|(x<<(32-r)); }}
static inline uint32_t S0(uint32_t x) {{ return ror32(x,2)^ror32(x,13)^ror32(x,22); }}
static inline uint32_t S1(uint32_t x) {{ return ror32(x,6)^ror32(x,11)^ror32(x,25); }}
static inline uint64_t sm(uint64_t *x) {{
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static inline void step1(uint32_t s[8], uint32_t w, uint32_t k) {{
    uint32_t t1 = s[7] + S1(s[4]) + ((s[4]&s[5])^((~s[4])&s[6])) + k + w;
    uint32_t t2 = S0(s[0]) + ((s[0]&s[1])^(s[0]&s[2])^(s[1]&s[2]));
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1;
    s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}}
void test_dw24(uint32_t dw24, const char *lbl) {{
    uint64_t N = 1ULL << 20;
    int64_t c27[32], c28[32]; memset(c27,0,sizeof(c27)); memset(c28,0,sizeof(c28));
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num();
        uint64_t rng = 7777ULL + (uint64_t)tid * 1009ULL + dw24;
        rng = sm(&rng); rng = sm(&rng);
        int64_t l27[32], l28[32]; memset(l27,0,sizeof(l27)); memset(l28,0,sizeof(l28));
        uint64_t per = N / (uint64_t)omp_get_num_threads();
        for(uint64_t it=0; it<per; it++) {{
            uint32_t sA[8], sB[8];
            for(int i=0;i<8;i++) sA[i] = sB[i] = (uint32_t)sm(&rng);
            uint32_t w24=(uint32_t)sm(&rng), w25=(uint32_t)sm(&rng), w26=(uint32_t)sm(&rng), w27=(uint32_t)sm(&rng);
            // Step 24 (dW=dw24), 25 (dW=0), 26 (dW=0), 27 (dW=0 -> a[27] after step 26 = R=34 peel!)
            step1(sA, w24, K[24]);        step1(sB, w24 + dw24, K[24]);
            step1(sA, w25, K[25]);        step1(sB, w25, K[25]);
            step1(sA, w26, K[26]);        step1(sB, w26, K[26]);
            uint32_t d27 = sA[0] ^ sB[0]; // a[27] == peel_a_m7(H_34)!!
            for(int b=0;b<32;b++) l27[b] += ((d27>>b)&1U) ? -1 : 1;
            step1(sA, w27, K[27]);        step1(sB, w27, K[27]);
            uint32_t d28 = sA[0] ^ sB[0]; // a[28] == peel_a_m7(H_35)!!
            for(int b=0;b<32;b++) l28[b] += ((d28>>b)&1U) ? -1 : 1;
        }}
        #pragma omp critical
        for(int b=0;b<32;b++) {{ c27[b]+=l27[b]; c28[b]+=l28[b]; }}
    }}
    double z27=0,b27c=0,z28=0,b28c=0; int i27=0,i28=0;
    for(int b=0;b<32;b++) {{
        double z=fabs((double)c27[b])/sqrt((double)N); if(z>z27){{z27=z; b27c=(double)c27[b]/(double)N; i27=b;}}
        z=fabs((double)c28[b])/sqrt((double)N); if(z>z28){{z28=z; b28c=(double)c28[b]/(double)N; i28=b;}}
    }}
    printf("  [ORACLE %-18s dw24=0x%08x] 34/64(a27): b%02d=%+.5f(%.1fs) | 35/64(a28): b%02d=%+.5f(%.1fs)\\n",
           lbl, dw24, i27, b27c, z27, i28, b28c, z28);
}}
int main() {{
    test_dw24(0x80000000U, "1-bit MSB");
    test_dw24(0x00000001U, "1-bit LSB");
    test_dw24(0x80000001U, "2-bit MSB+LSB");
    test_dw24(0x20040200U, "3-bit S0(MSB)");
    test_dw24(0x02880100U, "4-bit D3_cur");
    test_dw24(0x000000ffU, "8-bit low");
    return 0;
}}
"""
open("/tmp/w111c_ora.c", "w").write(c_ora)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w111c_ora.c", "-lm", "-o", "/tmp/w111c_ora"], check=True)
print("\n=== ORACLE CHECK: EXACT 34/64 (53.1%) & 35/64 (54.7%) THRESHOLD vs dW[24] ===", flush=True)
print(subprocess.check_output(["/tmp/w111c_ora"], text=True), flush=True)
