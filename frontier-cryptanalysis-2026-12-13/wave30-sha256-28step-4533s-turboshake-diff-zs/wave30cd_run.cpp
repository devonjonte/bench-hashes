
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static inline void chacha_qr(uint32_t x[16], int a, int b, int c, int d){
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],8);  x[c]+=x[d]; x[b]=rol32(x[b]^x[c],7);
}
static inline void chacha_rounds(uint32_t x[16], int nr){
    for(int r=0;r<nr;++r){
        if((r&1)==0){ chacha_qr(x,0,4,8,12); chacha_qr(x,1,5,9,13); chacha_qr(x,2,6,10,14); chacha_qr(x,3,7,11,15); }
        else        { chacha_qr(x,0,5,10,15); chacha_qr(x,1,6,11,12); chacha_qr(x,2,7,8,13); chacha_qr(x,3,4,9,14); }
    }
}
static const uint32_t CONSTS[4] = {0x61707865U, 0x3320646eU, 0x79622d32U, 0x6b206574U};
static const uint32_t CC5M[16] = {0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U,0U};
static const uint32_t IV32[8] = {0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const int B3P[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static int SIGB3[7][16];
static inline void G32(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror32(v[b]^v[c],7);
}
static const int NM32 = 9;
static const uint32_t M32[9][2] = { {259U, 33554434U}, {387U, 33554435U}, {32768U, 256U}, {8U, 268435456U}, {2147483777U, 16777217U}, {50331649U, 33685504U}, {524288U, 4096U}, {33554433U, 33685504U}, {41943041U, 33751040U} };

int main(){
    for(int i=0;i<16;++i) SIGB3[0][i]=i;
    for(int r=1;r<7;++r) for(int i=0;i<16;++i) SIGB3[r][i]=SIGB3[r-1][B3P[i]];

    // A. Test 1.5r SAT mask on LIVE 5-ROUND UNKNOWN-KEY BLACK-BOX ChaCha20 KEYSTREAM (all 128 single-bit pub inputs)!
    if(0){
        uint64_t N = 1ULL<<24; double bz=0, bc=0; int bw=-1, bb=-1, n6=0; double t0=omp_get_wtime();
        for(int pw=12; pw<=15; ++pw) for(int pb=0; pb<32; ++pb){
            int64_t ones = 0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x30CC55ULL ^ ((uint64_t)(pw*32+pb)<<32)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                uint64_t chunk = N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2, in1, 64); in2[pw] ^= (1U<<pb);
                    memcpy(z1, in1, 64); memcpy(z2, in2, 64);
                    chacha_rounds(z1, 5); chacha_rounds(z2, 5);
                    int par=0;
                    for(int i=0;i<16;++i) if(CC5M[i]){
                        uint32_t kz1=z1[i]+in1[i], kz2=z2[i]+in2[i]; bool p=(i<4||i>=12);
                        uint32_t d=(p?(kz1-in1[i]):kz1)^(p?(kz2-in2[i]):kz2);
                        par ^= __builtin_parity(d & CC5M[i]);
                    }
                    ones += par;
                }
            }
            double cor=1.0-2.0*(double)ones/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>=6.0) n6++;
            if(z>bz){ bz=z; bc=cor; bw=pw; bb=pb; }
        }
        printf("\n*** LIVE 5-ROUND UNKNOWN-KEY ChaCha20 KEYSTREAM (1.5r SAT mask, N=2^24, %.2fs): %d/128 >=6s | BEST: in[%d].b%d corr=%+.7f (2^%.2f, %.2f SIGMA!!) ***\n",
               omp_get_wtime()-t0, n6, bw, bb, bc, log2(max(fabs(bc),1e-18)), bz);
    }

    // B. WAVE 30D: BLAKE3 Diag0 2-WORD LOCAL-CANCELLATION DIFFS (dm[2k]=MSB, dm[2k+1]=-(2^31+2^3)=0x7ffffff8 -> Delta_a==0 at end of Diag0!!)
    //    tested against ALL 36 (col, W_ff=4) masks on TRUE BLACK-BOX FOLDED 2.5r (35.7%!) BLAKE3 at N=2^25!
    printf("\n=== WAVE 30D: BLAKE3 Diag0 2-WORD DELTA_a-CANCELLING DIFFS ON FOLDED 2.5r BLAKE3 (35.7%%!) ===\n");
    for(int pair_i = 0; pair_i < 4; ++pair_i){
        int m_even = 8 + 2*pair_i, m_odd = 9 + 2*pair_i;
        uint64_t N = 1ULL<<25; vector<int64_t> cnt(4*NM32, 0); double t0=omp_get_wtime();
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng = (0x30DB32ULL ^ ((uint64_t)pair_i<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            vector<int64_t> lc(4*NM32, 0); uint64_t chunk = N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t m1[16], m2[16], v1[16], v2[16];
                for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=m2[2*i]=(uint32_t)r; m1[2*i+1]=m2[2*i+1]=(uint32_t)(r>>32); }
                // Exact Delta_a == 0 in Diag0 G-function: dm_even = +2^31, dm_odd = -(2^31 + 2^3) = 0x7ffffff8!
                m2[m_even] = m1[m_even] + 0x80000000U;
                m2[m_odd]  = m1[m_odd]  + 0x7ffffff8U;
                for(int i=0;i<8;++i) v1[i]=IV32[i];
                v1[8]=IV32[0]; v1[9]=IV32[1]; v1[10]=IV32[2]; v1[11]=IV32[3]; v1[12]=0; v1[13]=0; v1[14]=64; v1[15]=11;
                memcpy(v2, v1, 64);
                for(int r=0;r<3;++r){
                    const int *s=SIGB3[r];
                    G32(v1,0,4,8,12,m1[s[0]],m1[s[1]]); G32(v1,1,5,9,13,m1[s[2]],m1[s[3]]); G32(v1,2,6,10,14,m1[s[4]],m1[s[5]]); G32(v1,3,7,11,15,m1[s[6]],m1[s[7]]);
                    G32(v2,0,4,8,12,m2[s[0]],m2[s[1]]); G32(v2,1,5,9,13,m2[s[2]],m2[s[3]]); G32(v2,2,6,10,14,m2[s[4]],m2[s[5]]); G32(v2,3,7,11,15,m2[s[6]],m2[s[7]]);
                    if(r==2) break;
                    G32(v1,0,5,10,15,m1[s[8]],m1[s[9]]); G32(v1,1,6,11,12,m1[s[10]],m1[s[11]]); G32(v1,2,7,8,13,m1[s[12]],m1[s[13]]); G32(v1,3,4,9,14,m1[s[14]],m1[s[15]]);
                    G32(v2,0,5,10,15,m2[s[8]],m2[s[9]]); G32(v2,1,6,11,12,m2[s[10]],m2[s[11]]); G32(v2,2,7,8,13,m2[s[12]],m2[s[13]]); G32(v2,3,4,9,14,m2[s[14]],m2[s[15]]);
                }
                uint32_t dy[8]; for(int i=0;i<8;++i) dy[i]=(v1[i]^v1[i+8])^(v2[i]^v2[i+8]);
                for(int c=0;c<4;++c) for(int k=0;k<NM32;++k)
                    lc[c*NM32+k] += (__builtin_parity(dy[c]&M32[k][0]) ^ __builtin_parity(dy[c+4]&M32[k][1]));
            }
            #pragma omp critical
            for(int i=0;i<4*NM32;++i) cnt[i]+=lc[i];
        }
        double bz=0, bc=0; int bcol=-1, bk=-1, n6=0;
        for(int c=0;c<4;++c) for(int k=0;k<NM32;++k){
            double cor=1.0-2.0*(double)cnt[c*NM32+k]/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>=6.0) n6++;
            if(z>bz){ bz=z; bc=cor; bcol=c; bk=k; }
        }
        printf("  Diag0 pair (m[%2d], m[%2d]) (N=2^25, %.2fs): %d/36 >=6s | BEST: col=%d mask#%d corr=%+.7f (%.2f SIGMA)\n",
               m_even, m_odd, omp_get_wtime()-t0, n6, bcol, bk, bc, bz);
    }
    return 0;
}
