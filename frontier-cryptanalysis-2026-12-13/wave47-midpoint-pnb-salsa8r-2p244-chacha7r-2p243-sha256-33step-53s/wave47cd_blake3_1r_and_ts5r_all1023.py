#!/usr/bin/env python3
"""
1. Wave 47C: Exact 1.0r (Col+Diag) feed-forward-invariant W_ff frontier on BLAKE3 (32-bit, cap=9, 10, 11, 12)!
   (Wave 36C proved <=8 UNSAT!)
2. Wave 47D: Exhaustive 2^10 - 1 = 1,023 linear combinations of the 10 active 5/12 TurboSHAKE128
   digest bits (lanes 0..3) + min 256-bit digest Hamming weight at 5/12 (41.7%) TurboSHAKE128!
"""
import subprocess, time, sys
sys.path.insert(0, "/home/devon/overnight_bt")
from wave36cd_standalone import solve_blake_wff

print("=== 1. WAVE 47C: EXACT 1.0r (Col+Diag) BLAKE3 W_ff FRONTIER (cap=9, 10, 11, 12) ===", flush=True)
for cap in [9, 10, 11, 12]:
    t0 = time.time()
    res = solve_blake_wff(32, (16,12,8,7), ["col", "diag"], cap, timeout_s=25)
    print(f"  BLAKE3 1.0r (Col+Diag) W_ff<={cap:2d}: {res} ({time.time()-t0:.2f}s)", flush=True)
    if res[0] == "SAT": break

src_ts = open("/home/devon/overnight_bt/wave30a_diff_zs.cpp").read()
hdr_ts = src_ts[:src_ts.index("int main")]
cpp = hdr_ts + r'''
static inline void xor_kv(uint64_t s[25], int idx){ for(int c=0;c<5;++c){ s[c]^=KV[idx][c]; s[10+c]^=KV[idx][5+c]; } }
int main(){
    printf("\n=== 2. WAVE 47D: ALL 1,023 LINEAR COMBINATIONS OF ACTIVE 5/12 TurboSHAKE128 DIGEST BITS & 5r PARTIAL-COLLISION ===\n");
    // 8 distinct bits appearing in our >=6s 1-bit & 2-bit digest hits:
    // L0.b10, L0.b63, L2.b28, L2.b32, L3.b10, L3.b28, L3.b32, L3.b63 (plus L1.b28, L1.b32 = 10 bits!)
    const int L[10]={0, 0, 2, 2, 3, 3, 3, 3, 1, 1};
    const int B[10]={10,63,28,32,10,28,32,63,28,32};
    uint64_t N=1ULL<<20;
    int64_t hist[1024]={0}; int min_hw=999; uint64_t or_d[4]={0}, and_d[4]={~0ULL,~0ULL,~0ULL,~0ULL};
    #pragma omp parallel
    {
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t rng=0x47D5120ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
        int64_t lh[1024]={0}; int lm=999; uint64_t lo[4]={0}, la[4]={~0ULL,~0ULL,~0ULL,~0ULL};
        for(uint64_t it=0; it<N/nt; ++it){
            uint64_t m=splitmix64(rng)&((1ULL<<NKV)-1);
            uint64_t a[25], b[25]; memcpy(a,BASE,200);
            for(int j=0;j<NKV;++j) if((m>>j)&1) xor_kv(a,j);
            for(int k=0;k<25;++k) b[k]=a[k]^DA0[k];
            keccak_p(a,12,5); keccak_p(b,12,5);
            int hw=0; uint32_t code=0;
            for(int l=0;l<4;++l){ uint64_t d=a[l]^b[l]; lo[l]|=d; la[l]&=d; hw+=__builtin_popcountll(d); }
            if(hw<lm) lm=hw;
            for(int k=0;k<10;++k) if(((a[L[k]]^b[L[k]])>>B[k])&1) code|=(1U<<k);
            lh[code]++;
        }
        #pragma omp critical
        {
            if(lm<min_hw) min_hw=lm;
            for(int l=0;l<4;++l){ or_d[l]|=lo[l]; and_d[l]&=la[l]; }
            for(int c=0;c<1024;++c) hist[c]+=lh[c];
        }
    }
    // FWHT over 1,024 masks!
    double best_c=0; int best_m=0, n_q=0;
    for(int mask=1; mask<1024; ++mask){
        int64_t sum=0;
        for(int c=0;c<1024;++c) sum += (__builtin_parity(c&mask) ? -hist[c] : hist[c]);
        double cor = (double)sum / N;
        if(fabs(cor) > 0.20) n_q++;
        if(fabs(cor) > fabs(best_c)){ best_c=cor; best_m=mask; }
    }
    int pz=0, po=0; for(int l=0;l<4;++l){ pz+=__builtin_popcountll(~or_d[l]); po+=__builtin_popcountll(and_d[l]); }
    printf("  ALL 1,023 LINEAR COMBINATIONS (N=2^20): masks with |corr|>0.20: %d | MAX |corr|=%+.6f (%6.1fs) at mask=0x%03x (pop=%d)!\n",
           n_q, best_c, fabs(best_c)*sqrt((double)N), best_m, __builtin_popcount(best_m));
    printf("  5/12 (41.7%%!) TurboSHAKE128 256-bit digest (lanes 0..3, N=2^20): prob-1 zero=%d/256, prob-1 one=%d/256, MIN hw_dig = %d/256 (%d/256 matching bits!)\n",
           pz, po, min_hw, 256-min_hw);
    return 0;
}
'''
open("/home/devon/overnight_bt/wave47d_run.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave47d_run.cpp", "-o", "/home/devon/overnight_bt/wave47d_run"], check=True)
print(subprocess.run(["/home/devon/overnight_bt/wave47d_run"], capture_output=True, text=True, check=True).stdout, flush=True)
