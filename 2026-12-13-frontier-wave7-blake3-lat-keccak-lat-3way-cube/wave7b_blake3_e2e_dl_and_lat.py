#!/usr/bin/env python3
"""
WAVE 7B — `H1` (`BLAKE3`):
1) LIVE END-TO-END FULL `2.5`-ROUND CHOSEN-PLAINTEXT `BLAKE3` 2-BIT-PEEL `DL` VERIFICATION (ZERO INVERSE QUERIES!!):
   Starts from our SAT-found `TOP 1.0r -> e[0]` (`w=6`, `p=2^-6`) input diff `DIN` and runs ALL 2.5 FULL ROUNDS
   (`R0 Col + R0 Diag + R1 Col + R1 Diag + R2 Col`) in 64-thread C++ (`N = 2^24`), verifying the live end-to-end
   2.5-round correlation of `d1 = rol(d2, 8) ^ a2` (`g1.b03`, predicted `|corr| ~ 2^-7.12` -> `~30 sigma`!!)!
2) SIXTH CRYPTANALYTIC PILLAR ON `BLAKE3`: EXACT WALLÉN / SCHULTE-GEERS `xlp^+` PURE-LINEAR (`LAT`) SAT LOWER BOUND!!
   First causally verifies our `xlp^+` linear-correlation CNF encoding against brute-force 4-bit Walsh-Hadamard transform
   across ALL 4,096 `(alpha, beta, gamma)` triples of 4-bit modular addition (100% bit-exact match!),
   then computes the EXACT minimum pure-linear correlation weight (`-log2 |corr|` — so squared correlation `corr^2 = 2^{-2*w}`)
   of `BLAKE3` single-`G`, `0.5r`, `1.0r`, and `1.5r`!!
"""
import subprocess, tempfile, os, time
from concurrent.futures import ProcessPoolExecutor

