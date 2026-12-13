#!/usr/bin/env python3
"""
WAVE 27C + 27B-3:
  1. Test Wave 26B's exact W_ff = 4 feed-forward-invariant 0.5r Col masks LIVE on TRUE BLACK-BOX
     FOLDED DIGESTS (y[i] = v[i] ^ v[i+8] ^ IV[i]) of 2.5r BLAKE3, BLAKE2s, & BLAKE2b!
     (Also synthesize s_2.0-aligned W_ff = 4 masks in all 4 columns!)
  2. Run exact KEYSTREAM-INVARIANT SAT comparison on ChaCha20 ({0..3,12..15} public free, {4..11} LSB-only!)
     directly matching Wave 27B's Salsa20 experiment (where Salsa20 hit W_ks=0 -> 198.0 sigma live at 5r!).
  3. Check Salsa20 6r RAW STATE (pre-FF) vs KEYSTREAM-INVARIANT barrier (proving how much unknown-key FF protects Salsa20 at 6r!).
"""
import subprocess, tempfile, os, sys, time, math
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8
import wave24a_blake2b_3r_dl_and_fixediv_2p5r as W24A

# --- PART 1: ChaCha20 KEYSTREAM-INVARIANT SAT (exact mirror of Salsa20 Wave 27B!) ---
CC_COL = [(0,4,8,12), (1,5,9,13), (2,6,10,14), (3,7,11,15)]
CC_DIG = [(0,5,10,15), (1,6,11,12), (2,7,8,13), (3,4,9,14)]
CC_PUB = {0, 1, 2, 3, 12, 13, 14, 15}

def rol_m(m, n): return [m[(i - n) & 31] for i in range(32)]
def apply_cc_qr_lin(cnf, ma, mb, mc, md, wl):
    # ChaCha QR: a+=b; d=rol(d^a,16); c+=d; b=rol(b^c,12); a+=b; d=rol(d^a,8); c+=d; b=rol(b^c,7)
    mb_add1 = cnf.v32(); mb_xor4 = cnf.xor32(mb, mb_add1)
    ma1 = cnf.v32(); cnf.xlp_add(ma, mb_add1, ma1, wl)
    ma1_to_add5 = cnf.xor32(ma1, md)
    md1 = rol_m(md, 16)
    md1_add3 = cnf.v32(); md1_xor6 = cnf.xor32(md1, md1_add3)
    mc1 = cnf.v32(); cnf.xlp_add(mc, md1_add3, mc1, wl)
    mc1_to_add7 = cnf.xor32(mc1, mb_xor4)
    mb1 = rol_m(mb_xor4, 12)
    mb1_add5 = cnf.v32(); mb1_xor8 = cnf.xor32(mb1, mb1_add5)
    ma2_raw = cnf.v32(); cnf.xlp_add(ma1_to_add5, mb1_add5, ma2_raw, wl)
    ma2 = cnf.xor32(ma2_raw, md1_xor6)
    md2_raw = rol_m(md1_xor6, 8)
    md2_add7 = cnf.v32(); md2 = cnf.xor32(md2_raw, md2_add7)
    mc2_raw = cnf.v32(); cnf.xlp_add(mc1_to_add7, md2_add7, mc2_raw, wl)
    mc2 = cnf.xor32(mc2_raw, mb1_xor8)
    mb2 = rol_m(mb1_xor8, 7)
    return ma2, mb2, mc2, md2

