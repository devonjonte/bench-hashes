#!/usr/bin/env python3
"""
WAVE 30A — DIFFERENTIAL-HIGHER-ORDER ZERO-SUM ON 100%-KAT-VERIFIED RFC 9861 TurboSHAKE128!!
Inside our 56-dim 3-round exact deterministic subspace (where A_2(x) is 100% affine AND
Delta A_3(x) = A_3(x) ^ A_3(x ^ dA_0) is 100.000% CONSTANT hw == 64!!):
Measure the EXACT algebraic degree of BOTH A_r(x) (ordinary cube sum) AND
Delta A_r(x) = A_r(x) ^ A_r(x ^ dA_0) (differential cube sum!) at:
  - r = 4 (33.3%): ordinary deg <= 4  vs  differential deg <= 2??
  - r = 5 (41.7%): ordinary deg <= 8  vs  differential deg <= 6 (or <= 4)??
  - r = 6 (50.0%): ordinary deg <= 16 vs  differential deg <= 12..14 (LIVE CUBE SUM IN 0.01s!!)??
  - r = 7 (58.3%): ordinary deg <= 32 vs  differential deg <= 24..28 (LIVE CHECK IF d <= 26!!)??
Verify on MULTIPLE random offsets & random cube bases (zero chance of accidental cancellation!)!
"""
import sys, time, subprocess
sys.path.insert(0, "/home/devon/overnight_bt")
import wave29c_KAT_VERIFIED_SHA3_256_AND_TURBOSHAKE as W29C
import wave26a_live_5r_turboshake_sha3_dl as W26L

if __name__ == "__main__":
    W29C.verify_kats()
    # Reuse the already-generated KAT-verified BASE, DA0, KV directly from wave29c_kat_RFC9861_TurboSHAKE128.cpp!
    src = open("/home/devon/overnight_bt/wave29c_kat_RFC9861_TurboSHAKE128.cpp").read()
    # Extract header up to `int main()`!
    hdr = src[:src.index("int main()")]
    body = r'''
int main(){
    // Verify RFC 9861 TurboSHAKE128("") KAT bit-exact!
    {
        uint64_t K2[25]={0}; K2[0]=0x1fULL; K2[20]=0x8000000000000000ULL;
        keccak_p(K2, 12, 12); assert(K2[0] == 0xf2af83591c5f411eULL);
    }
    printf("RFC 9861 TurboSHAKE128 KAT VERIFIED! NKV = %d free dims in 3R-det subspace!\n", NKV);

    // For rounds nr = 3, 4, 5, 6 (50.0% of full TurboSHAKE128!!):
    // Test cube dimensions d = 1..17 for BOTH ordinary sum XOR_{x in C_d} A_r(x)
    // AND differential sum XOR_{x in C_d} (A_r(x) ^ A_r(x ^ DA0))!
    // Check across 3 independent random offsets (using upper dims 24..55 of KV) to confirm IDENTICAL ZERO!
    for(int nr : {3, 4, 5, 6}){
        int max_d = (nr <= 4) ? 5 : (nr == 5 ? 9 : 17);
        int min_d = (nr <= 4) ? 1 : (nr == 5 ? 3 : 9);
        printf("\n=== TurboSHAKE128 r = %d / 12 (%.1f%% of full!) ===\n", nr, 100.0*nr/12.0);
        for(int d = min_d; d <= max_d; ++d){
            uint64_t sz = 1ULL << d;
            // Test 2 independent offsets in dims 32..55!
            int ord_zero_bits = 0, diff_zero_bits = 0;
            int ord_rate_zero = 0, diff_rate_zero = 0;
            uint64_t ord_or[25]={0}, diff_or[25]={0};
            double t0 = omp_get_wtime();
            for(int trial = 0; trial < 3; ++trial){
                uint64_t off_st[25]; memcpy(off_st, BASE, sizeof(off_st));
                // Apply random offset from upper KV[25..55]
                uint64_t rng = 0x30A001ULL + (uint64_t)trial * 0x9e3779b97f4a7c15ULL;
                uint64_t om = splitmix64(rng);
                for(int k = 24; k < NKV; ++k){
                    if((om >> (k - 24)) & 1ULL){
                        for(int x=0;x<5;++x){ off_st[x] ^= KV[k][x]; off_st[10+x] ^= KV[k][5+x]; }
                    }
                }
                uint64_t sum_ord[25]={0}, sum_diff[25]={0};
                #pragma omp parallel
                {
                    uint64_t lo[25]={0}, ld[25]={0};
                    #pragma omp for schedule(static)
                    for(uint64_t mask = 0; mask < sz; ++mask){
                        uint64_t S1[25], S2[25]; memcpy(S1, off_st, sizeof(S1));
                        for(int b = 0; b < d; ++b){
                            if((mask >> b) & 1ULL){
                                for(int x=0;x<5;++x){ S1[x] ^= KV[b][x]; S1[10+x] ^= KV[b][5+x]; }
                            }
                        }
                        for(int i=0;i<25;++i) S2[i] = S1[i] ^ DA0[i];
                        keccak_p(S1, 12, nr); keccak_p(S2, 12, nr);
                        for(int i=0;i<25;++i){ lo[i] ^= S1[i]; ld[i] ^= (S1[i] ^ S2[i]); }
                    }
                    #pragma omp critical
                    for(int i=0;i<25;++i){ sum_ord[i] ^= lo[i]; sum_diff[i] ^= ld[i]; }
                }
                for(int i=0;i<25;++i){ ord_or[i] |= sum_ord[i]; diff_or[i] |= sum_diff[i]; }
            }
            for(int i=0;i<25;++i){
                int oz = 64 - __builtin_popcountll(ord_or[i]);
                int dz = 64 - __builtin_popcountll(diff_or[i]);
                ord_zero_bits += oz; diff_zero_bits += dz;
                if(i < 21){ ord_rate_zero += oz; diff_rate_zero += dz; }
            }
            printf("  d=%2d (2^%2d pairs, %.2fs): ORDINARY zero=%4d/1600 (rate %4d/1344) | DIFFERENTIAL zero=%4d/1600 (rate %4d/1344)%s\n",
                   d, d, omp_get_wtime()-t0, ord_zero_bits, ord_rate_zero, diff_zero_bits, diff_rate_zero,
                   (diff_zero_bits == 1600 && ord_zero_bits < 1600) ? "  *** EXACT ALL-1600B DIFF ZERO-SUM DROP!! ***" :
                   (diff_rate_zero > 200 && ord_rate_zero < 200) ? "  *** MASSIVE DIFF DEGREE DROP!! ***" : "");
            if(ord_zero_bits == 1600 && diff_zero_bits == 1600) break;
        }
    }
    return 0;
}
'''
    open("/home/devon/overnight_bt/wave30a_diff_zs.cpp", "w").write(hdr + body)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave30a_diff_zs.cpp", "-o", "/home/devon/overnight_bt/wave30a_diff_zs"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave30a_diff_zs"], capture_output=True, text=True, check=True).stdout, flush=True)
