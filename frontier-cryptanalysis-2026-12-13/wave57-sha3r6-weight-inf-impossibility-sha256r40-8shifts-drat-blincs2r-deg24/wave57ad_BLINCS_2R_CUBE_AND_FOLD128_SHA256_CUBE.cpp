#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
// BLINCS 0x4/0x8 (m=0, flags=0x1B, block_len=0, 32-byte folded output!)
static const uint32_t B3_IV[8]={0x6A09E667U,0xBB67AE85U,0x3C6EF372U,0xA54FF53AU,0x510E527FU,0x9B05688CU,0x1F83D9ABU,0x5BE0CD19U};
static inline void b3_G0(uint32_t v[16], int a, int b, int c, int d){
    v[a]+=v[b]; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]; v[d]=ror32(v[d]^v[a], 8); v[c]+=v[d]; v[b]=ror32(v[b]^v[c], 7);
}
static inline void blincs_hr(const uint32_t sk[8], uint64_t t, int hr, uint32_t out[8]){
    uint32_t v[16];
    for(int i=0;i<8;++i) v[i]=sk[i];
    v[8]=B3_IV[0]; v[9]=B3_IV[1]; v[10]=B3_IV[2]; v[11]=B3_IV[3];
    v[12]=(uint32_t)(t & 0xFFFFFFFFULL); v[13]=(uint32_t)(t >> 32);
    v[14]=0U; v[15]=0x1BU;
    for(int h=0; h<hr; ++h){
        if((h&1)==0){ b3_G0(v,0,4,8,12); b3_G0(v,1,5,9,13); b3_G0(v,2,6,10,14); b3_G0(v,3,7,11,15); }
        else        { b3_G0(v,0,5,10,15); b3_G0(v,1,6,11,12); b3_G0(v,2,7,8,13); b3_G0(v,3,4,9,14); }
    }
    for(int i=0;i<8;++i) out[i] = v[i] ^ v[i+8];
}
// SHA-256 Fold128 [adrs(W0..3) || sk(W4..11) || P(W12..15)]
static const uint32_t IV32[8]={0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const uint32_t K32[64]={
    0x428a2f98U,0x71374491U,0xb5c0fbcfU,0xe9b5dba5U,0x3956c25bU,0x59f111f1U,0x923f82a4U,0xab1c5ed5U,
    0xd807aa98U,0x12835b01U,0x243185beU,0x550c7dc3U,0x72be5d74U,0x80deb1feU,0x9bdc06a7U,0xc19bf174U
};
static inline uint32_t S0(uint32_t x){ return ror32(x,2)^ror32(x,13)^ror32(x,22); }
static inline uint32_t S1(uint32_t x){ return ror32(x,6)^ror32(x,11)^ror32(x,25); }
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^((~x)&z); }
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^(x&z)^(y&z); }
static inline void sha256_fold128(const uint32_t W[16], int nr, uint32_t out[4]){
    uint32_t s[8]; memcpy(s, IV32, 32);
    for(int i=0;i<nr;++i){
        uint32_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+K32[i]+W[i], t2=S0(s[0])+Maj(s[0],s[1],s[2]);
        s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
    }
    for(int i=0;i<4;++i) out[i] = (s[i]+IV32[i]) ^ (s[i+4]+IV32[i+4]);
}

int main(){
    uint64_t krng=0x57AB3001ULL; uint32_t SK[8];
    for(int i=0;i<4;++i){ uint64_t r=splitmix64(krng); SK[2*i]=(uint32_t)r; SK[2*i+1]=(uint32_t)(r>>32); }

    printf("=== 1. WAVE 57A: HIGHER-ORDER CUBE / ALGEBRAIC-DEGREE PROBE ON BLINCS 0x4 (m=0, v[12..13] TWEAK!) ===\n");
    // Test multiple bit-slice placements in v[12] (which ror16 maps b16..31 -> b0..15!) and v[13]!
    struct Slice { const char *name; int shift; };
    vector<Slice> slices = {
        {"v[12] low  b0..d-1 ", 0},
        {"v[12] high b16..   ", 16},
        {"v[12] top  b32-d.. ", -1}, // top d bits of v[12]
        {"v[13] low  b0..d-1 ", 32},
    };
    for(int hr : {3, 4}){ // HR=3 = 1.5r (causal check!), HR=4 = 2.0r (EXACT BLINCS STOPPING WALL!)
        for(int d : {8, 12, 16, 20, 24}){
            if(hr==3 && d>16) continue;
            if(hr==4 && d<12) continue;
            for(auto &sl : slices){
                int sh = (sl.shift == -1) ? (32 - d) : sl.shift;
                if(sh + d > 54) continue;
                uint64_t N = 1ULL << d;
                uint64_t base_t = (4ULL<<54) | (splitmix64(krng) & ((1ULL<<54)-1));
                uint64_t mask_clear = ~(((1ULL<<d)-1) << sh);
                base_t &= mask_clear;
                uint32_t acc[8]={0};
                double ts=omp_get_wtime();
                #pragma omp parallel
                {
                    int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                    uint64_t chunk=N/nt, s0=tid*chunk;
                    uint32_t lacc[8]={0};
                    for(uint64_t i=0; i<chunk; ++i){
                        uint32_t o[8];
                        blincs_hr(SK, base_t | ((s0+i) << sh), hr, o);
                        for(int w=0;w<8;++w) lacc[w] ^= o[w];
                    }
                    #pragma omp critical
                    for(int w=0;w<8;++w) acc[w] ^= lacc[w];
                }
                int nz=0; for(int w=0;w<8;++w) nz+=__builtin_popcount(acc[w]);
                // Check zero bits across 3 independent random base_t if nz < 100!
                printf("  BLINCS HR=%d (%.1fr) | d=%2d | %s (sh=%2d, %.2fs): cube_sum active_bits = %3d / 256 %s\n",
                       hr, 0.5*hr, d, sl.name, sh, omp_get_wtime()-ts, nz, (nz < 96 ? "<<< LOW DEGREE HIT!!" : "(saturated)"));
                fflush(stdout);
            }
        }
    }

    printf("\n=== 2. WAVE 57D: Fold128-SHA-256 [adrs(W0..3) || sk(W4..11) || P(W12..15)] CUBE PROBE (10, 11, 12 STEPS) ===\n");
    uint32_t Wbase[16];
    for(int i=0;i<16;++i) Wbase[i]=(uint32_t)splitmix64(krng);
    for(int nr : {10, 11, 12}){
        for(int d : {12, 16, 20}){
            uint64_t N = 1ULL << d;
            uint32_t acc[4]={0};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t chunk=N/nt, s0=tid*chunk;
                uint32_t lacc[4]={0}, W[16]; memcpy(W, Wbase, 64);
                for(uint64_t i=0; i<chunk; ++i){
                    W[3] = (Wbase[3] & ~((1U<<d)-1)) | (uint32_t)(s0+i);
                    uint32_t o[4]; sha256_fold128(W, nr, o);
                    for(int w=0;w<4;++w) lacc[w] ^= o[w];
                }
                #pragma omp critical
                for(int w=0;w<4;++w) acc[w] ^= lacc[w];
            }
            int nz=0; for(int w=0;w<4;++w) nz+=__builtin_popcount(acc[w]);
            printf("  Fold128-SHA-256 [adrs||sk||P] | %2d steps | d=%2d (W[3]): active_bits = %3d / 128 %s\n",
                   nr, d, nz, (nz < 44 ? "<<< LOW DEGREE HIT!!" : "(saturated)"));
        }
    }
    return 0;
}
