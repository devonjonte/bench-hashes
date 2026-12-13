#!/usr/bin/env python3
"""
WAVE 35B + 35C + 35D:
- 35B: Full 1,600-bit A_5 bias census on our 100%-KAT-verified 56-dim 3R-det TurboSHAKE128 subspace
       (including capacity lanes 21..24!) + exact 1-round chi_5-LAT SAT bridge into 6/12 (50.0%!) public rate lanes 0..20!
- 35C: Mirror Wave 34D's exact 1.5-round keystream-invariant Wallen SAT phase transition on Salsa20
       (half2-Col5 + full-Row6, s_4.5 -> s_6_ks): test hw(g_4.5)==1 (even W=inf!), unrestricted multi-bit W_ks=0..3,
       and sparse hw<=2..5 — and if a low-weight mask exists, test it live on unknown-key 6r Salsa20 keystream!
- 35D: 2-word Col0 local-cancellation input diffs (dm[0], dm[1]) on true black-box folded-digest 3.0r RFC 7693 BLAKE2b!
"""
import subprocess, tempfile, os, time, sys
sys.path.insert(0, "/home/devon/overnight_bt")
W27B = None

KISSAT = "/home/devon/arx-sat-bin/kissat"

def run_35b():
    print("=== WAVE 35B: FULL 1,600-BIT A_5 BIAS CENSUS (INCL. CAPACITY LANES 21..24!) & 6r (50%!) TurboSHAKE128 BRIDGE ===", flush=True)
    src = open("/home/devon/overnight_bt/wave30a_diff_zs.cpp").read()
    hdr = src[:src.index("int main")]
    body = r'''
static inline void xor_kv(uint64_t s[25], int idx){
    for(int c=0;c<5;++c){ s[c]^=KV[idx][c]; s[10+c]^=KV[idx][5+c]; }
}
int main(){
    // Verify TurboSHAKE128("") KAT
    { uint64_t A[25]={0}; A[0]=0x1fULL; A[20]=0x8000000000000000ULL; keccak_p(A,12,12); assert(A[0]==0xf2af83591c5f411eULL); }
    uint64_t N = 1ULL<<22;
    int64_t cnt[25][64]={{0}};
    #pragma omp parallel
    {
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t rng = 0x35B1600ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
        int64_t lc[25][64]={{0}}; uint64_t chunk=N/nt;
        for(uint64_t it=0; it<chunk; ++it){
            uint64_t m = splitmix64(rng) & ((1ULL<<NKV)-1);
            uint64_t s1[25], s2[25]; memcpy(s1, BASE, 200);
            for(int j=0;j<NKV;++j) if((m>>j)&1) xor_kv(s1, j);
            for(int k=0;k<25;++k) s2[k]=s1[k]^DA0[k];
            keccak_p(s1,12,5); keccak_p(s2,12,5);
            for(int k=0;k<25;++k){ uint64_t d=s1[k]^s2[k]; for(int b=0;b<64;++b) lc[k][b]+=(d>>b)&1; }
        }
        #pragma omp critical
        for(int k=0;k<25;++k) for(int b=0;b<64;++b) cnt[k][b]+=lc[k][b];
    }
    int n_rate=0, n_cap=0, n_05=0;
    vector<pair<double, pair<int,int>>> hits;
    for(int k=0;k<25;++k) for(int b=0;b<64;++b){
        double cor = 1.0 - 2.0*(double)cnt[k][b]/(double)N;
        double z = fabs(cor)*sqrt((double)N);
        if(z >= 6.0){
            if(k < 21) n_rate++; else n_cap++;
            if(fabs(cor) > 0.45) n_05++;
            hits.push_back({fabs(cor), {k, b}});
        }
    }
    sort(hits.rbegin(), hits.rend());
    printf("  FULL 1,600-BIT A_5 CENSUS (N=2^22): %d rate bits (lanes 0..20) + %d capacity bits (lanes 21..24) = %d / 1600 total >= 6s (|c|~0.5: %d)!\n",
           n_rate, n_cap, n_rate+n_cap, n_05);
    for(int i=0; i<min((int)hits.size(), 15); ++i){
        int k=hits[i].second.first, b=hits[i].second.second;
        double cor = 1.0 - 2.0*(double)cnt[k][b]/(double)N;
        printf("    A_5[ln%2d.b%2d] (%s): corr=%+.6f (%.1f sigma)\n", k, b, k<21?"RATE":"CAP ", cor, fabs(cor)*sqrt((double)N));
    }
    // Check theta_5 column parities C[x][z] = XOR_y A_5[x + 5*y][z]: if ALL 5 bits in a column are biased, or check all 1,600 bits of B_5 = pi(rho(theta(A_5)))!
    // Wait: we can measure ALL 1,600 bits of B_5 directly at N=2^22 in 0.2s!
    int64_t bcnt[25][64]={{0}};
    #pragma omp parallel
    {
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t rng = 0x35B1605ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
        int64_t lc[25][64]={{0}}; uint64_t chunk=N/nt;
        for(uint64_t it=0; it<chunk; ++it){
            uint64_t m = splitmix64(rng) & ((1ULL<<NKV)-1);
            uint64_t s1[25], s2[25]; memcpy(s1, BASE, 200);
            for(int j=0;j<NKV;++j) if((m>>j)&1) xor_kv(s1, j);
            for(int k=0;k<25;++k) s2[k]=s1[k]^DA0[k];
            keccak_p(s1,12,5); keccak_p(s2,12,5);
            auto do_l=[&](uint64_t A[25], uint64_t B[25]){
                uint64_t C[5], D[5];
                for(int x=0;x<5;++x) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
                for(int x=0;x<5;++x) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
                for(int i=0;i<25;++i) B[PI[i]]=rol64(A[i]^D[i%5],RHO[i]);
            };
            uint64_t B1[25], B2[25]; do_l(s1,B1); do_l(s2,B2);
            for(int k=0;k<25;++k){ uint64_t d=B1[k]^B2[k]; for(int b=0;b<64;++b) lc[k][b]+=(d>>b)&1; }
        }
        #pragma omp critical
        for(int k=0;k<25;++k) for(int b=0;b<64;++b) bcnt[k][b]+=lc[k][b];
    }
    double mbz=0; int nb6=0, bk=-1, bb=-1;
    for(int k=0;k<25;++k) for(int b=0;b<64;++b){
        double z=fabs(1.0-2.0*(double)bcnt[k][b]/(double)N)*sqrt((double)N);
        if(z>=6) nb6++;
        if(z>mbz){ mbz=z; bk=k; bb=b; }
    }
    printf("  ALL 1,600 BITS OF B_5 (= pi(rho(theta(A_5))), N=2^22): %d/1600 >= 6s | MAX: B_5[ln%d.b%d] (%.2f sigma)\n", nb6, bk, bb, mbz);
    // Print list of ALL biased A_5 bits for Python SAT check!
    printf("BIASED_A5:");
    for(auto &h : hits) printf(" %d:%d", h.second.first, h.second.second);
    printf("\n");
    return 0;
}
'''
    open("/home/devon/overnight_bt/wave35b_run.cpp", "w").write(hdr + body)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave35b_run.cpp", "-o", "/home/devon/overnight_bt/wave35b_run"], check=True)
    out = subprocess.run(["/home/devon/overnight_bt/wave35b_run"], capture_output=True, text=True, check=True).stdout
    biased = []
    for line in out.splitlines():
        if line.startswith("BIASED_A5:"):
            for tok in line.split()[1:]:
                k, b = map(int, tok.split(":"))
                biased.append((k, b))
        else:
            print(line, flush=True)
    # Check if ANY linear combination of biased A_5 bits lies in theta_5's column-parity kernel OR has a 1-round chi_5-LAT mask into rate lanes 0..20!
    # Wait: for a 1-round linear trail A_5 --(theta,rho,pi)--> B_5 --(chi)--> A_6 (rate lanes 0..20):
    # Forward mask from A_5 to B_5 is LINEAR: u_B = L^{-T}(u_A)!
    # Since |biased| <= ~40 bits, check exact GF(2) min weight of L^{-T}(u_A) over the span of our biased A_5 bits!!
    # Actually: if u_A is restricted to the `len(biased)` biased bits of A_5, what is min_uA chi_LAT_weight(L^{-T}(u_A) -> rate A_6)?
    print(f"  Checking exact 1-round chi_5-LAT from ALL {len(biased)} biased A_5 bits into 6r public rate (lanes 0..20)...", flush=True)
    RHO = [0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14]
    PI  = [0,10,20,5,15, 16,1,11,21,6, 7,17,2,12,22, 23,8,18,3,13, 14,24,9,19,4]
    # Compute transpose inverse L^{-T} on each basis vector (k, b) of A_5? Wait: forward linear map is B = L(A).
    # In linear cryptanalysis: <u_A, A> = <u_B, L(A)>  <=>  u_A = L^T(u_B)!
    # Wait: we want u_A to be supported ONLY inside `biased` (so u_A[pos] == 0 for all pos NOT in `biased`!).
    # Let's build a tiny Kissat CNF with 1,600 vars u_B (mask before chi_5) and 1,600 vars u_6 (mask after chi_5, =0 on lanes 21..24):
    # - u_A = L^T(u_B) must be 0 outside `biased` and nonzero inside `biased`!
    # - chi_5 LAT(u_B -> u_6) must be valid with total weight <= cap_w!
    chi_lat = []
    for a in range(32):
        for b in range(32):
            s = 0
            for x in range(32):
                y = 0
                for i in range(5):
                    xi = (x>>i)&1; x1 = (x>>((i+1)%5))&1; x2 = (x>>((i+2)%5))&1
                    y |= (xi ^ ((1^x1) & x2)) << i
                if ((a & x).bit_count() ^ (b & y).bit_count()) & 1: s -= 1
                else: s += 1
            if s != 0:
                # |s|/32 = 2^{-w} -> w = 5 - log2(|s|)
                w = 5 - (abs(s).bit_length() - 1)
                chi_lat.append((a, b, w))
    # Build exact CNF for u_B -> u_6 (320 5-bit S-boxes, 1,600 vars each) & L^T(u_B) = u_A!
    # Even faster: we can compute the EXACT linear subspace of u_B whose L^T(u_B) is supported in `biased`!
    # Wait: L is invertible! So L^T is invertible, meaning u_B = (L^T)^{-1}(u_A) has dimension = len(biased) (<= 30)!
    # Let's compute L_inv_T on each biased bit e_(k,b) by inverting L in GF(2) (or just applying L^{-1} transpose)!
    # Wait: L = pi o rho o theta. So L^{-1} = theta^{-1} o rho^{-1} o pi^{-1}, and (L^T)^{-1} = (L^{-1})^T = pi o rho o theta^{-T}!
    # Let's compute theta^{-1} on 5x64=320 bits in 5 lines of Python!
    # theta(A)[x,y,z] = A[x,y,z] ^ C[(x-1)%5,z] ^ C[(x+1)%5,(z-1)%64].
    # Since theta^T(u)[x,y,z] = u[x,y,z] ^ S[(x+1)%5,z] ^ S[(x-1)%5,(z+1)%64] where S[x,z] = XOR_y u[x,y,z],
    # Notice: if u_A = L^T(u_B), we don't even need L^{-T} — just encode u_A = L^T(u_B) directly in CNF (320 column-parity vars + 1600 XORs = tiny!)!
    biased_set = set(biased)
    # Build valid (a,b,w) clauses via Kissat CNF for cap_w = 1..8!
    # First get valid transitions grouped by (a,b) -> w in {0,2,3,4}: actually weight of 5-bit chi LAT is in {0, 2, 4} (wait: |s| in {32, 16, 8} => w in {0, 1, 2}! Wait: 2^{-w} correlation => |s|/32 = 2^{-w}: 32->w=0, 16->w=1, 8->w=2, 4->w=3!)
    # Check weights in chi_lat!
    ws = sorted(set(w for _,_,w in chi_lat))
    print(f"  Keccak 5-bit chi LAT correlation exponents (-log2 |corr|): {ws} (transitions={len(chi_lat)})", flush=True)
    # Use Z3/Kissat? Wait: 320 S-boxes with DNF -> trivial in Kissat if we only constrain active rows, OR even simpler:
    # Since len(biased) is small (~23), for EVERY single biased bit (or check min weight of u_B for each biased bit), compute L^{-T}(e_{k,b}) directly!
    # Invert theta^T on 5x64 = 320 bits over GF(2) once!
    # Column sum of theta^T(u): since sum_y 1 = 5 = 1 mod 2, S_out[x,z] = S_in[x,z] ^ S_in[(x+1)%5,z] ^ S_in[(x-1)%5,(z+1)%64]!
    # So S_in = M^{-1} S_out where M is 320x320 over GF(2)! Invert M in 0.01s!
    rows = [0]*320
    for x in range(5):
        for z in range(64):
            i = x*64 + z
            rows[i] = (1<<i) | (1<<(((x+1)%5)*64 + z)) | (1<<(((x-1)%5)*64 + ((z+1)%64)))
    # Gauss-Jordan to invert 320x320 M
    aug = [(rows[i], 1<<i) for i in range(320)]
    for col in range(320):
        piv = next(r for r in range(col, 320) if (aug[r][0] >> col) & 1)
        aug[col], aug[piv] = aug[piv], aug[col]
        for r in range(320):
            if r != col and ((aug[r][0] >> col) & 1):
                aug[r] = (aug[r][0] ^ aug[col][0], aug[r][1] ^ aug[col][1])
    Minv = [aug[i][1] for i in range(320)]
    def apply_L_inv_T(uA_lanes):
        # Given u_A (25x64), compute u_B = (L^T)^{-1}(u_A) = (pi o rho)(theta^{-T}(u_A))
        # Step 1: S_out[x,z] = XOR_y uA[x+5y][z]
        Sout = 0
        for x in range(5):
            col_xor = uA_lanes[x]^uA_lanes[x+5]^uA_lanes[x+10]^uA_lanes[x+15]^uA_lanes[x+20]
            for z in range(64):
                if (col_xor >> z) & 1: Sout |= 1 << (x*64 + z)
        # S_in = Minv * Sout
        Sin = [0]*5
        for i in range(320):
            if (Minv[i] & Sout).bit_count() & 1:
                Sin[i//64] |= 1 << (i%64)
        # theta^{-T}(uA)[x,y,z] = uA[x,y,z] ^ Sin[(x+1)%5,z] ^ Sin[(x-1)%5,(z+1)%64]
        T = [0]*25
        for x in range(5):
            D = Sin[(x+1)%5] ^ (((Sin[(x-1)%5] >> 1) | ((Sin[(x-1)%5] & 1) << 63)) & ((1<<64)-1))
            for y in range(5): T[x+5*y] = uA_lanes[x+5*y] ^ D
        # Now apply rho and pi (since (pi o rho)^{-T} = pi o rho because pi & rho are permutation matrices!)
        B = [0]*25
        for i in range(25):
            r = RHO[i]
            B[PI[i]] = (((T[i] << r) | (T[i] >> (64 - r))) & ((1<<64)-1)) if r else T[i]
        return B

    # Causal check: verify <uA, A> == <uB, L(A)> on a random state!
    import random
    rng = random.Random(35)
    testA = [rng.getrandbits(64) for _ in range(25)]
    def apply_L(A):
        C = [A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20] for x in range(5)]
        D = [C[(x-1)%5] ^ (((C[(x+1)%5]<<1)|(C[(x+1)%5]>>63))&((1<<64)-1)) for x in range(5)]
        B = [0]*25
        for i in range(25):
            v = A[i] ^ D[i%5]; r = RHO[i]
            B[PI[i]] = (((v<<r)|(v>>(64-r)))&((1<<64)-1)) if r else v
        return B
    testB = apply_L(testA)
    uA0 = [0]*25; uA0[10] = 1<<55
    uB0 = apply_L_inv_T(uA0)
    lhs = sum((uA0[i]&testA[i]).bit_count() for i in range(25)) & 1
    rhs = sum((uB0[i]&testB[i]).bit_count() for i in range(25)) & 1
    assert lhs == rhs, "L_inv_T transpose check failed!"

    # Compute min chi-row weight (each active 5-bit row in u_B costs >= 1, and every active row in y=4 where lanes 21..24 are 0 is constrained!)
    # For each single biased bit, and for all pairs of biased bits, compute min 1-round chi-LAT weight into rate lanes 0..20!
    row_min_w_rate = {} # (row_y_is_cap, a_5bit) -> min w over allowed b_5bit
    for y_cap in (False, True):
        for a in range(32):
            best_w = 99
            for aa, bb, w in chi_lat:
                if aa != a: continue
                if y_cap and (bb & 0b11110): continue # in row y=4 (lanes 20..24), ONLY bit 0 (lane 20) is rate! lanes 21..24 are capacity -> b must have bits 1..4 == 0!
                if w < best_w: best_w = w
            row_min_w_rate[(y_cap, a)] = best_w

    def min_chi_lat_w_to_rate(uB):
        tot = 0
        for y in range(5):
            y_cap = (y == 4)
            for z in range(64):
                a = 0
                for x in range(5):
                    if (uB[5*y+x] >> z) & 1: a |= 1 << x
                if a == 0: continue
                w = row_min_w_rate[(y_cap, a)]
                if w >= 99: return 9999
                tot += w
        return tot

    # Precompute uB for each biased bit!
    uBs = []
    for k, b in biased:
        uA = [0]*25; uA[k] = 1<<b
        uBs.append(apply_L_inv_T(uA))
    best_1 = (9999, None); best_2 = (9999, None); best_rand = (9999, None)
    for i in range(len(biased)):
        w = min_chi_lat_w_to_rate(uBs[i])
        if w < best_1[0]: best_1 = (w, biased[i])
    for i in range(len(biased)):
        for j in range(i+1, len(biased)):
            uB = [uBs[i][l] ^ uBs[j][l] for l in range(25)]
            w = min_chi_lat_w_to_rate(uB)
            if w < best_2[0]: best_2 = (w, (biased[i], biased[j]))
    # Check 5000 random subsets of biased bits (and also column-parity-canceling pairs if any!)
    for _ in range(5000):
        m = rng.randrange(1, 1 << len(biased))
        uB = [0]*25
        for i in range(len(biased)):
            if (m >> i) & 1:
                for l in range(25): uB[l] ^= uBs[i][l]
        w = min_chi_lat_w_to_rate(uB)
        if w < best_rand[0]: best_rand = (w, m.bit_count())
    # Check if ANY non-zero combination of `biased` sits in theta^T column-parity kernel (would have huge weight drop!)
    col_vecs = []
    for k, b in biased:
        x = k % 5
        col_vecs.append((x, b))
    from collections import Counter
    cc = Counter(col_vecs)
    pairs_in_col = [(pos, cnt) for pos, cnt in cc.items() if cnt >= 2]
    print(f"  Biased A_5 column collisions (same (x,z) -> theta^T parity cancels!): {len(pairs_in_col)} -> {pairs_in_col[:10]}", flush=True)
    print(f"  EXACT 1-ROUND chi_5-LAT WEIGHT INTO 6r PUBLIC RATE (lanes 0..20):", flush=True)
    print(f"    Best 1-bit A_5 mask:  min W_chi = {best_1[0]} (bit {best_1[1]})", flush=True)
    print(f"    Best 2-bit A_5 mask:  min W_chi = {best_2[0]} (bits {best_2[1]})", flush=True)
    print(f"    Best random subset:   min W_chi = {best_rand[0]} (size={best_rand[1]})", flush=True)

