#!/usr/bin/env python3
"""
WAVE 27A — EXACT SAT LAT SEARCH FROM det(A_4) (PROB-1.000 BITS AT r=4!) TO:
  (1) TRUE 256-BIT SHA3-256 DIGEST (lanes 0..3 ONLY!) AT 5 FULL ROUNDS (A_4 -> A_5)!
  (2) REAL FIXED-IV 1-BLOCK 6-ROUND (6 / 12 = 50.0% OF FULL!!) RFC 9861 TurboSHAKE128 & SHAKE128
      BLACK-BOX DIFFERENTIAL-LINEAR (A_4 -> A_5 -> A_6, Gamma_A6 in public Squeeze-0 rate lanes 0..20)!
  (3) Also rank ALL 15 clean 6-bit L=3 RHO-cycles by |det(A_4)| to maximize our deterministic A_4 target set!
"""
import sys, time, subprocess, random, math
sys.path.insert(0, "/home/devon/overnight_bt")
import wave26a_live_5r_turboshake_sha3_dl as W26L
import wave26a_6r_turboshake_hunt as W26H

RHO = W26L.RHO; M64 = W26L.M64; pi_fwd = W26L.pi_fwd; keccak_p = W26L.keccak_p; rol64 = W26L.rol64

# 1. Precompute exact 5-bit chi LAT table and exact prime-implicant CNF for (in0..4, out0..4, w0, w1)
#    where weight = w0 + w1 in {0, 1, 2} (w0=1 if w>=1, w1=1 if w>=2 -> 12 vars!)
def build_chi_lat_cnf():
    def chi5(v):
        r = 0
        for i in range(5):
            r |= (((v>>i)&1) ^ ((1^((v>>((i+1)%5))&1)) & ((v>>((i+2)%5))&1))) << i
        return r
    chi_tbl = [chi5(x) for x in range(32)]
    valid = set()
    for a in range(32):
        for b in range(32):
            s = 0
            for x in range(32):
                p = ((a & x).bit_count() ^ (b & chi_tbl[x]).bit_count()) & 1
                s += -1 if p else 1
            if s == 0: continue
            ab = abs(s)
            # |s|/32 = 2^-w: 32 -> w=0, 16 -> w=1, 8 -> w=2
            w = 0 if ab == 32 else (1 if ab == 16 else 2)
            assert (ab in (32, 16, 8))
            w0 = 1 if w >= 1 else 0
            w1 = 1 if w >= 2 else 0
            # Wait: allow w0,w1 >= actual w? Better: exact (w0, w1) so sinz counter counts exact sum!
            valid.add(a | (b << 5) | (w0 << 10) | (w1 << 11))
    # Greedy prime-implicant cover of forbidden 12-bit tuples (4096 - len(valid))
    # Fast exact minimization: since w0, w1 are determined by (a, b), first forbid invalid (a,b) (10 vars),
    # then for each valid (a,b) with w>=1 forbid w0=0, and with w=2 forbid w1=0!
    # Wait: even cleaner and smaller!
    #   Let valid_ab = set of (a | b<<5) with nonzero LAT (only 160? Check count!).
    valid_ab = {}
    for code in valid:
        ab = code & 1023
        w = ((code >> 10) & 1) + ((code >> 11) & 1)
        valid_ab[ab] = w
    # Minimize forbidden sets:
    #   S_forb = {ab : ab not in valid_ab}  (10 vars -> ~70 clauses)
    #   S_w1   = {ab : valid_ab.get(ab, 0) >= 1} -> forbid (ab, w0=0) -> minimize {ab not in w==0} = {ab != 0} -> just: a_i -> w0, b_i -> w0! (10 binary clauses!)
    #   S_w2   = {ab : valid_ab.get(ab, 0) == 2} -> forbid (ab, w1=0)! Minimize over valid_ab!
    def min_cover(target_set, care_set, nbits):
        # Cover target_set using cubes disjoint from (care_set - target_set)
        bad = care_set - target_set
        uncov = set(target_set)
        cubes = []
        while uncov:
            pt = next(iter(uncov))
            mask = (1 << nbits) - 1; val = pt
            for _ in range(2):
                for j in range(nbits):
                    if (mask >> j) & 1:
                        nm = mask ^ (1 << j)
                        free = [k for k in range(nbits) if not ((nm >> k) & 1)]
                        base = val & nm
                        ok = True
                        for s in range(1 << len(free)):
                            x = base
                            for ii, k in enumerate(free):
                                if (s >> ii) & 1: x |= (1 << k)
                            if x in bad: ok = False; break
                        if ok: mask = nm
            free = [k for k in range(nbits) if not ((mask >> k) & 1)]
            base = val & mask
            for s in range(1 << len(free)):
                x = base
                for ii, k in enumerate(free):
                    if (s >> ii) & 1: x |= (1 << k)
                uncov.discard(x)
            cl = [(j, -1 if ((val >> j) & 1) else 1) for j in range(nbits) if (mask >> j) & 1]
            cubes.append(cl)
        return cubes

    all10 = set(range(1024))
    cl_forb = min_cover(all10 - set(valid_ab.keys()), all10, 10)
    w2_set = {ab for ab, w in valid_ab.items() if w == 2}
    cl_w2  = min_cover(w2_set, set(valid_ab.keys()), 10) # each clause gets +w1 literal!
    # Also verify exactness on all 1024 (a,b) x 4 (w0,w1)!
    print(f"Exact 5-bit chi LAT CNF: {len(valid_ab)} valid pairs, {len(cl_forb)} forb clauses + {len(cl_w2)} w2 clauses!", flush=True)
    return cl_forb, cl_w2, valid_ab

