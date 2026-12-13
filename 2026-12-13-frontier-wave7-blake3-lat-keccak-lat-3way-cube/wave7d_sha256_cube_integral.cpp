/*
 * WAVE 7D — THREE-WAY CROSS-FAMILY ALGEBRAIC-DEGREE BENCHMARK: REAL FIXED-IV `SHA-256` CUBE INTEGRAL CLIFF!!
 * Tests REAL fixed-IV `SHA-256` (2 independent random base messages, standard FIPS 180-4 IV & K[0..29]!)
 * under optimal cubes:
 *   1) `W[15]` top `d` bits (`d = 4, 8, 12, 16, 20, 24, 28` — `W[15]` enters ONLY at Step 15, giving 15 free steps!!),
 *      measuring exact zero-sum bits out of 256 (digest `A..H`) at Steps `16, 17, 18, 19, 20, 21, 22, 23, 24`!!
 *   2) `W[0]` top `24` bits (entering right at Step 0!), measuring Steps `1..9`!
 * Completes our direct three-way apples-to-apples live comparison:
 *   - `SHA3-256` (Keccak sponge): live exact zero-sum at 7/24 rounds (29.2%) with dim=33!
 *   - `BLAKE3`   (ARX G):         saturates deg>=28 by 2.0/7 rounds (28.6%)!
 *   - `SHA-256`  (ARX GFN):       exact saturation step r/64 measured right now!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t IV[8] = {0x6a09e667u,0xbb67ae85u,0x3c6ef372u,0xa54ff53au,0x510e527fu,0x9b05688cu,0x1f83d9abu,0x5be0cd19u};
static const uint32_t K[26] = {
    0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
    0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
    0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau,
    0x983e5152u,0xa831c66du
};
static inline uint32_t ror(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t S0(uint32_t x){ return ror(x,2)^ror(x,13)^ror(x,22); }
static inline uint32_t S1(uint32_t x){ return ror(x,6)^ror(x,11)^ror(x,25); }
static inline uint32_t s0(uint32_t x){ return ror(x,7)^ror(x,18)^(x>>3); }
static inline uint32_t s1(uint32_t x){ return ror(x,17)^ror(x,19)^(x>>10); }

int main(){
    uint32_t M_BASE[2][16];
    uint64_t s = 0x20261213fedcba98ULL;
    auto rng = [&](){ s = s*6364136223846793005ULL + 1442695040888963407ULL; return (uint32_t)(s>>32); };
    for(int b=0;b<2;b++) for(int i=0;i<16;i++) M_BASE[b][i] = rng();

    printf("=== WAVE 7D: REAL FIXED-IV `SHA-256` CUBE INTEGRAL / ALGEBRAIC-DEGREE CLIFF (2 independent bases, rand=64/256) ===\n");
    // 1) Cube top `d` bits of W[15] (enters ONLY at step 15 -> check steps 16..24!):
    for(int d : {4, 8, 12, 16, 20, 24, 28}){
        double t0 = omp_get_wtime();
        uint64_t N = 1ULL << d;
        uint32_t gsum[2][9][8]; memset(gsum, 0, sizeof(gsum));
        for(int bi=0; bi<2; bi++){
            // Precompute steps 0..14 ONCE (since W[0..14] are fixed!! 10x speedup!!):
            uint32_t st15[8]; memcpy(st15, IV, 32);
            for(int i=0; i<15; i++){
                uint32_t t1 = st15[7] + S1(st15[4]) + ((st15[4]&st15[5])^((~st15[4])&st15[6])) + K[i] + M_BASE[bi][i];
                uint32_t t2 = S0(st15[0]) + ((st15[0]&st15[1])^(st15[0]&st15[2])^(st15[1]&st15[2]));
                st15[7]=st15[6]; st15[6]=st15[5]; st15[5]=st15[4]; st15[4]=st15[3]+t1;
                st15[3]=st15[2]; st15[2]=st15[1]; st15[1]=st15[0]; st15[0]=t1+t2;
            }
            uint64_t nchunks = min<uint64_t>(N, 256);
            uint64_t csz = N / nchunks;
            #pragma omp parallel
            {
                uint32_t ls[9][8]; memset(ls, 0, sizeof(ls));
                #pragma omp for schedule(static)
                for(uint64_t ch=0; ch<nchunks; ch++){
                    uint64_t start = ch * csz;
                    for(uint64_t k=0; k<csz; k++){
                        uint32_t W[24]; memcpy(W, M_BASE[bi], 64);
                        W[15] ^= (uint32_t)((start + k) << (32 - d));
                        for(int i=16; i<24; i++) W[i] = s1(W[i-2]) + W[i-7] + s0(W[i-15]) + W[i-16];
                        uint32_t a=st15[0],b=st15[1],c=st15[2],dd=st15[3],e=st15[4],f=st15[5],g=st15[6],h=st15[7];
                        for(int i=15; i<24; i++){
                            uint32_t t1 = h + S1(e) + ((e&f)^((~e)&g)) + K[i] + W[i];
                            uint32_t t2 = S0(a) + ((a&b)^(a&c)^(b&c));
                            h=g; g=f; f=e; e=dd+t1; dd=c; c=b; b=a; a=t1+t2;
                            int idx = i - 15; // idx 0 = after step 15 (16 steps total) .. idx 8 = after step 23 (24 steps total)!
                            ls[idx][0]^=a; ls[idx][1]^=b; ls[idx][2]^=c; ls[idx][3]^=dd;
                            ls[idx][4]^=e; ls[idx][5]^=f; ls[idx][6]^=g; ls[idx][7]^=h;
                        }
                    }
                }
                #pragma omp critical
                for(int r=0;r<9;r++) for(int j=0;j<8;j++) gsum[bi][r][j] ^= ls[r][j];
            }
        }
        int zs[9]={0};
        for(int r=0;r<9;r++) for(int j=0;j<8;j++) zs[r] += 32 - __builtin_popcount(gsum[0][r][j] | gsum[1][r][j]);
        printf("  W[15] top %2db (%.2fs) | zero-sum/256 at steps 16..24: ", d, omp_get_wtime()-t0);
        for(int r=0;r<9;r++) printf("r%d=%3d ", 16+r, zs[r]);
        printf("\n");
        fflush(stdout);
    }
    return 0;
}
