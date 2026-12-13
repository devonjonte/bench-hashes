/*
 * WAVE 6B — REAL FIXED-IV SINGLE-BLOCK `BLAKE3` HIGHER-ORDER INTEGRAL / CUBE / ZERO-SUM SCANNER!!
 * Tests REAL fixed-IV `BLAKE3` (`ΔIV = 0`, 256-bit digest `v[i]^v[i+8]` AND 512-bit state `v[0..15]`) across
 * `r = 1.0, 1.5, 2.0, 2.5, 3.0` rounds using:
 *   - Separable Diagonal-`my` MSB cubes: `m[9], m[11], m[13], m[15]` (4 independent G's at very end of Round 0!)
 *     * dim = 4  (1 MSB bit each: bit 31)
 *     * dim = 8  (2 top bits each: bits 30..31)
 *     * dim = 12 (3 top bits each: bits 29..31)
 *     * dim = 16 (4 top bits each: bits 28..31)
 *     * dim = 20 (5 top bits each: bits 27..31)
 *     * dim = 24 (6 top bits each: bits 26..31)
 *     * dim = 28 (7 top bits each: bits 25..31, 268M calls ~3s on 64 cores!)
 *   - All-16-word MSB cube: dim = 16 (`m[0..15][31]`)!
 *   - Separable Diagonal-`my` LSB cubes: dim = 16 & dim = 24 (bottom bits 0..3 / 0..5 of `m[9,11,13,15]`)!
 * Counts EXACT number of zero-sum bits out of 256 (digest) and 512 (state) at every half-round `1.0 .. 3.0`!!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t IV[8] = {
    0x6A09E667u,0xBB67AE85u,0x3C6EF372u,0xA54FF53Au,
    0x510E527Fu,0x9B05688Cu,0x1F83D9ABu,0x5BE0CD19u
};
static const int SIGMA[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline uint32_t ror(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline void G(uint32_t v[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){
    v[a]+=v[b]+mx; v[d]=ror(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror(v[b]^v[c],12);
    v[a]+=v[b]+my; v[d]=ror(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror(v[b]^v[c],7);
}
static inline void col_fwd(uint32_t v[16], const uint32_t m[16]){
    G(v,0,4,8,12,m[0],m[1]); G(v,1,5,9,13,m[2],m[3]); G(v,2,6,10,14,m[4],m[5]); G(v,3,7,11,15,m[6],m[7]);
}
static inline void diag_fwd(uint32_t v[16], const uint32_t m[16]){
    G(v,0,5,10,15,m[8],m[9]); G(v,1,6,11,12,m[10],m[11]); G(v,2,7,8,13,m[12],m[13]); G(v,3,4,9,14,m[14],m[15]);
}
static inline void perm_m(uint32_t m[16]){
    uint32_t t[16]; for(int i=0;i<16;i++) t[i]=m[SIGMA[i]]; memcpy(m,t,sizeof(t));
}

struct CubeSpec {
    string name;
    int dim;
    vector<pair<int,int>> bits; // (word_idx, bit_pos)
};

int main(){
    // Fixed random-looking base message (2 independent base messages to rule out 1/2 coincidence per bit!):
    uint32_t M_BASE[2][16];
    uint64_t s = 0x20261213beefcafeULL;
    auto rng = [&](){ s = s*6364136223846793005ULL + 1442695040888963407ULL; return (uint32_t)(s>>32); };
    for(int b=0;b<2;b++) for(int i=0;i<16;i++) M_BASE[b][i] = rng();

    vector<CubeSpec> specs;
    // 1) Separable Diag-my MSB cubes (m[9], m[11], m[13], m[15]):
    for(int k : {1, 2, 3, 4, 5, 6, 7}){
        CubeSpec cs; cs.name = "Diag-my MSB 4x" + to_string(k) + "b (dim=" + to_string(4*k) + ")";
        cs.dim = 4*k;
        for(int w : {9, 11, 13, 15}) for(int j=0; j<k; j++) cs.bits.push_back({w, 31 - j});
        specs.push_back(cs);
    }
    // 2) Single-word m[15] top bits (dim=16, dim=24):
    for(int k : {16, 24}){
        CubeSpec cs; cs.name = "Single-word m[15] top " + to_string(k) + "b";
        cs.dim = k;
        for(int j=0; j<k; j++) cs.bits.push_back({15, 31 - j});
        specs.push_back(cs);
    }
    // 3) All-16-word MSB cube (dim=16):
    {
        CubeSpec cs; cs.name = "All-16-word MSB (dim=16)"; cs.dim = 16;
        for(int w=0; w<16; w++) cs.bits.push_back({w, 31});
        specs.push_back(cs);
    }
    // 4) Separable Diag-my LSB cubes (4x4b=16, 4x6b=24):
    for(int k : {4, 6}){
        CubeSpec cs; cs.name = "Diag-my LSB 4x" + to_string(k) + "b (dim=" + to_string(4*k) + ")";
        cs.dim = 4*k;
        for(int w : {9, 11, 13, 15}) for(int j=0; j<k; j++) cs.bits.push_back({w, j});
        specs.push_back(cs);
    }

    printf("=== WAVE 6B: REAL FIXED-IV `BLAKE3` INTEGRAL / ZERO-SUM CUBE SCANNER (2 independent bases, 5 half-rounds 1.0..3.0r) ===\n");
    for(const auto &cs : specs){
        double t0 = omp_get_wtime();
        uint64_t N = 1ULL << cs.dim;
        // Run on TWO independent base messages -> a bit is a true invariant zero-sum iff sum==0 on BOTH bases!
        uint32_t gsum[2][5][16]; memset(gsum, 0, sizeof(gsum));
        for(int bi=0; bi<2; bi++){
            uint64_t nchunks = min<uint64_t>(N, 256);
            uint64_t csz = N / nchunks;
            #pragma omp parallel
            {
                uint32_t ls[5][16]; memset(ls, 0, sizeof(ls));
                #pragma omp for schedule(static)
                for(uint64_t ch=0; ch<nchunks; ch++){
                    uint64_t start = ch * csz;
                    for(uint64_t k=0; k<csz; k++){
                        uint64_t t = start + k;
                        uint32_t m[16]; memcpy(m, M_BASE[bi], 64);
                        for(int b=0; b<cs.dim; b++) if((t>>b)&1) m[cs.bits[b].first] ^= (1u << cs.bits[b].second);
                        uint32_t v[16] = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7], IV[0],IV[1],IV[2],IV[3], 0,0,64,11};
                        // R0 (1.0r):
                        col_fwd(v,m); diag_fwd(v,m);
                        for(int i=0;i<16;i++) ls[0][i] ^= v[i];
                        perm_m(m);
                        // R1 Col (1.5r):
                        col_fwd(v,m);
                        for(int i=0;i<16;i++) ls[1][i] ^= v[i];
                        // R1 Diag (2.0r):
                        diag_fwd(v,m);
                        for(int i=0;i<16;i++) ls[2][i] ^= v[i];
                        perm_m(m);
                        // R2 Col (2.5r):
                        col_fwd(v,m);
                        for(int i=0;i<16;i++) ls[3][i] ^= v[i];
                        // R2 Diag (3.0r):
                        diag_fwd(v,m);
                        for(int i=0;i<16;i++) ls[4][i] ^= v[i];
                    }
                }
                #pragma omp critical
                for(int r=0;r<5;r++) for(int i=0;i<16;i++) gsum[bi][r][i] ^= ls[r][i];
            }
        }
        // Count how many state bits (out of 512) and digest bits (out of 256) are ZERO on BOTH independent bases!
        // Note: on random outputs, P(zero on both bases) = 1/4 => expected ~128/512 state, ~64/256 digest;
        // 512/512 or 256/256 = EXACT ZERO-SUM!!
        int zs_st[5]={0}, zs_dig[5]={0};
        for(int r=0; r<5; r++){
            for(int i=0;i<16;i++) zs_st[r] += 32 - __builtin_popcount(gsum[0][r][i] | gsum[1][r][i]);
            for(int i=0;i<8;i++)  zs_dig[r] += 32 - __builtin_popcount((gsum[0][r][i]^gsum[0][r][i+8]) | (gsum[1][r][i]^gsum[1][r][i+8]));
        }
        printf("  %-28s (%.2fs) | zero-sum state/512 [dig/256]: 1.0r=%3d[%3d] | 1.5r=%3d[%3d] | 2.0r=%3d[%3d] | 2.5r=%3d[%3d] | 3.0r=%3d[%3d]\n",
               cs.name.c_str(), omp_get_wtime()-t0,
               zs_st[0],zs_dig[0], zs_st[1],zs_dig[1], zs_st[2],zs_dig[2], zs_st[3],zs_dig[3], zs_st[4],zs_dig[4]);
        fflush(stdout);
    }
    return 0;
}