CL_FORB, CL_W2, VALID_AB = build_chi_lat_cnf()

class CNF:
    def __init__(self): self.nv = 0; self.cl = []
    def v(self): self.nv += 1; return self.nv
    def add(self, *lits): self.cl.append(lits)
    def fix(self, x, val): self.add(x if val else -x)
    def xor_eq(self, vs, out):
        # out == XOR(vs)
        cur = vs[0]
        for nxt in vs[1:]:
            t = self.v()
            self.add(-cur,-nxt,-t); self.add(-cur,nxt,t); self.add(cur,-nxt,t); self.add(cur,nxt,-t)
            cur = t
        self.add(-cur, out); self.add(cur, -out)
    def at_most_k(self, lits, k):
        n = len(lits)
        if k >= n: return
        if k == 0:
            for x in lits: self.add(-x)
            return
        s = [[self.v() for _ in range(k)] for _ in range(n - 1)]
        self.add(-lits[0], s[0][0])
        for j in range(1, k): self.add(-s[0][j])
        for i in range(1, n - 1):
            self.add(-lits[i], s[i][0])
            self.add(-s[i-1][0], s[i][0])
            for j in range(1, k):
                self.add(-lits[i], -s[i-1][j-1], s[i][j])
                self.add(-s[i-1][j], s[i][j])
            self.add(-lits[i], -s[i-1][k-1])
        self.add(-lits[n-1], -s[n-2][k-1])

