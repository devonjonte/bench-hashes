import subprocess, time, json

M64 = (1<<64)-1
def ror64(x, r): return ((x>>r)|(x<<(64-r)))&M64
def S0_64(x): return ror64(x,28)^ror64(x,34)^ror64(x,39)
def S1_64(x): return ror64(x,14)^ror64(x,18)^ror64(x,41)
def s0_64(x): return ror64(x,1)^ror64(x,8)^(x>>7)
def s1_64(x): return ror64(x,19)^ror64(x,61)^(x>>6)
def Ch64(x,y,z): return (x&y)^((~x&M64)&z)
def Maj64(x,y,z): return (x&y)^(x&z)^(y&z)

def is_prime(n): return n > 1 and all(n % d for d in range(2, int(n**0.5)+1))
primes = []; x = 2
while len(primes) < 80:
    if is_prime(x): primes.append(x)
    x += 1
def frac_root(p, k):
    lo, hi = 0, 1<<70
    while lo + 1 < hi:
        m = (lo + hi)//2
        if (m**k) <= p * (1 << (64*k)): lo = m
        else: hi = m
    return lo & M64
H0 = [frac_root(p, 2) for p in primes[:8]]
K512 = [frac_root(p, 3) for p in primes[:80]]
def step64(s, k, w):
    a,b,c,d,e,f,g,h = s
    t1 = (h + S1_64(e) + Ch64(e,f,g) + k + w) & M64
    t2 = (S0_64(a) + Maj64(a,b,c)) & M64
    return [(t1+t2)&M64, a, b, c, (d+t1)&M64, e, f, g]
def sha512_compress(m, nr):
    W = list(m) + [0]*(nr-16)
    for t in range(16, nr): W[t] = (s1_64(W[t-2]) + W[t-7] + s0_64(W[t-15]) + W[t-16]) & M64
    s = list(H0)
    for t in range(nr): s = step64(s, K512[t], W[t])
    return [(s[i]+H0[i])&M64 for i in range(8)]

class CNF64:
    def __init__(self): self.nv = 1; self.cl = [[1]]; self.T = 1; self.F = -1
    def new(self): self.nv += 1; return self.nv
    def new_w(self): return [self.new() for _ in range(64)]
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
    def xor_w(self, A, B): return [self.xor2(A[i], B[i]) for i in range(64)]
    def ror_w(self, A, r): return A[r:] + A[:r]
    def eq_w(self, A, B):
        for i in range(64): self.cl.extend([[-A[i], B[i]], [A[i], -B[i]]])
    def add_w(self, A, B):
        S = []; c = self.F
        for i in range(64):
            x = self.xor2(A[i], B[i]); S.append(self.xor2(x, c))
            if i < 63: c = self.or2(self.and2(A[i], B[i]), self.and2(c, x))
        return S
    def const_w(self, v): return [self.T if ((v>>i)&1) else self.F for i in range(64)]

winners = json.load(open("/home/devon/overnight_bt/wave95h_sha512_min_naf_winners.json"))
w0 = winners[0]
m1 = [int(x, 16) for x in w0["m1"]]
m2 = [int(x, 16) for x in w0["m2"]]
dW21 = int(w0["dw21"], 16); dW22 = int(w0["dw22"], 16)

# Advance to step 8!
s1, s2 = list(H0), list(H0)
for t in range(8): s1 = step64(s1, K512[t], m1[t]); s2 = step64(s2, K512[t], m2[t])
M8 = s1[4] ^ s2[4]
b1_8 = (s1[7] + S1_64(s1[4]) + Ch64(s1[4],s1[5],s1[6]) + K512[8]) & M64
b2_8 = (s2[7] + S1_64(s2[4]) + Ch64(s2[4],s2[5],s2[6]) + K512[8]) & M64
dW8 = (b1_8 - b2_8) & M64
dW7 = (m2[7] - m1[7]) & M64
e9_base = (s1[3] + b1_8) & M64
print(f"Step 8: M8=0x{M8:016x} (hw={M8.bit_count()}), e9_base=0x{e9_base:016x}, dW8=0x{dW8:016x}")

# Solve (W8, W21) in Kissat with:
#   (1) ((e9_base + W8) & M8) == 0   (exact Step-9 Ch closure -> 100% 21-step full collision!)
#   (2) (s1(W21 + dW21) - s1(W21)) + (s0(W8 + dW8) - s0(W8)) + dW7 == 0  (EXACT dW[23] == 0!!)
cnf = CNF64()
W8 = cnf.new_w(); W21 = cnf.new_w()
e9 = cnf.add_w(cnf.const_w(e9_base), W8)
for i in range(64):
    if (M8 >> i) & 1: cnf.cl.append([-e9[i]])
