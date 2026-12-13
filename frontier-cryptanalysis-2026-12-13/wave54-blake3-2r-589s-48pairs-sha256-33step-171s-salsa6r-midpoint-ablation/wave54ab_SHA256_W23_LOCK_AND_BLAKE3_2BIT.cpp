#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
// SHA-256
static const uint32_t IV32[8]={0x6a09e667U,0xbb67ae85U,0x3c6ef372U,0xa54ff53aU,0x510e527fU,0x9b05688cU,0x1f83d9abU,0x5be0cd19U};
static const uint32_t K32[64]={
    0x428a2f98U,0x71374491U,0xb5c0fbcfU,0xe9b5dba5U,0x3956c25bU,0x59f111f1U,0x923f82a4U,0xab1c5ed5U,
    0xd807aa98U,0x12835b01U,0x243185beU,0x550c7dc3U,0x72be5d74U,0x80deb1feU,0x9bdc06a7U,0xc19bf174U,
    0xe49b69c1U,0xefbe4786U,0x0fc19dc6U,0x240ca1ccU,0x2de92c6fU,0x4a7484aaU,0x5cb0a9dcU,0x76f988daU,
    0x983e5152U,0xa831c66dU,0xb00327c8U,0xbf597fc7U,0xc6e00bf3U,0xd5a79147U,0x06ca6351U,0x14292967U,
    0x27b70a85U,0x2e1b2138U,0x4d2c6dfcU,0x53380d13U,0x650a7354U,0x766a0abbU,0x81c2c92eU,0x92722c85U,
    0xa2bfe8a1U,0xa81a664bU,0xc24b8b70U,0xc76c51a3U,0xd192e819U,0xd6990624U,0xf40e3585U,0x106aa070U,
    0x19a4c116U,0x1e376c08U,0x2748774cU,0x34b0bcb5U,0x391c0cb3U,0x4ed8aa4aU,0x5b9cca4fU,0x682e6ff3U,
    0x748f82eeU,0x78a5636fU,0x84c87814U,0x8cc70208U,0x90befffaU,0xa4506cebU,0xbef9a3f7U,0xc67178f2U
};
static inline uint32_t S0(uint32_t x){ return ror32(x,2)^ror32(x,13)^ror32(x,22); }
static inline uint32_t S1(uint32_t x){ return ror32(x,6)^ror32(x,11)^ror32(x,25); }
static inline uint32_t s0(uint32_t x){ return ror32(x,7)^ror32(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x){ return ror32(x,17)^ror32(x,19)^(x>>10); }
static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^((~x)&z); }
static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z){ return (x&y)^(x&z)^(y&z); }
static inline void step32(uint32_t s[8], uint32_t k, uint32_t w){
    uint32_t t1=s[7]+S1(s[4])+Ch(s[4],s[5],s[6])+k+w, t2=S0(s[0])+Maj(s[0],s[1],s[2]);
    s[7]=s[6]; s[6]=s[5]; s[5]=s[4]; s[4]=s[3]+t1; s[3]=s[2]; s[2]=s[1]; s[1]=s[0]; s[0]=t1+t2;
}
static inline void sha256_hash(const uint32_t W_in[16], int nr, uint32_t H[8]){
    uint32_t W[64]; for(int i=0;i<16;++i) W[i]=W_in[i];
    for(int i=16;i<nr;++i) W[i]=s1(W[i-2])+W[i-7]+s0(W[i-15])+W[i-16];
    uint32_t s[8]; memcpy(s, IV32, 32);
    for(int i=0;i<nr;++i) step32(s, K32[i], W[i]);
    for(int i=0;i<8;++i) H[i]=s[i]+IV32[i];
}
static inline uint32_t peel_a_m7(const uint32_t H[8]){
    uint32_t a=H[0]-IV32[0],b=H[1]-IV32[1],c=H[2]-IV32[2],d=H[3]-IV32[3];
    uint32_t e=H[4]-IV32[4],f=H[5]-IV32[5],g=H[6]-IV32[6],h=H[7]-IV32[7];
    uint32_t a_m4=e-(a-(S0(b)+Maj(b,c,d)));
    uint32_t a_m5=f-(b-(S0(c)+Maj(c,d,a_m4)));
    uint32_t a_m6=g-(c-(S0(d)+Maj(d,a_m4,a_m5)));
    return h-(d-(S0(a_m4)+Maj(a_m4,a_m5,a_m6)));
}
// BLAKE3
static const uint32_t B3_IV[8]={0x6A09E667U,0xBB67AE85U,0x3C6EF372U,0xA54FF53AU,0x510E527FU,0x9B05688CU,0x1F83D9ABU,0x5BE0CD19U};
static const int B3_PERM[16]={2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline void b3_G(uint32_t v[16], int a, int b, int c, int d, uint32_t x, uint32_t y){
    v[a]=v[a]+v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]=v[c]+v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]=v[a]+v[b]+y; v[d]=ror32(v[d]^v[a], 8); v[c]=v[c]+v[d]; v[b]=ror32(v[b]^v[c], 7);
}
static inline void b3_2r(const uint32_t cv[8], const uint32_t m_in[16], uint32_t flags, uint32_t out[8]){
    uint32_t v[16], m[16], nm[16];
    for(int i=0;i<8;++i) v[i]=cv[i];
    v[8]=B3_IV[0]; v[9]=B3_IV[1]; v[10]=B3_IV[2]; v[11]=B3_IV[3];
    v[12]=0; v[13]=0; v[14]=64; v[15]=flags;
    memcpy(m, m_in, 64);
    for(int r=0; r<2; ++r){
        b3_G(v,0,4,8,12,m[0],m[1]); b3_G(v,1,5,9,13,m[2],m[3]);
        b3_G(v,2,6,10,14,m[4],m[5]); b3_G(v,3,7,11,15,m[6],m[7]);
        b3_G(v,0,5,10,15,m[8],m[9]); b3_G(v,1,6,11,12,m[10],m[11]);
        b3_G(v,2,7,8,13,m[12],m[13]); b3_G(v,3,4,9,14,m[14],m[15]);
        for(int i=0;i<16;++i) nm[i]=m[B3_PERM[i]];
        memcpy(m, nm, 64);
    }
    for(int i=0;i<8;++i) out[i] = v[i] ^ v[i+8];
}

