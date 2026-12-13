
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }
static inline void QR(uint32_t s[16], int a, int b, int c, int d){
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a],16); s[c]+=s[d]; s[b]=rol32(s[b]^s[c],12);
    s[a]+=s[b]; s[d]=rol32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=rol32(s[b]^s[c], 7);
}
static inline void QR_lin_inv(uint32_t s[16], int a, int b, int c, int d){
    s[b]=ror32(s[b], 7)^s[c]; s[c]^=s[d]; s[d]=ror32(s[d], 8)^s[a]; s[a]^=s[b];
    s[b]=ror32(s[b],12)^s[c]; s[c]^=s[d]; s[d]=ror32(s[d],16)^s[a]; s[a]^=s[b];
}
static inline void chacha_nr(uint32_t s[16], int nr){
    for(int r=0; r<nr; r++){
        if((r&1)==0){ QR(s,0,4,8,12); QR(s,1,5,9,13); QR(s,2,6,10,14); QR(s,3,7,11,15); }
        else        { QR(s,0,5,10,15); QR(s,1,6,11,12); QR(s,2,7,8,13); QR(s,3,4,9,14); }
    }
}
static const uint32_t M6[4][16] = { {0x00000001u,0x01010181u,0x00000001u,0x00000000u,0x00000000u,0x00080080u,0x00008080u,0x00000000u,0x00000001u,0x00000000u,0x00001000u,0x00000101u,0x01000001u,0x00000101u,0x00000000u,0x00000001u},{0x00000000u,0x00000001u,0x01010181u,0x00000001u,0x00000000u,0x00000000u,0x00080080u,0x00008080u,0x00000101u,0x00000001u,0x00000000u,0x00001000u,0x00000001u,0x01000001u,0x00000101u,0x00000000u},{0x00000001u,0x00000000u,0x00000001u,0x01010181u,0x00008080u,0x00000000u,0x00000000u,0x00080080u,0x00001000u,0x00000101u,0x00000001u,0x00000000u,0x00000000u,0x00000001u,0x01000001u,0x00000101u},{0x01010181u,0x00000001u,0x00000000u,0x00000001u,0x00080080u,0x00008080u,0x00000000u,0x00000000u,0x00000000u,0x00001000u,0x00000101u,0x00000001u,0x00000101u,0x00000000u,0x00000001u,0x01000001u} };
static const uint32_t M5[16] = { 0x01010181u,0x00000001u,0x00000000u,0x00000001u,0x00008080u,0x00080080u,0x00000000u,0x00000000u,0x00000101u,0x00001000u,0x00000000u,0x00000001u,0x01000001u,0x00000001u,0x00000000u,0x00000101u };

