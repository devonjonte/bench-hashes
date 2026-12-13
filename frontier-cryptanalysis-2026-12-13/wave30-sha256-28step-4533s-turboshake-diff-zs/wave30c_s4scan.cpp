
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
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

int main(){
    // Verify official RFC 8439 Section 2.3.2 ChaCha20 KAT!
    {
        uint32_t st[16] = {
            0x61707865U,0x3320646eU,0x79622d32U,0x6b206574U,
            0x03020100U,0x07060504U,0x0b0a0908U,0x0f0e0d0cU,
            0x13121110U,0x17161514U,0x1b1a1918U,0x1f1e1d1cU,
            0x00000001U,0x09000000U,0x4a000000U,0x00000000U
        };
        uint32_t x[16]; memcpy(x, st, 64); chacha_rounds(x, 20);
        assert((x[0]+st[0]) == 0xe4e7f110U && (x[15]+st[15]) == 0x4e3c50a2U);
        printf("KAT_OK\n");
    }
    uint64_t N = 1ULL<<22;
    vector<tuple<double,double,int,int,int,int>> hits;
    for(int pw=12; pw<=15; ++pw) for(int pb=0; pb<32; ++pb){
        vector<int64_t> cnt(512, 0);
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng = (0x30CC4ULL ^ ((uint64_t)(pw*32+pb)<<32)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
            rng = splitmix64(rng);
            int64_t lc[512]={0}; uint64_t chunk = N/nt;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16];
                for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                memcpy(in2, in1, 64); in2[pw] ^= (1U<<pb);
                memcpy(z1, in1, 64); memcpy(z2, in2, 64);
                chacha_rounds(z1, 4); chacha_rounds(z2, 4);
                for(int w=0;w<16;++w){ uint32_t d=z1[w]^z2[w]; while(d){ lc[w*32+__builtin_ctz(d)]++; d&=d-1; } }
            }
            #pragma omp critical
            for(int i=0;i<512;++i) cnt[i]+=lc[i];
        }
        for(int i=0;i<512;++i){
            double cor=1.0-2.0*(double)cnt[i]/(double)N, z=fabs(cor)*sqrt((double)N);
            if(z>=7.0) hits.push_back({fabs(cor), cor, pw, pb, i/32, i%32});
        }
    }
    sort(hits.begin(), hits.end(), [](auto&a, auto&b){ return get<0>(a)>get<0>(b); });
    printf("COUNT %zu\n", hits.size());
    for(size_t i=0; i<min(hits.size(), (size_t)40); ++i){
        auto [ac,cor,pw,pb,ow,ob]=hits[i];
        printf("S4 %d %d %d %d %.7f %.1f\n", pw, pb, ow, ob, cor, ac*sqrt((double)N));
    }
    return 0;
}
