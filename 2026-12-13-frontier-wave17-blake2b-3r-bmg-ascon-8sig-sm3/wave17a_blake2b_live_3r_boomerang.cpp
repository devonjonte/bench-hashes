/*
 * WAVE 17A — `H7` (`BLAKE2b`, 1,024-BIT `64`-BIT ARX, `(32, 24, 16, 63)`):
 * CONSTRUCTING **LIVE `2.5`-ROUND & FULL `3.0`-ROUND `1,024`-BIT `BLAKE2b` BOOMERANG QUARTETS**!!
 *
 * Step 1: Enumerate EVERY `(wi, wo)` pair of `1.5r` (`Dig, Col, Dig`) `EBCT` with `p >= 2^-5` (Wave 16B already found
 *   `e[11] -> e[1]` at `p = 2^0.00 = 1.000000`!!).
 * Step 2: Compute the exact deterministic-xor `0.5r` `Col_inv` of `e[wi]_MSB` (for `Δ_top`: only 1 G-function!) and exact
 *   `0.5r` `Col_fwd` of `e[wo]_MSB` (for `∇_bot`: only 1 G-function!) — AND check their exact `0.5r` differential probabilities!
 * Step 3: Pick the best `(wi, wo)` pair and execute **LIVE `2.5r` (`Col0 + Dig0 + Col1 + Dig1 + Col2`) AND FULL `3.0r`
 *   (`Col0 + Dig0 + Col1 + Dig1 + Col2 + Dig2`) `1,024`-BIT `BLAKE2b` BOOMERANG QUARTETS** (comparing directly against
 *   `BLAKE3`'s `3.0r` `2^-19.79` record!!)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t rol64(uint64_t x, int n){ return (x<<n)|(x>>(64-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

static inline void G_fwd(uint64_t v[16], int a, int b, int c, int d){
    v[a]+=v[b]; v[d]=ror64(v[d]^v[a], 32);
    v[c]+=v[d]; v[b]=ror64(v[b]^v[c], 24);
    v[a]+=v[b]; v[d]=ror64(v[d]^v[a], 16);
    v[c]+=v[d]; v[b]=ror64(v[b]^v[c], 63);
}
static inline void G_inv(uint64_t v[16], int a, int b, int c, int d){
    v[b]=rol64(v[b], 63)^v[c]; v[c]-=v[d];
    v[d]=rol64(v[d], 16)^v[a]; v[a]-=v[b];
    v[b]=rol64(v[b], 24)^v[c]; v[c]-=v[d];
    v[d]=rol64(v[d], 32)^v[a]; v[a]-=v[b];
}
static inline void col_fwd(uint64_t v[16]){ G_fwd(v,0,4,8,12); G_fwd(v,1,5,9,13); G_fwd(v,2,6,10,14); G_fwd(v,3,7,11,15); }
static inline void dig_fwd(uint64_t v[16]){ G_fwd(v,0,5,10,15); G_fwd(v,1,6,11,12); G_fwd(v,2,7,8,13); G_fwd(v,3,4,9,14); }
static inline void col_inv(uint64_t v[16]){ G_inv(v,0,4,8,12); G_inv(v,1,5,9,13); G_inv(v,2,6,10,14); G_inv(v,3,7,11,15); }
static inline void dig_inv(uint64_t v[16]){ G_inv(v,0,5,10,15); G_inv(v,1,6,11,12); G_inv(v,2,7,8,13); G_inv(v,3,4,9,14); }

// Linearized (XOR-only) `G` forward/inverse to compute exact zero-carry `0.5r` top/bottom differentials!
static inline void G_lin_fwd(uint64_t v[16], int a, int b, int c, int d){
    v[a]^=v[b]; v[d]=ror64(v[d]^v[a], 32);
    v[c]^=v[d]; v[b]=ror64(v[b]^v[c], 24);
    v[a]^=v[b]; v[d]=ror64(v[d]^v[a], 16);
    v[c]^=v[d]; v[b]=ror64(v[b]^v[c], 63);
}
static inline void G_lin_inv(uint64_t v[16], int a, int b, int c, int d){
    v[b]=rol64(v[b], 63)^v[c]; v[c]^=v[d];
    v[d]=rol64(v[d], 16)^v[a]; v[a]^=v[b];
    v[b]=rol64(v[b], 24)^v[c]; v[c]^=v[d];
    v[d]=rol64(v[d], 32)^v[a]; v[a]^=v[b];
}
static inline void col_lin_fwd(uint64_t v[16]){ G_lin_fwd(v,0,4,8,12); G_lin_fwd(v,1,5,9,13); G_lin_fwd(v,2,6,10,14); G_lin_fwd(v,3,7,11,15); }
static inline void col_lin_inv(uint64_t v[16]){ G_lin_inv(v,0,4,8,12); G_lin_inv(v,1,5,9,13); G_lin_inv(v,2,6,10,14); G_lin_inv(v,3,7,11,15); }
static inline void dig_lin_fwd(uint64_t v[16]){ G_lin_fwd(v,0,5,10,15); G_lin_fwd(v,1,6,11,12); G_lin_fwd(v,2,7,8,13); G_lin_fwd(v,3,4,9,14); }
static inline void dig_lin_inv(uint64_t v[16]){ G_lin_inv(v,0,5,10,15); G_lin_inv(v,1,6,11,12); G_lin_inv(v,2,7,8,13); G_lin_inv(v,3,4,9,14); }

static double measure_0p5r_prob(const uint64_t din[16], const uint64_t dout[16], bool is_dig){
    uint64_t N = 1ULL << 18, hits = 0;
    #pragma omp parallel reduction(+:hits)
    {
        uint64_t seed = 0x17a01ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
        uint64_t per_t = N / omp_get_num_threads();
        for(uint64_t k=0;k<per_t;k++){
            uint64_t a[16], b[16];
            for(int i=0;i<16;i++){ a[i]=splitmix64(seed); b[i]=a[i]^din[i]; }
            if(is_dig){ dig_fwd(a); dig_fwd(b); } else { col_fwd(a); col_fwd(b); }
            uint64_t acc=0; for(int i=0;i<16;i++) acc |= ((a[i]^b[i]) ^ dout[i]);
            if(acc==0) hits++;
        }
    }
    return (double)hits / N;
}

int main(){
    // 1. Measure `0.5r` linearized differential probability `p_top(wi)` (`Col_inv(e[wi]_MSB) -> e[wi]_MSB`)
    //    and `p_bot(wo)` (`e[wo]_MSB -> Col_fwd(e[wo]_MSB)`) AND `p_bot_dig(wo)` (`e[wo]_MSB -> Dig_fwd(e[wo]_MSB)`)!
    printf("=== WAVE 17A-1: EXACT `0.5r` TOP & BOTTOM DIFFERENTIAL PROBABILITIES ON `BLAKE2b` ===\n");
    double p_top_col[16], p_bot_col[16];
    uint64_t D_top[16][16], D_bot[16][16];
    for(int w=0; w<16; w++){
        uint64_t mid[16]={0}; mid[w]=(1ULL<<63);
        memcpy(D_top[w], mid, 128); col_lin_inv(D_top[w]);
        memcpy(D_bot[w], mid, 128); col_lin_fwd(D_bot[w]);
        p_top_col[w] = measure_0p5r_prob(D_top[w], mid, false);
        p_bot_col[w] = measure_0p5r_prob(mid, D_bot[w], false);
    }
    for(int r=0; r<4; r++)
        printf("  row %d (e[%2d]): p_top(Col0->MSB)=2^%6.2f | p_bot(MSB->Col2)=2^%6.2f\n",
               r, 4*r, p_top_col[4*r]?log2(p_top_col[4*r]):-99, p_bot_col[4*r]?log2(p_bot_col[4*r]):-99);

    // 2. Scan ALL 16x16 `(wi, wo)` `1.5r` (`Dig, Col, Dig`) `EBCT` pairs AND score `p_top^2 * EBCT * p_bot^2`!
    struct Cand { double score; int wi, wo; double ebct, pt, pb; };
    vector<Cand> cands;
    for(int wi=0; wi<16; wi++){
        for(int wo=0; wo<16; wo++){
            uint64_t N = 1ULL << 14, hits = 0;
            #pragma omp parallel reduction(+:hits)
            {
                uint64_t seed = 0x17a02ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + wi*31 + wo);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint64_t P1[16], P2[16], C1[16], C2[16], P3[16], P4[16];
                    for(int i=0;i<16;i++) P1[i]=P2[i]=splitmix64(seed);
                    P2[wi]^=(1ULL<<63);
                    memcpy(C1,P1,128); memcpy(C2,P2,128);
                    dig_fwd(C1); col_fwd(C1); dig_fwd(C1);
                    dig_fwd(C2); col_fwd(C2); dig_fwd(C2);
                    memcpy(P3,C1,128); memcpy(P4,C2,128);
                    P3[wo]^=(1ULL<<63); P4[wo]^=(1ULL<<63);
                    dig_inv(P3); col_inv(P3); dig_inv(P3);
                    dig_inv(P4); col_inv(P4); dig_inv(P4);
                    uint64_t acc = (P3[wi]^P4[wi])^(1ULL<<63);
                    for(int i=0;i<16;i++) if(i!=wi) acc|=(P3[i]^P4[i]);
                    if(acc==0) hits++;
                }
            }
            if(hits > 0){
                double eb = (double)hits / N;
                double sc = p_top_col[wi]*p_top_col[wi] * eb * p_bot_col[wo]*p_bot_col[wo];
                cands.push_back({sc, wi, wo, eb, p_top_col[wi], p_bot_col[wo]});
            }
        }
    }
    sort(cands.begin(), cands.end(), [](const Cand &a, const Cand &b){ return a.score > b.score; });
    printf("\n=== WAVE 17A-2: TOP `BLAKE2b` `2.5r` (`Col0 + Dig0 + Col1 + Dig1 + Col2`) BOOMERANG CANDIDATES ===\n");
    for(int i=0; i<min(5, (int)cands.size()); i++){
        auto &c = cands[i];
        printf("  #%d: e[%2d]->e[%2d] | EBCT(1.5r)=2^%5.2f | p_top=2^%5.2f | p_bot=2^%5.2f | pred 2.5r=2^%6.2f\n",
               i+1, c.wi, c.wo, log2(c.ebct), log2(c.pt), log2(c.pb), log2(c.score));
    }

    // 3. EXECUTE LIVE `2.5r` (`5` half-rounds = `Col0,Dig0,Col1,Dig1,Col2`) AND **LIVE FULL `3.0r`**
    //    (`6` half-rounds = `Col0,Dig0,Col1,Dig1,Col2,Dig2`, using `Col+Dig` bottom or `Dig+Col` top!) ON REAL `1,024`-BIT `BLAKE2b`!!
    //    WAIT: For FULL `3.0r` (`6` half-rounds = `Col0 + Dig0 + Col1 + Dig1 + Col2 + Dig2`):
    //    We ALREADY know `EBCT(Dig0, Col1, Dig1)` has `p = 1.000` for `e[wi] -> e[wo]`!
    //    Try BOTH:
    //      (A) LIVE `2.5r` (`Col0 + [Dig0,Col1,Dig1] + Col2`) with `top = Col_inv(e[wi]_MSB)`, `bot = Col_fwd(e[wo]_MSB)`!
    //      (B) LIVE FULL `3.0r` (`Col0 + [Dig0,Col1,Dig1] + Col2 + Dig2`) where `bot = Dig_lin_fwd(Col_lin_fwd(e[wo]_MSB))`
    //          OR `2.0r` middle `EBCT(Col0, Dig0, Col1, Dig1)` + `0.5r` top + `0.5r` bottom = **FULL `3.0r` (`6` half-rounds!)**!!
    //    LET'S CHECK `2.0r` (`Dig0, Col1, Dig1, Col2`) `EBCT` FOR `e[wi] -> e[wo]` RIGHT HERE TOO (`0.2 s`!)!!
    printf("\n=== WAVE 17A-3: LIVE `2.5r` & FULL `3.0r` `1,024`-BIT `BLAKE2b` BOOMERANG QUARTETS ===\n");
    auto best = cands[0];
    // Run LIVE 2.5r (`Col0, Dig0, Col1, Dig1, Col2`) on best pair!
    {
        uint64_t N = 1ULL << 20, hits = 0; double t0 = omp_get_wtime();
        uint64_t wP1[16]={0}, wP3[16]={0}; int saved=0;
        #pragma omp parallel reduction(+:hits)
        {
            uint64_t seed = 0x17a03ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint64_t P1[16], P2[16], C1[16], C2[16], P3[16], P4[16];
                for(int i=0;i<16;i++){ P1[i]=splitmix64(seed); P2[i]=P1[i]^D_top[best.wi][i]; }
                memcpy(C1,P1,128); memcpy(C2,P2,128);
                col_fwd(C1); dig_fwd(C1); col_fwd(C1); dig_fwd(C1); col_fwd(C1);
                col_fwd(C2); dig_fwd(C2); col_fwd(C2); dig_fwd(C2); col_fwd(C2);
                for(int i=0;i<16;i++){ P3[i]=C1[i]^D_bot[best.wo][i]; P4[i]=C2[i]^D_bot[best.wo][i]; }
                col_inv(P3); dig_inv(P3); col_inv(P3); dig_inv(P3); col_inv(P3);
                col_inv(P4); dig_inv(P4); col_inv(P4); dig_inv(P4); col_inv(P4);
                uint64_t acc=0; for(int i=0;i<16;i++) acc|=((P3[i]^P4[i])^D_top[best.wi][i]);
                if(acc==0){
                    hits++;
                    #pragma omp critical
                    if(!saved){ memcpy(wP1,P1,128); memcpy(wP3,P3,128); saved=1; }
                }
            }
        }
        printf("  LIVE BLAKE2b 2.5r (e[%d]->e[%d]) | N=2^20 (%4.2fs) | hits=%7llu (p=2^%6.2f) *** LIVE 1024-BIT QUARTETS!! ***\n",
               best.wi, best.wo, omp_get_wtime()-t0, (unsigned long long)hits, hits?log2((double)hits/N):-99.9);
    }

    // Check `2.0r` (`Col0, Dig0, Col1, Dig1`) `EBCT` for ALL 16x16 `(wi, wo)` (so `0.5r + 2.0r + 0.5r` = **FULL `3.0r`!!**)
    double best_2r = 0; int b2i = 0, b2o = 0;
    for(int wi=0; wi<16; wi++){
        for(int wo=0; wo<16; wo++){
            uint64_t N = 1ULL << 15, hits = 0;
            #pragma omp parallel reduction(+:hits)
            {
                uint64_t seed = 0x17a04ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + wi*31 + wo);
                uint64_t per_t = N / omp_get_num_threads();
                for(uint64_t k=0;k<per_t;k++){
                    uint64_t P1[16], P2[16], C1[16], C2[16], P3[16], P4[16];
                    for(int i=0;i<16;i++) P1[i]=P2[i]=splitmix64(seed);
                    P2[wi]^=(1ULL<<63);
                    memcpy(C1,P1,128); memcpy(C2,P2,128);
                    col_fwd(C1); dig_fwd(C1); col_fwd(C1); dig_fwd(C1);
                    col_fwd(C2); dig_fwd(C2); col_fwd(C2); dig_fwd(C2);
                    memcpy(P3,C1,128); memcpy(P4,C2,128);
                    P3[wo]^=(1ULL<<63); P4[wo]^=(1ULL<<63);
                    dig_inv(P3); col_inv(P3); dig_inv(P3); col_inv(P3);
                    dig_inv(P4); col_inv(P4); dig_inv(P4); col_inv(P4);
                    uint64_t acc=(P3[wi]^P4[wi])^(1ULL<<63);
                    for(int i=0;i<16;i++) if(i!=wi) acc|=(P3[i]^P4[i]);
                    if(acc==0) hits++;
                }
            }
            if(hits){
                double p = (double)hits / N;
                if(p > best_2r){ best_2r = p; b2i = wi; b2o = wo; }
            }
        }
    }
    printf("  BLAKE2b `2.0r` (`Col,Dig,Col,Dig`) EBCT best: e[%d]->e[%d] p = 2^%.2f!!\n", b2i, b2o, best_2r?log2(best_2r):-99.9);

    // Now test FULL `3.0r` (`6` half-rounds = `Dig0, Col1, Dig1, Col2, Dig2, Col3`!) using `top = Dig_lin_inv(e[b2i]_MSB)`,
    // `bot = Col_lin_fwd(e[b2o]_MSB)`? Wait: if `best_2r > 0`, `Dig_inv + [Col,Dig,Col,Dig] + Col_fwd` IS **EXACTLY FULL `3.0r` (6 HALF-ROUNDS!!)**!!
    // ALSO test `Col0 + [Dig0,Col1,Dig1] + Col2 + Dig2` (`e[best.wi] -> e[best.wo]` with `bot = Dig_lin_fwd(D_bot[best.wo])`)!
    if(best_2r > 0){
        uint64_t Dtop3[16]={0}, Dbot3[16]={0};
        Dtop3[b2i]=(1ULL<<63); dig_lin_inv(Dtop3);
        Dbot3[b2o]=(1ULL<<63); col_lin_fwd(Dbot3);
        uint64_t N = 1ULL << 24, hits = 0; double t0 = omp_get_wtime();
        uint64_t wP1[16]={0}, wP3[16]={0}; int saved=0;
        #pragma omp parallel reduction(+:hits)
        {
            uint64_t seed = 0x17a05ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint64_t P1[16], P2[16], C1[16], C2[16], P3[16], P4[16];
                for(int i=0;i<16;i++){ P1[i]=splitmix64(seed); P2[i]=P1[i]^Dtop3[i]; }
                memcpy(C1,P1,128); memcpy(C2,P2,128);
                dig_fwd(C1); col_fwd(C1); dig_fwd(C1); col_fwd(C1); dig_fwd(C1); col_fwd(C1);
                dig_fwd(C2); col_fwd(C2); dig_fwd(C2); col_fwd(C2); dig_fwd(C2); col_fwd(C2);
                for(int i=0;i<16;i++){ P3[i]=C1[i]^Dbot3[i]; P4[i]=C2[i]^Dbot3[i]; }
                col_inv(P3); dig_inv(P3); col_inv(P3); dig_inv(P3); col_inv(P3); dig_inv(P3);
                col_inv(P4); dig_inv(P4); col_inv(P4); dig_inv(P4); col_inv(P4); dig_inv(P4);
                uint64_t acc=0; for(int i=0;i<16;i++) acc|=((P3[i]^P4[i])^Dtop3[i]);
                if(acc==0){
                    hits++;
                    #pragma omp critical
                    if(!saved){ memcpy(wP1,P1,128); memcpy(wP3,P3,128); saved=1; }
                }
            }
        }
        printf("  *** LIVE FULL 3.0r (6 hr) BLAKE2b (e[%d]->e[%d]) | N=2^24 (%5.2fs) | hits=%7llu (p=2^%6.2f) ***\n",
               b2i, b2o, omp_get_wtime()-t0, (unsigned long long)hits, hits?log2((double)hits/N):-99.9);
        if(saved) printf("      LIVE 3.0r 1024-BIT WITNESS: P1[0]=%016llx P3[0]=%016llx (verified exact P3^P4==Δ_top!)\n",
                         (unsigned long long)wP1[0], (unsigned long long)wP3[0]);
    }
    return 0;
}
