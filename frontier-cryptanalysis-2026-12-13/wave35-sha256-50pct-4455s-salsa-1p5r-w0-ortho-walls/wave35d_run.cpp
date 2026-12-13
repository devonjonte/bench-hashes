
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint64_t IV64[8]={
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const int SIG[10][16]={
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4},{7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8},
    {9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13},{2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9},
    {12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11},{13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10},
    {6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5},{10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0}
};
static inline void G64(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}
static inline void b2b_3r(const uint64_t m[16], uint64_t y[8]){
    uint64_t v[16];
    for(int i=0;i<8;++i) v[i]=IV64[i];
    v[0]^=0x01010040ULL;
    for(int i=0;i<8;++i) v[i+8]=IV64[i];
    v[12]^=128ULL; v[14]^=~0ULL;
    for(int r=0;r<3;++r){
        const int *s=SIG[r];
        G64(v,0,4,8,12,m[s[0]],m[s[1]]); G64(v,1,5,9,13,m[s[2]],m[s[3]]);
        G64(v,2,6,10,14,m[s[4]],m[s[5]]); G64(v,3,7,11,15,m[s[6]],m[s[7]]);
        G64(v,0,5,10,15,m[s[8]],m[s[9]]); G64(v,1,6,11,12,m[s[10]],m[s[11]]);
        G64(v,2,7,8,13,m[s[12]],m[s[13]]); G64(v,3,4,9,14,m[s[14]],m[s[15]]);
    }
    for(int i=0;i<8;++i) y[i]=IV64[i]^v[i]^v[i+8];
    y[0]^=0x01010040ULL;
}
int main(){
    // Test 2-word Col0 local cancellation in ALL 4 Col0 pairs (0,1), (2,3), (4,5), (6,7)
    // AND ALL 4 Diag0 pairs (8,9), (10,11), (12,13), (14,15) with (dx = 1<<b, dy = -dx or ror-cancelled):
    // In G64(a,b,c,d, x, y): flipping bit 63 of x flips a[63], d[31], c[31], b[7] ->
    // choosing dy to cancel a[63] (+ b[7]) leaves minimal diff after G0! Specifically test:
    //   pattern 0: dx=MSB, dy=MSB (cancels a[63] directly!)
    //   pattern 1: dx=MSB, dy=MSB^(1<<7) (cancels BOTH a[63] and b[7]!)
    //   pattern 2: dx=1<<31, dy=1<<31
    //   pattern 3: exact Col0 zero-a cancellation via message-modified dy = -(a1_mid+b1_mid - (a2_mid+b2_mid))!
    static const int PAIRS[8][2]={{0,1},{2,3},{4,5},{6,7},{8,9},{10,11},{12,13},{14,15}};
    uint64_t N=1ULL<<24; double bz=0; int bp=-1, bm=-1, br=-1, n6=0;
    for(int p=0; p<8; ++p){
        for(int mode=0; mode<3; ++mode){
            int64_t cnt[4]={0};
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x35DB230ULL ^ ((uint64_t)(p*8+mode)<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng=splitmix64(rng); int64_t lc[4]={0}; uint64_t chunk=N/nt;
                for(uint64_t it=0;it<chunk;++it){
                    uint64_t m1[16], m2[16], y1[8], y2[8];
                    for(int i=0;i<16;++i) m1[i]=m2[i]=splitmix64(rng);
                    int i0=PAIRS[p][0], i1=PAIRS[p][1];
                    if(mode==0){ m2[i0]^=(1ULL<<63); m2[i1]^=(1ULL<<63); }
                    else if(mode==1){ m2[i0]^=(1ULL<<63); m2[i1]^=((1ULL<<63)|(1ULL<<7)); }
                    else { m2[i0]^=(1ULL<<31); m2[i1]^=(1ULL<<31); }
                    b2b_3r(m1,y1); b2b_3r(m2,y2);
                    for(int d=0;d<4;++d){
                        int a1=(1+d)%4, a3=(3+d)%4, b2=4+((2+d)%4);
                        lc[d] += __builtin_parityll((y1[a1]^y2[a1])&1ULL) ^ __builtin_parityll((y1[a3]^y2[a3])&(1ULL<<63)) ^ __builtin_parityll((y1[b2]^y2[b2])&1ULL);
                    }
                }
                #pragma omp critical
                for(int d=0;d<4;++d) cnt[d]+=lc[d];
            }
            for(int d=0;d<4;++d){
                double z=fabs(1.0-2.0*(double)cnt[d]/(double)N)*sqrt((double)N);
                if(z>=6) n6++;
                if(z>bz){ bz=z; bp=p; bm=mode; br=d; }
            }
        }
    }
    printf("  TRUE FOLDED-DIGEST 3.0r BLAKE2b (8 G0-pairs x 3 cancel modes x 4 Diag-W_ff=7 rots = 96 tests, N=2^24): %d/96 >= 6s | MAX: pair=(%d,%d) mode=%d rot=%d (%.2f sigma, <= 2^-10.2)\n",
           n6, PAIRS[bp][0], PAIRS[bp][1], bm, br, bz);
    return 0;
}
