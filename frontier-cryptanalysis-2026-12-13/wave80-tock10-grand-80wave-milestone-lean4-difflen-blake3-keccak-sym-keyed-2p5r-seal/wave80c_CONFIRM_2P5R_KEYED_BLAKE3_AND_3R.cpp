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
    s[12]=0; s[13]=0; s[14]=len; s[15]=27;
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

    // 1. Fresh N=2^24 (16.7M pairs) x 8 UNKNOWN KEYS on 2.5r (5 hr) + split by m4&1 for BLIND KEY-BIT RECOVERY!
    const uint64_t N = 1ULL << 24;
    printf("=== 1. FRESH CONFIRMATION: 2.5r (35.7%%) OFFICIAL KEYED BLAKE3 (62B vs 63B, N=2^24/key x 8 keys) ===\n");
    int key_bit_correct = 0;
    for (int k = 0; k < 8; k++) {
        uint64_t kr = 0x80C00000ULL + (uint64_t)k * 0x987654321ULL;
        uint32_t key[8]; for (int i=0;i<8;i++) key[i] = (uint32_t)sm(kr);
        int true_bit = (key[2] + key[6]) & 1;
        uint64_t cnt_even[256] = {0}, cnt_odd[256] = {0};
        #pragma omp parallel
        {
            int tid = omp_get_thread_num(); uint64_t r = 0x80C10000ULL ^ ((uint64_t)(k*100+tid+1)*0x9e3779b97f4a7c15ULL);
            uint64_t le[256] = {0}, lo[256] = {0};
            #pragma omp for schedule(static)
            for (uint64_t i = 0; i < N; i++) {
                uint32_t wA[16], wB[16], o1[8], o2[8];
                for(int j=0;j<16;j+=2){uint64_t v=sm(r); wA[j]=(uint32_t)v; wA[j+1]=(uint32_t)(v>>32);}
                wA[15] &= 0x0000FFFFU;
                uint32_t par = (uint32_t)(i & 1ULL);
                wA[4] = (wA[4] & ~1U) | par;
                for(int j=0;j<16;j++) wB[j]=wA[j];
                wB[4] = wA[4] + 1U; wB[5] = wA[5] - 1U;
                b3_keyed(key, wA, 62, 5, o1); b3_keyed(key, wB, 63, 5, o2);
                uint64_t *dst = par ? lo : le;
                for(int w=0;w<8;w++){uint32_t d=o1[w]^o2[w]; for(int b=0;b<32;b++) dst[w*32+b]+=(d>>b)&1;}
            }
            #pragma omp critical
            for(int b=0;b<256;b++){ cnt_even[b]+=le[b]; cnt_odd[b]+=lo[b]; }
        }
        double NH = 0.5 * (double)N;
        double best_all = 0, best_e = 0, best_o = 0; int best_b = 0;
        for (int b = 0; b < 256; b++) {
            double za = std::fabs((double)(cnt_even[b]+cnt_odd[b]) - 0.5*(double)N) / (0.5*std::sqrt((double)N));
            double ze = std::fabs((double)cnt_even[b] - 0.5*NH) / (0.5*std::sqrt(NH));
            double zo = std::fabs((double)cnt_odd[b]  - 0.5*NH) / (0.5*std::sqrt(NH));
            if (za > best_all) { best_all = za; best_b = b; }
            if (ze > best_e) best_e = ze;
            if (zo > best_o) best_o = zo;
        }
        // When (key[2]+key[6]+m4)&1 == 0, 1.0r cancels cleanly -> stronger bias!
        // So true_bit==0 => m4_even (par=0) has stronger bias; true_bit==1 => m4_odd (par=1) has stronger bias!
        int pred_bit = (best_o > best_e) ? 1 : 0;
        if (pred_bit == true_bit) key_bit_correct++;
        printf("  key#%d: ALL_Z=%6.2f sigma (out[%d].b%02d) | m4_even_Z=%6.2f | m4_odd_Z=%6.2f | true=%d pred=%d (%s)\n",
               k, best_all, best_b/32, best_b%32, best_e, best_o, true_bit, pred_bit, pred_bit==true_bit?"EXACT":"miss");
    }
    printf("  ==> BLIND (key[2]+key[6])&1 RECOVERY ON 2.5r KEYED BLAKE3: %d / 8 KEYS EXACT!!\n", key_bit_correct);

    // 2. Negative control (62B vs 62B same length, same Δm4=+1, Δm5=-1!) at 2.5r AND check 3.0r (6 hr) 62B vs 63B (N=2^26)!
    for (int test = 0; test < 2; test++) {
        int nhr = (test == 0) ? 5 : 6;
        uint32_t lenB = (test == 0) ? 62 : 63;
        uint64_t NT = (test == 0) ? (1ULL << 24) : (1ULL << 26);
        uint32_t key[8]; uint64_t kr = 0x999999ULL; for(int i=0;i<8;i++) key[i]=(uint32_t)sm(kr);
        uint64_t cnt[256] = {0};
        #pragma omp parallel
        {
            int tid = omp_get_thread_num(); uint64_t r = 0x80D00000ULL ^ ((uint64_t)(test*100+tid+1)*0x9e3779b97f4a7c15ULL);
            uint64_t loc[256] = {0};
            #pragma omp for schedule(static)
            for (uint64_t i = 0; i < NT; i++) {
                uint32_t wA[16], wB[16], o1[8], o2[8];
                for(int j=0;j<16;j+=2){uint64_t v=sm(r); wA[j]=(uint32_t)v; wA[j+1]=(uint32_t)(v>>32);}
                wA[15] &= 0x0000FFFFU;
                // For 3.0r test, also test WITH known-parity (unkeyed/IV, 100% 1.0r cancel!) on 2^26 pairs!
                if (test == 1 && (((B3_IV[2]+B3_IV[6]+wA[4])&1U)==1U)) wA[4] ^= 1U;
                for(int j=0;j<16;j++) wB[j]=wA[j];
                wB[4] = wA[4] + 1U; wB[5] = wA[5] - 1U;
                const uint32_t *kptr = (test == 1) ? B3_IV : key;
                b3_keyed(kptr, wA, 62, nhr, o1); b3_keyed(kptr, wB, lenB, nhr, o2);
                for(int w=0;w<8;w++){uint32_t d=o1[w]^o2[w]; for(int b=0;b<32;b++) loc[w*32+b]+=(d>>b)&1;}
            }
            #pragma omp critical
            for(int b=0;b<256;b++) cnt[b]+=loc[b];
        }
        double mz = 0; int mb = 0;
        for(int b=0;b<256;b++){double z=std::fabs((double)cnt[b]-0.5*(double)NT)/(0.5*std::sqrt((double)NT)); if(z>mz){mz=z;mb=b;}}
        printf("  [%s] N=2^%d: max |Z| = %6.2f sigma (out[%d].b%02d)\n",
               test==0 ? "CONTROL 2.5r 62v62B SAME-LEN" : "3.0r BLAKE3-r3 62v63B 100%-1.0r-CANCEL",
               test==0 ? 24 : 26, mz, mb/32, mb%32);
    }
    return 0;
}
