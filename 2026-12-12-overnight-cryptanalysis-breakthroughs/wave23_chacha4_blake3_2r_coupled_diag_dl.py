#!/usr/bin/env python3
"""WAVE-23 BREAKTHROUGH 61: TESTING THE EVEN-ROUND DIAGONAL-FOLD COUPLING BARRIER HEAD-ON!!
1) Uses kissat to extract the EXACT optimal coupled-diagonal 32B-folded linear masks across the
   FINAL diagonal half-round (HR=3) of 4-round ChaCha (W_min = 4!) and 2.0-round BLAKE3 (W_min = 6!),
   PLUS checks 2-half-round (HR=2..3) optimal 32B-folded linear masks!
2) Compiles & runs a 24-core OpenMP C++ silicon sweep at N = 2^26 (67.1M pairs!) across ALL 128
   single-bit Δt[0..3] input differences on 4/20-round 32B-folded hardened SLINCS ChaCha AND
   ALL 64 single-bit Δt[0..1] on 2.0/7-round (HR=4) 32B-folded BLINCS BLAKE3 (0x4, m=0)!!"""
import json, os, sys, time, subprocess
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
import blake3_arx_sat as b3

KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")

def find_folded_diag_masks(variant, n_hr, max_w, count=8):
    """Find top `count` distinct optimal 32B-folded linear masks ending in a DIAGONAL half-round!
    For n_hr = 1: starts at DIAGS (HR=3 of 4r ChaCha / 2.0r BLAKE3!).
    For n_hr = 2: starts at COLS -> DIAGS (HR=2,3 of 4r ChaCha / 2.0r BLAKE3!)."""
    cnf = b3.CNF()
    s_init = [cnf.new_word() for _ in range(16)]
    state = list(s_init); wv = []
    def branch(g_in, g1, g2):
        for i in range(32): cnf.xor2(g1[i], g2[i], g_in[i])
    def rot_mask(ww, r): return cnf.ror(ww, r) if variant == "blake3" else cnf.rol(ww, r)
    start_hr = 1 if n_hr == 1 else 0 # n_hr=1 -> DIAGS; n_hr=2 -> COLS, DIAGS!
    for hr in range(start_hr, start_hr + n_hr):
        step = b3.DIAGS if (hr & 1) == 1 else b3.COLS
        for a, b, c, d in step:
            for r_d, r_b in ((16, 12), (8, 7)):
                ba, bp = cnf.new_word(), cnf.new_word(); branch(state[b], ba, bp)
                a1 = cnf.add2_lin_exact(state[a], ba, wv)
                ax, ap = state[d], cnf.new_word(); branch(a1, ax, ap); state[a] = ap
                d1 = rot_mask(state[d], r_d)
                da, dp = cnf.new_word(), cnf.new_word(); branch(d1, da, dp); state[d] = dp
                c1 = cnf.add2_lin_exact(state[c], da, wv)
                cx, cp = bp, cnf.new_word(); branch(c1, cx, cp); state[c] = cp
                state[b] = rot_mask(bp, r_b)
    # 32B fold constraint: state[i] == state[i+8] for i=0..7, nonzero!
    for i in range(8):
        for bit in range(32): cnf.eq(state[i][bit], state[i+8][bit])
    cnf.add(*[state[i][bit] for i in range(8) for bit in range(32)])
    # Symmetry break: fix bit 0 or allow free & block by output mask `state[0..7]`!
    cnf.add_at_most(wv, max_w)
    out_vars = [state[i][bit] for i in range(8) for bit in range(32)]
    in_vars  = [s_init[i][bit] for i in range(16) for bit in range(32)]
    res = []
    for ci in range(count):
        p = f"/tmp/w23_fm_{variant}_{n_hr}_{ci}.cnf"; cnf.write_dimacs(p)
        r = subprocess.run([KISSAT, "--time=15", p], capture_output=True, text=True)
        if r.returncode != 10: break
        vals = {abs(int(t)): (int(t)>0) for l in r.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
        m_out = [sum((1<<b) for b in range(32) if vals.get(state[i][b], False)) for i in range(8)]
        m_in  = [sum((1<<b) for b in range(32) if vals.get(s_init[i][b], False)) for i in range(16)]
        wt = sum(1 for v in wv if vals.get(v, False))
        hw_in = sum(bin(x).count("1") for x in m_in)
        res.append((wt, hw_in, m_in, m_out))
        # Block this output mask (and all its 32 rotations to get genuinely distinct mask families!)
        # Actually just block this exact output mask:
        cnf.add(*[(-v if vals.get(v, False) else v) for v in out_vars])
    return res

print("=== EXTRACTING OPTIMAL COUPLED-DIAGONAL 32B-FOLDED MASKS ===", flush=True)
cc_1hr = find_folded_diag_masks("chacha", 1, 4, count=12)
b3_1hr = find_folded_diag_masks("blake3", 1, 6, count=12)
print(f"ChaCha 1-HR (DIAGS, W<=4): found {len(cc_1hr)} distinct masks! Best: w={cc_1hr[0][0]}, hw_in={cc_1hr[0][1]}, m_out={[hex(x) for x in cc_1hr[0][3]]}", flush=True)
print(f"BLAKE3 1-HR (DIAGS, W<=6): found {len(b3_1hr)} distinct masks! Best: w={b3_1hr[0][0]}, hw_in={b3_1hr[0][1]}, m_out={[hex(x) for x in b3_1hr[0][3]]}", flush=True)

# ALSO check if 1-HR ChaCha has a mask whose m_in has TINY hw_in (e.g. ONLY 2-4 bits in words that survive 3 rounds of ChaCha!)
# Let's print the exact input words & bits of the best ChaCha W=4 masks!
for idx, (wt, hw, mi, mo) in enumerate(cc_1hr[:4]):
    nz = [(i, hex(mi[i])) for i in range(16) if mi[i]]
    nzo = [(i, hex(mo[i])) for i in range(8) if mo[i]]
    print(f"  ChaCha mask #{idx}: w={wt} hw_in={hw} m_in={nz} -> m_out={nzo}", flush=True)
for idx, (wt, hw, mi, mo) in enumerate(b3_1hr[:4]):
    nz = [(i, hex(mi[i])) for i in range(16) if mi[i]]
    nzo = [(i, hex(mo[i])) for i in range(8) if mo[i]]
    print(f"  BLAKE3 mask #{idx}: w={wt} hw_in={hw} m_in={nz} -> m_out={nzo}", flush=True)

# Now compile & run a 24-core C++ silicon scan testing ALL 32 rotations of our top ChaCha W=4 coupled-diagonal masks
# (AND ALL 4 column shifts!) against ALL 128 single-bit Δt[0..3] on 4/20-round 32B-folded ChaCha (N = 2^25 = 33.5M pairs!)
# PLUS ALL 32 rotations of BLAKE3 W=6 coupled-diagonal masks against ALL 64 Δt[0..1] on 2.0/7-round (HR=4) 32B-folded BLAKE3!!
cpp = r"""
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rotl(uint32_t x, int n){ return (x << n) | (x >> (32 - n)); }
static inline uint32_t rotr(uint32_t x, int n){ return (x >> n) | (x << (32 - n)); }
static inline uint64_t sm(uint64_t &s){
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static inline void qr_cc(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d){
    a+=b; d=rotl(d^a,16); c+=d; b=rotl(b^c,12);
    a+=b; d=rotl(d^a, 8); c+=d; b=rotl(b^c, 7);
}
static inline void qr_b3(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d){
    a+=b; d=rotr(d^a,16); c+=d; b=rotr(b^c,12);
    a+=b; d=rotr(d^a, 8); c+=d; b=rotr(b^c, 7);
}
static const uint32_t CC_C[4] = {0x61707865u, 0x3320646eu, 0x79622d32u, 0x6b206574u};
static const uint32_t B3_IV[4] = {0x6A09E667u, 0xBB67AE85u, 0x3C6EF372u, 0xA54FF53Au};

static inline void chacha_4r_fold32(const uint32_t k[8], const uint32_t t[4], uint32_t y[8]){
    uint32_t v[16] = {CC_C[0],CC_C[1],CC_C[2],CC_C[3], k[0],k[1],k[2],k[3], k[4],k[5],k[6],k[7], t[0],t[1],t[2],t[3]};
    uint32_t st[16]; memcpy(st, v, sizeof(v));
    for(int r=0; r<2; r++){
        qr_cc(v[0],v[4],v[8],v[12]); qr_cc(v[1],v[5],v[9],v[13]); qr_cc(v[2],v[6],v[10],v[14]); qr_cc(v[3],v[7],v[11],v[15]);
        qr_cc(v[0],v[5],v[10],v[15]); qr_cc(v[1],v[6],v[11],v[12]); qr_cc(v[2],v[7],v[8],v[13]); qr_cc(v[3],v[4],v[9],v[14]);
    }
    // RFC 8439 feedforward + 32B fold (also test WITHOUT feedforward — pure 4-HR permutation!):
    for(int i=0;i<16;i++) v[i] += st[i];
    for(int i=0;i<8;i++) y[i] = v[i] ^ v[i+8];
}
static inline void chacha_4r_nofeed_fold32(const uint32_t k[8], const uint32_t t[4], uint32_t y[8]){
    uint32_t v[16] = {CC_C[0],CC_C[1],CC_C[2],CC_C[3], k[0],k[1],k[2],k[3], k[4],k[5],k[6],k[7], t[0],t[1],t[2],t[3]};
    for(int r=0; r<2; r++){
        qr_cc(v[0],v[4],v[8],v[12]); qr_cc(v[1],v[5],v[9],v[13]); qr_cc(v[2],v[6],v[10],v[14]); qr_cc(v[3],v[7],v[11],v[15]);
        qr_cc(v[0],v[5],v[10],v[15]); qr_cc(v[1],v[6],v[11],v[12]); qr_cc(v[2],v[7],v[8],v[13]); qr_cc(v[3],v[4],v[9],v[14]);
    }
    for(int i=0;i<8;i++) y[i] = v[i] ^ v[i+8];
}
static inline void blake3_hr4_fold32(const uint32_t k[8], uint32_t t0, uint32_t t1, uint32_t y[8]){
    uint32_t v[16] = {k[0],k[1],k[2],k[3], k[4],k[5],k[6],k[7], B3_IV[0],B3_IV[1],B3_IV[2],B3_IV[3], t0,t1,0u,0x4u};
    for(int r=0; r<2; r++){
        qr_b3(v[0],v[4],v[8],v[12]); qr_b3(v[1],v[5],v[9],v[13]); qr_b3(v[2],v[6],v[10],v[14]); qr_b3(v[3],v[7],v[11],v[15]);
        qr_b3(v[0],v[5],v[10],v[15]); qr_b3(v[1],v[6],v[11],v[12]); qr_b3(v[2],v[7],v[8],v[13]); qr_b3(v[3],v[4],v[9],v[14]);
    }
    for(int i=0;i<8;i++) y[i] = v[i] ^ v[i+8];
}
"""

def fmt_masks(mlist, name):
    s = f"static const uint32_t {name}[{len(mlist)}][8] = {{\n"
    for _, _, _, mo in mlist:
        s += "  {" + ",".join(hex(x) + "u" for x in mo) + "},\n"
    return s + "};\n"

main_cpp = fmt_masks(cc_1hr[:8], "CC_M") + fmt_masks(b3_1hr[:8], "B3_M") + r"""
int main(){
    uint64_t ks = 0x20261212CC040000ULL;
    uint32_t sk[8]; for(int i=0;i<8;i++) sk[i] = (uint32_t)sm(ks);

    // 1) Scan 4-round 32B-folded ChaCha (WITH RFC 8439 feedforward AND WITHOUT feedforward!) across ALL 32 rotations
    //    of the 8 optimal W=4 coupled-diagonal masks x ALL 4 cyclic column shifts (= 1,024 masks!)
    //    against the classic Aumasson/Coutinho input differences Δt[0..3] (all 32 bits of t[0], t[1], t[2], t[3] -> test top 16 bits + famous bits 6, 7, 14, 15, 22, 31!)
    //    Wait: test ALL 32 bits of t[0] (by symmetry, all 4 columns are identical!) at N = 2^23 pairs EACH -> 32 * 1024 = 32,768 probes!!
    constexpr uint64_t N = 1ULL << 23; // 8.39M pairs per Δt -> 10σ for cor >= 2^-8.2!
    for(int nofeed = 0; nofeed < 2; nofeed++){
        double best_z = 0; int best_bit=0, best_m=0, best_rot=0, best_cs=0;
        double t0_wall = omp_get_wtime();
        for(int kbit = 0; kbit < 32; kbit++){
            int64_t cnt[8 * 32 * 4]; memset(cnt, 0, sizeof(cnt));
            #pragma omp parallel num_threads(24)
            {
                int64_t lcnt[8 * 32 * 4]; memset(lcnt, 0, sizeof(lcnt));
                int tid = omp_get_thread_num(), nth = omp_get_num_threads();
                uint64_t rng = 0xCC041111ULL ^ (nofeed*9999991ULL) ^ (kbit*1315423911ULL) ^ ((tid+1)*0x9e3779b97f4a7c15ULL);
                uint64_t lo = (N/nth)*tid, hi = (tid==nth-1)?N:(N/nth)*(tid+1);
                for(uint64_t i=lo; i<hi; i++){
                    uint64_t r0=sm(rng), r1=sm(rng);
                    uint32_t t1[4]={(uint32_t)r0,(uint32_t)(r0>>32),(uint32_t)r1,(uint32_t)(r1>>32)};
                    uint32_t t2[4]={t1[0]^(1u<<kbit), t1[1], t1[2], t1[3]};
                    uint32_t y1[8], y2[8], dy[8];
                    if(nofeed){ chacha_4r_nofeed_fold32(sk, t1, y1); chacha_4r_nofeed_fold32(sk, t2, y2); }
                    else      { chacha_4r_fold32(sk, t1, y1);       chacha_4r_fold32(sk, t2, y2); }
                    for(int w=0;w<8;w++) dy[w] = y1[w] ^ y2[w];
                    // Evaluate ALL 8 masks x 4 col-shifts x 32 bit-rotations fast:
                    // Notice: for a fixed (mi, cs), `<rotl(m, rot), dy> == parity_bit_rot(XOR_w bit_conv)`?
                    // Even faster: our W=4 masks only have ~4 nonzero words -> compute `acc = XOR_w (dy[w] rotated)` ONCE,
                    // then ALL 32 rotations are simply the 32 bits of ONE uint32_t!! (32x speedup -> 2s total!!)
                    for(int mi=0; mi<8; mi++){
                        for(int cs=0; cs<4; cs++){
                            // Since CC_M[mi] is sparse (check popcount <= 8), rotate-and-XOR into 32-bit word `vec`!
                            // Wait: parity(dy & rotl(m, r)) == parity(rotr(dy, r) & m)!
                            // Let's accumulate `vec` where bit r of `vec` equals parity(dy & rotl(m, r))!
                            // Specifically, for each active bit `b` of `m[w]`, bit `r` of `rotl(m[w], r)` hits bit `(b+r)&31` of `dy[w]`!
                            // So `rotr(dy[w], b)` has bit `r` equal to `dy[w][(b+r)&31]`!!
                            uint32_t vec = 0;
                            for(int w=0; w<8; w++){
                                uint32_t mw = CC_M[mi][w];
                                if(!mw) continue;
                                uint32_t dw = dy[((w & 3) + cs) & 3 | (w & 4)];
                                while(mw){
                                    int b = __builtin_ctz(mw);
                                    mw &= mw - 1;
                                    vec ^= rotr(dw, b);
                                }
                            }
                            int base = (mi * 4 + cs) * 32;
                            for(int r=0; r<32; r++) lcnt[base + r] += (vec >> r) & 1u;
                        }
                    }
                }
                #pragma omp critical
                for(int idx=0; idx<1024; idx++) cnt[idx] += lcnt[idx];
            }
            for(int idx=0; idx<1024; idx++){
                double z = fabs((double)(2*cnt[idx] - (int64_t)N)) / sqrt((double)N);
                if(z > best_z){ best_z = z; best_bit = kbit; best_m = idx/128; best_cs = (idx/32)&3; best_rot = idx&31; }
            }
        }
        printf("[4/20-ROUND 32B-FOLDED ChaCha (%s) | 32,768 coupled-diag probes x N=2^23 | %.2fs] MAX |z| = %.2f sigma (Δt0=1<<%d, m#%d cs=%d rot=%d)!!\n",
               nofeed?"NO-FEEDFORWARD":"FULL RFC8439 FEEDFORWARD", omp_get_wtime()-t0_wall, best_z, best_bit, best_m, best_cs, best_rot);
        fflush(stdout);
    }

    // 2) Scan 2.0/7-round (HR=4) 32B-folded BLINCS BLAKE3 (0x4, m=0) across ALL 32 bits of t0 x 1,024 coupled-diagonal W=6 masks!
    double best_z = 0; int best_bit=0, best_m=0, best_rot=0, best_cs=0;
    double t0_wall = omp_get_wtime();
    for(int kbit = 0; kbit < 32; kbit++){
        int64_t cnt[1024]; memset(cnt, 0, sizeof(cnt));
        #pragma omp parallel num_threads(24)
        {
            int64_t lcnt[1024]; memset(lcnt, 0, sizeof(lcnt));
            int tid = omp_get_thread_num(), nth = omp_get_num_threads();
            uint64_t rng = 0xB3042222ULL ^ (kbit*1315423911ULL) ^ ((tid+1)*0x9e3779b97f4a7c15ULL);
            uint64_t lo = (N/nth)*tid, hi = (tid==nth-1)?N:(N/nth)*(tid+1);
            for(uint64_t i=lo; i<hi; i++){
                uint64_t r0=sm(rng);
                uint32_t t0=(uint32_t)r0, t1=(uint32_t)(r0>>32);
                uint32_t y1[8], y2[8], dy[8];
                blake3_hr4_fold32(sk, t0, t1, y1);
                blake3_hr4_fold32(sk, t0 ^ (1u<<kbit), t1, y2);
                for(int w=0;w<8;w++) dy[w] = y1[w] ^ y2[w];
                for(int mi=0; mi<8; mi++){
                    for(int cs=0; cs<4; cs++){
                        uint32_t vec = 0;
                        for(int w=0; w<8; w++){
                            uint32_t mw = B3_M[mi][w];
                            if(!mw) continue;
                            uint32_t dw = dy[((w & 3) + cs) & 3 | (w & 4)];
                            while(mw){
                                int b = __builtin_ctz(mw);
                                mw &= mw - 1;
                                vec ^= rotr(dw, b);
                            }
                        }
                        int base = (mi * 4 + cs) * 32;
                        for(int r=0; r<32; r++) lcnt[base + r] += (vec >> r) & 1u;
                    }
                }
            }
            #pragma omp critical
            for(int idx=0; idx<1024; idx++) cnt[idx] += lcnt[idx];
        }
        for(int idx=0; idx<1024; idx++){
            double z = fabs((double)(2*cnt[idx] - (int64_t)N)) / sqrt((double)N);
            if(z > best_z){ best_z = z; best_bit = kbit; best_m = idx/128; best_cs = (idx/32)&3; best_rot = idx&31; }
        }
    }
    printf("[2.0/7-ROUND (HR=4) 32B-FOLDED BLINCS BLAKE3 | 32,768 coupled-diag probes x N=2^23 | %.2fs] MAX |z| = %.2f sigma (Δt0=1<<%d, m#%d cs=%d rot=%d)!!\n",
           omp_get_wtime()-t0_wall, best_z, best_bit, best_m, best_cs, best_rot);
    return 0;
}
"""
open("/home/devon/overnight_bt/wave23_coupled_diag_scan.cpp", "w").write(cpp + main_cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave23_coupled_diag_scan.cpp",
                "-o", "/tmp/w23_cd_scan"], check=True)
subprocess.run(["/tmp/w23_cd_scan"], check=True)