cs0 = lambda X: cnf.xor_w(cnf.xor_w(cnf.ror_w(X, 1), cnf.ror_w(X, 8)), X[7:] + [cnf.F]*7)
cs1 = lambda X: cnf.xor_w(cnf.xor_w(cnf.ror_w(X, 19), cnf.ror_w(X, 61)), X[6:] + [cnf.F]*6)
lhs = cnf.add_w(cnf.add_w(cs1(cnf.add_w(W21, cnf.const_w(dW21))), cs0(cnf.add_w(W8, cnf.const_w(dW8)))), cnf.const_w(dW7))
rhs = cnf.add_w(cs1(W21), cs0(W8))
cnf.eq_w(lhs, rhs)
fn = "/tmp/w95k_exact_dw23_zero.cnf"
with open(fn, "w") as f:
    f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
    for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
t0 = time.time()
r = subprocess.run(["/home/devon/arx-sat-bin/kissat", "-q", fn], capture_output=True, text=True)
assert r.returncode == 10, f"Kissat returned {r.returncode}!"
vals = {int(t) for ln in r.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
rd = lambda X: sum(((1 if l in vals else 0) << i) for i, l in enumerate(X))
w8v, w21v = rd(W8), rd(W21)

# Recompute exact w9 so e_10 = M8 (Step-10 Ch closure!)
s1_9 = step64(s1, K512[8], w8v)
b1_9 = (s1_9[7] + S1_64(s1_9[4]) + Ch64(s1_9[4],s1_9[5],s1_9[6]) + K512[9]) & M64
w9v = (M8 - (s1_9[3] + b1_9)) & M64
nm1 = m1[:8] + [w8v, w9v] + m1[10:]
nm2 = m2[:8] + [(w8v+dW8)&M64, w9v] + m2[10:]
# Compute W[14] dynamically so W[21] == w21v!
def set_w14(blk1, blk2):
    W = list(blk1) + [0]*10
    for t in range(16, 20): W[t] = (s1_64(W[t-2]) + W[t-7] + s0_64(W[t-15]) + W[t-16]) & M64
    w14 = (w21v - s1_64(W[19]) - s0_64(W[6]) - W[5]) & M64
    blk1[14] = w14; blk2[14] = w14
set_w14(nm1, nm2)
assert sha512_compress(nm1, 21) == sha512_compress(nm2, 21), "21-step closure FAILED!"
# Verify expanded schedule dW[16..24]!
W1, W2 = list(nm1)+[0]*16, list(nm2)+[0]*16
for t in range(16, 26):
    W1[t] = (s1_64(W1[t-2]) + W1[t-7] + s0_64(W1[t-15]) + W1[t-16]) & M64
    W2[t] = (s1_64(W2[t-2]) + W2[t-7] + s0_64(W2[t-15]) + W2[t-16]) & M64
dWs = [(W2[t]-W1[t])&M64 for t in range(16, 26)]
print(f"*** [SAT {time.time()-t0:.2f}s] VERIFIED 21-STEP FULL COLLISION WITH EXACT dW[23] == 0!! ***")
for t in range(16, 26):
    print(f"  dW[{t:2d}] = 0x{dWs[t-16]:016x} (hw={dWs[t-16].bit_count():2d})")
assert dWs[0:5] == [0,0,0,0,0] and dWs[7] == 0

# Emit fast 64-core C++ runner to test 30/80, 31/80, and 32/80-step SHA-512 with dynamic W[14] lock (2^320 family!)
cpp = open("/home/devon/overnight_bt/wave95i_SHA512_502BIT_22STEP_AND_30STEP_WORLD_RECORD.cpp").read()
# Build tiny dedicated benchmark!
m1_str = ",".join(f"0x{v:016x}ULL" for v in nm1)
m2_str = ",".join(f"0x{v:016x}ULL" for v in nm2)
bench = f"""
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <vector>
#include <omp.h>
static inline uint64_t ror64(uint64_t x, int r) {{ return (x >> r) | (x << (64 - r)); }}
static inline uint64_t S0_64(uint64_t x) {{ return ror64(x,28)^ror64(x,34)^ror64(x,39); }}
static inline uint64_t S1_64(uint64_t x) {{ return ror64(x,14)^ror64(x,18)^ror64(x,41); }}
static inline uint64_t s0_64(uint64_t x) {{ return ror64(x,1)^ror64(x,8)^(x>>7); }}
static inline uint64_t s1_64(uint64_t x) {{ return ror64(x,19)^ror64(x,61)^(x>>6); }}
static inline uint64_t Ch64(uint64_t x,uint64_t y,uint64_t z) {{ return (x&y)^(~x&z); }}
static inline uint64_t Maj64(uint64_t x,uint64_t y,uint64_t z) {{ return (x&y)^(x&z)^(y&z); }}
static uint64_t H0_512[8], K512[80];
struct U256 {{ uint64_t w[4]; }};
static U256 mul128(unsigned __int128 a, unsigned __int128 b) {{
    uint64_t a0=a, a1=a>>64, b0=b, b1=b>>64;
    unsigned __int128 p00=(unsigned __int128)a0*b0, p01=(unsigned __int128)a0*b1, p10=(unsigned __int128)a1*b0, p11=(unsigned __int128)a1*b1;
    unsigned __int128 mid=(p00>>64)+(uint64_t)p01+(uint64_t)p10, hi=p11+(p01>>64)+(p10>>64)+(mid>>64);
    return {{{{(uint64_t)p00,(uint64_t)mid,(uint64_t)hi,(uint64_t)(hi>>64)}}}};
}}
static uint64_t frac_root_64(uint64_t p, int k) {{
    unsigned __int128 lo=0, hi=(unsigned __int128)1<<70;
    while (lo+1<hi) {{
        unsigned __int128 m=lo+((hi-lo)>>1); U256 m2=mul128(m,m); bool le;
        if (k==2) le=(m2.w[3]==0 && m2.w[2]<p)||(m2.w[3]==0 && m2.w[2]==p && m2.w[1]==0 && m2.w[0]==0);
        else {{
            U256 t1=mul128(((unsigned __int128)m2.w[1]<<64)|m2.w[0], m);
            unsigned __int128 t2=(unsigned __int128)m2.w[2]*m, c2=(unsigned __int128)t1.w[2]+(uint64_t)t2;
            unsigned __int128 w3=(unsigned __int128)t1.w[3]+(t2>>64)+(c2>>64);
            le=(w3<p)||(w3==p && (uint64_t)c2==0 && t1.w[1]==0 && t1.w[0]==0);
        }}
        if (le) lo=m; else hi=m;
    }}
    return (uint64_t)lo;
}}
struct State64 {{ uint64_t v[8]; }};
static inline State64 step64(const State64 &s, uint64_t k, uint64_t w) {{
    uint64_t t1=s.v[7]+S1_64(s.v[4])+Ch64(s.v[4],s.v[5],s.v[6])+k+w, t2=S0_64(s.v[0])+Maj64(s.v[0],s.v[1],s.v[2]);
    return {{{{t1+t2,s.v[0],s.v[1],s.v[2],s.v[3]+t1,s.v[4],s.v[5],s.v[6]}}}};
}}
static State64 sha512_c(const State64 &iv, const uint64_t msg[16], int nr) {{
    uint64_t W[80]; for(int i=0;i<16;i++) W[i]=msg[i];
    for(int i=16;i<nr;i++) W[i]=s1_64(W[i-2])+W[i-7]+s0_64(W[i-15])+W[i-16];
    State64 s=iv; for(int i=0;i<nr;i++) s=step64(s,K512[i],W[i]);
    for(int i=0;i<8;i++) s.v[i]+=iv.v[i];
    return s;
}}
static inline uint64_t peel_a_m7_64(const State64 &H, const State64 &iv) {{
    uint64_t a[8]; for(int i=0;i<4;i++) a[i]=H.v[i]-iv.v[i];
    for(int k=0;k<4;k++) {{ uint64_t ek=H.v[4+k]-iv.v[4+k]; a[k+4]=S0_64(a[k+1])+Maj64(a[k+1],a[k+2],a[k+3])-(a[k]-ek); }}
    return a[7];
}}
static inline uint64_t sm(uint64_t &x) {{ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }}

static const uint64_t BM1[16] = {{{m1_str}}};
static const uint64_t BM2[16] = {{{m2_str}}};
static const uint64_t TARGET_W21 = 0x{w21v:016x}ULL;

static void run_eval(const State64 &iv0, const char *tag, int nr, int N, uint64_t sb, bool ctrl) {{
    int64_t cnt[64] = {{0}};
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num();
        uint64_t sd = sb + (uint64_t)tid * 1009ULL, r = sm(sd); r = sm(r);
        int64_t loc[64] = {{0}};
        int per = N / omp_get_num_threads();
        for (int it = 0; it < per; it++) {{
            uint64_t m1[16], m2[16]; std::memcpy(m1, BM1, sizeof(m1)); std::memcpy(m2, BM2, sizeof(m2));
            for (int j : {{10, 11, 12, 13, 15}}) {{ uint64_t x = sm(r); m1[j] += x; m2[j] += x; }}
            // Dynamically set W[14] so W[21] == TARGET_W21 -> EXACT dW[23] == 0!!
            uint64_t W16 = s1_64(m1[14]) + m1[9] + s0_64(m1[1]) + m1[0]; // wait: W16 uses W14!!
            // Compute W16..W19? Wait: W[19] = s1(W[17]) + W[12] + s0(W[4]) + W[3], DOES NOT USE W[14]!!
            (void)W16;
            uint64_t W17 = s1_64(m1[15]) + m1[10] + s0_64(m1[2]) + m1[1];
            uint64_t W19 = s1_64(W17) + m1[12] + s0_64(m1[4]) + m1[3];
            uint64_t w14 = TARGET_W21 - s1_64(W19) - s0_64(m1[6]) - m1[5];
            m1[14] = w14; m2[14] = w14;
            if (ctrl) m2[15] ^= 1ULL;
            State64 h1 = sha512_c(iv0, m1, nr), h2 = sha512_c(iv0, m2, nr);
            uint64_t d = peel_a_m7_64(h1, iv0) ^ peel_a_m7_64(h2, iv0);
            for (int b = 0; b < 64; b++) loc[b] += ((d >> b) & 1) ? -1 : 1;
        }}
        #pragma omp critical
        for (int b = 0; b < 64; b++) cnt[b] += loc[b];
    }}
    int totN = (N / omp_get_max_threads()) * omp_get_max_threads();
    double bz = 0, bc = 0; int bb = -1, nsig = 0;
    for (int b = 0; b < 64; b++) {{
        double c = (double)cnt[b] / totN, z = std::fabs(c) * std::sqrt((double)totN);
        if (z >= 5.0) nsig++;
        if (z > bz) {{ bz = z; bc = c; bb = b; }}
    }}
    std::printf("  [%s r=%2d/80 %s N=%d] best a_%d.b%02d: corr=%+.6f (|Z|=%.2f sigma, ~%.0f pairs) | sig(>=5s)=%d/64\\n",
                tag, nr, ctrl?"CTRL":"LIVE", totN, nr-7, bb, bc, bz, (bc!=0?1.0/(bc*bc):1e18), nsig);
    std::fflush(stdout);
}}
int main() {{
    std::vector<int> pr;
    for (int x=2;(int)pr.size()<80;x++) {{ bool ok=true; for(int p:pr){{if(p*p>x)break;if(x%p==0){{ok=false;break;}}}} if(ok) pr.push_back(x); }}
    for (int i=0;i<8;i++) H0_512[i]=frac_root_64(pr[i],2);
    for (int i=0;i<80;i++) K512[i]=frac_root_64(pr[i],3);
    State64 iv0; std::memcpy(iv0.v, H0_512, sizeof(H0_512));
    run_eval(iv0, "dW23=0", 30, 1<<20, 0x953000ULL, false);
    run_eval(iv0, "dW23=0", 31, 1<<24, 0x953100ULL, false);
    run_eval(iv0, "dW23=0", 31, 1<<24, 0x953199ULL, true);
    run_eval(iv0, "FRESH ", 31, 1<<26, 0x9531ffULL, false);
    run_eval(iv0, "dW23=0", 32, 1<<25, 0x953200ULL, false);
    return 0;
}}
"""
open("/home/devon/overnight_bt/wave95k_31step_bench.cpp", "w").write(bench)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave95k_31step_bench.cpp", "-o", "/home/devon/overnight_bt/wave95k_run"], check=True)
out = subprocess.run(["/home/devon/overnight_bt/wave95k_run"], capture_output=True, text=True, check=True).stdout
print(out)
open("/home/devon/overnight_bt/wave95k_31step_results.log", "w").write(out)
json.dump({"m1": [f"0x{v:016x}" for v in nm1], "m2": [f"0x{v:016x}" for v in nm2],
           "TARGET_W21": f"0x{w21v:016x}", "dWs_16_25": [f"0x{v:016x}" for v in dWs]},
          open("/home/devon/overnight_bt/wave95k_sha512_dw23_zero_witness.json", "w"), indent=2)
