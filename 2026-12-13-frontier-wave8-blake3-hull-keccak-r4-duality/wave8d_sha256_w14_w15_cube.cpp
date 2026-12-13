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
    uint64_t s = 0x13579bdf2468ace0ULL;
    auto rng = [&](){ s = s*6364136223846793005ULL + 1442695040888963407ULL; return (uint32_t)(s>>32); };
    for(int b=0;b<2;b++) for(int i=0;i<16;i++) M_BASE[b][i] = rng();
    printf("=== WAVE 8D: SHA-256 JOINT (W[14], W[15]) & LSB W[15] CUBE INTEGRAL CHECK (dim=24, rand=64/256) ===\n");
    for(int mode=0; mode<3; mode++){
        int d = 24; uint64_t N = 1ULL << d;
        uint32_t gsum[2][9][8]; memset(gsum, 0, sizeof(gsum));
        for(int bi=0; bi<2; bi++){
            uint32_t st14[8]; memcpy(st14, IV, 32);
            for(int i=0; i<14; i++){
                uint32_t t1 = st14[7]+S1(st14[4])+((st14[4]&st14[5])^((~st14[4])&st14[6]))+K[i]+M_BASE[bi][i];
                uint32_t t2 = S0(st14[0])+((st14[0]&st14[1])^(st14[0]&st14[2])^(st14[1]&st14[2]));
                st14[7]=st14[6]; st14[6]=st14[5]; st14[5]=st14[4]; st14[4]=st14[3]+t1;
                st14[3]=st14[2]; st14[2]=st14[1]; st14[1]=st14[0]; st14[0]=t1+t2;
            }
            uint64_t nchunks = 256, csz = N / nchunks;
            #pragma omp parallel
            {
                uint32_t ls[9][8]; memset(ls, 0, sizeof(ls));
                #pragma omp for schedule(static)
                for(uint64_t ch=0; ch<nchunks; ch++){
                    uint64_t start = ch * csz;
                    for(uint64_t k=0; k<csz; k++){
                        uint64_t t = start + k;
                        uint32_t W[24]; memcpy(W, M_BASE[bi], 64);
                        if(mode==0){ W[15] ^= (uint32_t)(t); } // W[15] LSB 24b!
                        else if(mode==1){ W[14] ^= (uint32_t)((t & 0xFFF) << 20); W[15] ^= (uint32_t)(((t>>12)&0xFFF) << 20); } // joint (W14, W15) top 12+12!
                        else { W[15] ^= (uint32_t)(t << 8); W[14] = M_BASE[bi][14] - s1(W[15]); } // wait: cancel W[17]? No, W[16]=s1(W14)+...; test W[14] top 24b!
                        if(mode==2){ memcpy(W, M_BASE[bi], 64); W[14] ^= (uint32_t)(t << 8); }
                        for(int i=16; i<24; i++) W[i] = s1(W[i-2]) + W[i-7] + s0(W[i-15]) + W[i-16];
                        uint32_t a=st14[0],b=st14[1],c=st14[2],dd=st14[3],e=st14[4],f=st14[5],g=st14[6],h=st14[7];
                        for(int i=14; i<24; i++){
                            uint32_t t1 = h+S1(e)+((e&f)^((~e)&g))+K[i]+W[i];
                            uint32_t t2 = S0(a)+((a&b)^(a&c)^(b&c));
                            h=g; g=f; f=e; e=dd+t1; dd=c; c=b; b=a; a=t1+t2;
                            if(i >= 15){
                                int idx = i - 15;
                                ls[idx][0]^=a; ls[idx][1]^=b; ls[idx][2]^=c; ls[idx][3]^=dd;
                                ls[idx][4]^=e; ls[idx][5]^=f; ls[idx][6]^=g; ls[idx][7]^=h;
                            }
                        }
                    }
                }
                #pragma omp critical
                for(int r=0;r<9;r++) for(int j=0;j<8;j++) gsum[bi][r][j] ^= ls[r][j];
            }
        }
        int zs[9]={0};
        for(int r=0;r<9;r++) for(int j=0;j<8;j++) zs[r] += 32 - __builtin_popcount(gsum[0][r][j] | gsum[1][r][j]);
        const char* nm[3] = {"W[15] LSB 24b      ", "Joint W14+W15 12+12", "W[14] top 24b      "};
        printf("  %s | steps 16..24: ", nm[mode]);
        for(int r=0;r<9;r++) printf("r%d=%3d ", 16+r, zs[r]);
        printf("\n");
    }
    return 0;
}