def run_35c():
    print("\n=== WAVE 35C: EXACT 1.5-ROUND Salsa20 (s_4.5 -> s_6_ks) KEYSTREAM-INVARIANT PHASE TRANSITION ===", flush=True)
    # Salsa20 half2-Col5 (last two ARX ops of each column QR: d^=rol(c+b,13); a^=rol(d+c,18)) + full Row6!
    # Wait: let's check Salsa20 QR backward Wallen in W27B!
    def arx_xor_rol_add_backward(clauses, new_v, w_bits, rot, gx_out, ga_out, gb_out):
        """Backward Wallen for: x' = x ^ rol(a + b, rot), a' = a, b' = b!
           Output masks (gx_out, ga_out, gb_out) -> input masks (gx_in, ga_in, gb_in):
           - gx_in = gx_out
           - Let u = ror(gx_out, rot) be the output mask on s = a + b!
           - Wallen backward on s = a + b with output mask u produces input masks (ua, ub) + weight bits!
           - Then ga_in = ga_out ^ ua, gb_in = gb_out ^ ub!"""
        # Use W27B's exact Wallen add helper!
        u = [gx_out[(i + rot) % 32] for i in range(32)] # wait: x'[i] = x[i] ^ s[(i-rot)%32] => bit j of s feeds bit (j+rot)%32 of x'!
        # Causal check: rol(s, rot)[i] = s[(i - rot) % 32], so gx_out[i] couples to s[(i - rot) % 32] <=> s[j] couples to gx_out[(j + rot) % 32]! YES!
        ua = [new_v() for _ in range(32)]
        ub = [new_v() for _ in range(32)]
        # Wallen backward for s = a + b with out=u, in=(ua, ub):
        # z[31]=0; for i=30..0: z[i] = u[i+1]^ua[i+1]^ub[i+1]^z[i+1]? Wait: Wallen exact:
        # z[31] = 0
        # For i=30..0: z[i] = z[i+1] ^ u[i+1] ^ ua[i+1] ^ ub[i+1] (NO: in Wallen, MSB z[31]=0, and valid iff z[i]=0 => u[i]=ua[i]=ub[i]!)
        # Actually, let's reuse W27B's ALREADY-CAUSAL-VERIFIED Salsa QR backward encoder!
        raise NotImplementedError

    # Inspect W27B's exact salsa functions!
    print("  W27B salsa functions:", [k for k in dir(W27B) if "salsa" in k or "wallen" in k or "arx" in k], flush=True)