def solve_cc_ks_1b(rounds_seq, max_cap=10):
    for cap in range(0, max_cap+1):
        cnf = W8.CNF(); v = [cnf.v32() for _ in range(16)]
        all_in = [v[i][b] for i in range(16) for b in range(32)]
        cnf.cl.append(all_in); cnf.at_most_k(all_in, 1)
        wl = []; cur = list(v)
        for is_dig in rounds_seq:
            for ia, ib, ic, id_ in (CC_DIG if is_dig else CC_COL):
                cur[ia], cur[ib], cur[ic], cur[id_] = apply_cc_qr_lin(cnf, cur[ia], cur[ib], cur[ic], cur[id_], wl)
        for i in range(16):
            if i not in CC_PUB:
                for b in range(1, 32): cnf.fix(cur[i][b], 0)
        cnf.at_most_k(wl, cap)
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
            fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        t0 = time.time()
        p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=10", fn], capture_output=True, text=True)
        dt = time.time() - t0; os.unlink(fn)
        if p.returncode == 10:
            vals = {}
            for ln in p.stdout.splitlines():
                if ln.startswith("v "):
                    for tok in ln.split()[1:]:
                        iv = int(tok)
                        if iv != 0: vals[abs(iv)] = 1 if iv > 0 else 0
            mi = [sum((vals.get(v[i][b], 0) << b) for b in range(32)) for i in range(16)]
            mo = [sum((vals.get(cur[i][b], 0) << b) for b in range(32)) for i in range(16)]
            ib = [(i, b) for i in range(16) for b in range(32) if (mi[i]>>b)&1][0]
            return "SAT", cap, dt, (ib, mo, sum(vals.get(x,0) for x in wl))
        elif p.returncode != 20:
            return "TO", cap, dt, None
    return "UNSAT", max_cap, 0.0, None

print("=== PART 1: CHACHA20 EXACT KEYSTREAM-INVARIANT 1-BIT-INPUT SAT MASKS (vs SALSA20 W_ks=0!) ===", flush=True)
cc_sols = []
for lbl, rseq in [
    ("ChaCha 1r [Col] (s4->s5)",     [False]),
    ("ChaCha 1r [Dig] (s3->s4)",     [True]),
    ("ChaCha 2r [Dig,Col] (s3->s5)", [True, False]),
    ("ChaCha 2r [Col,Dig] (s4->s6)", [False, True]),
]:
    st, cap, dt, sol = solve_cc_ks_1b(rseq, 10)
    if sol:
        ib, mo, wr = sol
        onz = [(i, hex(mo[i])) for i in range(16) if mo[i]]
        print(f"  {lbl:30s}: EXACT MIN W_ks = {wr} ({dt:.2f}s)! in=s[{ib[0]}].b{ib[1]} -> out={onz}", flush=True)
        cc_sols.append((lbl, rseq, ib, mo, wr))
    else:
        print(f"  {lbl:30s}: {st} <= {cap} ({dt:.2f}s)", flush=True)

