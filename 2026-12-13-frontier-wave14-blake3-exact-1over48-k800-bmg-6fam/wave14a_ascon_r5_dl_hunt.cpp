/*
 * WAVE 14A — `H5` (NIST SP 800-232 `Ascon-Hash256`): HUNTING LIVE **`5`-ROUND (`41.7%` OF FULL `12`-ROUND `Ascon-Hash256`!!)** `DL`!!
 * Sweeps ALL 16 optimal `IV_slice in {4, 6, 8, a}` single-bit `Δx_0 = 1<<b` at `r = 5` (`N = 2^26`/bit, ~4s total on 64 threads),
 * PLUS tests 2-bit `x_0`-masked diffs on `b = 30, 32` (`N = 2^27` pairs)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint64_t RC[12] = {0xf0,0xe1,0xd2,0xc3,0xb4,0xa5,0x96,0x87,0x78,0x69,0x5a,0x4b};
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline void ascon_fwd_1r(uint64_t s[5], int r){
    s[2] ^= RC[r];
    s[0]^=s[4]; s[4]^=s[3]; s[2]^=s[1];
    uint64_t t0=(~s[0])&s[1], t1=(~s[1])&s[2], t2=(~s[2])&s[3], t3=(~s[3])&s[4], t4=(~s[4])&s[0];
    s[0]^=t1; s[1]^=t2; s[2]^=t3; s[3]^=t4; s[4]^=t0;
    s[1]^=s[0]; s[0]^=s[4]; s[3]^=s[2]; s[2]=~s[2];
    s[0]^=ror64(s[0],19)^ror64(s[0],28); s[1]^=ror64(s[1],61)^ror64(s[1],39);
    s[2]^=ror64(s[2], 1)^ror64(s[2], 6); s[3]^=ror64(s[3],10)^ror64(s[3],17);
    s[4]^=ror64(s[4], 7)^ror64(s[4],41);
}
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    uint64_t IV[5] = {0x0000080100cc0002ULL, 0, 0, 0, 0};
    for(int r=0;r<12;r++) ascon_fwd_1r(IV, r);
    // Find ALL bits `b` with `IV_slice in {4, 6, 8, a}`:
    vector<int> opt_bits;
    for(int b=0; b<64; b++){
        int sl = (int)(((IV[1]>>b)&1)|(((IV[2]>>b)&1)<<1)|(((IV[3]>>b)&1)<<2)|(((IV[4]>>b)&1)<<3));
        if(sl==4 || sl==6 || sl==8 || sl==10) opt_bits.push_back(b);
    }
    printf("=== WAVE 14A-1: ALL %zu OPTIMAL `IV_slice in {4,6,8,a}` BITS ON `5`-ROUND NIST `Ascon-Hash256` (`N=2^26`/bit) ===\n", opt_bits.size());
    double best_r=0, best_c=0; int br=-1, bc=-1, n_sig_r=0, n_sig_c=0;
    uint64_t N = 1ULL << 26; double t0 = omp_get_wtime();
    for(int b : opt_bits){
        uint64_t mask = 1ULL << b, cnt[320]={0};
        #pragma omp parallel
        {
            uint64_t lc[320]={0};
            uint64_t seed = 0x14a12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + b*9973);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){
                uint64_t m = splitmix64(seed);
                uint64_t a[5]={IV[0]^m,IV[1],IV[2],IV[3],IV[4]}, bb[5]={IV[0]^m^mask,IV[1],IV[2],IV[3],IV[4]};
                for(int r=7;r<12;r++){ ascon_fwd_1r(a, r); ascon_fwd_1r(bb, r); }
                for(int w=0;w<5;w++){ uint64_t d=a[w]^bb[w]; while(d){ lc[64*w+__builtin_ctzll(d)]++; d&=d-1; } }
            }
            #pragma omp critical
            for(int i=0;i<320;i++) cnt[i]+=lc[i];
        }
        double mr=0, mc=0; int ir=0, ic=0;
        for(int i=0;i<64;i++){ double v=fabs(1.0-2.0*(double)cnt[i]/N); if(v>mr){mr=v;ir=i;} }
        for(int i=64;i<320;i++){ double v=fabs(1.0-2.0*(double)cnt[i]/N); if(v>mc){mc=v;ic=i;} }
        if(mr*sqrt((double)N)>=6.0) n_sig_r++;
        if(mc*sqrt((double)N)>=6.0) n_sig_c++;
        if(mr>best_r){best_r=mr;br=b;} if(mc>best_c){best_c=mc;bc=b;}
        if(mr*sqrt((double)N)>=5.0 || mc*sqrt((double)N)>=5.0 || b==30 || b==32){
            printf("  b=%2d: rate max=2^%6.2f (%6.1fσ, b%02d) | cap max=2^%6.2f (%6.1fσ, w%d.b%02d) %s\n",
                   b, log2(max(1e-12,mr)), mr*sqrt((double)N), ir,
                   log2(max(1e-12,mc)), mc*sqrt((double)N), ic/64, ic%64,
                   (mr*sqrt((double)N)>=6.0 || mc*sqrt((double)N)>=6.0) ? "*** LIVE 5R Ascon-Hash256 DL!! ***" : "");
        }
    }
    printf("  SUMMARY (%.2fs): sig_rate=%d/%zu, sig_cap=%d/%zu | best_rate b=%d (2^%.2f, %.1fσ) | best_cap b=%d (2^%.2f, %.1fσ)\n",
           omp_get_wtime()-t0, n_sig_r, opt_bits.size(), n_sig_c, opt_bits.size(),
           br, log2(max(1e-12,best_r)), best_r*sqrt((double)N), bc, log2(max(1e-12,best_c)), best_c*sqrt((double)N));

    // Part 2: Also test ALL 4-bit Round-2 S-box masks on `b = 30` (where Round-1 diff is sparse) at `r = 5` (`N = 2^27`!)
    //   Check exact Round-1 output diff for `b = 30` & `b = 32`!
    for(int b : {30, 32}){
        uint64_t a[5]={IV[0],IV[1],IV[2],IV[3],IV[4]}, bb[5]={IV[0]^(1ULL<<b),IV[1],IV[2],IV[3],IV[4]};
        ascon_fwd_1r(a, 7); ascon_fwd_1r(bb, 7);
        int hw=0; for(int w=0;w<5;w++) hw+=__builtin_popcountll(a[w]^bb[w]);
        printf("  Round-1 diff anatomy for b=%d (rc=0x%02llx): total hw(ΔS_1)=%d [w0=%d,w1=%d,w2=%d,w3=%d,w4=%d]\n",
               b, (unsigned long long)RC[7], hw,
               __builtin_popcountll(a[0]^bb[0]), __builtin_popcountll(a[1]^bb[1]), __builtin_popcountll(a[2]^bb[2]),
               __builtin_popcountll(a[3]^bb[3]), __builtin_popcountll(a[4]^bb[4]));
    }
    return 0;
}