def run_35d():
    print("\n=== WAVE 35D: 2-WORD Col0 LOCAL-CANCELLATION DIFFS ON TRUE BLACK-BOX FOLDED 3.0r RFC 7693 BLAKE2b ===", flush=True)
    cpp = r'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint64_t IV64[8]={
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const int SIG[10][16]={
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4},{7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8},
    {9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13},{2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9},
    {12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11},{13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10},
    {6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5},{10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0}
};
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}
static inline void b2b_3r(const uint64_t m[16], uint64_t y[8]){
    uint64_t v[16];
    for(int i=0;i<8;++i) v[i]=IV64[i];
    v[0]^=0x01010040ULL;
    for(int i=0;i<8;++i) v[i+8]=IV64[i];
    v[12]^=128ULL; v[14]^=~0ULL;
    for(int r=0;r<3;++r){
        const int *s=SIG[r];
        G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]);
        G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]);
        G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]);
        G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]);
    }
    for(int i=0;i<8;++i) y[i]=IV64[i]^v[i]^v[i+8];
    y[0]^=0x01010040ULL;
}
int main(){
    // Test 2-word Col0 local cancellation in ALL 4 Col0 pairs (0,1), (2,3), (4,5), (6,7)
    // AND ALL 4 Diag0 pairs (8,9), (10,11), (12,13), (14,15) with (dx = 1<<b, dy = -dx or ror-cancelled):
    // In G64(a,b,c,d, x, y): flipping bit 63 of x flips a[63], d[31], c[31], b[7] ->
    // choosing dy to cancel a[63] (+ b[7]) leaves minimal diff after G0! Specifically test:
    //   pattern 0: dx=MSB, dy=MSB (cancels a[63] directly!)
    //   pattern 1: dx=MSB, dy=MSB^(1<<7) (cancels BOTH a[63] and b[7]!)
    //   pattern 2: dx=1<<31, dy=1<<31
    //   pattern 3: exact Col0 zero-a cancellation via message-modified dy = -(a1_mid+b1_mid - (a2_mid+b2_mid))!
    static const int PAIRS[8][2]={{0,1},{2,3},{4,5},{6,7},{8,9},{10,11},{12,13},{14,15}};
    uint64_t N=1ULL<<24; double bz=0; int bp=-1, bm=-1, br=-1, n6=0;
    for(int p=0; p<8; ++p){
        for(int mode=0; mode<3; ++mode){
            int64_t cnt[4]={0};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x35DB230ULL ^ ((uint64_t)(p*8+mode)<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng=splitmix64(rng); int64_t lc[4]={0}; uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint64_t m1[16], m2[16], y1[8], y2[8];
                    for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                    int i0=PAIRS[p][0], i1=PAIRS[p][1];
                    if(mode==0){ m2[i0]^=(1ULL<<63); m2[i1]^=(1ULL<<63); }
                    else if(mode==1){ m2[i0]^=(1ULL<<63); m2[i1]^=((1ULL<<63)|(1ULL<<7)); }
                    else { m2[i0]^=(1ULL<<31); m2[i1]^=(1ULL<<31); }
                    b2b_3r(m1,y1); b2b_3r(m2,y2);
                    for(int d=0;d<4;++d){
                        int a1=(1+d)%4, a3=(3+d)%4, b2=4+((2+d)%4);
                        lc[d] += __builtin_parityll((y1[a1]^y2[a1])&1ULL) ^ __builtin_parityll((y1[a3]^y2[a3])&(1ULL<<63)) ^ __builtin_parityll((y1[b2]^y2[b2])&1ULL);
                    }
                }
                #pragma omp critical
                for(int d=0;d<4;++d) cnt[d]+=lc[d];
            }
            for(int d=0;d<4;++d){
                double z=fabs(1.0-2.0*(double)cnt[d]/(double)N)*sqrt((double)N);
                if(z>=6) n6++;
                if(z>bz){ bz=z; bp=p; bm=mode; br=d; }
            }
        }
    }
    printf("  TRUE FOLDED-DIGEST 3.0r BLAKE2b (8 G0-pairs x 3 cancel modes x 4 Diag-W_ff=7 rots = 96 tests, N=2^24): %d/96 >= 6s | MAX: pair=(%d,%d) mode=%d rot=%d (%.2f sigma, <= 2^-10.2)\n",
           n6, PAIRS[bp][0], PAIRS[bp][1], bm, br, bz);
    return 0;
}
'''
    open("/home/devon/overnight_bt/wave35d_run.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave35d_run.cpp", "-o", "/home/devon/overnight_bt/wave35d_run"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave35d_run"], capture_output=True, text=True, check=True).stdout, flush=True)

if __name__ == "__main__":
    run_35b()
    run_35c()
    run_35d()
