#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t IV[8] = {
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19
};
static const int PERM[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline uint32_t rotr(uint32_t x, int n){ return (x >> n) | (x << (32 - n)); }
static inline void G(uint32_t *v, int a, int b, int c, int d, uint32_t mx, uint32_t my){
    v[a] = v[a] + v[b] + mx; v[d] = rotr(v[d] ^ v[a], 16);
    v[c] = v[c] + v[d];      v[b] = rotr(v[b] ^ v[c], 12);
    v[a] = v[a] + v[b] + my; v[d] = rotr(v[d] ^ v[a], 8);
    v[c] = v[c] + v[d];      v[b] = rotr(v[b] ^ v[c], 7);
}
static inline void blake3_r2_folded(const uint32_t cv[8], const uint32_t m_in[16], uint32_t out[8]){
    uint32_t v[16], m[16], nm[16];
    for(int i=0;i<8;i++) v[i]=cv[i];
    v[8]=IV[0]; v[9]=IV[1]; v[10]=IV[2]; v[11]=IV[3];
    v[12]=0; v[13]=0; v[14]=64; v[15]=0x08;
    for(int i=0;i<16;i++) m[i]=m_in[i];
    for(int r=0;r<2;r++){
        G(v,0,4,8,12,m[0],m[1]);  G(v,1,5,9,13,m[2],m[3]);
        G(v,2,6,10,14,m[4],m[5]); G(v,3,7,11,15,m[6],m[7]);
        G(v,0,5,10,15,m[8],m[9]); G(v,1,6,11,12,m[10],m[11]);
        G(v,2,7,8,13,m[12],m[13]);G(v,3,4,9,14,m[14],m[15]);
        if(r==0){ for(int i=0;i<16;i++) nm[i]=m[PERM[i]]; memcpy(m,nm,64); }
    }
    for(int i=0;i<8;i++) out[i] = v[i] ^ v[i+8]; // 32 B folded (SLINCS-2026-12-10-r2!)
}

int main(){
    // Test ALL single-bit flips in m[8..11] (adrs in 0x8) across 2^22 random tweaks for fixed random (cv, P)!
    // Also test BOTH fixed-key AND random-key to see key-independent vs key-dependent (When Trails Align!) biases!
    uint64_t N = 1ULL << 22;
    uint32_t cv[8] = {0x12345678,0x9abcdef0,0xdeadbeef,0xcafebabe,0x01234567,0x89abcdef,0xfedcba98,0x76543210};
    uint32_t P[8]  = {0xa1b2c3d4,0xe5f60718,0x293a4b5c,0x6d7e8f90,0x11223344,0x55667788,0x99aabbcc,0xddeeff00};

    for(int w : {8, 9, 10, 11}){
        for(int bit : {31, 30, 23, 15, 7, 0}){
            uint32_t mask = 1U << bit;
            long long cnt_fixed[256] = {0}, cnt_rand[256] = {0};
            #pragma omp parallel
            {
                long long lf[256]={0}, lr[256]={0};
                uint64_t s = 0x9e3779b97f4a7c15ULL ^ (omp_get_thread_num()+1)*0xbf58476d1ce4e5b9ULL ^ (w*100+bit);
                auto next64 = [&](){ s += 0x9e3779b97f4a7c15ULL; uint64_t z=s; z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); };
                #pragma omp for schedule(static)
                for(uint64_t i=0;i<N;i++){
                    uint32_t m1[16]={0}, m2[16]={0}, o1[8], o2[8];
                    for(int j=0;j<8;j++) m1[j]=P[j];
                    uint64_t r0=next64(), r1=next64();
                    m1[8]=r0; m1[9]=r0>>32; m1[10]=r1; m1[11]=r1>>32;
                    memcpy(m2, m1, 64); m2[w] ^= mask;
                    blake3_r2_folded(cv, m1, o1); blake3_r2_folded(cv, m2, o2);
                    for(int j=0;j<8;j++){ uint32_t d=o1[j]^o2[j]; for(int b=0;b<32;b++) lf[j*32+b] += (d>>b)&1; }
                    uint32_t rcv[8];
                    for(int j=0;j<8;j+=2){ uint64_t rr=next64(); rcv[j]=rr; rcv[j+1]=rr>>32; }
                    blake3_r2_folded(rcv, m1, o1); blake3_r2_folded(rcv, m2, o2);
                    for(int j=0;j<8;j++){ uint32_t d=o1[j]^o2[j]; for(int b=0;b<32;b++) lr[j*32+b] += (d>>b)&1; }
                }
                #pragma omp critical
                for(int k=0;k<256;k++){ cnt_fixed[k]+=lf[k]; cnt_rand[k]+=lr[k]; }
            }
            double best_zf=0, best_zr=0; int bf=-1, br=-1;
            for(int k=0;k<256;k++){
                double zf = fabs(2.0*cnt_fixed[k] - (double)N) / sqrt((double)N);
                double zr = fabs(2.0*cnt_rand[k]  - (double)N) / sqrt((double)N);
                if(zf>best_zf){ best_zf=zf; bf=k; }
                if(zr>best_zr){ best_zr=zr; br=k; }
            }
            if(best_zf > 6.0 || best_zr > 6.0)
                printf("HIT!! dm[%d][%2d]: FIXED_KEY max_z=%8.2f (y[%d][%2d], cor=%+.6f) | RAND_KEY max_z=%8.2f (y[%d][%2d], cor=%+.6f)\n",
                       w, bit, best_zf, bf/32, bf%32, 1.0 - 2.0*cnt_fixed[bf]/N,
                       best_zr, br/32, br%32, 1.0 - 2.0*cnt_rand[br]/N);
        }
    }
    printf("Done 2-round folded BLAKE3 0x8 scan (N=2^22).\n");
}