int main(){
    // 1. LIVE **`6`-ROUND (`3.0` DOUBLE-ROUND!!)** `ChaCha` PERMUTATION `DL`!
    //    Look: `Col_lin_inv(e_0.b31)` has `p_top = 1.000` (check exact `p_top` of `e_0.b31` and `e_8.b31` and `e_12.b31` through Col0!)
    //    EVEN BETTER: Test ALL 4 row-representatives `e_0, e_4, e_8, e_12` at `b = 31` (MSB -> minimal carry!) AND `b = 13`!
    printf("=== WAVE 25B-1: LIVE **`6`-ROUND (`3.0` DOUBLE-ROUND!!)** `ChaCha` PERMUTATION `DL` (`Col_lin_inv` Top + `LAT_w=1` Bottom, N=2^26) ===\n");
    uint64_t N = 1ULL << 26;
    for(int wi : {0, 8, 12}){
        for(int bi : {31, 13}){
            uint32_t Dtop[16]={0}; Dtop[wi]=(1u<<bi);
            QR_lin_inv(Dtop,0,4,8,12); QR_lin_inv(Dtop,1,5,9,13); QR_lin_inv(Dtop,2,6,10,14); QR_lin_inv(Dtop,3,7,11,15);
            int64_t bias[4]={0}; uint64_t top_ok=0; double t0=omp_get_wtime();
            #pragma omp parallel reduction(+:top_ok)
            {
                int64_t lb[4]={0};
                uint64_t seed=0x25b1ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + wi*997 + bi*31);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint32_t s1[16], s2[16];
                    for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); s1[i]=(uint32_t)r; s1[i+1]=(uint32_t)(r>>32); }
                    for(int i=0;i<16;i++) s2[i]=s1[i]^Dtop[i];
                    chacha_nr(s1, 6); chacha_nr(s2, 6);
                    for(int mi=0;mi<4;mi++){ int p=0; for(int i=0;i<16;i++) if(M6[mi][i]) p^=__builtin_popcount((s1[i]^s2[i])&M6[mi][i]); lb[mi]+=(p&1)?-1:1; }
                }
                #pragma omp critical
                for(int mi=0;mi<4;mi++) bias[mi]+=lb[mi];
            }
            double mm=0; int bm=0;
            for(int mi=0;mi<4;mi++){ double v=fabs((double)bias[mi]/N); if(v>mm){mm=v;bm=mi;} }
            printf("  ChaCha-perm 6r (Col_inv(e[%2d].b%02d) -> c%d, %.2fs): max|corr|=2^%6.2f (%7.1fσ!!) %s\n",
                   wi, bi, 8+bm, omp_get_wtime()-t0, log2(max(1e-12,mm)), mm*sqrt((double)N),
                   mm*sqrt((double)N)>=6.0 ? "*** LIVE 6-ROUND (3.0 DOUBLE-ROUND!) ChaCha DL!! ***" : "");
        }
    }

    // 2. TEST WAVE 21A's `5`-ROUND `111.2σ` `ChaCha` MASK UNDER RFC 8439 FEED-FORWARD `out = s_5 + in`!
    //    Compare: (A) raw state `s_5` (control = `2^-7.20`), (B) feed-forward `out = s_5 + in` with fixed random key!
    printf("\n=== WAVE 25B-2: EFFECT OF RFC 8439 FEED-FORWARD `out = s_5 + in` ON `5`-ROUND `ChaCha` `111.2σ` DISTINGUISHER (N=2^26) ===\n");
    const uint32_t C[4]={0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u};
    for(int mode=0; mode<2; mode++){
        int64_t bias=0;
        #pragma omp parallel reduction(+:bias)
        {
            uint64_t seed=0x25b2ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + mode*997);
            uint64_t per_t = N / omp_get_num_threads(); int64_t lb=0;
            for(uint64_t k=0;k<per_t;k++){
                uint32_t in1[16], in2[16], s1[16], s2[16];
                for(int i=0;i<4;i++) in1[i]=C[i];
                for(int i=4;i<16;i+=2){ uint64_t r=splitmix64(seed); in1[i]=(uint32_t)r; in1[i+1]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[13]^=(1u<<13);
                memcpy(s1,in1,64); memcpy(s2,in2,64);
                chacha_nr(s1, 5); chacha_nr(s2, 5);
                if(mode==1){
                    // Feed-forward `out = s_5 + in` (subtracting ONLY public const in[0..3] & public nonce/ctr in[12..15], keeping key in[4..11] added!)
                    for(int i=4;i<12;i++){ s1[i]+=in1[i]; s2[i]+=in2[i]; }
                }
                int p=0; for(int i=0;i<16;i++) if(M5[i]) p^=__builtin_popcount((s1[i]^s2[i])&M5[i]);
                lb += (p&1)?-1:1;
            }
            bias += lb;
        }
        double emp = (double)bias / N;
        printf("  mode=%d (%s): emp=%+.7f (2^%6.2f, %7.1fσ) %s\n",
               mode, mode ? "KEY-FREE RFC 8439 feed-forward (+key on w4..11)" : "state s_5 control",
               emp, log2(max(1e-12,fabs(emp))), fabs(emp)*sqrt((double)N),
               fabs(emp)*sqrt((double)N)>=6.0 ? "*** LIVE 5-ROUND ChaCha KEYSTREAM DL!! ***" : "");
    }
    return 0;
}
