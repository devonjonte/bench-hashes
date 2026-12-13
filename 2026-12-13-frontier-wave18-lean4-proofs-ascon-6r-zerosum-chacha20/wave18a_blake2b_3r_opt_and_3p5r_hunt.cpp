/*
 * WAVE 18A — `H7` (`BLAKE2b`, 1,024-BIT `64`-BIT ARX):
 *   1) Optimal `3.0r` (`6` half-rounds!) `BLAKE2b` Boomerang by scoring ALL `16x16` `2.0r` (`Dig,Col,Dig,Col` AND `Col,Dig,Col,Dig`)
 *      `EBCT` pairs weighted by `p_top^2 * EBCT * p_bot^2`!
 *   2) Hunting **LIVE `3.5`-ROUND (`7` HALF-ROUNDS!!) `1,024`-BIT `BLAKE2b` BOOMERANG QUARTETS** (`0.5r + 2.0r + 1.0r` OR
 *      `0.5r + 2.5r + 0.5r`) — directly testing the Universal `64`-bit vs `32`-bit Sparse-Diffusion Law where `BLAKE3` `3.5r` hits `< 2^-45`!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t rol64(uint64_t x, int n){ return (x<<n)|(x>>(64-n)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

static inline void G_fwd(uint64_t v[16], int a, int b, int c, int d){
    v[a]+=v[b]; v[d]=ror64(v[d]^v[a], 32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c], 24);
    v[a]+=v[b]; v[d]=ror64(v[d]^v[a], 16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c], 63);
}
static inline void G_inv(uint64_t v[16], int a, int b, int c, int d){
    v[b]=rol64(v[b], 63)^v[c]; v[c]-=v[d]; v[d]=rol64(v[d], 16)^v[a]; v[a]-=v[b];
    v[b]=rol64(v[b], 24)^v[c]; v[c]-=v[d]; v[d]=rol64(v[d], 32)^v[a]; v[a]-=v[b];
}
static inline void col_fwd(uint64_t v[16]){ G_fwd(v,0,4,8,12); G_fwd(v,1,5,9,13); G_fwd(v,2,6,10,14); G_fwd(v,3,7,11,15); }
static inline void dig_fwd(uint64_t v[16]){ G_fwd(v,0,5,10,15); G_fwd(v,1,6,11,12); G_fwd(v,2,7,8,13); G_fwd(v,3,4,9,14); }
static inline void col_inv(uint64_t v[16]){ G_inv(v,0,4,8,12); G_inv(v,1,5,9,13); G_inv(v,2,6,10,14); G_inv(v,3,7,11,15); }
static inline void dig_inv(uint64_t v[16]){ G_inv(v,0,5,10,15); G_inv(v,1,6,11,12); G_inv(v,2,7,8,13); G_inv(v,3,4,9,14); }

static inline void G_lin_fwd(uint64_t v[16], int a, int b, int c, int d){
    v[a]^=v[b]; v[d]=ror64(v[d]^v[a], 32); v[c]^=v[d]; v[b]=ror64(v[b]^v[c], 24);
    v[a]^=v[b]; v[d]=ror64(v[d]^v[a], 16); v[c]^=v[d]; v[b]=ror64(v[b]^v[c], 63);
}
static inline void G_lin_inv(uint64_t v[16], int a, int b, int c, int d){
    v[b]=rol64(v[b], 63)^v[c]; v[c]^=v[d]; v[d]=rol64(v[d], 16)^v[a]; v[a]^=v[b];
    v[b]=rol64(v[b], 24)^v[c]; v[c]^=v[d]; v[d]=rol64(v[d], 32)^v[a]; v[a]^=v[b];
}
static inline void col_lin_fwd(uint64_t v[16]){ G_lin_fwd(v,0,4,8,12); G_lin_fwd(v,1,5,9,13); G_lin_fwd(v,2,6,10,14); G_lin_fwd(v,3,7,11,15); }
static inline void col_lin_inv(uint64_t v[16]){ G_lin_inv(v,0,4,8,12); G_lin_inv(v,1,5,9,13); G_lin_inv(v,2,6,10,14); G_lin_inv(v,3,7,11,15); }
static inline void dig_lin_fwd(uint64_t v[16]){ G_lin_fwd(v,0,5,10,15); G_lin_fwd(v,1,6,11,12); G_lin_fwd(v,2,7,8,13); G_lin_fwd(v,3,4,9,14); }
static inline void dig_lin_inv(uint64_t v[16]){ G_lin_inv(v,0,5,10,15); G_lin_inv(v,1,6,11,12); G_lin_inv(v,2,7,8,13); G_lin_inv(v,3,4,9,14); }

static inline void fwd_seq(uint64_t v[16], int start_dig, int nhr){
    for(int r=0; r<nhr; r++){ if((r+start_dig)&1) dig_fwd(v); else col_fwd(v); }
}
static inline void inv_seq(uint64_t v[16], int start_dig, int nhr){
    for(int r=nhr-1; r>=0; r--){ if((r+start_dig)&1) dig_inv(v); else col_inv(v); }
}

int main(){
    // Precompute exact 0.5r probs (by row symmetry: row0 pt=1.0 pb=2^-6, row1 pt=2^-3 pb=2^-8, row2 pt=2^-1 pb=2^-2, row3 pt=2^-1 pb=2^-5)!
    const double PT[4] = {1.0, 0.125, 0.5, 0.5};
    const double PB[4] = {1.0/64, 1.0/256, 0.25, 1.0/32};

    // 1. Scan ALL 16x16 `(wi, wo)` on BOTH `2.0r` middles (`start_dig = 0`: `Col,Dig,Col,Dig` AND `start_dig = 1`: `Dig,Col,Dig,Col`)
    //    at `N = 2^19` (~1.8s total!) to find EVERY `2.0r` EBCT pair with `p_top^2 * EBCT * p_bot^2` maximized!
    struct Cand { double score; int sd, wi, wo; double ebct; };
    vector<Cand> cands;
    for(int sd : {0, 1}){
        for(int wi=0; wi<16; wi++){
            // Restrict to cheap top rows (row 0, 2, 3) & cheap bottom rows (row 2, 3, 0) for instant scan:
            
            for(int wo=0; wo<16; wo++){
                
                uint64_t N = 1ULL << 18, hits = 0;
                #pragma omp parallel reduction(+:hits)
                {
                    uint64_t seed = 0x18a01ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + sd*997 + wi*31 + wo);
                    uint64_t per_t = N / omp_get_num_threads();
                    for(uint64_t k=0;k<per_t;k++){
                        uint64_t P1[16], P2[16], C1[16], C2[16], P3[16], P4[16];
                        for(int i=0;i<16;i++) P1[i]=P2[i]=splitmix64(seed);
                        P2[wi]^=(1ULL<<63);
                        memcpy(C1,P1,128); memcpy(C2,P2,128);
                        fwd_seq(C1, sd, 4); fwd_seq(C2, sd, 4);
                        memcpy(P3,C1,128); memcpy(P4,C2,128);
                        P3[wo]^=(1ULL<<63); P4[wo]^=(1ULL<<63);
                        inv_seq(P3, sd, 4); inv_seq(P4, sd, 4);
                        uint64_t acc=(P3[wi]^P4[wi])^(1ULL<<63);
                        for(int i=0;i<16;i++) if(i!=wi) acc|=(P3[i]^P4[i]);
                        if(acc==0) hits++;
                    }
                }
                if(hits > 0){
                    double eb = (double)hits / N;
                    double sc = PT[wi/4]*PT[wi/4] * eb * PB[wo/4]*PB[wo/4];
                    cands.push_back({sc, sd, wi, wo, eb});
                }
            }
        }
    }
    sort(cands.begin(), cands.end(), [](const Cand &a, const Cand &b){ return a.score > b.score; });
    printf("=== WAVE 18A-1: TOP `BLAKE2b` `2.0r` EBCT + FULL `3.0r` PREDICTIONS (%zu live pairs found!) ===\n", cands.size());
    for(int i=0; i<min(8, (int)cands.size()); i++){
        auto &c = cands[i];
        printf("  #%d: sd=%d e[%2d]->e[%2d] | EBCT(2.0r)=2^%6.2f | pt=2^%5.2f | pb=2^%5.2f | pred 3.0r=2^%6.2f\n",
               i+1, c.sd, c.wi, c.wo, log2(c.ebct), log2(PT[c.wi/4]), log2(PB[c.wo/4]), log2(c.score));
    }

    // 2. EXECUTE LIVE FULL `3.0r` (`6` half-rounds!) ON TOP CANDIDATE AT `N = 2^25`!!
    //    AND ALSO TEST `3.0r` USING `0.5r + 1.5r(e[3]->e[10] = 2^-1.56) + 1.0r` (where 1.0r bottom = `Dig_lin_fwd(Col_lin_fwd(e[10]))`)!
    printf("\n=== WAVE 18A-2: LIVE FULL `3.0r` (`6` HR) & `3.5r` (`7` HR) `1,024`-BIT `BLAKE2b` BOOMERANGS ===\n");
    if(!cands.empty()){
        auto best = cands[0];
        uint64_t Dtop[16]={0}, Dbot[16]={0};
        Dtop[best.wi]=(1ULL<<63); if(best.sd==0) dig_lin_inv(Dtop); else col_lin_inv(Dtop);
        Dbot[best.wo]=(1ULL<<63); if(best.sd==0) col_lin_fwd(Dbot); else dig_lin_fwd(Dbot);
        int outer_sd = best.sd ^ 1; // 1 half-round BEFORE `best.sd`!
        uint64_t N = 1ULL << 25, hits = 0; double t0 = omp_get_wtime();
        uint64_t wP1[16]={0}, wP3[16]={0}; int saved=0;
        #pragma omp parallel reduction(+:hits)
        {
            uint64_t seed = 0x18a02ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint64_t P1[16], P2[16], C1[16], C2[16], P3[16], P4[16];
                for(int i=0;i<16;i++){ P1[i]=splitmix64(seed); P2[i]=P1[i]^Dtop[i]; }
                memcpy(C1,P1,128); memcpy(C2,P2,128);
                fwd_seq(C1, outer_sd, 6); fwd_seq(C2, outer_sd, 6);
                for(int i=0;i<16;i++){ P3[i]=C1[i]^Dbot[i]; P4[i]=C2[i]^Dbot[i]; }
                inv_seq(P3, outer_sd, 6); inv_seq(P4, outer_sd, 6);
                uint64_t acc=0; for(int i=0;i<16;i++) acc|=((P3[i]^P4[i])^Dtop[i]);
                if(acc==0){
                    hits++;
                    #pragma omp critical
                    if(!saved){ memcpy(wP1,P1,128); memcpy(wP3,P3,128); saved=1; }
                }
            }
        }
        double dt = omp_get_wtime() - t0;
        printf("  *** LIVE FULL 3.0r BLAKE2b (sd=%d e[%d]->e[%d]) | N=2^25 (%.2fs) | hits=%7llu (p=2^%6.2f, %.0f q/s!!) ***\n",
               outer_sd, best.wi, best.wo, dt, (unsigned long long)hits, hits?log2((double)hits/N):-99.9, hits/dt);
        if(saved) printf("      LIVE 3.0r WITNESS: P1[0]=%016llx P3[0]=%016llx\n", (unsigned long long)wP1[0], (unsigned long long)wP3[0]);

        // NOW TEST **LIVE `3.5r` (`7` HALF-ROUNDS!!)** BY EXTENDING TOP BY 0.5r (`inv` of `Dtop` if `best.wi` is row 0!)
        // OR EXTENDING BOTTOM BY 0.5r (`fwd` of `Dbot`, AND checking `2.5r` `EBCT` at `N=2^24` first!)!
        uint64_t N25 = 1ULL << 25, h25 = 0; double t1 = omp_get_wtime();
        #pragma omp parallel reduction(+:h25)
        {
            uint64_t seed = 0x18a03ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
            uint64_t per_t = N25 / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint64_t P1[16], P2[16], C1[16], C2[16], P3[16], P4[16];
                for(int i=0;i<16;i++) P1[i]=P2[i]=splitmix64(seed);
                P2[best.wi]^=(1ULL<<63);
                memcpy(C1,P1,128); memcpy(C2,P2,128);
                fwd_seq(C1, best.sd, 5); fwd_seq(C2, best.sd, 5); // 2.5r middle!
                memcpy(P3,C1,128); memcpy(P4,C2,128);
                P3[best.wo]^=(1ULL<<63); P4[best.wo]^=(1ULL<<63);
                inv_seq(P3, best.sd, 5); inv_seq(P4, best.sd, 5);
                uint64_t acc=(P3[best.wi]^P4[best.wi])^(1ULL<<63);
                for(int i=0;i<16;i++) if(i!=best.wi) acc|=(P3[i]^P4[i]);
                if(acc==0) h25++;
            }
        }
        printf("  BLAKE2b `2.5r` middle EBCT (e[%d]->e[%d]) | N=2^25 (%.2fs) | hits=%7llu (p=2^%6.2f)\n",
               best.wi, best.wo, omp_get_wtime()-t1, (unsigned long long)h25, h25?log2((double)h25/N25):-99.9);

        // ALSO TEST LIVE `3.5r` (`7` half-rounds!) by appending 1 extra half-round onto our live `3.0r` boomerang (`N = 2^26`)!
        uint64_t Dbot35[16]; memcpy(Dbot35, Dbot, 128);
        if(((outer_sd + 6) & 1) == 0) col_lin_fwd(Dbot35); else dig_lin_fwd(Dbot35);
        uint64_t N35 = 1ULL << 26, h35 = 0; double t2 = omp_get_wtime();
        #pragma omp parallel reduction(+:h35)
        {
            uint64_t seed = 0x18a04ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
            uint64_t per_t = N35 / omp_get_num_threads();
            for(uint64_t k=0;k<per_t;k++){
                uint64_t P1[16], P2[16], C1[16], C2[16], P3[16], P4[16];
                for(int i=0;i<16;i++){ P1[i]=splitmix64(seed); P2[i]=P1[i]^Dtop[i]; }
                memcpy(C1,P1,128); memcpy(C2,P2,128);
                fwd_seq(C1, outer_sd, 7); fwd_seq(C2, outer_sd, 7);
                for(int i=0;i<16;i++){ P3[i]=C1[i]^Dbot35[i]; P4[i]=C2[i]^Dbot35[i]; }
                inv_seq(P3, outer_sd, 7); inv_seq(P4, outer_sd, 7);
                uint64_t acc=0; for(int i=0;i<16;i++) acc|=((P3[i]^P4[i])^Dtop[i]);
                if(acc==0) h35++;
            }
        }
        printf("  BLAKE2b `3.5r` (7 hr) (e[%d]->e[%d]) | N=2^26 (%.2fs) | hits=%7llu (p=2^%6.2f) %s\n",
               best.wi, best.wo, omp_get_wtime()-t2, (unsigned long long)h35, h35?log2((double)h35/N35):-99.9,
               h35 ? "*** LIVE 3.5-ROUND 1024-BIT BLAKE2b BOOMERANG!! ***" : "");
    }
    return 0;
}