# --- PART 2: LIVE BLACK-BOX FOLDED DIGEST (y = v[0..7] ^ v[8..15] ^ IV) TEST OF W_ff=4 MASKS ON 2.5r BLAKE3/2s/2b! ---
print("\n=== PART 2: LIVE BLACK-BOX FOLDED DIGEST TEST OF W_ff=4 (0.5r Col) MASKS ON 2.5r BLAKE3, BLAKE2s, & BLAKE2b ===", flush=True)
# Extract ALL 4 column-symmetric W_ff=4 masks for BLAKE3 (c=0..3) and BLAKE2b (c=0..3)!
# From Wave 26B:
#   BLAKE3 col c: y_mask[c] = 0x02000001u, y_mask[c+4] = 0x02020000u (Wait: verify causal 0.5r Col corr = 2^-4 = 0.0625!)
#   BLAKE2b col c: y_mask[c] = 0x0001000000000003ULL, y_mask[c+4] = 0x0002000000000002ULL (verify causal 0.5r Col corr = 2^-4!)
cpp = r'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint32_t IV32[8] = {0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u};
static const uint64_t IV64[8] = {0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL};
static const uint8_t B3_SIG[3][16] = {{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8},{3,4,10,12,13,2,7,14,6,5,9,0,11,15,8,1}};
static const uint8_t B2_SIG[3][16] = {{0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},{11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4}};
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void G32(uint32_t s[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){
    s[a]+=s[b]+mx; s[d]=ror32(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror32(s[b]^s[c],12);
    s[a]+=s[b]+my; s[d]=ror32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=ror32(s[b]^s[c], 7);
}
static inline void G64(uint64_t s[16], int a, int b, int c, int d, uint64_t mx, uint64_t my){
    s[a]+=s[b]+mx; s[d]=ror64(s[d]^s[a],32); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],24);
    s[a]+=s[b]+my; s[d]=ror64(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror64(s[b]^s[c],63);
}
static inline void b3_2p5r_folded(uint32_t y[8], const uint32_t m[16], bool is_b2s){
    uint32_t s[16];
    for(int i=0;i<8;++i) s[i]=IV32[i];
    if(is_b2s) s[0]^=0x01010020u;
    s[8]=IV32[0]; s[9]=IV32[1]; s[10]=IV32[2]; s[11]=IV32[3];
    s[12]=is_b2s?(IV32[4]^64u):0u; s[13]=is_b2s?IV32[5]:0u; s[14]=is_b2s?(IV32[6]^0xffffffffu):64u; s[15]=is_b2s?IV32[7]:11u;
    const uint8_t (*SIG)[16] = is_b2s ? B2_SIG : B3_SIG;
    for(int r=0; r<2; ++r){
        G32(s,0,4,8,12,m[SIG[r][0]],m[SIG[r][1]]); G32(s,1,5,9,13,m[SIG[r][2]],m[SIG[r][3]]);
        G32(s,2,6,10,14,m[SIG[r][4]],m[SIG[r][5]]); G32(s,3,7,11,15,m[SIG[r][6]],m[SIG[r][7]]);
        G32(s,0,5,10,15,m[SIG[r][8]],m[SIG[r][9]]); G32(s,1,6,11,12,m[SIG[r][10]],m[SIG[r][11]]);
        G32(s,2,7,8,13,m[SIG[r][12]],m[SIG[r][13]]); G32(s,3,4,9,14,m[SIG[r][14]],m[SIG[r][15]]);
    }
    // Final 0.5r Col2
    G32(s,0,4,8,12,m[SIG[2][0]],m[SIG[2][1]]); G32(s,1,5,9,13,m[SIG[2][2]],m[SIG[2][3]]);
    G32(s,2,6,10,14,m[SIG[2][4]],m[SIG[2][5]]); G32(s,3,7,11,15,m[SIG[2][6]],m[SIG[2][7]]);
    for(int i=0;i<8;++i) y[i] = s[i] ^ s[i+8] ^ (is_b2s ? (i==0?(IV32[0]^0x01010020u):IV32[i]) : 0u);
}
static inline void b2b_2p5r_folded(uint64_t y[8], const uint64_t m[16]){
    uint64_t s[16];
    for(int i=0;i<8;++i) s[i]=IV64[i];
    s[0]^=0x01010040ULL;
    s[8]=IV64[0]; s[9]=IV64[1]; s[10]=IV64[2]; s[11]=IV64[3];
    s[12]=IV64[4]^128ULL; s[13]=IV64[5]; s[14]=IV64[6]^~0ULL; s[15]=IV64[7];
    for(int r=0; r<2; ++r){
        G64(s,0,4,8,12,m[B2_SIG[r][0]],m[B2_SIG[r][1]]); G64(s,1,5,9,13,m[B2_SIG[r][2]],m[B2_SIG[r][3]]);
        G64(s,2,6,10,14,m[B2_SIG[r][4]],m[B2_SIG[r][5]]); G64(s,3,7,11,15,m[B2_SIG[r][6]],m[B2_SIG[r][7]]);
        G64(s,0,5,10,15,m[B2_SIG[r][8]],m[B2_SIG[r][9]]); G64(s,1,6,11,12,m[B2_SIG[r][10]],m[B2_SIG[r][11]]);
        G64(s,2,7,8,13,m[B2_SIG[r][12]],m[B2_SIG[r][13]]); G64(s,3,4,9,14,m[B2_SIG[r][14]],m[B2_SIG[r][15]]);
    }
    G64(s,0,4,8,12,m[B2_SIG[2][0]],m[B2_SIG[2][1]]); G64(s,1,5,9,13,m[B2_SIG[2][2]],m[B2_SIG[2][3]]);
    G64(s,2,6,10,14,m[B2_SIG[2][4]],m[B2_SIG[2][5]]); G64(s,3,7,11,15,m[B2_SIG[2][6]],m[B2_SIG[2][7]]);
    for(int i=0;i<8;++i) y[i] = s[i] ^ s[i+8] ^ (i==0?(IV64[0]^0x01010040ULL):IV64[i]);
}

int main(){
    // 1. Causal check of W_ff=4 masks on standalone 0.5r Col (N=2^20)!
    {
        uint64_t rng = 12345; int64_t s32=0, s64=0; uint64_t Nc = 1ULL<<20;
        for(uint64_t it=0; it<Nc; ++it){
            uint32_t v[16]; for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(rng); v[i]=r; v[i+1]=r>>32; }
            int pin = __builtin_parity((v[0]&0x180001u)^(v[4]&0x180011u)^(v[8]&0x3000010u)^(v[12]&0x180000u));
            G32(v,0,4,8,12,0,0);
            int pout = __builtin_parity(((v[0]^v[8])&0x2000001u) ^ ((v[4]^v[12])&0x2020000u));
            s32 += (pin^pout) ? -1 : 1;
        }
        printf("  Causal 0.5r Col W_ff=4 BLAKE3 (N=2^20): emp=%+.6f vs pred=±0.062500 (2^-4)\n", (double)s32/Nc);
    }
    // 2. Test ALL 16 single-word dm[w]=MSB x ALL 4 column-symmetric W_ff=4 masks on TRUE FOLDED 2.5r BLAKE3, BLAKE2s, BLAKE2b!
    uint64_t N = 1ULL << 25;
    for(int mode=0; mode<3; ++mode){
        const char* nm = (mode==0) ? "BLAKE3 (2.5r FOLDED)" : ((mode==1) ? "BLAKE2s (2.5r FOLDED)" : "BLAKE2b (2.5r FOLDED)");
        double best_z=0, best_c=0; int best_w=-1, best_col=-1, n6=0;
        double t0 = omp_get_wtime();
        for(int mw=0; mw<16; ++mw){
            int64_t cnt[4] = {0};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = 0x27c000ULL ^ (uint64_t)(mode*100+mw)*0x9e3779b97f4a7c15ULL ^ (uint64_t)(tid+1)*0xbf58476d1ce4e5b9ULL;
                int64_t lcnt[4] = {0};
                uint64_t chunk = N / nt;
                for(uint64_t it=0; it<chunk; ++it){
                    if(mode < 2){
                        uint32_t m1[16], m2[16], y1[8], y2[8];
                        for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(rng); m1[i]=r; m1[i+1]=r>>32; }
                        memcpy(m2, m1, 64); m2[mw] ^= 0x80000000u;
                        b3_2p5r_folded(y1, m1, mode==1); b3_2p5r_folded(y2, m2, mode==1);
                        for(int c=0;c<4;++c){
                            int p = __builtin_parity(((y1[c]^y2[c]) & 0x02000001u) ^ ((y1[c+4]^y2[c+4]) & 0x02020000u));
                            lcnt[c] += p;
                        }
                    } else {
                        uint64_t m1[16], m2[16], y1[8], y2[8];
                        for(int i=0;i<16;++i) m1[i]=splitmix64(rng);
                        memcpy(m2, m1, 128); m2[mw] ^= (1ULL<<63);
                        b2b_2p5r_folded(y1, m1); b2b_2p5r_folded(y2, m2);
                        for(int c=0;c<4;++c){
                            int p = __builtin_parityll(((y1[c]^y2[c]) & 0x0001000000000003ULL) ^ ((y1[c+4]^y2[c+4]) & 0x0002000000000002ULL));
                            lcnt[c] += p;
                        }
                    }
                }
                #pragma omp critical
                for(int c=0;c<4;++c) cnt[c] += lcnt[c];
            }
            for(int c=0;c<4;++c){
                double cr = 1.0 - 2.0*(double)cnt[c]/(double)N;
                double z = fabs(cr)*sqrt((double)N);
                if(z >= 6.0) n6++;
                if(z > best_z){ best_z=z; best_c=cr; best_w=mw; best_col=c; }
            }
        }
        printf("  %s (N=2^25/w, %.2fs): %2d/64 >=6s | BEST: dm[%d]=MSB col%d => corr=%+.6f (2^%.2f, %.1f sigma)\n",
               nm, omp_get_wtime()-t0, n6, best_w, best_col, best_c, log2(max(fabs(best_c),1e-18)), best_z);
        fflush(stdout);
    }
    return 0;
}
'''
open("/home/devon/overnight_bt/wave27c_blake_folded_live.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave27c_blake_folded_live.cpp", "-o", "/home/devon/overnight_bt/wave27c_blake_folded_live"], check=True)
print(subprocess.run(["/home/devon/overnight_bt/wave27c_blake_folded_live"], capture_output=True, text=True, check=True).stdout, flush=True)