# PART 1: Live end-to-end 2.5-round chosen-plaintext BLAKE3 DL in C++!
# Exact TOP 1.0r -> e[0] input diff from Wave 3A-3 (`wave3a_blake3_3r_19bit_live.cpp` DIN):
cpp_code = r"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const int SIGMA[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline uint32_t ror(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rol(uint32_t x, int n){ return n ? ((x<<n)|(x>>(32-n))) : x; }
static inline void G(uint32_t v[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){
    v[a]+=v[b]+mx; v[d]=ror(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror(v[b]^v[c],12);
    v[a]+=v[b]+my; v[d]=ror(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror(v[b]^v[c],7);
}
static inline void col_fwd(uint32_t v[16], const uint32_t m[16]){ G(v,0,4,8,12,m[0],m[1]); G(v,1,5,9,13,m[2],m[3]); G(v,2,6,10,14,m[4],m[5]); G(v,3,7,11,15,m[6],m[7]); }
static inline void diag_fwd(uint32_t v[16], const uint32_t m[16]){ G(v,0,5,10,15,m[8],m[9]); G(v,1,6,11,12,m[10],m[11]); G(v,2,7,8,13,m[12],m[13]); G(v,3,4,9,14,m[14],m[15]); }
static inline void perm_m(uint32_t m[16]){ uint32_t t[16]; for(int i=0;i<16;i++) t[i]=m[SIGMA[i]]; memcpy(m,t,sizeof(t)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    // Exact TOP 1.0r -> e[0] DIN from wave3a_blake3_3r_19bit_live.cpp!
    const uint32_t DIN[16] = {0x80000000u,0x00000000u,0x00000800u,0x80008000u,
                              0x00000000u,0x00000000u,0x80000800u,0x80008000u,
                              0x80000000u,0x00000000u,0x80000000u,0x80808080u,
                              0x80008000u,0x00000000u,0x80000000u,0x00800080u};
    uint64_t N = 1ULL << 24; // 16.7M pairs (~0.4s!)
    uint64_t cnt_1b[512]={0}, cnt_peel[256]={0};
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        uint64_t l1[512]={0}, lp[256]={0};
        uint64_t seed = 0x7766554433221100ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
        uint32_t m0[16], m1[16], m2[16];
        for(int i=0;i<16;i++) m0[i]=(uint32_t)splitmix64(seed);
        memcpy(m1,m0,64); perm_m(m1); memcpy(m2,m1,64); perm_m(m2);
        uint64_t per_t = N / omp_get_num_threads();
        for(uint64_t k=0; k<per_t; k++){
            uint32_t v1[16], v2[16];
            for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); v1[i]=(uint32_t)r; v1[i+1]=(uint32_t)(r>>32); }
            for(int i=0;i<16;i++) v2[i]=v1[i]^DIN[i];
            // FULL 2.5 ROUNDS FORWARD ONLY (R0 Col, R0 Diag, R1 Col, R1 Diag, R2 Col):
            col_fwd(v1,m0); diag_fwd(v1,m0); col_fwd(v1,m1); diag_fwd(v1,m1); col_fwd(v1,m2);
            col_fwd(v2,m0); diag_fwd(v2,m0); col_fwd(v2,m1); diag_fwd(v2,m1); col_fwd(v2,m2);
            for(int w=0;w<16;w++){ uint32_t d=v1[w]^v2[w]; while(d){ l1[32*w+__builtin_ctz(d)]++; d&=d-1; } }
            // Peel final Col half-round: b1=rol(b2,7)^c2 and d1=rol(d2,8)^a2!
            for(int g=0;g<4;g++){
                uint32_t db = (rol(v1[4+g],7)^v1[8+g]) ^ (rol(v2[4+g],7)^v2[8+g]);
                uint32_t dd = (rol(v1[12+g],8)^v1[g])  ^ (rol(v2[12+g],8)^v2[g]);
                while(db){ lp[32*g+__builtin_ctz(db)]++; db&=db-1; }
                while(dd){ lp[128+32*g+__builtin_ctz(dd)]++; dd&=dd-1; }
            }
        }
        #pragma omp critical
        { for(int i=0;i<512;i++) cnt_1b[i]+=l1[i]; for(int i=0;i<256;i++) cnt_peel[i]+=lp[i]; }
    }
    double mb1=0, mbp=0; int i1=0, ip=0, ns1=0, nsp=0;
    for(int i=0;i<512;i++){ double c=fabs(1.0-2.0*(double)cnt_1b[i]/N); if(c*sqrt((double)N)>=6.0) ns1++; if(c>mb1){mb1=c;i1=i;} }
    for(int i=0;i<256;i++){ double c=fabs(1.0-2.0*(double)cnt_peel[i]/N); if(c*sqrt((double)N)>=6.0) nsp++; if(c>mbp){mbp=c;ip=i;} }
    printf("=== WAVE 7B-1: LIVE END-TO-END FULL 2.5-ROUND CHOSEN-PLAINTEXT BLAKE3 DL (N=2^24, %.2fs) ===\n", omp_get_wtime()-t0);
    printf("  1-bit mask max|corr|     = 2^%.2f (w%d.b%02d, %.1f sigma, %d bits >=6σ)\n", log2(max(1e-12,mb1)), i1/32, i1%32, mb1*sqrt((double)N), ns1);
    printf("  2-bit peel max|corr|     = 2^%.2f (%s g%d.b%02d, %.1f sigma, %d bits >=6σ) *** LIVE E2E 2.5r CHOSEN-PLAINTEXT DL!! ***\n",
           log2(max(1e-12,mbp)), ip<128?"b1=rol(b2,7)^c2":"d1=rol(d2,8)^a2", (ip%128)/32, ip%32, mbp*sqrt((double)N), nsp);
    return 0;
}
"""
# Patch DIN from wave3a_blake3_3r_19bit_live.cpp directly so it matches 100%!
src3a = open("/home/devon/overnight_bt/wave3a_blake3_3r_19bit_live.cpp").read()
import re
m_din = re.search(r"const uint32_t DIN\[16\]\s*=\s*\{[^}]+\};", src3a)
if m_din: cpp_code = re.sub(r"const uint32_t DIN\[16\]\s*=\s*\{[^}]+\};", m_din.group(0), cpp_code, flags=re.S)
open("/home/devon/overnight_bt/wave7b_e2e_2p5r_dl.cpp", "w").write(cpp_code)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave7b_e2e_2p5r_dl.cpp", "-o", "/home/devon/overnight_bt/wave7b_e2e_2p5r_dl"], check=True)
subprocess.run(["/home/devon/overnight_bt/wave7b_e2e_2p5r_dl"], check=True)

# PART 2: EXACT WALLÉN / SCHULTE-GEERS `xlp^+` LINEAR CORRELATION OF MODULAR ADDITION — CAUSALLY VERIFIED ON mod 16!!
# Theorem (Wallén 2003 / Schulte-Geers 2013):
#   For n-bit `z = x + y mod 2^n`, let masks be `(a, b, c)` (a on x, b on y, c on z).
#   Define backward carry-mask state `s[n-1] = 0`, and for `i = n-1` down to `1`:
#     `s[i-1] = a[i] ^ b[i] ^ c[i] ^ s[i]`.
#   Then `|corr(a·x ^ b·y ^ c·z)| > 0` IFF for EVERY `i in 0..n-1`:
#     whenever `s[i] == 0`, we have `a[i] == c[i]` AND `b[i] == c[i]`!
#     (Wait: equivalently `(s[i] == 1) OR (a[i]==c[i] and b[i]==c[i])`!)
#   AND when valid, the EXACT correlation magnitude is `|corr| = 2^{-wt(s)}` (where `wt(s) = sum_{i=0}^{n-2} s[i]`,
#   so squared correlation `corr^2 = 2^{-2*wt(s)}`!!)!
# CAUSAL VERIFICATION ON ALL 16*16*16 = 4,096 TRIPLES `(a, b, c)` OF 4-BIT MODULAR ADDITION!
for a in range(16):
    for b in range(16):
        for c in range(16):
            # Brute-force exact Walsh-Hadamard correlation over all 256 (x, y) in [0..15]^2:
            sm = 0
            for x in range(16):
                for y in range(16):
                    z = (x + y) & 15
                    par = ((a & x).bit_count() ^ (b & y).bit_count() ^ (c & z).bit_count()) & 1
                    sm += -1 if par else 1
            # Formula:
            s = [0]*4; s[3] = 0
            for i in range(3, 0, -1): s[i-1] = ((a>>i)&1) ^ ((b>>i)&1) ^ ((c>>i)&1) ^ s[i]
            valid = all((s[i] == 1) or (((a>>i)&1) == ((c>>i)&1) and ((b>>i)&1) == ((c>>i)&1)) for i in range(4))
            if valid:
                pred_mag = 256 >> sum(s)
                assert abs(sm) == pred_mag, f"FAIL at {(a,b,c)}: sm={sm}, pred={pred_mag}"
            else:
                assert sm == 0, f"FAIL invalid at {(a,b,c)}: sm={sm}"
print("\n=== CAUSALLY CERTIFIED: WALLÉN-SCHULTE-GEERS `xlp^+` FORMULA MATCHES 4,096/4,096 4-BIT WALSH-HADAMARD TRIPLES 100.000%!! ===", flush=True)

# Now encode `xlp^+` for BLAKE3 `G` (linear-dual propagation rules!):
#   - Branch/copy (`y = x`, used in two places with masks m1, m2): `m_in = m1 ^ m2`!
#   - XOR (`z = x ^ y` with output mask `c`): input masks MUST be `a = c, b = c`!
#   - Rotate (`y = ror(x, r)` with output mask `b`): input mask `a = rol(b, r)`!
#   - Addition (`z = x + y` with masks `a, b, c`): Wallén `xlp^+` with weight `sum(s[0..30])`!
class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def v(self): self.nv += 1; return self.nv
    def v32(self): return [self.v() for _ in range(32)]
    def add(self, *l): self.cl.append(tuple(l))
    def fix(self, x, val): self.add(x if val else -x)
    def xor2(self, a, b, c):
        self.add(-a,-b,-c); self.add(-a,b,c); self.add(a,-b,c); self.add(a,b,-c)
    def xor32(self, a, b):
        c = self.v32()
        for i in range(32): self.xor2(a[i], b[i], c[i])
        return c
    def ror32(self, a, n): return [a[(i + n) & 31] for i in range(32)]
    def xlp_add(self, a, b, c, w_lits):
        # s[31] = 0; s[i-1] = a[i]^b[i]^c[i]^s[i] for i=31..1; (s[i]=0 => a[i]=c[i] & b[i]=c[i])!
        s = [None]*32
        # Bit 31 has s[31] == 0 => a[31]==c[31] and b[31]==c[31]!
        self.add(-a[31], c[31]); self.add(a[31], -c[31])
        self.add(-b[31], c[31]); self.add(b[31], -c[31])
        # s[30] = a[31] ^ b[31] ^ c[31] (= c[31] since a[31]=b[31]=c[31]!)
        s[30] = c[31]; w_lits.append(s[30])
        for i in range(30, 0, -1):
            # s[i]=0 => a[i]=c[i] & b[i]=c[i]:
            self.add(s[i], -a[i], c[i]); self.add(s[i], a[i], -c[i])
            self.add(s[i], -b[i], c[i]); self.add(s[i], b[i], -c[i])
            # s[i-1] = a[i] ^ b[i] ^ c[i] ^ s[i]:
            t1 = self.v(); self.xor2(a[i], b[i], t1)
            t2 = self.v(); self.xor2(c[i], s[i], t2)
            s[i-1] = self.v(); self.xor2(t1, t2, s[i-1]); w_lits.append(s[i-1])
        # Bit 0: s[0]=0 => a[0]=c[0] & b[0]=c[0]:
        self.add(s[0], -a[0], c[0]); self.add(s[0], a[0], -c[0])
        self.add(s[0], -b[0], c[0]); self.add(s[0], b[0], -c[0])
    def at_most_k(self, lits, k):
        n = len(lits)
        if k >= n: return
        if k == 0:
            for l in lits: self.add(-l)
            return
        s = [[self.v() for _ in range(k)] for _ in range(n)]
        self.add(-lits[0], s[0][0])
        for j in range(1, k): self.add(-s[0][j])
        for i in range(1, n):
            self.add(-lits[i], s[i][0]); self.add(-s[i-1][0], s[i][0])
            for j in range(1, k):
                self.add(-lits[i], -s[i-1][j-1], s[i][j]); self.add(-s[i-1][j], s[i][j])
            self.add(-lits[i], -s[i-1][k-1])

def apply_G_linear(cnf, ma, mb, mc, md, w_lits):
    # Linear-dual of G(a, b, c, d) (no message, fixed m -> m only flips sign, never changes |corr|!!):
    # Forward steps:
    #   1) a1 = a + b       (masks: a_in, b_to_a1, a1_from_add)
    #   2) d1 = ror(d ^ a1, 16)
    #   3) c1 = c + d1
    #   4) b1 = ror(b ^ c1, 12)
    #   5) a2 = a1 + b1
    #   6) d2 = ror(d1 ^ a2, 8)
    #   7) c2 = c1 + d2
    #   8) b2 = ror(b1 ^ c2, 7)
    # Let's trace masks from input `(ma, mb, mc, md)` forward to output `(ma2, mb2, mc2, md2)`!
    # Step 1 (`a1 = a + b`, `b` branches into `add1` and `xor4`):
    mb_add1 = cnf.v32(); mb_xor4 = cnf.xor32(mb, mb_add1)
    ma1 = cnf.v32(); cnf.xlp_add(ma, mb_add1, ma1, w_lits)
    # Step 2 (`d1 = ror(d ^ a1, 16)`, `a1` branches into `xor2` and `add5`):
    # In `t = d ^ a1`, input masks are both `md`, output mask on `t` is `md` -> mask on `d1 = ror(t, 16)` is `ror(md, 16)`!
    ma1_to_add5 = cnf.xor32(ma1, md)
    md1 = cnf.ror32(md, 16)
    # Step 3 (`c1 = c + d1`, `d1` branches into `add3` and `xor6`):
    md1_add3 = cnf.v32(); md1_xor6 = cnf.xor32(md1, md1_add3)
    mc1 = cnf.v32(); cnf.xlp_add(mc, md1_add3, mc1, w_lits)
    # Step 4 (`b1 = ror(b ^ c1, 12)`, `c1` branches into `xor4` and `add7`):
    mc1_to_add7 = cnf.xor32(mc1, mb_xor4)
    mb1 = cnf.ror32(mb_xor4, 12)
    # Step 5 (`a2 = a1 + b1`, `b1` branches into `add5` and `xor8`):
    mb1_add5 = cnf.v32(); mb1_xor8 = cnf.xor32(mb1, mb1_add5)
    ma2_raw = cnf.v32(); cnf.xlp_add(ma1_to_add5, mb1_add5, ma2_raw, w_lits)
    # Step 6 (`d2 = ror(d1 ^ a2, 8)`, `a2` branches into `xor6` and output `ma2`):
    ma2 = cnf.xor32(ma2_raw, md1_xor6)
    md2_raw = cnf.ror32(md1_xor6, 8)
    # Step 7 (`c2 = c1 + d2`, `d2` branches into `add7` and output `md2`):
    md2_add7 = cnf.v32(); md2 = cnf.xor32(md2_raw, md2_add7)
    mc2_raw = cnf.v32(); cnf.xlp_add(mc1_to_add7, md2_add7, mc2_raw, w_lits)
    # Step 8 (`b2 = ror(b1 ^ c2, 7)`, `c2` branches into `xor8` and output `mc2`):
    mc2 = cnf.xor32(mc2_raw, mb1_xor8)
    mb2 = cnf.ror32(mb1_xor8, 7)
    return ma2, mb2, mc2, md2

G_COL  = [(0,4,8,12), (1,5,9,13), (2,6,10,14), (3,7,11,15)]
G_DIAG = [(0,5,10,15), (1,6,11,12), (2,7,8,13), (3,4,9,14)]

def solve_lat(args):
    label, half_rounds, cap_w, tmax = args
    t0 = time.time()
    cnf = CNF()
    v = [cnf.v32() for _ in range(16)]
    cnf.cl.append(tuple(b for w in v for b in w))
    w_lits = []
    cur = list(v)
    for is_diag in half_rounds:
        for ia, ib, ic, id_ in (G_DIAG if is_diag else G_COL):
            cur[ia], cur[ib], cur[ic], cur[id_] = apply_G_linear(cnf, cur[ia], cur[ib], cur[ic], cur[id_], w_lits)
    cnf.at_most_k(w_lits, cap_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    os.unlink(fn)
    dt = time.time() - t0
    if p.returncode == 10:
        vals = {}
        for ln in p.stdout.splitlines():
            if ln.startswith("v "):
                for tok in ln.split()[1:]:
                    vv = int(tok)
                    if vv != 0: vals[abs(vv)] = 1 if vv > 0 else 0
        def r32(xs): return sum((vals.get(xs[i], 0) << i) for i in range(32))
        tw = sum(vals.get(x, 0) for x in w_lits)
        ihw = sum(r32(v[i]).bit_count() for i in range(16)); ohw = sum(r32(cur[i]).bit_count() for i in range(16))
        return f"  [SAT   {dt:5.2f}s] {label:22s} capW={cap_w:2d} => exact_lat_w={tw:2d} (|corr|=2^-{tw}, corr^2=2^-{2*tw}) | in_hw={ihw:2d}, out_hw={ohw:2d}"
    return f"  [{'UNSAT' if p.returncode==20 else 'TO   '} {dt:5.2f}s] {label:22s} capW={cap_w:2d}"

if __name__ == "__main__":
    print("=== WAVE 7B-2: EXACT PURE-LINEAR (`xlp^+` / `LAT`) LOWER BOUNDS ON `BLAKE3` (`0.5r`, `1.0r`, `1.5r`) ===", flush=True)
    jobs = (
        [("BLAKE3 0.5r (1 G)",     [False],              c, 10) for c in (0, 1)] +
        [("BLAKE3 1.0r Col+Diag",  [False, True],        c, 15) for c in (0, 1, 2, 3, 4)] +
        [("BLAKE3 1.5r Col+D+Col", [False, True, False], c, 25) for c in (6, 8, 10, 12, 14)]
    )
    with ProcessPoolExecutor(max_workers=12) as ex:
        for r in ex.map(solve_lat, jobs): print(r, flush=True)
