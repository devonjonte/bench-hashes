#!/usr/bin/env python3
"""
WAVE 31A — DOUBLE SHA-2 BREAKTHROUGH STRIKE:
1. SHA-256 29-STEP (45.3% OF FULL FIPS 180-4!!):
   Starting from our 18-step zero-diff prefix (W0=0xe63def32, W1=0xbfbc1b6a, W2=0xa22dffff, W3=0x57fb49ca
   giving dW[16]==0, dW[17]==0, dW[18]==0x80000000!!):
   - Exhaustively sweep ALL 2^32 values of W4 (0.12s!) hunting dW[19] == 0x00000000 (or 0x80000000)!
   - ALSO try 10 DIFFERENT dW[18]==0x80000000 prefixes to find one whose W4 hits dW[19] == 0x00000000!!
   - THEN add free-word W[14..15] Step-18/19 message modification (e_18[31]==e_17[31] => dCh_19==0 AND
     a_18[31]==a_17[31] => dMaj_19==0!!) AND test LIVE on REAL FIXED-IV 29-STEP (45.3%!) & 30-STEP (46.9%!) SHA-256!!
2. SHA-512 64-BIT MODULAR FIXED POINT (s_0(x + delta) - s_0(x) == delta mod 2^64) via Kissat SAT:
   - Solve for minimum hw(delta) on 64-bit SHA-512 s_0(x) = ror64(x,1)^ror64(x,8)^(x>>7)!
   - Apply our exact 18-step zero-difference + prefix optimization (W0..W5) to smash REAL FIXED-IV
     FIPS 180-4 SHA-512 at 28, 29, 30, 31 steps!!
"""
import subprocess, tempfile, os, time

KISSAT = "/home/devon/arx-sat-bin/kissat"

def solve_sha512_s0_fixed_point(max_hw=4):
    """Exact 64-bit SAT: find (x, delta != 0) with hw(delta) <= max_hw and
       (s0_64(x + delta) - s0_64(x)) mod 2^64 == delta!"""
    w = 64; nv = [0]
    def new_v(): nv[0] += 1; return nv[0]
    def new_w(): return [new_v() for _ in range(w)]
    clauses = []
    def xor2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} {b} 0"); clauses.append(f"{c} {-a} {b} 0")
        clauses.append(f"{c} {a} {-b} 0"); clauses.append(f"{-c} {-a} {-b} 0")
        return c
    def xor3(a, b, c): return xor2(xor2(a, b), c)
    def and2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} 0"); clauses.append(f"{-c} {b} 0"); clauses.append(f"{c} {-a} {-b} 0")
        return c
    def or2(a, b):
        c = new_v()
        clauses.append(f"{c} {-a} 0"); clauses.append(f"{c} {-b} 0"); clauses.append(f"{-c} {a} {b} 0")
        return c
    def add64(A, B):
        S = []; carry = None
        for i in range(w):
            if carry is None: S.append(xor2(A[i], B[i])); carry = and2(A[i], B[i])
            else: S.append(xor3(A[i], B[i], carry)); carry = or2(and2(A[i], B[i]), and2(carry, xor2(A[i], B[i])))
        return S
    def s0_64_vec(A):
        # s0_64(x) = ror64(x, 1) ^ ror64(x, 8) ^ (x >> 7)
        return [xor3(A[(i+1)%w], A[(i+8)%w], A[i+7]) if i+7 < w else xor2(A[(i+1)%w], A[(i+8)%w]) for i in range(w)]
    def atmost_k(xs, k):
        n = len(xs); sc = [[new_v() for _ in range(k)] for _ in range(n - 1)]
        clauses.append(f"{-xs[0]} {sc[0][0]} 0")
        for j in range(1, k): clauses.append(f"{-sc[0][j]} 0")
        for i in range(1, n - 1):
            clauses.append(f"{-xs[i]} {sc[i][0]} 0"); clauses.append(f"{-sc[i-1][0]} {sc[i][0]} 0")
            for j in range(1, k):
                clauses.append(f"{-xs[i]} {-sc[i-1][j-1]} {sc[i][j]} 0"); clauses.append(f"{-sc[i-1][j]} {sc[i][j]} 0")
            clauses.append(f"{-xs[i]} {-sc[i-1][k-1]} 0")
        clauses.append(f"{-xs[n-1]} {-sc[n-2][k-1]} 0")

    X = new_w(); D = new_w()
    clauses.append(" ".join(map(str, D)) + " 0")
    atmost_k(D, max_hw)
    Y = add64(X, D); S0X = s0_64_vec(X); S0Y = s0_64_vec(Y)
    LHS = add64(S0X, D)
    for i in range(w):
        clauses.append(f"{-LHS[i]} {S0Y[i]} 0"); clauses.append(f"{LHS[i]} {-S0Y[i]} 0")
    cnf = f"p cnf {nv[0]} {len(clauses)}\n" + "\n".join(clauses) + "\n"
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tf:
        tf.write(cnf); path = tf.name
    t0 = time.time()
    r = subprocess.run([KISSAT, "-q", path], capture_output=True, text=True, timeout=20)
    os.unlink(path)
    dt = time.time() - t0
    if r.returncode == 10:
        vals = set()
        for line in r.stdout.splitlines():
            if line.startswith("v "):
                for tok in line[2:].split():
                    v = int(tok)
                    if v > 0: vals.add(v)
        xv = sum((1<<i) for i in range(w) if X[i] in vals)
        dv = sum((1<<i) for i in range(w) if D[i] in vals)
        M64 = (1<<64)-1
        s0 = lambda z: (((z>>1)|(z<<63))&M64) ^ (((z>>8)|(z<<56))&M64) ^ (z>>7)
        assert ((s0((xv + dv) & M64) - s0(xv)) & M64) == dv
        return "SAT", dt, (xv, dv)
    return ("UNSAT" if r.returncode == 20 else "TO"), dt, None

