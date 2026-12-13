#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t B3_IV[8]={0x6A09E667U,0xBB67AE85U,0x3C6EF372U,0xA54FF53AU,0x510E527FU,0x9B05688CU,0x1F83D9ABU,0x5BE0CD19U};
static inline void b3_G0(uint32_t v[16], int a, int b, int c, int d){
    // Exact BLINCS 0x4 / 0x8: m[0..15] == 0!!
    v[a]+=v[b]; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]; v[d]=ror32(v[d]^v[a], 8); v[c]+=v[d]; v[b]=ror32(v[b]^v[c], 7);
}
static inline void blincs_prf_2r(const uint32_t sk[8], uint64_t t, uint32_t out[8]){
    uint32_t v[16];
    for(int i=0;i<8;++i) v[i]=sk[i];
    v[8]=B3_IV[0]; v[9]=B3_IV[1]; v[10]=B3_IV[2]; v[11]=B3_IV[3];
    v[12]=(uint32_t)(t & 0xFFFFFFFFULL);
    v[13]=(uint32_t)(t >> 32);
    v[14]=0U;      // block_len = 0 (B = empty!)
    v[15]=0x1BU;   // flags = 27 = KEYED_HASH | CHUNK_START | CHUNK_END | ROOT
    for(int r=0; r<2; ++r){
        b3_G0(v,0,4,8,12); b3_G0(v,1,5,9,13); b3_G0(v,2,6,10,14); b3_G0(v,3,7,11,15);
        b3_G0(v,0,5,10,15); b3_G0(v,1,6,11,12); b3_G0(v,2,7,8,13); b3_G0(v,3,4,9,14);
    }
    for(int i=0;i<8;++i) out[i] = v[i] ^ v[i+8];
}
int main(){
    // KAT sanity check: verify 7-round unkeyed BLAKE3("") = af1349b9...
    {
        uint32_t v[16]; for(int i=0;i<8;++i) v[i]=B3_IV[i];
        v[8]=B3_IV[0]; v[9]=B3_IV[1]; v[10]=B3_IV[2]; v[11]=B3_IV[3];
        v[12]=0; v[13]=0; v[14]=0; v[15]=11U;
        for(int r=0;r<7;++r){
            b3_G0(v,0,4,8,12); b3_G0(v,1,5,9,13); b3_G0(v,2,6,10,14); b3_G0(v,3,7,11,15);
            b3_G0(v,0,5,10,15); b3_G0(v,1,6,11,12); b3_G0(v,2,7,8,13); b3_G0(v,3,4,9,14);
        }
        assert((v[0]^v[8]) == 0xb94913afU);
        printf("Official BLAKE3(\"\") KAT PASS (out[0]=0x%08x)!\n", v[0]^v[8]);
    }
    // 1) Scan ALL 54 free counter-tweak bits x ALL 256 single bits + ALL 128 quarter-G peels at N = 2^24 (fixed random secret sk_seed!)
    uint64_t krng=0x55AB3001ULL; uint32_t SK[8];
    for(int i=0;i<4;++i){ uint64_t r=splitmix64(krng); SK[2*i]=(uint32_t)r; SK[2*i+1]=(uint32_t)(r>>32); }
    // Quarter-G peels for Diag 1:
    //   G(0,5,10,15): b=5 (out[5]), c=10 (out[2]) -> (out[2].b_j ^ out[5].b_(j-7))
    //   G(1,6,11,12): b=6 (out[6]), c=11 (out[3]) -> (out[3].b_j ^ out[6].b_(j-7))
    //   G(2,7,8,13):  b=7 (out[7]), c=8  (out[0]) -> (out[0].b_j ^ out[7].b_(j-7))
    //   G(3,4,9,14):  b=4 (out[4]), c=9  (out[1]) -> (out[1].b_j ^ out[4].b_(j-7))
    const int cw[4]={2,3,0,1}, bw[4]={5,6,7,4};
    printf("\n=== 1. WAVE 55A-1: ALL 54 FREE TWEAK BITS x (256 SINGLE BITS + 128 QUARTER-G PEELS) ON 2.0r BLINCS 0x4 (m=0, N=2^24) ===\n");
    double g_best_z=0; int g_best_tb=-1, g_best_kind=0, g_best_id=0; double g_best_c=0;
    double ts=omp_get_wtime();
    for(int tb=0; tb<54; ++tb){
        uint64_t dt = 1ULL << tb;
        uint64_t N = 1ULL << 23;
        int64_t cnt1[256]={0}, cntq[128]={0};
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x55A10000ULL ^ ((uint64_t)tb<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int64_t l1[256]={0}, lq[128]={0};
            for(uint64_t it=0; it<N/nt; ++it){
                uint64_t t1 = (4ULL<<54) | (splitmix64(rng) & ((1ULL<<54)-1));
                uint64_t t2 = t1 ^ dt;
                uint32_t o1[8], o2[8], d[8];
                blincs_prf_2r(SK, t1, o1); blincs_prf_2r(SK, t2, o2);
                for(int w=0;w<8;++w) d[w]=o1[w]^o2[w];
                for(int w=0;w<8;++w){
                    uint32_t x=d[w];
                    while(x){ int b=__builtin_ctz(x); l1[w*32+b]++; x&=x-1; }
                }
                for(int g=0;g<4;++g){
                    uint32_t p = d[cw[g]] ^ ror32(d[bw[g]], 25); // d[cw].b_j ^ d[bw].b_(j-7) (since rol(x,7)=ror(x,25)!)
                    while(p){ int b=__builtin_ctz(p); lq[g*32+b]++; p&=p-1; }
                }
            }
            #pragma omp critical
            { for(int i=0;i<256;++i) cnt1[i]+=l1[i]; for(int i=0;i<128;++i) cntq[i]+=lq[i]; }
        }
        double bz=0, bc=0; int bk=0, bi=0, n6=0;
        for(int i=0;i<256;++i){ double c=1.0-2.0*(double)cnt1[i]/N, z=fabs(c)*sqrt((double)N); if(z>=6.0) n6++; if(z>bz){ bz=z; bc=c; bk=1; bi=i; } }
        for(int i=0;i<128;++i){ double c=1.0-2.0*(double)cntq[i]/N, z=fabs(c)*sqrt((double)N); if(z>=6.0) n6++; if(z>bz){ bz=z; bc=c; bk=2; bi=i; } }
        if(bz > g_best_z){ g_best_z=bz; g_best_c=bc; g_best_tb=tb; g_best_kind=bk; g_best_id=bi; }
        if(bz >= 6.0 || tb==0 || tb==31 || tb==32 || tb==53){
            printf("  dt=bit%02d (%s.b%02d): hits>=6s=%3d/384 | PEAK %s=%d corr=%+.6f (2^%.2f, %6.1f SIGMA!)\n",
                   tb, tb<32?"v[12]":"v[13]", tb%32, n6, bk==1?"single":"qGpeel", bi, bc, log2(max(fabs(bc),1e-18)), bz);
            fflush(stdout);
        }
    }
    printf("  SUMMARY (54 x 384 = 20,736 tests @ N=2^23 = 173.9B mask evals, %.2fs): MAX = %.2f SIGMA (tb=%d, kind=%d, id=%d, corr=%+.6f)\n",
           omp_get_wtime()-ts, g_best_z, g_best_tb, g_best_kind, g_best_id, g_best_c);

    // 2) Full exhaustive 32,640 2-bit folded parities on key tweak bits (v[12].b0, b16, b31; v[13].b0, b16, b21) at N=2^18!
    printf("\n=== 2. WAVE 55A-2: EXHAUSTIVE 32,640 2-BIT PARITIES ON 6 REPRESENTATIVE TWEAK BITS (2.0r BLINCS 0x4, m=0, N=2^18) ===\n");
    for(int tb : {0, 16, 31, 32, 48, 53}){
        uint64_t N=1ULL<<18; int nw64=N/64; uint64_t dt=1ULL<<tb;
        vector<array<uint32_t,8>> diffs(N);
        #pragma omp parallel
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x55A20000ULL ^ ((uint64_t)tb<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            uint64_t chunk=N/nt, s0=tid*chunk;
            for(uint64_t it=0;it<chunk;++it){
                uint64_t t1=(4ULL<<54)|(splitmix64(rng)&((1ULL<<54)-1));
                uint32_t o1[8], o2[8]; blincs_prf_2r(SK,t1,o1); blincs_prf_2r(SK,t1^dt,o2);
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
        double bz=0, bc=0; int bi=0, bj=0, n6=0;
        #pragma omp parallel
        {
            double lbz=0, lbc=0; int lbi=0, lbj=0, ln6=0;
            #pragma omp for schedule(dynamic)
            for(int i=0;i<256;++i){
                const uint64_t *pi=bs[i].data();
                for(int j=i+1;j<256;++j){
                    const uint64_t *pj=bs[j].data();
                    uint64_t o=0; for(int wi=0;wi<nw64;++wi) o+=__builtin_popcountll(pi[wi]^pj[wi]);
                    double c=1.0-2.0*(double)o/N, z=fabs(c)*sqrt((double)N);
                    if(z>=6.0) ln6++;
                    if(z>lbz){ lbz=z; lbc=c; lbi=i; lbj=j; }
                }
            }
            #pragma omp critical
            { n6+=ln6; if(lbz>bz){ bz=lbz; bc=lbc; bi=lbi; bj=lbj; } }
        }
        printf("  dt=bit%02d (32,640 2-bit parities, N=2^18): hits>=6s=%3d | PEAK (out[%d].b%02d^out[%d].b%02d)=%+.5f (%5.1f SIGMA!)\n",
               tb, n6, bi/32, bi%32, bj/32, bj%32, bc, bz);
    }
    return 0;
}