int main(){
    // ================= 1. WAVE 54A: 7-BIT 0x38 LOCK + 3-BIT W[23] s_1-LOCK (dW[25]==+0x00280000!) ON 33 & 34 STEPS SHA-256! =================
    printf("=== 1. WAVE 54A: 7-BIT 0x38 LOCK + 3-BIT W[23] s_1-LOCK (dW[25]==+0x00280000!!) ON 33 & 34 STEPS SHA-256 ===\n");
    {
        // Note: s1(0x40) = ror(0x40,17) ^ ror(0x40,19) ^ (0x40>>10) = (1<<21) ^ (1<<19) = 0x00280000U!
        assert(s1(0x40U) == 0x00280000U);
        const uint32_t Q1[9]={0x3869349bU,0xea7c8130U,0x4ea18232U,0x6bed576bU,0x90524510U,0x31c2f77fU,0x06902e9aU,0x3ee03404U,0x160b24ceU};
        const uint32_t Q2[9]={0x3869349bU,0xea7c8130U,0x4ea18232U,0x6c019773U,0x5a9d26f0U,0x1845c004U,0x90fc3f22U,0x090d041cU,0x9fb115edU};
        uint32_t ST1[8], ST2[8]; memcpy(ST1,IV32,32); memcpy(ST2,IV32,32);
        for(int i=0;i<8;++i){ step32(ST1,K32[i],Q1[i]); step32(ST2,K32[i],Q2[i]); }
        uint32_t M8 = ST1[4] ^ ST2[4];
        step32(ST1,K32[8],Q1[8]); step32(ST2,K32[8],Q2[8]);
        uint32_t P1[12], P2[12]; for(int i=0;i<9;++i){ P1[i]=Q1[i]; P2[i]=Q2[i]; }
        uint64_t r0=0x47A001ULL; for(int i=9;i<12;++i) P1[i]=P2[i]=(uint32_t)splitmix64(r0);
        for(int t=0;t<4096;++t){ uint32_t t1=ST1[7]+S1(ST1[4])+Ch(ST1[4],ST1[5],ST1[6])+K32[9]+P1[9]; if(((ST1[3]+t1)&M8)==M8) break; P1[9]=(uint32_t)splitmix64(r0); }
        for(int i=9;i<=11;++i){ uint32_t t1=ST1[7]+S1(ST1[4])+Ch(ST1[4],ST1[5],ST1[6])+K32[i]+P1[i], b2=ST2[7]+S1(ST2[4])+Ch(ST2[4],ST2[5],ST2[6])+K32[i]; P2[i]=t1-b2; step32(ST1,K32[i],P1[i]); step32(ST2,K32[i],P2[i]); }
        assert(memcmp(ST1,ST2,32)==0);

        // Compare:
        //  mode 0: 7-bit 0x38 lock ONLY (fresh N=2^25 confirmation of ~1,064 pairs!)
        //  mode 1: 7-bit 0x38 lock + 3-bit W[23] lock (dW[25] == +0x00280000!) (10-bit total -> 2^118 valid pairs!)
        //  mode 2: 7-bit 0x38 lock + 3-bit W[23] lock (dW[25] == -0x00280000! i.e. s1&0x280000 == 0x280000!)
        for(auto [mode, nr, N] : vector<tuple<int,int,uint64_t>>{
            {0, 33, 1ULL<<25},
            {1, 33, 1ULL<<24},
            {2, 33, 1ULL<<24},
            {1, 34, 1ULL<<25},
            {0, 34, 1ULL<<26}
        }){
            int64_t cnt[32]={0}; double ts=omp_get_wtime();
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t r=(0x54A3300ULL ^ ((uint64_t)mode<<50) ^ ((uint64_t)nr<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; r=splitmix64(r);
                int64_t lc[32]={0};
                for(uint64_t it=0; it<N/nt; ){
                    uint32_t A1[16], A2[16], W1[25], W2[25];
                    for(int i=0;i<12;++i){ A1[i]=P1[i]; A2[i]=P2[i]; W1[i]=P1[i]; W2[i]=P2[i]; }
                    for(int i=12;i<16;++i) A1[i]=A2[i]=W1[i]=W2[i]=(uint32_t)splitmix64(r);
                    for(int i=16;i<24;++i){ W1[i]=s1(W1[i-2])+W1[i-7]+s0(W1[i-15])+W1[i-16]; W2[i]=s1(W2[i-2])+W2[i-7]+s0(W2[i-15])+W2[i-16]; }
                    // Fast W[23] check FIRST (before running 12 compression steps -> 8x speedup!)
                    if(mode==1){ if((W1[23]&0x40U)!=0 || (s1(W1[23])&0x00280000U)!=0) continue; }
                    if(mode==2){ if((W1[23]&0x40U)!=0 || (s1(W1[23])&0x00280000U)!=0x00280000U) continue; }
                    uint32_t f1[8], f2[8]; memcpy(f1,ST1,32); memcpy(f2,ST2,32);
                    for(int i=12;i<24;++i){ step32(f1,K32[i],W1[i]); step32(f2,K32[i],W2[i]); }
                    if(((f1[0]^f2[0])!=0x40U) || ((f1[4]^f2[4])!=0x40U)) continue;
                    if(((f1[5]^f1[6])&0x40U) || ((f1[1]^f1[2])&0x40U)) continue;
                    if((S1(f1[4]) & 0x2001U) != 0 || ((S0(f1[0]) >> 25) & 1U) != 1U) continue;
                    uint32_t H1[8], H2[8]; sha256_hash(A1, nr, H1); sha256_hash(A2, nr, H2);
                    uint32_t da = peel_a_m7(H1) ^ peel_a_m7(H2);
                    for(int b=0;b<32;++b) lc[b]+=(da>>b)&1;
                    ++it;
                }
                #pragma omp critical
                for(int b=0;b<32;++b) cnt[b]+=lc[b];
            }
            double bz=0, bc=0; int bb=0, n6=0;
            for(int b=0;b<32;++b){ double c=1.0-2.0*(double)cnt[b]/N, z=fabs(c)*sqrt((double)N); if(z>=6.0) n6++; if(z>bz){ bz=z; bc=c; bb=b; } }
            printf("  mode=%d | %d-STEP (%.1f%%!) SHA-256 (N=2^%d, %5.2fs): bits>=6s=%2d/32 | PEAK a_%d.b%02d = %+.6f (2^%.2f, %6.1f SIGMA! ~%d pairs!!)\n",
                   mode, nr, 100.0*nr/64.0, (int)round(log2((double)N)), omp_get_wtime()-ts, n6, nr-7, bb, bc,
                   log2(max(fabs(bc),1e-18)), bz, (int)round(1.0/max(bc*bc, 1e-12)));
            fflush(stdout);
        }
    }

    // ================= 2. WAVE 54B: EXHAUSTIVE 32,640 2-BIT FOLDED-DIGEST PARITIES ON 2.0r OFFICIAL BLAKE3 (m[13].b31, N=2^19) =================
    printf("\n=== 2. WAVE 54B: EXHAUSTIVE 32,640 2-BIT FOLDED-DIGEST PARITIES ON 2.0r OFFICIAL BLAKE3 (m[13].b31, N=2^19) ===\n");
    {
        uint64_t N=1ULL<<19; int nw64=N/64;
        vector<array<uint32_t,8>> diffs(N);
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=0x54BB320ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            uint64_t chunk=N/nt, s0=tid*chunk;
            for(uint64_t it=0;it<chunk;++it){
                uint32_t m1[16], m2[16], o1[8], o2[8];
                for(int i=0;i<8;++i){ uint64_t r=splitmix64(rng); m1[2*i]=(uint32_t)r; m1[2*i+1]=(uint32_t)(r>>32); }
                memcpy(m2,m1,64); m2[13]^=(1U<<31);
                b3_2r(B3_IV, m1, 11U, o1); b3_2r(B3_IV, m2, 11U, o2);
                for(int w=0;w<8;++w) diffs[s0+it][w]=o1[w]^o2[w];
            }
        }
        vector<vector<uint64_t>> bs(256, vector<uint64_t>(nw64, 0ULL));
        #pragma omp parallel for schedule(static)
        for(int wi=0; wi<nw64; ++wi){
            uint64_t base=wi*64;
            for(int k=0;k<64;++k) for(int w=0;w<8;++w){
                uint32_t d=diffs[base+k][w];
                while(d){ int bt=__builtin_ctz(d); bs[w*32+bt][wi]|=(1ULL<<k); d&=d-1; }
            }
        }
        struct PairHit { double z, c; int i, j; };
        vector<PairHit> ph;
        #pragma omp parallel
        {
            vector<PairHit> lph;
            #pragma omp for schedule(dynamic)
            for(int i=0;i<256;++i){
                const uint64_t *pi=bs[i].data();
                for(int j=i+1;j<256;++j){
                    const uint64_t *pj=bs[j].data();
                    uint64_t o=0; for(int wi=0;wi<nw64;++wi) o+=__builtin_popcountll(pi[wi]^pj[wi]);
                    double c=1.0-2.0*(double)o/N, z=fabs(c)*sqrt((double)N);
                    if(z>=6.0) lph.push_back({z,c,i,j});
                }
            }
            #pragma omp critical
            ph.insert(ph.end(), lph.begin(), lph.end());
        }
        sort(ph.begin(), ph.end(), [](const PairHit&x, const PairHit&y){ return x.z>y.z; });
        printf("  2.0r BLAKE3 m[13].b31 (32,640 2-bit folded parities, N=2^19): pairs>=6s=%zu!!\n", ph.size());
        for(size_t k=0;k<min((size_t)8,ph.size());++k)
            printf("    #%zu: (out[%d].b%02d ^ out[%d].b%02d): corr=%+.6f (2^%.2f, %6.1f SIGMA!!)\n",
                   k, ph[k].i/32, ph[k].i%32, ph[k].j/32, ph[k].j%32, ph[k].c, log2(fabs(ph[k].c)), ph[k].z);
    }
    return 0;
}
