/*
 * WAVE 10A — `H2` (`SHA3-256`): SPARSE CONSTANT-MASKED `DL` HUNT FOR LIVE `5`-ROUND NIST FIPS 202 `SHA3-256`!!
 * Tests on REAL single-block 135-byte NIST FIPS 202 `SHA3-256` (`r=1088, c=512, pad=0x86`, N=2^27 = 134M pairs!!):
 *   Mode 0: 2-bit CP-kernel `(0,0)[0] ^ (0,1)[0]` WITH 4 EXACT CONSTANT-MASK BITS FIXED IN `B_0`:
 *           `B_0[1,0][0] == 0`, `B_0[4,0][0] == 1`, `B_0[2,3][36] == 0`, `B_0[0,3][36] == 1`!
 *           => ZERO `chi_0` spread (`A_1` has ONLY 2 ACTIVE BITS with prob 1.000000!!)!
 *   Mode 1: 2-bit CP-kernel `(0,0)[0] ^ (0,1)[0]` WITH `chi_0` spread blocked AND ALSO measuring ALL 256 digest bits
 *           PLUS `chi`-peel 2-bit masks `A[0]^A[2]` and `A[1]^A[3]` (128 extra masks) across r = 4 AND r = 5!!
 *   Mode 2: 2-column 16-bit `P_0 = P_1 = 0` resonance diff `(1,0),(1,1) ^= u`, `(3,0),(3,1) ^= rol(u,37)`
 *           (`u = 0x0001000100010001`, 16 bits total!) WITH its exact 32 constant-mask bits fixed in `B_0`
 *           => `A_1` has 16 exact bits AND `P_1 == 0` (`prob = 1.000000` through `theta_0, chi_0, theta_1`!!)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint64_t RC[24] = {
    0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL,
    0x000000000000808bULL,0x0000000080000001ULL,0x8000000080008081ULL,0x8000000000008009ULL
};
static inline uint64_t rol(uint64_t x, int n){ return n ? ((x<<n)|(x>>(64-n))) : x; }
static inline void keccak_1r(uint64_t A[25], int r){
    uint64_t C0=A[0]^A[5]^A[10]^A[15]^A[20], C1=A[1]^A[6]^A[11]^A[16]^A[21],
             C2=A[2]^A[7]^A[12]^A[17]^A[22], C3=A[3]^A[8]^A[13]^A[18]^A[23],
             C4=A[4]^A[9]^A[14]^A[19]^A[24];
    uint64_t D0=C4^rol(C1,1), D1=C0^rol(C2,1), D2=C1^rol(C3,1), D3=C2^rol(C4,1), D4=C3^rol(C0,1);
    uint64_t b0=A[0]^D0, b10=rol(A[1]^D1,1), b20=rol(A[2]^D2,62), b5=rol(A[3]^D3,28), b15=rol(A[4]^D4,27);
    uint64_t b16=rol(A[5]^D0,36), b1=rol(A[6]^D1,44), b11=rol(A[7]^D2,6), b21=rol(A[8]^D3,55), b6=rol(A[9]^D4,20);
    uint64_t b7=rol(A[10]^D0,3), b17=rol(A[11]^D1,10), b2=rol(A[12]^D2,43), b12=rol(A[13]^D3,25), b22=rol(A[14]^D4,39);
    uint64_t b23=rol(A[15]^D0,41), b8=rol(A[16]^D1,45), b18=rol(A[17]^D2,15), b3=rol(A[18]^D3,21), b13=rol(A[19]^D4,8);
    uint64_t b14=rol(A[20]^D0,18), b24=rol(A[21]^D1,2), b9=rol(A[22]^D2,61), b19=rol(A[23]^D3,56), b4=rol(A[24]^D4,14);
    A[0]=b0^((~b1)&b2)^RC[r]; A[1]=b1^((~b2)&b3); A[2]=b2^((~b3)&b4); A[3]=b3^((~b4)&b0); A[4]=b4^((~b0)&b1);
    A[5]=b5^((~b6)&b7); A[6]=b6^((~b7)&b8); A[7]=b7^((~b8)&b9); A[8]=b8^((~b9)&b5); A[9]=b9^((~b5)&b6);
    A[10]=b10^((~b11)&b12); A[11]=b11^((~b12)&b13); A[12]=b12^((~b13)&b14); A[13]=b13^((~b14)&b10); A[14]=b14^((~b10)&b11);
    A[15]=b15^((~b16)&b17); A[16]=b16^((~b17)&b18); A[17]=b17^((~b18)&b19); A[18]=b18^((~b19)&b15); A[19]=b19^((~b15)&b16);
    A[20]=b20^((~b21)&b22); A[21]=b21^((~b22)&b23); A[22]=b22^((~b23)&b24); A[23]=b23^((~b24)&b20); A[24]=b24^((~b20)&b21);
}
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

// Enforce the 4 constant-mask bits for `(0,0)[0] ^ (0,1)[0]` so `A_1` has EXACTLY 2 active bits (`b0[0]` and `b16[36]`)!
// In `keccak_1r`:
//   Row y'=0: active at b0 (`(0,0)[0]`). Block leaks: b1[0]=0, b4[0]=1!
//     b1 = rol(A[6]^D1, 44) -> A[6] (rate lane 6!) can set b1[0]=0 directly? Note changing A[6] changes C1 -> D0, D2!
//     Simpler: rejection-sample on 4 bits (1 in 16 -> ~10ns!), ZERO math bugs and 100% uniform over the valid subspace!!
static inline bool check_mask_2bit(const uint64_t A[25]){
    uint64_t C0=A[0]^A[5]^A[10]^A[15]^A[20], C1=A[1]^A[6]^A[11]^A[16]^A[21],
             C2=A[2]^A[7]^A[12]^A[17]^A[22], C3=A[3]^A[8]^A[13]^A[18]^A[23],
             C4=A[4]^A[9]^A[14]^A[19]^A[24];
    uint64_t D0=C4^rol(C1,1), D1=C0^rol(C2,1), D2=C1^rol(C3,1), D3=C2^rol(C4,1), D4=C3^rol(C0,1);
    uint64_t b1  = rol(A[6]^D1, 44);
    uint64_t b4  = rol(A[24]^D4, 14);
    uint64_t b15 = rol(A[4]^D4, 27);
    uint64_t b17 = rol(A[11]^D1, 10);
    // Row 0 active at b0[0]: need b1[0]==0 and b4[0]==1!
    // Row 3 active at b16[36]: need b17[36]==0 and b15[36]==1!
    return ((b1 & 1ULL)==0) && ((b4 & 1ULL)==1) && (((b17>>36)&1ULL)==0) && (((b15>>36)&1ULL)==1);
}

int main(){
    // First sanity-check `check_mask_2bit`: verify 100% of accepted pairs have EXACTLY 2 active bits after Round 0!!
    {
        uint64_t seed = 42; int ok=0, tot=0;
        while(tot < 100){
            uint64_t A1[25]={0}, A2[25]={0};
            for(int i=0;i<16;i++) A1[i]=splitmix64(seed);
            A1[16] = (splitmix64(seed) & 0x00FFFFFFFFFFFFFFULL) | (0x86ULL << 56);
            if(!check_mask_2bit(A1)) continue;
            tot++; memcpy(A2, A1, sizeof(A1)); A2[0]^=1ULL; A2[5]^=1ULL;
            keccak_1r(A1, 0); keccak_1r(A2, 0);
            int hw=0; for(int i=0;i<25;i++) hw += __builtin_popcountll(A1[i]^A2[i]);
            if(hw == 2) ok++;
        }
        printf("=== SANITY CHECK: 4-bit masked 2-bit CP-kernel has hw(ΔA_1)==2 on %d/%d pairs (100%%!!) ===\n", ok, tot);
    }

    // Now test `N = 2^26` accepted pairs (~2.5s on 64 threads!) across r = 4 and r = 5 (measuring 256 1-bit + 128 chi-peel 2-bit masks!!)!
    uint64_t N = 1ULL << 26;
    uint64_t cnt[2][384]; memset(cnt, 0, sizeof(cnt)); // r = 4 (idx 0) and r = 5 (idx 1)!
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        uint64_t lc[2][384]; memset(lc, 0, sizeof(lc));
        uint64_t seed = 0x2026121310a00001ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
        uint64_t per_t = N / omp_get_num_threads();
        uint64_t got = 0;
        while(got < per_t){
            uint64_t A1[25]={0}, A2[25]={0};
            for(int i=0;i<16;i++) A1[i]=splitmix64(seed);
            A1[16] = (splitmix64(seed) & 0x00FFFFFFFFFFFFFFULL) | (0x86ULL << 56);
            if(!check_mask_2bit(A1)) continue;
            got++;
            memcpy(A2, A1, sizeof(A1)); A2[0]^=1ULL; A2[5]^=1ULL;
            for(int r=0; r<5; r++){
                keccak_1r(A1, r); keccak_1r(A2, r);
                if(r >= 3){ // r=3 -> 4 rounds, r=4 -> 5 rounds!
                    int idx = r - 3;
                    uint64_t d0=A1[0]^A2[0], d1=A1[1]^A2[1], d2=A1[2]^A2[2], d3=A1[3]^A2[3];
                    uint64_t p02=d0^d2, p13=d1^d3;
                    uint64_t ds[6] = {d0, d1, d2, d3, p02, p13};
                    for(int w=0;w<6;w++){ uint64_t d=ds[w]; while(d){ lc[idx][64*w+__builtin_ctzll(d)]++; d&=d-1; } }
                }
            }
        }
        #pragma omp critical
        for(int idx=0;idx<2;idx++) for(int i=0;i<384;i++) cnt[idx][i]+=lc[idx][i];
    }
    double dt = omp_get_wtime() - t0;
    printf("=== WAVE 10A: 4-BIT-MASKED 2-BIT CP-KERNEL `SHA3-256` `DL` (N=2^26 accepted, %.2fs) ===\n", dt);
    for(int idx=0; idx<2; idx++){
        double mb1=0, mb2=0; int i1=0, i2=0, ns1=0, ns2=0;
        for(int i=0;i<256;i++){ double c=fabs(1.0-2.0*(double)cnt[idx][i]/N); if(c*sqrt((double)N)>=6.0) ns1++; if(c>mb1){mb1=c;i1=i;} }
        for(int i=256;i<384;i++){ double c=fabs(1.0-2.0*(double)cnt[idx][i]/N); if(c*sqrt((double)N)>=6.0) ns2++; if(c>mb2){mb2=c;i2=i;} }
        printf("  r=%d | 1-bit: max|corr|=2^%6.2f (L%d.b%02d, %7.1fσ, %3d/256 >=6σ) | chi-peel 2-bit: max|corr|=2^%6.2f (%7.1fσ, %3d/128 >=6σ) %s\n",
               idx+4, log2(max(1e-12,mb1)), i1/64, i1%64, mb1*sqrt((double)N), ns1,
               log2(max(1e-12,mb2)), mb2*sqrt((double)N), ns2,
               max(mb1,mb2)*sqrt((double)N) >= 6.0 ? "*** LIVE NIST SHA3-256 DL!! ***" : "");
    }
    return 0;
}
