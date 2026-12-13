/*
 * WAVE 13D — `H5` (NIST SP 800-232 `Ascon-Hash256` & `Ascon-p`):
 *   1) Exhaustive ALL-64-BIT `Δx_0 = 1ULL << b` (`b = 0..63`) fixed-IV `Ascon-Hash256` `r = 4` `DL` sweep (`N = 2^23`/bit)!
 *      (Because `IV[1..4]` are fixed, different bit slices `b` experience different Round-1 S-box linearizations!)
 *   2) Exact `Ascon-p^{-1}` (`1,000 / 1,000` roundtrip verified!) -> FIRST LIVE `Ascon-p` BOOMERANG (`EBCT`) FRONTIER (`r = 2, 3, 4, 5`)!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint64_t RC[12] = {0xf0,0xe1,0xd2,0xc3,0xb4,0xa5,0x96,0x87,0x78,0x69,0x5a,0x4b};
static inline uint64_t ror64(uint64_t x, int n){ n&=63; return n ? ((x>>n)|(x<<(64-n))) : x; }

// Precompute exact 64-bit inverse linear diffusion masks `LINV[row]` for `Σ_row(x) = x ^ ror(x, r1) ^ ror(x, r2)`!
static uint64_t LINV[5];
static const int SROT[5][2] = {{19,28},{61,39},{1,6},{10,17},{7,41}};
static void init_ascon_linv(){
    for(int row=0; row<5; row++){
        array<bitset<65>, 64> mat;
        for(int i=0; i<64; i++){
            mat[i].reset();
            mat[i][i] = 1;
            mat[i][(i + SROT[row][0]) & 63] = 1;
            mat[i][(i + SROT[row][1]) & 63] = 1;
            if(i == 0) mat[i][64] = 1;
        }
        for(int c=0;c<64;c++){
            int p=c; while(p<64 && !mat[p][c]) p++;
            assert(p<64); swap(mat[c], mat[p]);
            for(int r=0;r<64;r++) if(r!=c && mat[r][c]) mat[r]^=mat[c];
        }
        LINV[row] = 0;
        for(int i=0;i<64;i++) if(mat[i][64]) LINV[row] |= (1ULL << i);
    }
}
static uint8_t SBOX_INV[32];
static void init_sbox_inv(){
    for(int x=0; x<32; x++){
        uint64_t s[5]; for(int i=0;i<5;i++) s[i] = (x >> i) & 1;
        s[0]^=s[4]; s[4]^=s[3]; s[2]^=s[1];
        uint64_t t0=(~s[0]&1)&s[1], t1=(~s[1]&1)&s[2], t2=(~s[2]&1)&s[3], t3=(~s[3]&1)&s[4], t4=(~s[4]&1)&s[0];
        s[0]^=t1; s[1]^=t2; s[2]^=t3; s[3]^=t4; s[4]^=t0;
        s[1]^=s[0]; s[0]^=s[4]; s[3]^=s[2]; s[2]^=1;
        int y = (int)(s[0] | (s[1]<<1) | (s[2]<<2) | (s[3]<<3) | (s[4]<<4));
        SBOX_INV[y] = (uint8_t)x;
    }
}

static inline void ascon_fwd_1r(uint64_t s[5], int r){
    s[2] ^= RC[r];
    s[0] ^= s[4]; s[4] ^= s[3]; s[2] ^= s[1];
    uint64_t t0=(~s[0])&s[1], t1=(~s[1])&s[2], t2=(~s[2])&s[3], t3=(~s[3])&s[4], t4=(~s[4])&s[0];
    s[0]^=t1; s[1]^=t2; s[2]^=t3; s[3]^=t4; s[4]^=t0;
    s[1]^=s[0]; s[0]^=s[4]; s[3]^=s[2]; s[2]=~s[2];
    s[0]^=ror64(s[0],19)^ror64(s[0],28); s[1]^=ror64(s[1],61)^ror64(s[1],39);
    s[2]^=ror64(s[2], 1)^ror64(s[2], 6); s[3]^=ror64(s[3],10)^ror64(s[3],17);
    s[4]^=ror64(s[4], 7)^ror64(s[4],41);
}
static inline void ascon_inv_1r(uint64_t s[5], int r){
    // Inverse linear layer `Σ_row^{-1}`:
    for(int row=0; row<5; row++){
        uint64_t m = LINV[row], src = s[row], out = 0;
        while(m){ int k=__builtin_ctzll(m); out ^= ror64(src, (64-k)&63); m &= m-1; }
        s[row] = out;
    }
    // Inverse 5-bit S-box via LUT across 64 slices:
    uint64_t o[5]={0};
    for(int b=0; b<64; b++){
        int y = ((s[0]>>b)&1) | (((s[1]>>b)&1)<<1) | (((s[2]>>b)&1)<<2) | (((s[3]>>b)&1)<<3) | (((s[4]>>b)&1)<<4);
        int x = SBOX_INV[y];
        for(int i=0;i<5;i++) if((x>>i)&1) o[i] |= (1ULL << b);
    }
    memcpy(s, o, 40);
    s[2] ^= RC[r];
}
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    init_ascon_linv(); init_sbox_inv();
    // 0. CAUSAL VERIFICATION: `ascon_inv(ascon_fwd(s)) == s` on 1000/1000 random 6-round states!
    {
        uint64_t seed=13; int ok=0;
        for(int t=0;t<1000;t++){
            uint64_t s[5], o[5]; for(int i=0;i<5;i++) s[i]=o[i]=splitmix64(seed);
            for(int r=6;r<12;r++) ascon_fwd_1r(s, r);
            for(int r=11;r>=6;r--) ascon_inv_1r(s, r);
            if(memcmp(s, o, 40)==0) ok++;
        }
        printf("=== CAUSAL CHECK: exact Ascon-p^{-1} roundtrip %d/1000!! ===\n", ok);
        assert(ok == 1000);
    }

    // 1. ALL-64-BIT `Δx_0 = 1ULL << b` FIXED-IV `Ascon-Hash256` `r = 4` `DL` SWEEP (`N = 2^23`/bit)!
    uint64_t IV[5] = {0x0000080100cc0002ULL, 0, 0, 0, 0};
    for(int r=0;r<12;r++) ascon_fwd_1r(IV, r);
    printf("\n=== WAVE 13D-1: ALL-64-BIT `Δx_0 = 1<<b` FIXED-IV `Ascon-Hash256` `r = 4` `DL` SWEEP (N=2^23/bit) ===\n");
    double best_rate=0, best_cap=0; int br=-1, bc=-1; int n_sig_bits = 0; double t0 = omp_get_wtime();
    for(int b=0; b<64; b++){
        uint64_t mask = 1ULL << b, N = 1ULL << 23;
        uint64_t cnt[320]={0};
        #pragma omp parallel
        {
            uint64_t lc[320]={0};
            uint64_t seed = 0x13d12026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + b*9973);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){
                uint64_t m = splitmix64(seed);
                uint64_t a[5]={IV[0]^m,IV[1],IV[2],IV[3],IV[4]}, bb[5]={IV[0]^m^mask,IV[1],IV[2],IV[3],IV[4]};
                for(int r=8;r<12;r++){ ascon_fwd_1r(a, r); ascon_fwd_1r(bb, r); }
                for(int w=0;w<5;w++){ uint64_t d=a[w]^bb[w]; while(d){ lc[64*w+__builtin_ctzll(d)]++; d&=d-1; } }
            }
            #pragma omp critical
            for(int i=0;i<320;i++) cnt[i]+=lc[i];
        }
        double mr=0, mc=0;
        for(int i=0;i<64;i++) mr=max(mr, fabs(1.0-2.0*(double)cnt[i]/N));
        for(int i=64;i<320;i++) mc=max(mc, fabs(1.0-2.0*(double)cnt[i]/N));
        if(mr*sqrt((double)N) >= 6.0){ n_sig_bits++; printf("  b=%2d (IV_slice=%x): LIVE r=4 RATE DL max|corr|=2^%6.2f (%6.1fσ)!!\n",
               b, (int)(((IV[1]>>b)&1)|(((IV[2]>>b)&1)<<1)|(((IV[3]>>b)&1)<<2)|(((IV[4]>>b)&1)<<3)),
               log2(max(1e-12,mr)), mr*sqrt((double)N)); }
        if(mr>best_rate){best_rate=mr;br=b;}
        if(mc>best_cap){best_cap=mc;bc=b;}
    }
    printf("  ALL-64-BIT SUMMARY (%.2fs): %d/64 bits hit >=6σ on RATE! best_rate b=%d (2^%.2f, %.1fσ) | best_cap b=%d (2^%.2f, %.1fσ)\n",
           omp_get_wtime()-t0, n_sig_bits, br, log2(max(1e-12,best_rate)), best_rate*sqrt((double)(1ULL<<23)),
           bc, log2(max(1e-12,best_cap)), best_cap*sqrt((double)(1ULL<<23)));

    // 2. FIRST LIVE `Ascon-p` BOOMERANG (`EBCT`) FRONTIER (`r = 2, 3, 4`)!
    //    Top Δ: single-bit `x_0[0]` (DDT min weight in Ascon S-box: 1->1 is weight 2, e.g. `0x04 -> 0x04` or `0x08 -> 0x08`!).
    //    Check ALL 31x31 1-slice S-box DDT transitions: which `Δ` has min weight (weight 2!) forward and `∇` min weight backward?
    //    For Ascon S-box, input `0x08` (x3) -> output `0x08` has prob 1/4 (weight 2!), and `0x01` (x0) -> `0x04` (x2) has prob 1/4!
    //    Test `Δ = s[3][0]` (weight 2 in R0!) & `∇ = Σ_3(s[3][0])` (or `s[3][0]` at output of `r` rounds -> `Σ^{-1}` is dense vs placing `∇ = Σ(1-bit)` so backward `Σ^{-1}` is 1-BIT!!)!
    printf("\n=== WAVE 13D-2: FIRST LIVE `Ascon-p` FULL-320-BIT BOOMERANG FRONTIER (`r = 2, 3, 4`) ===\n");
    // Optimal bottom `∇` placed AFTER final linear layer: `∇_opt = Σ_row(1ULL << 17)` (disjoint bit slice 17!) so `Σ^{-1}(∇_opt) = 1ULL << 17` (1 SINGLE BIT!!)!
    uint64_t nabla_row[5] = {
        (1ULL<<17) ^ ror64(1ULL<<17,19) ^ ror64(1ULL<<17,28),
        (1ULL<<17) ^ ror64(1ULL<<17,61) ^ ror64(1ULL<<17,39),
        (1ULL<<17) ^ ror64(1ULL<<17, 1) ^ ror64(1ULL<<17, 6),
        (1ULL<<17) ^ ror64(1ULL<<17,10) ^ ror64(1ULL<<17,17),
        (1ULL<<17) ^ ror64(1ULL<<17, 7) ^ ror64(1ULL<<17,41)
    };
    for(int nr : {2, 3, 4}){
        uint64_t N = (nr == 2) ? (1ULL << 18) : (nr == 3) ? (1ULL << 23) : (1ULL << 24);
        uint64_t hits = 0; double t1 = omp_get_wtime();
        #pragma omp parallel reduction(+:hits)
        {
            uint64_t seed = 0x13d22026ULL ^ (uint64_t)(omp_get_thread_num()*1000033 + nr*97);
            uint64_t per_t = N / omp_get_num_threads();
            for(uint64_t k=0; k<per_t; k++){
                uint64_t P1[5], P2[5], C1[5], C2[5], P3[5], P4[5];
                for(int i=0;i<5;i++) P1[i]=P2[i]=splitmix64(seed);
                P2[3] ^= 1ULL; // Δ = single bit in x3[0] (Ascon S-box optimal 1->1!)
                memcpy(C1, P1, 40); memcpy(C2, P2, 40);
                for(int r=12-nr; r<12; r++){ ascon_fwd_1r(C1, r); ascon_fwd_1r(C2, r); }
                memcpy(P3, C1, 40); memcpy(P4, C2, 40);
                P3[3] ^= nabla_row[3]; P4[3] ^= nabla_row[3]; // ∇ = Σ_3(bit 17) -> Σ^{-1} = 1 bit!
                for(int r=11; r>=12-nr; r--){ ascon_inv_1r(P3, r); ascon_inv_1r(P4, r); }
                if(((P3[3]^P4[3]) == 1ULL) && ((P3[0]^P4[0])|(P3[1]^P4[1])|(P3[2]^P4[2])|(P3[4]^P4[4])) == 0) hits++;
            }
        }
        printf("  Ascon-p r=%d | N=2^%2d (%5.2fs) | exact_hits=%7llu (p=2^%6.2f) %s\n",
               nr, (int)round(log2((double)N)), omp_get_wtime()-t1,
               (unsigned long long)hits, hits ? log2((double)hits/N) : -99.9,
               hits ? "*** LIVE Ascon-p BOOMERANG!! ***" : "");
    }
    return 0;
}
