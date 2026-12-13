
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &x){
    uint64_t z=(x+=0x9e3779b97f4a7c15ULL);
    z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL;
    return z^(z>>31);
}
static inline void salsa_qr(uint32_t s[16], int a, int b, int c, int d){
    s[b] ^= rol32(s[a] + s[d], 7);
    s[c] ^= rol32(s[b] + s[a], 9);
    s[d] ^= rol32(s[c] + s[b], 13);
    s[a] ^= rol32(s[d] + s[c], 18);
}
static inline void salsa_keystream(uint32_t Z[16], const uint32_t st[16], int nr){
    uint32_t x[16]; memcpy(x, st, 64);
    for(int r=0; r<nr; ++r){
        if((r&1)==0){ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }
        else        { salsa_qr(x,0,1,2,3); salsa_qr(x,5,6,7,4); salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }
    }
    for(int i=0; i<16; ++i) Z[i] = x[i] + st[i]; // REAL UNKNOWN-KEY FEED-FORWARD!
}
static const int PUB_MASK = (1<<0)|(1<<5)|(1<<6)|(1<<7)|(1<<8)|(1<<9)|(1<<10)|(1<<15);
static const int NT = 5;
static const uint32_t MASKS[5][16] = {
  {0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000001u,0x00000000u,0x00000000u,0x00000000u,0x00000001u,0x00000000u,0x00000000u,0x00000000u,0x00040000u},
  {0x00040000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000001u,0x00000000u,0x00000000u,0x00000000u,0x00000001u,0x00000000u,0x00000000u,0x00000000u},
  {0x00000000u,0x00000001u,0x00000000u,0x00000000u,0x00000000u,0x00040000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000001u,0x00000000u,0x00000000u},
  {0x00000000u,0x00000000u,0x00000001u,0x00000000u,0x00000000u,0x00000000u,0x00002000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000001u,0x00000000u},
  {0x00000000u,0x00000000u,0x00000001u,0x00000000u,0x00000000u,0x00000000u,0x00000001u,0x00000000u,0x00000000u,0x00000000u,0x00040000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u,0x00000000u}
};
static const int NRS[5] = {5,5,5,5,5};
static const char* TAGS[5] = {"5r_from_s4(s[15].b18,w=0)","5r_from_s4(s[0].b18,w=0)","5r_from_s4(s[5].b18,w=0)","5r_from_s4(s[6].b13,w=0)","5r_from_s4(s[10].b18,w=0)"};

int main(){
    // Test across ALL 128 public input bits (words 6,7,8,9 x bits 0..31) for r=5,6,7!
    for(int target_r : {5, 6, 7}){
        vector<int> idxs;
        for(int k=0; k<NT; ++k) if(NRS[k] == target_r) idxs.push_back(k);
        if(idxs.empty()) continue;
        uint64_t N = (target_r == 5) ? (1ULL<<22) : ((target_r == 6) ? (1ULL<<24) : (1ULL<<25));
        double best_z = 0, best_c = 0; int best_k = -1, best_pw = -1, best_ib = -1, n6 = 0;
        double t0 = omp_get_wtime();
        // Fast scan: test words 6, 7, 8, 9 x bits 0..31 (128 public inputs) in parallel over threads!
        struct Best { double z, c; int k, pw, ib; };
        vector<Best> res(128, {0,0,-1,-1,-1});
        #pragma omp parallel for schedule(dynamic)
        for(int inp=0; inp<128; ++inp){
            int pw = 6 + (inp / 32), ib = inp % 32;
            uint64_t rng = 0x27b027b0ULL ^ (uint64_t)(target_r*1000 + inp)*0x9e3779b97f4a7c15ULL;
            int64_t cnt[64] = {0};
            int M = (int)idxs.size();
            for(uint64_t it=0; it<N; ++it){
                uint32_t st1[16], st2[16], z1[16], z2[16];
                st1[0]=0x61707865u; st1[5]=0x3320646eu; st1[10]=0x79622d32u; st1[15]=0x6b206574u;
                uint64_t r1=splitmix64(rng), r2=splitmix64(rng), r3=splitmix64(rng), r4=splitmix64(rng), r5=splitmix64(rng), r6=splitmix64(rng);
                st1[1]=r1; st1[2]=r1>>32; st1[3]=r2; st1[4]=r2>>32;
                st1[6]=r3; st1[7]=r3>>32; st1[8]=r4; st1[9]=r4>>32;
                st1[11]=r5; st1[12]=r5>>32; st1[13]=r6; st1[14]=r6>>32;
                memcpy(st2, st1, 64); st2[pw] ^= (1u << ib);
                salsa_keystream(z1, st1, target_r);
                salsa_keystream(z2, st2, target_r);
                // Compute STRICTLY KEY-FREE observables: subtract st on PUBLIC words only, raw keystream LSB on secret words!
                uint32_t d[16];
                for(int i=0; i<16; ++i){
                    if((PUB_MASK >> i) & 1) d[i] = (z1[i] - st1[i]) ^ (z2[i] - st2[i]);
                    else                    d[i] = (z1[i] ^ z2[i]) & 1u; // ONLY LSB! ZERO KEY ACCESS!
                }
                for(int j=0; j<M; ++j){
                    int k = idxs[j];
                    int par = 0;
                    for(int i=0; i<16; ++i) if(MASKS[k][i]) par ^= __builtin_parity(d[i] & MASKS[k][i]);
                    cnt[j] += par;
                }
            }
            Best lb = {0,0,-1,pw,ib};
            for(int j=0; j<M; ++j){
                double c = 1.0 - 2.0*(double)cnt[j]/(double)N;
                double z = fabs(c)*sqrt((double)N);
                if(z > lb.z){ lb.z = z; lb.c = c; lb.k = idxs[j]; }
            }
            res[inp] = lb;
        }
        double dt = omp_get_wtime() - t0;
        for(auto &b : res){
            if(b.z >= 6.0) n6++;
            if(b.z > best_z){ best_z = b.z; best_c = b.c; best_k = b.k; best_pw = b.pw; best_ib = b.ib; }
        }
        printf("\n*** LIVE BLACK-BOX UNKNOWN-KEY SALSA20 KEYSTREAM r=%d (N=2^%d/in, %d masks, %.2fs): %d/128 inputs >= 6s ***\n",
               target_r, (int)round(log2((double)N)), (int)idxs.size(), dt, n6);
        printf("    BEST: d_in[%d].b%d + %s => corr=%+.6f (2^%.2f, %.1f SIGMA!!)\n",
               best_pw, best_ib, TAGS[best_k], best_c, log2(max(fabs(best_c),1e-18)), best_z);
        fflush(stdout);
    }
    return 0;
}
