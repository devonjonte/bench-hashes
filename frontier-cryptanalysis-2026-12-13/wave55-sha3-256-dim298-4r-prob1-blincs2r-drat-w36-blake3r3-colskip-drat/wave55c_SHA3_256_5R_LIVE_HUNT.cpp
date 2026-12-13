#include <bits/stdc++.h>
#include <omp.h>
#include "wave55c_sha3_subspaces.h"
using namespace std;
static inline uint64_t rol64(uint64_t x, int n){ return n ? ((x<<n)|(x>>(64-n))) : x; }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const int RHO[25]={0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14};
static const int PI[25]={0,10,20,5,15, 16,1,11,21,6, 7,17,2,12,22, 23,8,18,3,13, 14,24,9,19,4};
static uint64_t RC[24];
static void init_rc(){
    int r=1;
    for(int i=0;i<24;++i){ uint64_t rc=0; for(int j=0;j<7;++j){ if(r&1) rc|=(1ULL<<((1<<j)-1)); r=((r<<1)^(r&0x80?0x71:0))&0xff; } RC[i]=rc; }
}
static inline void keccak_p(uint64_t A[25], int nr){
    for(int rnd=0; rnd<nr; ++rnd){
        uint64_t C[5], D[5], B[25];
        for(int x=0;x<5;++x) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
        for(int x=0;x<5;++x) D[x]=C[(x+4)%5]^rol64(C[(x+1)%5],1);
        for(int i=0;i<25;++i) A[i]^=D[i%5];
        for(int i=0;i<25;++i) B[PI[i]]=rol64(A[i],RHO[i]);
        for(int y=0;y<25;y+=5) for(int x=0;x<5;++x) A[y+x]=B[y+x]^((~B[y+(x+1)%5])&B[y+(x+2)%5]);
        A[0]^=RC[rnd];
    }
}
void run_one(const char *lbl, const uint64_t M0[17], const uint64_t DA0[17], const uint64_t BV[64][17], int nr, uint64_t N, uint64_t seed){
    int64_t cnt[256]={0}; int min_hw=256;
    double ts=omp_get_wtime();
    #pragma omp parallel
    {
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t rng=seed ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
        int64_t lc[256]={0}; int lmin=256;
        for(uint64_t it=0; it<N/nt; ++it){
            uint64_t S1[25]={0}, S2[25]={0};
            for(int i=0;i<17;++i) S1[i]=M0[i];
            uint64_t mask=splitmix64(rng);
            while(mask){ int k=__builtin_ctzll(mask); mask&=mask-1; for(int i=0;i<17;++i) S1[i]^=BV[k][i]; }
            for(int i=0;i<17;++i) S2[i]=S1[i]^DA0[i];
            keccak_p(S1, nr); keccak_p(S2, nr);
            int hw=0;
            for(int l=0;l<4;++l){
                uint64_t d=S1[l]^S2[l]; hw+=__builtin_popcountll(d);
                while(d){ int b=__builtin_ctzll(d); lc[l*64+b]++; d&=d-1; }
            }
            if(hw<lmin) lmin=hw;
        }
        #pragma omp critical
        { for(int i=0;i<256;++i) cnt[i]+=lc[i]; if(lmin<min_hw) min_hw=lmin; }
    }
    vector<tuple<double,double,int,int>> hits;
    int n10=0, n6=0;
    for(int i=0;i<256;++i){
        double c=1.0-2.0*(double)cnt[i]/N, z=fabs(c)*sqrt((double)N);
        if(fabs(c)>=0.999999) n10++;
        if(z>=6.0) n6++;
        hits.push_back({z,c,i/64,i%64});
    }
    sort(hits.rbegin(), hits.rend());
    auto [bz, bc, bl, bb] = hits[0];
    printf("  REAL 1-blk SHA3-256 %-6s | %d-ROUND (N=2^%d, %5.2fs): prob1=%2d/256 | bits>=6s=%3d/256 | min_hw=%3d/256 | PEAK L%d.b%02d=%+.6f (%7.1f SIGMA!)\n",
           lbl, nr, (int)round(log2((double)N)), omp_get_wtime()-ts, n10, n6, min_hw, bl, bb, bc, bz);
    if(nr==5 && n6>0){
        for(int k=0;k<min(6,(int)hits.size());++k){
            auto [z,c,l,b]=hits[k]; if(z>=6.0) printf("      #%d: L%d.b%02d = %+.6f (2^%.2f, %6.1f SIGMA!)\n", k, l, b, c, log2(fabs(c)), z);
        }
    }
    fflush(stdout);
}
int main(){
    init_rc();
    // KAT check SHA3-256("abc")
    uint64_t K[25]={0}; K[0]=0x06636261ULL; K[16]=1ULL<<63; keccak_p(K,24);
    assert(K[0]==0xb225e24fa75d983aULL);
    printf("Official FIPS 202 SHA3-256(\"abc\") C++ KAT PASS!\n\n");
    run_one("CYC0", CYC0_M0, CYC0_DA0, CYC0_BV, 4, 1ULL<<20, 0x55C4001ULL);
    run_one("W28A", W28A_M0, W28A_DA0, W28A_BV, 4, 1ULL<<20, 0x55C4002ULL);
    run_one("CYC0", CYC0_M0, CYC0_DA0, CYC0_BV, 5, 1ULL<<23, 0x55C5001ULL);
    run_one("W28A", W28A_M0, W28A_DA0, W28A_BV, 5, 1ULL<<23, 0x55C5002ULL);
    return 0;
}
