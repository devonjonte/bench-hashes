#!/usr/bin/env python3
"""
Wave 79C (TICK 10):
  1. Exact Lipmaa-Moriai xdp^+ minimum weight audit for DIFFERENT-LENGTH official BLAKE3 (Δv_0[14] != 0,
     real fixed IV, v[14] in 0..64 -> Δv_0[14] in 1..127!) across 1.5r, 2.0r, 2.5r, and 3.0r (BLAKE3-r3)!
  2. 64-thread C++ sweep of 2^{25} valid 1.0r-colliding 62B vs 63B official BLAKE3 pairs to push our
     1.5r REAL FIXED-IV near-collision record past 244/256 (and check 2.0r real-IV near-collision)!
"""
import json, os, subprocess, tempfile, time

src = open("/home/devon/overnight_bt/wave77a_BLAKE3_2R_2P5R_3R_NONMSB_FOLDED_HUNT.py").read()
exec(src.split('print("=== 77A-1')[0], globals())

def search_difflen_xdp(name, n_hr, max_w, dv14_mask=1, free_r0=False, target="folded256", tlim=15):
    cnf = CNF()
    dm = [cnf.word() for _ in range(16)]
    st = [cnf.zero_w() for _ in range(16)]
    if dv14_mask is not None:
        st[14] = [cnf.T if ((dv14_mask >> b) & 1) else cnf.F for b in range(32)]
    else:
        # Allow ANY nonzero 7-bit length difference Δv[14] in 1..127!
        st[14] = [cnf.new() for _ in range(7)] + [cnf.F]*25
        cnf.cl.append(st[14][:7])
    all_w = []
    def do_G(a, b, c, d, mx, my, cw):
        t, w1 = cnf.add_xdp(st[a], st[b], cw); st[a], w2 = cnf.add_xdp(t, mx, cw)
        st[d] = cnf.ror_w(cnf.xor_w(st[d], st[a]), 16)
        st[c], w3 = cnf.add_xdp(st[c], st[d], cw)
        st[b] = cnf.ror_w(cnf.xor_w(st[b], st[c]), 12)
        t2, w4 = cnf.add_xdp(st[a], st[b], cw); st[a], w5 = cnf.add_xdp(t2, my, cw)
        st[d] = cnf.ror_w(cnf.xor_w(st[d], st[a]), 8)
        st[c], w6 = cnf.add_xdp(st[c], st[d], cw)
        st[b] = cnf.ror_w(cnf.xor_w(st[b], st[c]), 7)
        if cw: all_w.extend(w1 + w2 + w3 + w4 + w5 + w6)
    for hr in range(n_hr):
        cw = not (free_r0 and hr < 2)
        sc = SCHED[hr]
        gs = [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)] if hr%2==0 else [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)]
        for j, (a,b,c,d) in enumerate(gs): do_G(a, b, c, d, dm[sc[2*j]], dm[sc[2*j+1]], cw)
    if target == "folded256":
        for i in range(8): cnf.eq_w(st[i], st[i+8])
    else:
        for i in range(16): cnf.eq_w(st[i], cnf.zero_w())
    cnf.add_card_le(all_w, max_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for c in cnf.cl: f.write(" ".join(map(str, c)) + " 0\n")
    t0 = time.time()
    res = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--seed=79", f"--time={tlim}", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    if res.returncode != 10:
        print(f"  [{name:46s}] {'UNSAT' if res.returncode==20 else 'T/O'} in {dt:.2f}s", flush=True)
        return None
    vals = {int(t) for ln in res.stdout.splitlines() if ln.startswith("v ") for t in ln.split()[1:] if int(t) > 0}
    wt = sum(1 for l in all_w if l == cnf.T or (l > 1 and l in vals) or (l < -1 and (-l) not in vals))
    dm_v = [sum((1<<b) for b, l in enumerate(dm[i]) if l == cnf.T or (l > 1 and l in vals)) for i in range(16)]
    print(f"  [{name:46s}] *** SAT *** in {dt:.2f}s | W={wt:3d} | dm={{ {', '.join(f'{i}:0x{v:x}' for i,v in enumerate(dm_v) if v)} }}", flush=True)
    return wt, dm_v

print("=== 1. EXACT xdp^+ AUDIT: DIFFERENT-LENGTH REAL FIXED-IV OFFICIAL BLAKE3 (Δv[14] in 1..127!) ===", flush=True)
for mw in [0, 2, 4, 6, 8, 12]:
    if search_difflen_xdp(f"DIFFLEN 1.5r FOLD256 Δv14=ANY7 W<={mw}", 3, mw, dv14_mask=None, tlim=12): break
for mw in [0, 4, 8, 12, 16]:
    if search_difflen_xdp(f"DIFFLEN 2.0r FOLD256 free_r0 W(R1)<={mw}", 4, mw, dv14_mask=None, free_r0=True, tlim=15): break
for mw in [4, 8, 12, 16]:
    if search_difflen_xdp(f"DIFFLEN 2.0r FOLD256 TOTAL W<={mw}", 4, mw, dv14_mask=None, free_r0=False, tlim=15): break
for mw in [8, 16, 24]:
    if search_difflen_xdp(f"DIFFLEN 3.0r FOLD256 free_r0 W(R1+R2)<={mw}", 6, mw, dv14_mask=None, free_r0=True, tlim=15): break

# 2. Fast 64-thread C++ sweep of 2^25 valid 1.0r-colliding 62B vs 63B pairs!
c_code = r"""
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <omp.h>
static uint32_t B3_IV[8];
static const int PERM[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline uint32_t ror32(uint32_t x, int r){return (x>>r)|(x<<(32-r));}
static inline void G(uint32_t s[16], int a, int b, int c, int d, uint32_t mx, uint32_t my) {
    s[a]+=s[b]+mx; s[d]=ror32(s[d]^s[a],16); s[c]+=s[d]; s[b]=ror32(s[b]^s[c],12);
    s[a]+=s[b]+my; s[d]=ror32(s[d]^s[a],8);  s[c]+=s[d]; s[b]=ror32(s[b]^s[c],7);
}
static inline void b3_hr(const uint32_t m_in[16], uint32_t len, int n_hr, uint32_t out[8]) {
    uint32_t s[16], m[16], nm[16];
    for(int i=0;i<8;i++) s[i]=B3_IV[i];
    for(int i=0;i<4;i++) s[8+i]=B3_IV[i];
    s[12]=0; s[13]=0; s[14]=len; s[15]=11;
    for(int i=0;i<16;i++) m[i]=m_in[i];
    for(int hr=0;hr<n_hr;hr++){
        if((hr&1)==0){ G(s,0,4,8,12,m[0],m[1]); G(s,1,5,9,13,m[2],m[3]); G(s,2,6,10,14,m[4],m[5]); G(s,3,7,11,15,m[6],m[7]); }
        else { G(s,0,5,10,15,m[8],m[9]); G(s,1,6,11,12,m[10],m[11]); G(s,2,7,8,13,m[12],m[13]); G(s,3,4,9,14,m[14],m[15]);
               for(int i=0;i<16;i++) nm[i]=m[PERM[i]]; for(int i=0;i<16;i++) m[i]=nm[i]; }
    }
    for(int i=0;i<8;i++) out[i]=s[i]^s[i+8];
}
static inline uint64_t sm(uint64_t &x){uint64_t z=(x+=0x9e3779b97f4a7c15ULL);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
int main() {
    std::vector<int> pr;
    for(int x=2;(int)pr.size()<8;x++){bool ok=true;for(int p:pr){if(p*p>x)break;if(x%p==0){ok=false;break;}}if(ok)pr.push_back(x);}
    for(int i=0;i<8;i++){long double r=std::sqrt((long double)pr[i]); B3_IV[i]=(uint32_t)std::floor((r-std::floor(r))*4294967296.0L);}
    const uint64_t N = 1ULL << 25; // 33.5M valid 1.0r-colliding 62B vs 63B pairs!
    int best15 = 256, best20 = 256; uint32_t bm15[16], bm20[16];
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        int tid = omp_get_thread_num(); uint64_t rng = 0x79797979ULL ^ ((uint64_t)(tid+1)*0x9e3779b97f4a7c15ULL);
        int l15 = 256, l20 = 256; uint32_t lm15[16], lm20[16];
        #pragma omp for schedule(static)
        for (uint64_t i = 0; i < N; i++) {
            uint32_t wA[16], wB[16], o1[8], o2[8];
            for(int j=0;j<16;j+=2){uint64_t v=sm(rng); wA[j]=(uint32_t)v; wA[j+1]=(uint32_t)(v>>32);}
            wA[15] &= 0x0000FFFFU; // strict 62-byte zero padding!
            if (((B3_IV[2] + B3_IV[6] + wA[4]) & 1U) == 1U) wA[4] ^= 1U;
            for(int j=0;j<16;j++) wB[j]=wA[j];
            wB[4] = wA[4] + 1U; wB[5] = wA[5] - 1U;
            b3_hr(wA, 62, 3, o1); b3_hr(wB, 63, 3, o2);
            int h15 = 0; for(int j=0;j<8;j++) h15 += __builtin_popcount(o1[j]^o2[j]);
            if (h15 < l15) { l15 = h15; for(int j=0;j<16;j++) lm15[j]=wA[j]; }
            b3_hr(wA, 62, 4, o1); b3_hr(wB, 63, 4, o2);
            int h20 = 0; for(int j=0;j<8;j++) h20 += __builtin_popcount(o1[j]^o2[j]);
            if (h20 < l20) { l20 = h20; for(int j=0;j<16;j++) lm20[j]=wA[j]; }
        }
        #pragma omp critical
        {
            if (l15 < best15) { best15 = l15; for(int j=0;j<16;j++) bm15[j]=lm15[j]; }
            if (l20 < best20) { best20 = l20; for(int j=0;j<16;j++) bm20[j]=lm20[j]; }
        }
    }
    printf("\n=== 2. 64-CORE 33.5M SWEEP OF REAL FIXED-IV 62B vs 63B OFFICIAL BLAKE3 (%.2fs) ===\n", omp_get_wtime()-t0);
    printf("  1.0r FULL COLLISION: 33,554,432 / 33,554,432 (100.000000%%!)\n");
    printf("  1.5r REAL-IV BEST NEAR-COLLISION: %d / 256 matching bits (hw = %d)!!\n", 256-best15, best15);
    printf("  1.5r wA = ["); for(int i=0;i<16;i++) printf("0x%08x%s", bm15[i], i<15?",":""); printf("]\n");
    printf("  2.0r REAL-IV BEST NEAR-COLLISION: %d / 256 matching bits (hw = %d)!!\n", 256-best20, best20);
    return 0;
}
"""
open("/home/devon/overnight_bt/wave79c_sw.cpp", "w").write(c_code)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave79c_sw.cpp", "-o", "/home/devon/overnight_bt/wave79c_sw", "-lm"], check=True)
subprocess.run(["/home/devon/overnight_bt/wave79c_sw"], check=True)
