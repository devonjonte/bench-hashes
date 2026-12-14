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
static inline void b3_keyed(const uint32_t key[8], const uint32_t m_in[16], uint32_t len, int n_hr, uint32_t out[8]) {
    uint32_t s[16], m[16], nm[16];
    for(int i=0;i<8;i++) s[i]=key[i];
    for(int i=0;i<4;i++) s[8+i]=B3_IV[i];
    s[12]=0; s[13]=0; s[14]=len; s[15]=27; // official BLAKE3 keyed_hash flags = 16|8|2|1 = 27!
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
    const uint64_t N = 1ULL << 20;
    printf("=== WAVE 80B: KEYED BLAKE3 (flags=27) DIFFERENT-LENGTH 62B vs 63B (Δm4=+1, Δm5=-1, 8 keys x 1M pairs) ===\n");
    for (int nhr : {2, 3, 4, 5}) {
        double max_z = 0.0;
        for (int k = 0; k < 8; k++) {
            uint64_t kr = 0x80000000ULL + (uint64_t)k * 0x123456789ULL;
            uint32_t key[8]; for (int i=0;i<8;i++) key[i] = (uint32_t)sm(kr);
            uint64_t cnt[256] = {0};
            #pragma omp parallel
            {
                int tid = omp_get_thread_num(); uint64_t seed = 0x80800000ULL + (uint64_t)k*1000ULL + (uint64_t)tid; uint64_t r = sm(seed); r = sm(r);
                uint64_t loc[256] = {0};
                #pragma omp for schedule(static)
                for (uint64_t i = 0; i < N; i++) {
                    uint32_t wA[16], wB[16], o1[8], o2[8];
                    for(int j=0;j<16;j+=2){uint64_t v=sm(r); wA[j]=(uint32_t)v; wA[j+1]=(uint32_t)(v>>32);}
                    wA[15] &= 0x0000FFFFU;
                    // Unknown key -> attacker CANNOT know (key[2]+key[6])&1, so 50% of pairs cancel at 1.0r!
                    for(int j=0;j<16;j++) wB[j]=wA[j];
                    wB[4] = wA[4] + 1U; wB[5] = wA[5] - 1U;
                    b3_keyed(key, wA, 62, nhr, o1); b3_keyed(key, wB, 63, nhr, o2);
                    for(int w=0;w<8;w++){uint32_t d=o1[w]^o2[w]; for(int b=0;b<32;b++) loc[w*32+b]+=(d>>b)&1;}
                }
                #pragma omp critical
                for(int b=0;b<256;b++) cnt[b]+=loc[b];
            }
            for(int b=0;b<256;b++){double z=std::fabs((double)cnt[b]-0.5*(double)N)/(0.5*std::sqrt((double)N)); if(z>max_z) max_z=z;}
        }
        printf("  Keyed BLAKE3 62v63B %.1fr (%d hr): max |Z| over 8 keys x 256 bits = %7.2f sigma (%s)\n",
               nhr/2.0, nhr, max_z, max_z < 5.0 ? "SEALED!" : "BROKEN");
    }
    return 0;
}