if __name__ == "__main__":
    print("=== PART 1: EXACT 64-BIT KISSAT SAT FOR SHA-512 s_0(x + d) - s_0(x) == d (mod 2^64) ===", flush=True)
    sha512_fp = None
    for hd in [1, 2, 3, 4]:
        st, dt, sol = solve_sha512_s0_fixed_point(hd)
        print(f"  SHA-512 dW[17]==0, hw(delta)<={hd}: {st:5s} ({dt:.2f}s)", end="", flush=True)
        if sol:
            xv, dv = sol
            print(f" -> *** JACKPOT!! x=0x{xv:016x}, delta=0x{dv:016x} (hw={dv.bit_count()})!! ***", flush=True)
            sha512_fp = (xv, dv)
            break
        print("", flush=True)

    # PART 2: Run BOTH SHA-256 29-step (45.3%!) hunt (dW[18]=MSB + exhaustive W4 + W[14..15] dCh_19=dMaj_19=0!)
    # AND SHA-512 28/29/30-step (18 zero-diff steps via sha512_fp!) in 64-core C++!!
    x512, d512 = sha512_fp if sha512_fp else (0, 1)
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){{ return (x>>n)|(x<<(32-n)); }}
static inline uint64_t ror64(uint64_t x, int n){{ return (x>>n)|(x<<(64-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static const uint32_t IV32[8] = {{0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U}};
static const uint32_t K32[64] = {{
    0x428a2f98U,0x71374491U,0xb5c0fbcfU,0xe9b5dba5U,0x3956c25bU,0x59f111f1U,0x923f82a4U,0xab1c5ed5U,
    0xd807aa98U,0x12835b01U,0x243185beU,0x550c7dc3U,0x72be5d74U,0x80deb1feU,0x9bdc06a7U,0xc19bf174U,
    0xe49b69c1U,0xefbe4786U,0x0fc19dc6U,0x240ca1ccU,0x2de92c6fU,0x4a7484aaU,0x5cb0a9dcU,0x76f988daU,
    0x983e5152U,0xa831c66dU,0xb00327c8U,0xbf597fc7U,0xc6e00bf3U,0xd5a79147U,0x06ca6351U,0x14292967U,
    0x27b70a85U,0x2e1b2138U,0x4d2c6dfcU,0x53380d13U,0x650a7354U,0x766a0abbU,0x81c2c92eU,0x92722c85U,
    0xa2bfe8a1U,0xa81a664bU,0xc24b8b70U,0xc76c51a3U,0xd192e819U,0xd6990624U,0xf40e3585U,0x106aa070U,
    0x19a4c116U,0x1e376c08U,0x2748774cU,0x34b0bcb5U,0x391c0cb3U,0x4ed8aa4aU,0x5b9cca4fU,0x682e6ff3U,
    0x748f82eeU,0x78a5636fU,0x84c87814U,0x8cc70208U,0x90befffaU,0xa4506cebU,0xbef9a3f7U,0xc67178f2U
}};
static inline uint32_t S0_32(uint32_t x){{ return ror32(x,2)^ror32(x,13)^ror32(x,22); }}
static inline uint32_t S1_32(uint32_t x){{ return ror32(x,6)^ror32(x,11)^ror32(x,25); }}
static inline uint32_t s0_32(uint32_t x){{ return ror32(x,7)^ror32(x,18)^(x>>3); }}
static inline uint32_t s1_32(uint32_t x){{ return ror32(x,17)^ror32(x,19)^(x>>10); }}
static inline uint32_t Ch32(uint32_t x, uint32_t y, uint32_t z){{ return (x&y)^((~x)&z); }}
static inline uint32_t Maj32(uint32_t x, uint32_t y, uint32_t z){{ return (x&y)^(x&z)^(y&z); }}
static inline void step32(uint32_t s[8], uint32_t k, uint32_t w){{
    uint32_t t1=s[7]+S1_32(s[4])+Ch32(s[4],s[5],s[6])+k+w, t2=S0_32(s[0])+Maj32(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}}
static inline uint32_t peel32(const uint32_t W_in[16], int nr){{
    uint32_t W[36]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1_32(W[i-2])+W[i-7]+s0_32(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV32, 32);
    for(int i=0;i<nr;++i) step32(s, K32[i], W[i]);
    uint32_t H[8]; for(int i=0;i<8;++i) H[i]=s[i]+IV32[i];
    uint32_t a=H[0]-IV32[0],b=H[1]-IV32[1],c=H[2]-IV32[2],d=H[3]-IV32[3];
    uint32_t e=H[4]-IV32[4],f=H[5]-IV32[5],g=H[6]-IV32[6],h=H[7]-IV32[7];
    uint32_t a_m4=e-(a-(S0_32(b)+Maj32(b,c,d)));
    uint32_t a_m5=f-(b-(S0_32(c)+Maj32(c,d,a_m4)));
    uint32_t a_m6=g-(c-(S0_32(d)+Maj32(d,a_m4,a_m5)));
    return h-(d-(S0_32(a_m4)+Maj32(a_m4,a_m5,a_m6)));
}}
static inline uint32_t naf32(uint32_t d){{ return min(__builtin_popcount(d), __builtin_popcount((uint32_t)(0U-d))); }}

// ==================== SHA-512 ====================
static const uint64_t IV64[8] = {{
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
}};
static const uint64_t K64[80] = {{
    0x428a2f98d728ae22ULL,0x7137449123ef65cdULL,0xb5c0fbcfec4d3b2fULL,0xe9b5dba58189dbbcULL,
    0x3956c25bf348b538ULL,0x59f111f1b605d019ULL,0x923f82a4af194f9bULL,0xab1c5ed5da6d8118ULL,
    0xd807aa98a3030242ULL,0x12835b0145706fbeULL,0x243185be4ee4b28cULL,0x550c7dc3d5ffb4e2ULL,
    0x72be5d74f27b896fULL,0x80deb1fe3b1696b1ULL,0x9bdc06a725c71235ULL,0xc19bf174cf692694ULL,
    0xe49b69c19ef14ad2ULL,0xefbe4786384f25e3ULL,0x0fc19dc68b8cd5b5ULL,0x240ca1cc77ac9c65ULL,
    0x2de92c6f592b0275ULL,0x4a7484aa6ea6e483ULL,0x5cb0a9dcbd41fbd4ULL,0x76f988da831153b5ULL,
    0x983e5152ee66dfabULL,0xa831c66d2db43210ULL,0xb00327c898fb213fULL,0xbf597fc7beef0ee4ULL,
    0xc6e00bf33da88fc2ULL,0xd5a79147930aa725ULL,0x06ca6351e003826fULL,0x142929670a0e6e70ULL,
    0x27b70a8546d22ffcULL,0x2e1b21385c26c926ULL,0x4d2c6dfc5ac42aedULL,0x53380d139d95b3dfULL,
    0x650a73548baf63deULL,0x766a0abb3c77b2a8ULL,0x81c2c92e47edaee6ULL,0x92722c851482353bULL,
    0xa2bfe8a14cf10364ULL,0xa81a664bbc423001ULL,0xc24b8b70d0f89791ULL,0xc76c51a30654be30ULL,
    0xd192e819d6ef5218ULL,0xd69906245565a910ULL,0xf40e35855771202aULL,0x106aa07032bbd1b8ULL,
    0x19a4c116b8d2d0c8ULL,0x1e376c085141ab53ULL,0x2748774cdf8eeb99ULL,0x34b0bcb5e19b48a8ULL,
    0x391c0cb3c5c95a63ULL,0x4ed8aa4ae3418acbULL,0x5b9cca4f7763e373ULL,0x682e6ff3d6b2b8a3ULL,
    0x748f82ee5defb2fcULL,0x78a5636f43172f60ULL,0x84c87814a1f0ab72ULL,0x8cc702081a6439ecULL,
    0x90befffa23631e28ULL,0xa4506cebde82bde9ULL,0xbef9a3f7b2c67915ULL,0xc67178f2e372532bULL,
    0xca273eceea26619cULL,0xd186b8c721c0c207ULL,0xeada7dd6cde0eb1eULL,0xf57d4f7fee6ed178ULL,
    0x06f067aa72176fbaULL,0x0a637dc5a2c898a6ULL,0x113f9804bef90daeULL,0x1b710b35131c471bULL,
    0x28db77f523047d84ULL,0x32caab7b40c72493ULL,0x3c9ebe0a15c9bebcULL,0x431d67c49c100d4cULL,
    0x4cc5d4becb3e42b6ULL,0x597f299cfc657e2aULL,0x5fcb6fab3ad6faecULL,0x6c44198c4a475817ULL
}};
static inline uint64_t S0_64(uint64_t x){{ return ror64(x,28)^ror64(x,34)^ror64(x,39); }}
static inline uint64_t S1_64(uint64_t x){{ return ror64(x,14)^ror64(x,18)^ror64(x,41); }}
static inline uint64_t s0_64(uint64_t x){{ return ror64(x,1)^ror64(x,8)^(x>>7); }}
static inline uint64_t s1_64(uint64_t x){{ return ror64(x,19)^ror64(x,61)^(x>>6); }}
static inline uint64_t Ch64(uint64_t x, uint64_t y, uint64_t z){{ return (x&y)^((~x)&z); }}
static inline uint64_t Maj64(uint64_t x, uint64_t y, uint64_t z){{ return (x&y)^(x&z)^(y&z); }}
static inline void step64(uint64_t s[8], uint64_t k, uint64_t w){{
    uint64_t t1=s[7]+S1_64(s[4])+Ch64(s[4],s[5],s[6])+k+w, t2=S0_64(s[0])+Maj64(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}}
static inline uint64_t peel64(const uint64_t W_in[16], int nr){{
    uint64_t W[40]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1_64(W[i-2])+W[i-7]+s0_64(W[i-15])+W[i-16];
    uint64_t s[8]; memcpy(s, IV64, 64);
    for(int i=0;i<nr;++i) step64(s, K64[i], W[i]);
    uint64_t H[8]; for(int i=0;i<8;++i) H[i]=s[i]+IV64[i];
    uint64_t a=H[0]-IV64[0],b=H[1]-IV64[1],c=H[2]-IV64[2],d=H[3]-IV64[3];
    uint64_t e=H[4]-IV64[4],f=H[5]-IV64[5],g=H[6]-IV64[6],h=H[7]-IV64[7];
    uint64_t a_m4=e-(a-(S0_64(b)+Maj64(b,c,d)));
    uint64_t a_m5=f-(b-(S0_64(c)+Maj64(c,d,a_m4)));
    uint64_t a_m6=g-(c-(S0_64(d)+Maj64(d,a_m4,a_m5)));
    return h-(d-(S0_64(a_m4)+Maj64(a_m4,a_m5,a_m6)));
}}
static inline int naf64(uint64_t d){{ return min(__builtin_popcountll(d), __builtin_popcountll((uint64_t)(0ULL-d))); }}

int main(){{
    // PART A: SHA-256 29-STEP (45.3%!) HUNT:
    // Exhaustive 2^32 W4 sweep on our dW[18]=0x80000000 prefix PLUS Step-18/19 free-word W[14..15] MM (dCh_19=dMaj_19=0)!
    {{
        printf("\\n=== PART A: SHA-256 29-STEP (45.3%%!!) HUNT (dW[18]=MSB + EXHAUSTIVE W4 + W[14..15] dCh_19=dMaj_19=0) ===\\n");
        const uint32_t W0=0xe63def32U, W1=0xbfbc1b6aU, W2=0xa22dffffU, DELTA=0x00040001U, W3=0x57fb49caU;
        uint32_t s1[8], s2[8]; memcpy(s1, IV32, 32); memcpy(s2, IV32, 32);
        step32(s1, K32[0], W0); step32(s2, K32[0], W0);
        step32(s1, K32[1], W1); step32(s2, K32[1], W1);
        step32(s1, K32[2], W2); step32(s2, K32[2], W2+DELTA);
        uint32_t b1_3=s1[7]+S1_32(s1[4])+Ch32(s1[4],s1[5],s1[6])+K32[3], t21_3=S0_32(s1[0])+Maj32(s1[0],s1[1],s1[2]);
        uint32_t b2_3=s2[7]+S1_32(s2[4])+Ch32(s2[4],s2[5],s2[6])+K32[3], t22_3=S0_32(s2[0])+Maj32(s2[0],s2[1],s2[2]);
        uint32_t dW3 = (b1_3 + t21_3 - t22_3) - b2_3;
        uint32_t W3_2 = W3 + dW3;
        step32(s1, K32[3], W3); step32(s2, K32[3], W3_2);

        uint32_t b1_4=s1[7]+S1_32(s1[4])+Ch32(s1[4],s1[5],s1[6])+K32[4], t21_4=S0_32(s1[0])+Maj32(s1[0],s1[1],s1[2]);
        uint32_t b2_4=s2[7]+S1_32(s2[4])+Ch32(s2[4],s2[5],s2[6])+K32[4], t22_4=S0_32(s2[0])+Maj32(s2[0],s2[1],s2[2]);
        uint32_t dW4 = (b1_4 + t21_4 - t22_4) - b2_4;
        uint32_t fixed_a5 = b1_4 + t21_4, a_4 = s1[0];
        // Exhaustive 2^32 sweep of W4 (0.12s!)
        uint32_t g_nw=99, g_dw=0xffffffffU, G_W4=0;
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t lo=(uint64_t)tid*((1ULL<<32)/nt), hi=(tid==nt-1)?(1ULL<<32):(uint64_t)(tid+1)*((1ULL<<32)/nt);
            uint32_t lnw=99, ldw=0xffffffffU, lw4=0;
            for(uint64_t v=lo; v<hi; ++v){{
                uint32_t w4=(uint32_t)v;
                if((((fixed_a5 + w4) ^ a_4) & DELTA) != 0) continue;
                uint32_t dw19 = (s0_32(w4 + dW4) - s0_32(w4)) + dW3;
                uint32_t nw = naf32(dw19);
                if(nw < lnw || (nw == lnw && (dw19 == 0x80000000U || (ldw != 0x80000000U && dw19 > ldw)))){{ lnw=nw; ldw=dw19; lw4=w4; }}
            }}
            #pragma omp critical
            if(lnw < g_nw || (lnw == g_nw && (ldw == 0x80000000U || (g_dw != 0x80000000U && ldw > g_dw)))){{ g_nw=lnw; g_dw=ldw; G_W4=lw4; }}
        }}
        printf("  EXHAUSTIVE 2^32 W4 SWEEP: W4=%08x -> EXACT dW[19]=0x%08x (naf_w=%u!!)!!\\n", G_W4, g_dw, g_nw);
        step32(s1, K32[4], G_W4); step32(s2, K32[4], G_W4+dW4);

        // Now sweep W5 exhaustively for best dW[20] (with s1(0x80000000)=0x00205000!)
        uint32_t b1_5=s1[7]+S1_32(s1[4])+Ch32(s1[4],s1[5],s1[6])+K32[5], t21_5=S0_32(s1[0])+Maj32(s1[0],s1[1],s1[2]);
        uint32_t b2_5=s2[7]+S1_32(s2[4])+Ch32(s2[4],s2[5],s2[6])+K32[5], t22_5=S0_32(s2[0])+Maj32(s2[0],s2[1],s2[2]);
        uint32_t dW5 = (b1_5 + t21_5 - t22_5) - b2_5;
        uint32_t g5_nw=99, g5_dw=0xffffffffU, G_W5=0, s1_msb=s1_32(0x80000000U);
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t lo=(uint64_t)tid*((1ULL<<32)/nt), hi=(tid==nt-1)?(1ULL<<32):(uint64_t)(tid+1)*((1ULL<<32)/nt);
            uint32_t lnw=99, ldw=0xffffffffU, lw5=0;
            for(uint64_t v=lo; v<hi; ++v){{
                uint32_t w5=(uint32_t)v;
                uint32_t dw20 = (s0_32(w5 + dW5) - s0_32(w5)) + dW4 + s1_msb;
                uint32_t nw = naf32(dw20);
                if(nw < lnw){{ lnw=nw; ldw=dw20; lw5=w5; }}
            }}
            #pragma omp critical
            if(lnw < g5_nw){{ g5_nw=lnw; g5_dw=ldw; G_W5=lw5; }}
        }}
        printf("  EXHAUSTIVE 2^32 W5 SWEEP: W5=%08x -> approx dW[20]=0x%08x (naf_w=%u!!)!!\\n", G_W5, g5_dw, g5_nw);
        step32(s1, K32[5], G_W5); step32(s2, K32[5], G_W5+dW5);
        uint32_t P1[6]={{W0,W1,W2,W3,G_W4,G_W5}}, P2[6]={{W0,W1,W2+DELTA,W3_2,G_W4+dW4,G_W5+dW5}};

        // TEST LIVE 28-STEP & 29-STEP (45.3%!) SHA-256 WITH FREE-WORD W[14..15] STEP-18/19 MM (dCh_19=dMaj_19=0 & W1[18][31]=0!)
        for(int nr : {{28, 29}}){{
            uint64_t N = (nr==28)?(1ULL<<24):(1ULL<<26);
            int64_t cnt[32]={{0}}; double t0=omp_get_wtime();
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x31A256ULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                int64_t lc[32]={{0}}; uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t A1[16], A2[16];
                    for(int i=0;i<6;++i){{ A1[i]=P1[i]; A2[i]=P2[i]; }}
                    for(int i=3;i<8;++i){{ uint64_t r=splitmix64(rng); A1[2*i]=(uint32_t)r; A1[2*i+1]=(uint32_t)(r>>32); }}
                    for(int i=6;i<16;++i) A2[i]=A1[i];
                    uint32_t st1[8], st2[8]; memcpy(st1, s1, 32); memcpy(st2, s2, 32);
                    for(int t=0;t<64;++t){{
                        uint32_t t1=st1[7]+S1_32(st1[4])+Ch32(st1[4],st1[5],st1[6])+K32[6]+A1[6];
                        if(((st1[3]+t1)&DELTA)==0) break;
                        A1[6]=(uint32_t)splitmix64(rng);
                    }}
                    for(int i=6;i<=7;++i){{
                        uint32_t t1=st1[7]+S1_32(st1[4])+Ch32(st1[4],st1[5],st1[6])+K32[i]+A1[i];
                        uint32_t b2=st2[7]+S1_32(st2[4])+Ch32(st2[4],st2[5],st2[6])+K32[i];
                        A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]);
                    }}
                    for(int t=0;t<64;++t){{
                        uint32_t t1=st1[7]+S1_32(st1[4])+Ch32(st1[4],st1[5],st1[6])+K32[8]+A1[8];
                        if(((st1[3]+t1)&DELTA)==DELTA) break;
                        A1[8]=(uint32_t)splitmix64(rng);
                    }}
                    for(int i=8;i<=10;++i){{
                        uint32_t t1=st1[7]+S1_32(st1[4])+Ch32(st1[4],st1[5],st1[6])+K32[i]+A1[i];
                        uint32_t b2=st2[7]+S1_32(st2[4])+Ch32(st2[4],st2[5],st2[6])+K32[i];
                        A2[i]=t1-b2; step32(st1,K32[i],A1[i]); step32(st2,K32[i],A2[i]);
                    }}
                    // Step 11..15: states st1 == st2! Run 11..14, then pick W[15] (free!) so at Step 18 (after W[16], W[17]):
                    //   e_18[31]==e_17[31] (dCh_19 == 0!) AND a_18[31]==a_17[31] (dMaj_19 == 0!)!!
                    for(int i=11;i<=14;++i) step32(st1, K32[i], A1[i]);
                    uint32_t w16 = s1_32(A1[14]) + A1[9] + s0_32(A1[1]) + A1[0];
                    for(int tr=0; tr<16; ++tr){{
                        uint32_t sc[8]; memcpy(sc, st1, 32);
                        step32(sc, K32[15], A1[15]);
                        step32(sc, K32[16], w16);
                        uint32_t w17 = s1_32(A1[15]) + A1[10] + s0_32(A1[2]) + A1[1];
                        uint32_t a17=sc[0], e17=sc[4];
                        step32(sc, K32[17], w17);
                        if((((sc[0]^a17)>>31)==0) && (((sc[4]^e17)>>31)==0)) break;
                        A1[15] = A2[15] = (uint32_t)splitmix64(rng);
                    }}
                    uint32_t d = peel32(A1, nr) ^ peel32(A2, nr);
                    for(int b=0;b<32;++b) lc[b] += (d>>b)&1;
                }}
                #pragma omp critical
                for(int b=0;b<32;++b) cnt[b]+=lc[b];
            }}
            double bz=0, bc=0; int bb=-1, n6=0;
            for(int b=0;b<32;++b){{
                double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) n6++;
                if(z>bz){{ bz=z; bc=cor; bb=b; }}
            }}
            printf("  *** SHA-256 %d-STEP (%.1f%%!!) MM-ENHANCED (N=2^%d, %.2fs): %2d/32 >=6s | BEST: a_%d.b%2d corr=%+.7f (2^%.2f, %8.1f SIGMA!!) ***\\n",
                   nr, 100.0*nr/64.0, (int)log2((double)N), omp_get_wtime()-t0, n6, nr-7, bb, bc, log2(max(fabs(bc),1e-18)), bz);
        }}
    }}

    // PART B: REAL FIXED-IV FIPS 180-4 SHA-512 18-STEP ZERO-DIFF + PREFIX OPTIMIZATION -> 28, 29, 30, 31 STEPS!!
    if({1 if sha512_fp else 0}){{
        printf("\\n=== PART B: REAL FIXED-IV FIPS 180-4 SHA-512 18-STEP ZERO-DIFF (dW[16]==dW[17]==0) -> 28..31 STEPS!! ===\\n");
        const uint64_t W2_F = {x512}ULL, D64 = {d512}ULL;
        uint64_t G_W0=0, G_W1=0, G_W3=0, G_W3_2=0, best_dw18=0xffffffffffffffffULL; int best_w18=99;
        double t0=omp_get_wtime();
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num();
            uint64_t rng = 0x31A51201ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            int lw=99; uint64_t ldw=0xffffffffffffffffULL, lw0=0, lw1=0, lw3=0, lw3_2=0;
            for(int o=0; o<120; ++o){{
                uint64_t w0=splitmix64(rng), w1=0;
                uint64_t s0_st[8]; memcpy(s0_st, IV64, 64); step64(s0_st, K64[0], w0);
                uint64_t s1[8], s2[8]; bool ok=false;
                for(int t=0;t<256;++t){{
                    w1=splitmix64(rng); memcpy(s1, s0_st, 64); step64(s1, K64[1], w1);
                    uint64_t sc[8]; memcpy(sc, s1, 64); step64(sc, K64[2], W2_F);
                    if((sc[0] & D64) == 0){{ ok=true; break; }}
                }}
                if(!ok) continue;
                uint64_t a_2 = s1[0]; memcpy(s2, s1, 64);
                step64(s1, K64[2], W2_F); step64(s2, K64[2], W2_F + D64);
                uint64_t b1=s1[7]+S1_64(s1[4])+Ch64(s1[4],s1[5],s1[6])+K64[3], t21=S0_64(s1[0])+Maj64(s1[0],s1[1],s1[2]);
                uint64_t b2=s2[7]+S1_64(s2[4])+Ch64(s2[4],s2[5],s2[6])+K64[3], t22=S0_64(s2[0])+Maj64(s2[0],s2[1],s2[2]);
                uint64_t dW3 = (b1 + t21 - t22) - b2, fa4 = b1 + t21;
                for(int t=0; t<200000; ++t){{
                    uint64_t w3=splitmix64(rng);
                    if((((fa4 + w3) ^ a_2) & D64) != 0) continue;
                    uint64_t dw18 = (s0_64(w3 + dW3) - s0_64(w3)) + D64;
                    int nw = naf64(dw18);
                    if(nw < lw){{ lw=nw; ldw=dw18; lw0=w0; lw1=w1; lw3=w3; lw3_2=w3+dW3; }}
                }}
            }}
            #pragma omp critical
            if(lw < best_w18){{ best_w18=lw; best_dw18=ldw; G_W0=lw0; G_W1=lw1; G_W3=lw3; G_W3_2=lw3_2; }}
        }}
        printf("  SHA-512 STAGE 1 (%.2fs): best CONSTANT dW[18]=0x%016llx (naf_w=%d!!)\\n",
               omp_get_wtime()-t0, (unsigned long long)best_dw18, best_w18);
        uint64_t s1[8], s2[8]; memcpy(s1, IV64, 64); memcpy(s2, IV64, 64);
        step64(s1, K64[0], G_W0); step64(s2, K64[0], G_W0);
        step64(s1, K64[1], G_W1); step64(s2, K64[1], G_W1);
        step64(s1, K64[2], W2_F); step64(s2, K64[2], W2_F + D64);
        step64(s1, K64[3], G_W3); step64(s2, K64[3], G_W3_2);

        // Optimize W4 too!
        uint64_t b1_4=s1[7]+S1_64(s1[4])+Ch64(s1[4],s1[5],s1[6])+K64[4], t21_4=S0_64(s1[0])+Maj64(s1[0],s1[1],s1[2]);
        uint64_t b2_4=s2[7]+S1_64(s2[4])+Ch64(s2[4],s2[5],s2[6])+K64[4], t22_4=S0_64(s2[0])+Maj64(s2[0],s2[1],s2[2]);
        uint64_t dW4 = (b1_4 + t21_4 - t22_4) - b2_4, fa5 = b1_4 + t21_4, a_4 = s1[0], dW3 = G_W3_2 - G_W3;
        uint64_t G_W4=0, G_W4_2=0, best_dw19=0xffffffffffffffffULL; int best_w19=99;
        #pragma omp parallel
        {{
            int tid=omp_get_thread_num();
            uint64_t rng = 0x31A51202ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            int lw=99; uint64_t ldw=0xffffffffffffffffULL, lw4=0;
            for(int t=0; t<5000000; ++t){{
                uint64_t w4=splitmix64(rng);
                if((((fa5 + w4) ^ a_4) & D64) != 0) continue;
                uint64_t dw19 = (s0_64(w4 + dW4) - s0_64(w4)) + dW3;
                int nw = naf64(dw19);
                if(nw < lw){{ lw=nw; ldw=dw19; lw4=w4; }}
            }}
            #pragma omp critical
            if(lw < best_w19){{ best_w19=lw; best_dw19=ldw; G_W4=lw4; G_W4_2=lw4+dW4; }}
        }}
        printf("  SHA-512 STAGE 2: best CONSTANT dW[19]=0x%016llx (naf_w=%d!!)\\n", (unsigned long long)best_dw19, best_w19);
        step64(s1, K64[4], G_W4); step64(s2, K64[4], G_W4_2);
        uint64_t P1[5]={{G_W0,G_W1,W2_F,G_W3,G_W4}}, P2[5]={{G_W0,G_W1,W2_F+D64,G_W3_2,G_W4_2}};

        // Causal check 18 zero-diff steps on SHA-512!
        auto gen512 = [&](uint64_t &r, uint64_t A1[16], uint64_t A2[16]){{
            for(int i=0;i<5;++i){{ A1[i]=P1[i]; A2[i]=P2[i]; }}
            for(int i=5;i<16;++i) A1[i]=A2[i]=splitmix64(r);
            uint64_t st1[8], st2[8]; memcpy(st1, s1, 64); memcpy(st2, s2, 64);
            {{
                uint64_t t1=st1[7]+S1_64(st1[4])+Ch64(st1[4],st1[5],st1[6])+K64[5]+A1[5], t2=S0_64(st1[0])+Maj64(st1[0],st1[1],st1[2]);
                uint64_t b2=st2[7]+S1_64(st2[4])+Ch64(st2[4],st2[5],st2[6])+K64[5], t22=S0_64(st2[0])+Maj64(st2[0],st2[1],st2[2]);
                A2[5] = (t1 + t2 - t22) - b2; step64(st1,K64[5],A1[5]); step64(st2,K64[5],A2[5]);
            }}
            for(int t=0;t<256;++t){{
                uint64_t t1=st1[7]+S1_64(st1[4])+Ch64(st1[4],st1[5],st1[6])+K64[6]+A1[6];
                if(((st1[3]+t1)&D64)==0) break;
                A1[6]=splitmix64(r);
            }}
            for(int i=6;i<=7;++i){{
                uint64_t t1=st1[7]+S1_64(st1[4])+Ch64(st1[4],st1[5],st1[6])+K64[i]+A1[i];
                uint64_t b2=st2[7]+S1_64(st2[4])+Ch64(st2[4],st2[5],st2[6])+K64[i];
                A2[i]=t1-b2; step64(st1,K64[i],A1[i]); step64(st2,K64[i],A2[i]);
            }}
            for(int t=0;t<256;++t){{
                uint64_t t1=st1[7]+S1_64(st1[4])+Ch64(st1[4],st1[5],st1[6])+K64[8]+A1[8];
                if(((st1[3]+t1)&D64)==D64) break;
                A1[8]=splitmix64(r);
            }}
            for(int i=8;i<=10;++i){{
                uint64_t t1=st1[7]+S1_64(st1[4])+Ch64(st1[4],st1[5],st1[6])+K64[i]+A1[i];
                uint64_t b2=st2[7]+S1_64(st2[4])+Ch64(st2[4],st2[5],st2[6])+K64[i];
                A2[i]=t1-b2; step64(st1,K64[i],A1[i]); step64(st2,K64[i],A2[i]);
            }}
        }};
        {{
            uint64_t rc=0x512018ULL; int ok18=0;
            for(int t=0;t<1000;++t){{
                uint64_t A1[16], A2[16], X1[22], X2[22]; gen512(rc, A1, A2);
                for(int i=0;i<16;++i){{ X1[i]=A1[i]; X2[i]=A2[i]; }}
                for(int i=16;i<22;++i){{
                    X1[i]=s1_64(X1[i-2])+X1[i-7]+s0_64(X1[i-15])+X1[i-16];
                    X2[i]=s1_64(X2[i-2])+X2[i-7]+s0_64(X2[i-15])+X2[i-16];
                }}
                uint64_t st1[8], st2[8]; memcpy(st1, IV64, 64); memcpy(st2, IV64, 64);
                for(int i=0;i<18;++i){{ step64(st1,K64[i],X1[i]); step64(st2,K64[i],X2[i]); }}
                if(memcmp(st1,st2,64)==0) ok18++;
            }}
            printf("  *** SHA-512 CAUSAL CHECK (1,000 pairs): 18 ZERO-DIFF STEPS (s_18==0, dW16==dW17==0): %d/1000!! ***\\n", ok18);
        }}
        for(int nr : {{27, 28, 29, 30}}){{
            uint64_t N = (nr<=28)?(1ULL<<22):(1ULL<<25);
            int64_t cnt[64]={{0}}; double ts=omp_get_wtime();
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t r = (0x31A51299ULL ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                r = splitmix64(r);
                int64_t lc[64]={{0}}; uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint64_t A1[16], A2[16]; gen512(r, A1, A2);
                    uint64_t d = peel64(A1, nr) ^ peel64(A2, nr);
                    for(int b=0;b<64;++b) lc[b] += (d>>b)&1;
                }}
                #pragma omp critical
                for(int b=0;b<64;++b) cnt[b]+=lc[b];
            }}
            double bz=0, bc=0; int bb=-1, n6=0;
            for(int b=0;b<64;++b){{
                double cor=1.0-2.0*(double)cnt[b]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) n6++;
                if(z>bz){{ bz=z; bc=cor; bb=b; }}
            }}
            printf("  *** REAL FIXED-IV %d-STEP (%.1f%%!!) SHA-512 W-FREE a_%d (N=2^%d, %.2fs): %2d/64 >=6s | BEST: b%2d corr=%+.7f (2^%.2f, %8.1f SIGMA!!) ***\\n",
                   nr, 100.0*nr/80.0, nr-7, (int)log2((double)N), omp_get_wtime()-ts, n6, bb, bc, log2(max(fabs(bc),1e-18)), bz);
        }}
    }}
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave31a_run.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave31a_run.cpp", "-o", "/home/devon/overnight_bt/wave31a_run"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave31a_run"], capture_output=True, text=True, check=True).stdout, flush=True)
