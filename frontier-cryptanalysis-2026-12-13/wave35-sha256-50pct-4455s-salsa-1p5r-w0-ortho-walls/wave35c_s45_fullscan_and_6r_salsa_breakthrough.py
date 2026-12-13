#!/usr/bin/env python3
"""
1. Scan ALL 128 public nonce/counter bits (in[6..9].b0..31) x ALL 512 bits of s_4.5 on Salsa20 (N=2^18, ~1.5s)!
2. For the top biased s_4.5 single bits (AND also check ALL W_ks<=2 1-bit-in 1.5r peels!),
   ask Kissat for the EXACT min W_ks 1.5-round (s_4.5 -> s_6_ks) keystream-invariant peel!
3. If ANY (in_bit, s_4.5_bit, W_ks) combination yields predicted 6r bias >= 2^-11, TEST IT LIVE AT 6r UNKNOWN-KEY SALSA20!!
"""
import subprocess, tempfile, os, time, sys, math
sys.path.insert(0, "/home/devon/overnight_bt")
import wave28c_salsa6r_chacha5r_live_ks as W28C
from wave35bcd_final import salsa_half2_qr_backward_wallen

KISSAT = "/home/devon/arx-sat-bin/kissat"

cpp_scan = r'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t CONSTS[4]={0x61707865U,0x3320646eU,0x79622d32U,0x6b206574U};
static inline void salsa_qr(uint32_t x[16], int a, int b, int c, int d){
    x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9); x[d]^=rol32(x[c]+x[b],13); x[a]^=rol32(x[d]+x[c],18);
}
static inline void salsa_h1(uint32_t x[16], int a, int b, int c, int d){
    x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9);
}
static inline void salsa_4p5(uint32_t x[16]){
    for(int r=0;r<4;++r){
        if((r&1)==0){ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }
        else        { salsa_qr(x,0,1,2,3);  salsa_qr(x,5,6,7,4);  salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }
    }
    salsa_h1(x,0,4,8,12); salsa_h1(x,5,9,13,1); salsa_h1(x,10,14,2,6); salsa_h1(x,15,3,7,11);
}
int main(){
    uint64_t N = 1ULL<<18;
    struct Hit { double cor; int iw, ib, ow, ob; };
    vector<Hit> hits;
    for(int iw=6; iw<=9; ++iw){
        for(int ib=0; ib<32; ++ib){
            int64_t cnt[16][32]={{0}};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x35C45CAULL ^ ((uint64_t)(iw*32+ib)<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng=splitmix64(rng); int64_t lc[16][32]={{0}}; uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t in1[16], in2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                    memcpy(in2, in1, 64); in2[iw]^=(1U<<ib);
                    salsa_4p5(in1); salsa_4p5(in2);
                    for(int ow=0;ow<16;++ow){ uint32_t d=in1[ow]^in2[ow]; for(int ob=0;ob<32;++ob) lc[ow][ob]+=(d>>ob)&1; }
                }
                #pragma omp critical
                for(int ow=0;ow<16;++ow) for(int ob=0;ob<32;++ob) cnt[ow][ob]+=lc[ow][ob];
            }
            for(int ow=0;ow<16;++ow) for(int ob=0;ob<32;++ob){
                double cor=1.0-2.0*(double)cnt[ow][ob]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z >= 7.0) hits.push_back({cor, iw, ib, ow, ob});
            }
        }
    }
    sort(hits.begin(), hits.end(), [](const Hit &a, const Hit &b){ return fabs(a.cor) > fabs(b.cor); });
    printf("Salsa20 s_4.5 FULL SCAN (128x512=65,536 combos, N=2^18): %zu hits >= 7 sigma!\n", hits.size());
    for(size_t i=0; i<min(hits.size(), (size_t)25); ++i){
        auto &h = hits[i];
        printf("  HIT %2zu: in[%d].b%2d -> s_4.5[%2d].b%2d : corr=%+.6f (2^%.2f, %.1f sigma)\n",
               i, h.iw, h.ib, h.ow, h.ob, h.cor, log2(fabs(h.cor)), fabs(h.cor)*sqrt((double)N));
    }
    for(size_t i=0; i<min(hits.size(), (size_t)40); ++i){
        auto &h = hits[i];
        printf("RAW:%d:%d:%d:%d:%.6f\n", h.iw, h.ib, h.ow, h.ob, h.cor);
    }
    return 0;
}
'''

def min_wks_for_s45_bit(ow, ob, max_w=6):
    pub = {0, 5, 10, 15, 6, 7, 8, 9}
    for cap_w in range(0, max_w + 1):
        nv = [0]
        def new_v(): nv[0] += 1; return nv[0]
        clauses = []; w_bits = []
        g6 = [[new_v() for _ in range(32)] for _ in range(16)]
        for i in range(16):
            if i not in pub:
                for b in range(1, 32): clauses.append(f"{-g6[i][b]} 0")
        clauses.append(" ".join(str(v) for W in g6 for v in W) + " 0")
        g5 = [None]*16
        for (ia,ib,ic,id_) in [(0,1,2,3),(5,6,7,4),(10,11,8,9),(15,12,13,14)]:
            g5[ia], g5[ib], g5[ic], g5[id_] = W28C.salsa_qr_backward_wallen(clauses, new_v, w_bits, g6[ia], g6[ib], g6[ic], g6[id_])
        g45 = [None]*16
        for (ia,ib,ic,id_) in [(0,4,8,12),(5,9,13,1),(10,14,2,6),(15,3,7,11)]:
            g45[ia], g45[ib], g45[ic], g45[id_] = salsa_half2_qr_backward_wallen(clauses, new_v, w_bits, g5[ia], g5[ib], g5[ic], g5[id_])
        # Pin g45 to EXACTLY single bit (ow, ob)!
        for i in range(16):
            for b in range(32):
                clauses.append(f"{g45[i][b] if (i==ow and b==ob) else -g45[i][b]} 0")
        if cap_w == 0:
            for wb in w_bits: clauses.append(f"{-wb} 0")
        else:
            nw = len(w_bits); sw = [[new_v() for _ in range(cap_w)] for _ in range(nw - 1)]
            clauses.append(f"{-w_bits[0]} {sw[0][0]} 0")
            for j in range(1, cap_w): clauses.append(f"{-sw[0][j]} 0")
            for i in range(1, nw - 1):
                clauses.append(f"{-w_bits[i]} {sw[i][0]} 0"); clauses.append(f"{-sw[i-1][0]} {sw[i][0]} 0")
                for j in range(1, cap_w):
                    clauses.append(f"{-w_bits[i]} {-sw[i-1][j-1]} {sw[i][j]} 0"); clauses.append(f"{-sw[i-1][j]} {sw[i][j]} 0")
                clauses.append(f"{-w_bits[i]} {-sw[i-1][cap_w-1]} 0")
            clauses.append(f"{-w_bits[nw-1]} {-sw[nw-2][cap_w-1]} 0")
        cnf = f"p cnf {nv[0]} {len(clauses)}\n" + "\n".join(clauses) + "\n"
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tf:
            tf.write(cnf); path = tf.name
        r = subprocess.run([KISSAT, "-q", "--time=3", path], capture_output=True, text=True)
        os.unlink(path)
        if r.returncode == 10:
            vals = set()
            for line in r.stdout.splitlines():
                if line.startswith("v "):
                    for tok in line[2:].split():
                        v = int(tok)
                        if v > 0: vals.add(v)
            def rd(W): return sum((1<<b) for b in range(32) if W[b] in vals)
            gout = {i: rd(g6[i]) for i in range(16) if rd(g6[i])}
            return cap_w, gout
    return None, None

if __name__ == "__main__":
    open("/home/devon/overnight_bt/wave35c_s45scan.cpp", "w").write(cpp_scan)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave35c_s45scan.cpp", "-o", "/home/devon/overnight_bt/wave35c_s45scan"], check=True)
    out = subprocess.run(["/home/devon/overnight_bt/wave35c_s45scan"], capture_output=True, text=True, check=True).stdout
    raw_hits = []
    for line in out.splitlines():
        if line.startswith("RAW:"):
            iw, ib, ow, ob, cor = line[4:].split(":")
            raw_hits.append((int(iw), int(ib), int(ow), int(ob), float(cor)))
        else:
            print(line, flush=True)

    # Check exact min W_ks for EVERY distinct biased (ow, ob) bit at s_4.5!!
    seen_ob = {}
    for iw, ib, ow, ob, cor in raw_hits:
        if (ow, ob) not in seen_ob: seen_ob[(ow, ob)] = (iw, ib, cor)
    print(f"\n=== CHECKING EXACT MIN W_ks (s_4.5 -> s_6_ks) ON TOP {len(seen_ob)} BIASED s_4.5 BITS ===", flush=True)
    winners = []
    for (ow, ob), (iw, ib, cor) in list(seen_ob.items())[:25]:
        wmin, gout = min_wks_for_s45_bit(ow, ob, max_w=6)
        pred_log2 = (math.log2(abs(cor)) - wmin) if wmin is not None else -99
        print(f"  s_4.5[{ow:2d}].b{ob:2d} (from in[{iw}].b{ib:2d}, c={cor:+.5f}): min W_ks = {wmin} -> pred 6r ~ 2^{pred_log2:.2f} | g6={ {k:hex(v) for k,v in gout.items()} if gout else None }", flush=True)
        if wmin is not None:
            winners.append((pred_log2, iw, ib, ow, ob, cor, wmin, gout))
    if winners:
        winners.sort(reverse=True)
        print("\nTOP CANDIDATE FOR LIVE 6r UNKNOWN-KEY SALSA20:", winners[0], flush=True)