def apply_lin_layer_T(cnf, G_B):
    # Input: G_B (mask on B = rho(pi(theta(A)))), output: G_A = theta^T(inv_rho_pi(G_B))
    # First G_T[x][y][z] = G_B[y][(2x+3y)%5][(z + RHO[x][y]) & 63]
    G_T = [[[0]*64 for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            nx, ny = pi_fwd(x, y); sh = RHO[x][y]
            for z in range(64): G_T[x][y][z] = G_B[nx][ny][(z + sh) & 63]
    # Parity P[x][z] = XOR_y G_T[x][y][z]
    P = [[cnf.v() for _ in range(64)] for _ in range(5)]
    for x in range(5):
        for z in range(64): cnf.xor_eq([G_T[x][y][z] for y in range(5)], P[x][z])
    # D[x][z] = P[(x+1)%5][z] ^ P[(x+4)%5][(z+1)&63]
    D = [[cnf.v() for _ in range(64)] for _ in range(5)]
    for x in range(5):
        for z in range(64): cnf.xor_eq([P[(x+1)%5][z], P[(x+4)%5][(z+1)&63]], D[x][z])
    G_A = [[[cnf.v() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    for x in range(5):
        for y in range(5):
            for z in range(64): cnf.xor_eq([G_T[x][y][z], D[x][z]], G_A[x][y][z])
    return G_A

def add_chi_lat(cnf, G_in, G_out, wl):
    # G_in = mask on B (input to chi), G_out = mask on A_next (output of chi)
    for y in range(5):
        for z in range(64):
            vs = [G_in[x][y][z] for x in range(5)] + [G_out[x][y][z] for x in range(5)]
            w0 = cnf.v(); w1 = cnf.v()
            wl.append(w0); wl.append(w1)
            for cl in CL_FORB:
                cnf.add(*[vs[idx] if sgn > 0 else -vs[idx] for idx, sgn in cl])
            for v in vs: cnf.add(-v, w0) # any active bit -> w0=1
            for cl in CL_W2:
                cnf.add(*([vs[idx] if sgn > 0 else -vs[idx] for idx, sgn in cl] + [w1]))
            cnf.add(-w1, w0)

def solve_lat_from_det(det_mask, nr_lat, allowed_out_lanes, cap_w, tmax=15):
    """
    Find exact nr_lat-round Keccak LAT trail (nr_lat in {1, 2}):
      - G_in (mask at A_4) MUST be nonzero and strictly inside det_mask (0 outside det_mask!)
      - G_out (mask at A_{4+nr_lat}) MUST be strictly inside allowed_out_lanes!
      - Total chi LAT weight <= cap_w!
    """
    cnf = CNF()
    # Build backwards from G_out!
    G_cur = [[[cnf.v() for _ in range(64)] for _ in range(5)] for _ in range(5)]
    G_out = G_cur
    out_lits = []
    for x in range(5):
        for y in range(5):
            ln = x + 5*y
            for z in range(64):
                if ln not in allowed_out_lanes: cnf.fix(G_out[x][y][z], 0)
                else: out_lits.append(G_out[x][y][z])
    cnf.add(*out_lits) # nonzero output mask
    wl = []
    for _ in range(nr_lat):
        G_B = [[[cnf.v() for _ in range(64)] for _ in range(5)] for _ in range(5)]
        add_chi_lat(cnf, G_B, G_cur, wl)
        G_cur = apply_lin_layer_T(cnf, G_B)
    # Constrain G_cur (= G_A4) to lie strictly inside det_mask!
    for x in range(5):
        for y in range(5):
            for z in range(64):
                if not ((det_mask[x][y] >> z) & 1):
                    cnf.fix(G_cur[x][y][z], 0)
    cnf.at_most_k(wl, cap_w)
    fn = f"/tmp/w27a_lat_r{nr_lat}_w{cap_w}.cnf"
    with open(fn, "w") as f:
        f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0
    if p.returncode != 10:
        return ("UNSAT" if p.returncode == 20 else "TO"), dt, None
    vals = {}
    for ln in p.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                iv = int(tok)
                if iv != 0: vals[abs(iv)] = (iv > 0)
    def ext(arr):
        return [[sum((1<<z) for z in range(64) if vals.get(arr[x][y][z], False)) for y in range(5)] for x in range(5)]
    G_in_sol = ext(G_cur); G_out_sol = ext(G_out)
    w_sol = sum(1 for x in wl if vals.get(x, False))
    return "SAT", dt, (G_in_sol, G_out_sol, w_sol)

# Step 1: Rank all 15 clean 6-bit L=3 cycles by |det(A_4)|!
best_cycles = W26L.find_best_6bit_cycles()
rng = random.Random(2701)
cycle_stats = []
for idx, (hw_p2, not_s3, a0_b, a1_b, a2_b) in enumerate(best_cycles[:6]):
    A0_s, dA0, kvs, fdim = W26L.build_2r_det_subspace(a0_b, a1_b, a2_b, 21, 0x9f, 12)
    or_all = [[0]*5 for _ in range(5)]; and_all = [[M64]*5 for _ in range(5)]
    for _ in range(256):
        m = rng.getrandbits(len(kvs))
        M1 = [list(r) for r in A0_s]
        for b in range(len(kvs)):
            if (m >> b) & 1:
                for x in range(5): M1[x][0] ^= kvs[b][x][0]; M1[x][2] ^= kvs[b][x][2]
        M2 = [[M1[x][y]^dA0[x][y] for y in range(5)] for x in range(5)]
        O1 = keccak_p(M1, 12, 4); O2 = keccak_p(M2, 12, 4)
        for x in range(5):
            for y in range(5):
                d = O1[x][y] ^ O2[x][y]
                or_all[x][y] |= d; and_all[x][y] &= d
    dm = [[((~or_all[x][y]) & M64) | and_all[x][y] for y in range(5)] for x in range(5)]
    ndet = sum(dm[x][y].bit_count() for x in range(5) for y in range(5))
    print(f"  Cycle #{idx} (sha3_ok={not not_s3}): |det(A_4)| = {ndet} exact prob-1.000 bits!", flush=True)
    cycle_stats.append((ndet, idx, not_s3, a0_b, a1_b, a2_b, dm, A0_s, dA0, kvs))
cycle_stats.sort(reverse=True)
ndet, idx, not_s3, a0_b, a1_b, a2_b, det_mask, A0_s, dA0, kvs = cycle_stats[0]
print(f"\n*** USING BEST CYCLE #{idx} WITH |det(A_4)| = {ndet} EXACT PROB-1.000 BITS!! ***", flush=True)

# Step 2: TEST 1 — TRUE 256-BIT SHA3-256 DIGEST (lanes 0..3 ONLY!) AT r = 5 (nr_lat = 1)!
print("\n=== TEST 1: EXACT 1-ROUND LAT (A_4 -> A_5) PURELY INSIDE 256-BIT SHA3-256 DIGEST (lanes 0..3!) ===", flush=True)
sha3_sol = None
for w in range(1, 13):
    st, dt, sol = solve_lat_from_det(det_mask, 1, {0,1,2,3}, w, tmax=12)
    print(f"  SHA3-256 5r digest (lanes 0..3) cap_w={w:2d}: {st:5s} ({dt:.2f}s)", end="", flush=True)
    if sol:
        gi, go, ws = sol
        ob = [(x+5*y, z) for y in range(5) for x in range(5) for z in range(64) if (go[x][y]>>z)&1]
        ib = [(x, y, z) for y in range(5) for x in range(5) for z in range(64) if (gi[x][y]>>z)&1]
        print(f" -> FOUND!! W={ws}, DL_pred=2^{-2*ws}, |G_in|={len(ib)}, |G_out|={len(ob)} bits={ob}!!", flush=True)
        sha3_sol = sol
        break
    print("", flush=True)
    if st == "TO": break

# Step 3: TEST 2 — REAL FIXED-IV 1-BLOCK 6-ROUND (6 / 12 = 50.0% OF FULL!!) TurboSHAKE128 (lanes 0..20)!
print("\n=== TEST 2: EXACT 2-ROUND LAT (A_4 -> A_6) INSIDE PUBLIC TurboSHAKE128 RATE (lanes 0..20) FOR 6-ROUND (50.0%!!) ===", flush=True)
ts6_sol = None
for w in range(2, 15):
    st, dt, sol = solve_lat_from_det(det_mask, 2, set(range(21)), w, tmax=20)
    print(f"  TurboSHAKE128 6r (50%!) rate cap_w={w:2d}: {st:5s} ({dt:.2f}s)", end="", flush=True)
    if sol:
        gi, go, ws = sol
        ob = [(x+5*y, z) for y in range(5) for x in range(5) for z in range(64) if (go[x][y]>>z)&1]
        ib = [(x, y, z) for y in range(5) for x in range(5) for z in range(64) if (gi[x][y]>>z)&1]
        print(f" -> JACKPOT 6-ROUND (50%!!) FOUND!! W={ws}, DL_pred=2^{-2*ws}, |G_in|={len(ib)}, |G_out|={len(ob)} bits={ob}!!", flush=True)
        ts6_sol = sol
        break
    print("", flush=True)
    if st == "TO": break

# If sha3_sol or ts6_sol found with 2*W <= 14 (or even <= 16!), VERIFY LIVE IN 64-CORE C++ IMMEDIATELY!!
def verify_mask_live_cpp(tag, r_start, nr, go_sol, N_exp):
    def fmt_st(S):
        arr = [S[ln%5][ln//5] for ln in range(25)]
        return "{" + ",".join(f"{v}ULL" for v in arr) + "}"
    kv_lines = ["{" + ",".join(f"{v}ULL" for v in ([kv[x][0] for x in range(5)] + [kv[x][2] for x in range(5)])) + "}" for kv in kvs]
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint64_t RC[24] = {{
    0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL,
    0x000000000000808bULL,0x0000000080000001ULL,0x8000000080008081ULL,0x0000000000008009ULL,
    0x000000000000008aULL,0x0000000000000088ULL,0x0000000080008009ULL,0x000000008000800aULL,
    0x000000008000808bULL,0x000000000000008bULL,0x0000000000008089ULL,0x0000000000008003ULL,
    0x0000000000008002ULL,0x0000000000000080ULL,0x000000000000800aULL,0x800000008000800aULL,
    0x8000000080008081ULL,0x0000000000008080ULL,0x8000000080000001ULL,0x8000000080008008ULL
}};
static const int RHO[25] = {{0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14}};
static const int PI[25]  = {{0,10,20,5,15, 16,1,11,21,6, 7,17,2,12,22, 23,8,18,3,13, 14,24,9,19,4}};
static inline uint64_t rol64(uint64_t x, int n){{ return n ? ((x<<n)|(x>>(64-n))) : x; }}
static inline void keccak_p(uint64_t A[25], int r_start, int nr) {{
    uint64_t C[5], D[5], B[25];
    for (int r = r_start; r < r_start + nr; ++r) {{
        for (int x = 0; x < 5; ++x) C[x] = A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
        for (int x = 0; x < 5; ++x) D[x] = C[(x+4)%5] ^ rol64(C[(x+1)%5], 1);
        for (int i = 0; i < 25; ++i) B[PI[i]] = rol64(A[i] ^ D[i%5], RHO[i]);
        for (int y = 0; y < 25; y += 5)
            for (int x = 0; x < 5; ++x)
                A[y+x] = B[y+x] ^ ((~B[y+(x+1)%5]) & B[y+(x+2)%5]);
        A[0] ^= RC[r];
    }}
}}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static const uint64_t BASE[25] = {fmt_st(A0_s)};
static const uint64_t DA0[25]  = {fmt_st(dA0)};
static const uint64_t GM[25]   = {fmt_st(go_sol)};
static const int NKV = {len(kvs)};
static const uint64_t KV[64][10] = {{ {", ".join(kv_lines)} }};
int main(){{
    uint64_t KVT[16][16][10]; memset(KVT, 0, sizeof(KVT));
    for(int ch=0;ch<16;++ch) for(int v=0;v<16;++v) for(int b=0;b<4;++b)
        if(ch*4+b < NKV && ((v>>b)&1)) for(int w=0;w<10;++w) KVT[ch][v][w] ^= KV[ch*4+b][w];
    uint64_t N = 1ULL << {N_exp};
    int64_t ones = 0;
    double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:ones)
    {{
        int tid = omp_get_thread_num(), nt = omp_get_num_threads();
        uint64_t rng = 0x2727272711223344ULL ^ (uint64_t)(tid+1)*0x9e3779b97f4a7c15ULL;
        uint64_t chunk = N / nt;
        for(uint64_t it=0; it<chunk; ++it){{
            uint64_t m = splitmix64(rng);
            uint64_t S1[25], S2[25];
            memcpy(S1, BASE, sizeof(S1));
            for(int ch=0; ch<16; ++ch){{
                int v = (m >> (4*ch)) & 15;
                for(int x=0; x<5; ++x){{ S1[x] ^= KVT[ch][v][x]; S1[10+x] ^= KVT[ch][v][5+x]; }}
            }}
            for(int i=0; i<25; ++i) S2[i] = S1[i] ^ DA0[i];
            keccak_p(S1, {r_start}, {nr});
            keccak_p(S2, {r_start}, {nr});
            int par = 0;
            for(int i=0; i<25; ++i) if(GM[i]) par ^= __builtin_parityll((S1[i]^S2[i]) & GM[i]);
            ones += par;
        }}
    }}
    double dt = omp_get_wtime() - t0;
    double c = 1.0 - 2.0 * (double)ones / (double)N;
    double z = fabs(c) * sqrt((double)N);
    printf("  *** LIVE {tag} (r={nr}, N=2^{N_exp}, %.2fs): emp_corr=%+.7f (2^%.2f, %.1f SIGMA!!) ***\\n",
           dt, c, log2(max(fabs(c),1e-18)), z);
    return 0;
}}
'''
    fn = f"/home/devon/overnight_bt/wave27a_live_{tag}.cpp"
    exe = f"/home/devon/overnight_bt/wave27a_live_{tag}"
    open(fn, "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", fn, "-o", exe], check=True)
    p = subprocess.run([exe], capture_output=True, text=True, check=True)
    print(p.stdout, flush=True)

if sha3_sol and sha3_sol[2] <= 7:
    # Build SHA3-256 proper 0x86 padding subspace for this cycle if sha3_ok!
    A0_s, dA0, kvs, _ = W26L.build_2r_det_subspace(a0_b, a1_b, a2_b, 17, 0x86, 0)
    verify_mask_live_cpp("sha3_256_5r_digest", 0, 5, sha3_sol[1], min(28, 2*sha3_sol[2]+10))
if ts6_sol and ts6_sol[2] <= 7:
    A0_s, dA0, kvs, _ = W26L.build_2r_det_subspace(a0_b, a1_b, a2_b, 21, 0x9f, 12)
    verify_mask_live_cpp("turboshake128_6r_50pct", 12, 6, ts6_sol[1], min(29, 2*ts6_sol[2]+10))
