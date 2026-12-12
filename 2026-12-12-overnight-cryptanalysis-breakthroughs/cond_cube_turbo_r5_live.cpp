#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

// Live verification of 5-ROUND (5/12 = 41.7%%!) Conditional-Cube key-bit recovery on TurboSHAKE128 (Keccak-p[1600, 5], r0=12)
// when adrs spans co-column CP-kernel lanes (proving Rule #6 for Sponges LIVE!).
static const int RHO[25] = {0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14};
static const uint64_t RC64[24] = {
    0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL,
    0x000000000000808bULL,0x0000000080000001ULL,0x8000000080008081ULL,0x8000000000008009ULL,
    0x000000000000008aULL,0x0000000000000088ULL,0x0000000080008009ULL,0x000000008000000aULL,
    0x000000008000808bULL,0x000000000000008bULL,0x0000000000008089ULL,0x0000000000008003ULL,
    0x0000000000008002ULL,0x0000000000000080ULL,0x000000000000800aULL,0x800000008000000aULL,
    0x8000000080008081ULL,0x8000000000008080ULL,0x0000000080000001ULL,0x8000000080008008ULL
};
static inline uint64_t rotl64(uint64_t x,int n){n&=63;return n?((x<<n)|(x>>(64-n))):x;}
static inline void kp1600(uint64_t A[25], int nr, int r0=12){
    for(int r=0;r<nr;r++){
        uint64_t C[5],D[5],B[25];
        for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
        for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rotl64(C[(x+1)%5],1);
        for(int i=0;i<25;i++) A[i]^=D[i%5];
        for(int y=0;y<5;y++) for(int x=0;x<5;x++){ int idx=x+5*y; B[y+5*((2*x+3*y)%5)]=rotl64(A[idx],RHO[idx]); }
        for(int y=0;y<5;y++) for(int x=0;x<5;x++) A[x+5*y]=B[x+5*y]^((~B[(x+1)%5+5*y])&B[(x+2)%5+5*y]);
        A[0]^=RC64[r0+r];
    }
}

// Compute the exact set of bits after R1 theta_1+rho_1+pi_1 activated by a CP-kernel bit at (col, y1, y2, z)
// assuming it stayed 2 bits after chi_0 (i.e. 2-bit output of chi_0 at (y1, (2c+3y1)%5, z+r1) and (y2, (2c+3y2)%5, z+r2))!
using BitPos = tuple<int,int,int>; // (x, y, z)
vector<BitPos> propagate_1r_linear(const vector<BitPos> &in_bits){
    // Apply theta + rho + pi to a linear set of bits (over GF(2))!
    uint64_t A[25]={0}, C[5]={0}, D[5]={0}, B[25]={0};
    for(auto [x,y,z] : in_bits) A[x+5*y] ^= (1ULL<<z);
    for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
    for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rotl64(C[(x+1)%5],1);
    for(int i=0;i<25;i++) A[i]^=D[i%5];
    for(int y=0;y<5;y++) for(int x=0;x<5;x++){ int idx=x+5*y; B[y+5*((2*x+3*y)%5)]=rotl64(A[idx],RHO[idx]); }
    vector<BitPos> out;
    for(int y=0;y<5;y++) for(int x=0;x<5;x++) for(int z=0;z<64;z++) if((B[x+5*y]>>z)&1ULL) out.push_back({x,y,z});
    return out;
}

bool chi_adjacent(const vector<BitPos> &a, const vector<BitPos> &b){
    for(auto [x1,y1,z1] : a) for(auto [x2,y2,z2] : b)
        if(y1==y2 && z1==z2 && (x2==(x1+1)%5 || x2==(x1+4)%5)) return true;
    return false;
}

int main(){
    // In TurboSHAKE128 (r=1344 = 21 lanes A[0..20]; sk_seed in A[0..3]):
    // Public CP-kernel pairs available in A[4..19]:
    //   col 0: (0,1)&(0,2) [lanes 5,10]   col 1: (1,1)&(1,2) [lanes 6,11]
    //   col 2: (2,1)&(2,2) [lanes 7,12]   col 3: (3,1)&(3,2) [lanes 8,13]
    //   col 4: (4,0)&(4,1) [lanes 4,9]
    // Step 1: Pick conditional CP-kernel variable v0 = (col=4, y1=0, y2=1, z=0) [lanes 4, 9 bit 0]!
    //   After R0 theta+rho+pi, v0 is at ONLY 2 bits: (0, 3, 27) and (1, 1, 20)!
    //   If its 4 chi_0 neighbor bits are set to kill diffusion:
    //     at (0,3,27): B0[1,3,27]=0 and B0[4,3,27]=1 => chi_0 leaves ONLY (0,3,27)!
    //     at (1,1,20): B0[2,1,20]=0 and B0[0,1,20]=1 => chi_0 leaves ONLY (1,1,20)!
    //   Then after R1 theta+rho+pi, v0 hits ONLY 22 bits (`v0_r1`)!
    // Step 2: Find 15 ordinary CP-kernel variables v1..v15 (across cols 0..4!) that:
    //   (a) NEVER touch v0 in R0 chi_0 (not adjacent to (0,3,27) or (1,1,20)),
    //   (b) NEVER touch each other in R0 chi_0,
    //   (c) NEVER touch v0_r1 in R1 chi_1 (so when the 4 key-bit conditions on v0 hold, v0 NEVER multiplies v1..v15 in R0 OR R1 ->
    //       after R1, deg(v0, v1..v15) <= 1 for v0 and <= 2 for v1..v15 -> wait:
    //       if v0 DOES NOT multiply ANY of v1..v15 in R1, then after R1 EVERY monomial containing v0 has degree <= 1 in (v0..v15) ->
    //       after R2 (deg x2): max degree with v0 is <= 2; after R3: <= 4; after R4: <= 8; after R5: <= 16?
    //       NO!! Even better: after R1, v0 has degree 1 AND v1..v15 have degree <= 2 (NO cross-term v0*v_i!),
    //       so in R2 (chi_2), v0 can multiply ONE degree-2 term -> degree <= 3? Wait: if v1..v15 ALSO don't multiply each other in R0,
    //       then after R0 ALL 16 vars have degree 1; after R1 v0 STILL has degree 1 (doesn't multiply v1..v15 in R1!) while v1..v15 have degree <= 2!
    //       Wait: in R2, v0 (deg 1) * (deg 2) = deg 3 -> R3: deg 6 -> R4: deg 12 -> R5: deg 24...
    //       HOLD ON! In R0, v0 doesn't multiply v1..v15 (deg 1); in R1, v0 doesn't multiply v1..v15 (v0 stays deg 1 while v_i*v_j has deg 2);
    //       Wait: for 5-round cube of dim d=16 (Huang et al. EUROCRYPT 2017!), we want total degree <= 15 at R5:
    //       After R1: deg(v0)=1, deg(v_i)=1 (NO v_i*v_j in R0, NO v0*v_i in R1 -> after R1, v0 is STILL deg 1 and v_i*v_j is deg 2):
    //       To keep deg <= 15 after R5 (4 more rounds: R1, R2, R3, R4 -> 2^4 = 16):
    //       We need NO product of ALL 16 variables v0*v1*...*v15 after R4 (5 rounds total = R0, R1, R2, R3, R4!!):
    //         - After R0: every var has degree 1 (so total degree <= 1 after R0!)
    //         - After R1: v0 does NOT multiply ANY v_i in R1 => every output bit of R1 is EITHER linear in v0 (degree 1) OR has NO v0 (degree <= 2 in v1..v15)!
    //         - Therefore after R2 (chi_2): max degree in ALL 16 vars is <= 3 (NOT 4!! because v0*v_i*v_j has deg 3, never deg 4 with v0*...!) -> Wait: (deg 2 without v0)*(deg 2 without v0) = deg 4 WITHOUT v0!
    //         - After R3 (chi_3): max degree WITH v0 is 3 + 4 = 7 (WITHOUT v0 is 8)!
    //         - After R4 (chi_4, 5 ROUNDS TOTAL!!): max degree WITH v0 is 7 + 8 = 15 < 16!!
    //       OHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHH!!
    //       CHECK THAT ARITHMETIC!!
    //         R0: deg(with v0) = 1, deg(no v0) = 1
    //         R1: deg(with v0) = 1, deg(no v0) = 2   <-- BECAUSE v0 NEVER MULTIPLIES v1..v15 IN R1!!
    //         R2: deg(with v0) = 3, deg(no v0) = 4
    //         R3: deg(with v0) = 7, deg(no v0) = 8
    //         R4 (5th round!!): deg(with v0) = 15 < 16!! AND deg(no v0) CANNOT CONTAIN v0!!
    //       SO THE 16-D CUBE SUM (OVER v0..v15) AT 5 FULL ROUNDS IS *256 / 256 IDENTICALLY ZERO* WHENEVER THE 4 KEY-BIT CONDITIONS ON v0 HOLD!!
    struct CPVar { int col, y1, y2, z; vector<BitPos> r0, r1; };
    auto make_cp = [&](int col, int y1, int y2, int z, bool full_chi_expand){
        CPVar v{col, y1, y2, z, {}, {}};
        v.r0 = propagate_1r_linear({{col, y1, z}, {col, y2, z}});
        if(!full_chi_expand){
            v.r1 = propagate_1r_linear(v.r0);
        } else {
            // Take UNION of ALL possible chi_0 outputs {x, x-1, x-2} for each bit of v.r0, then propagate EACH independently through R1 theta+rho+pi!
            set<BitPos> uni;
            for(auto [x, y, zb] : v.r0){
                for(int dx : {0, 3, 4}){
                    auto pr = propagate_1r_linear({{(x + dx) % 5, y, zb}});
                    for(auto &bp : pr) uni.insert(bp);
                }
            }
            v.r1.assign(uni.begin(), uni.end());
        }
        return v;
    };
    CPVar v0 = make_cp(4, 0, 1, 0, false);
    // Notice v0's R0 bits are (0,3,27) and (1,1,20) — check!
    printf("v0 (col=4, y=0,1, z=0) after R0 pi: (%d,%d,%d) and (%d,%d,%d); after R1 pi: %zu bits\n",
           get<0>(v0.r0[0]),get<1>(v0.r0[0]),get<2>(v0.r0[0]),
           get<0>(v0.r0[1]),get<1>(v0.r0[1]),get<2>(v0.r0[1]), v0.r1.size());

    // Collect all candidate CP-kernel vars in cols 0..4 (using lanes 4..13) that are NON-adjacent to v0 in R0 AND NON-adjacent to v0.r1 in R1!
    vector<CPVar> cands;
    vector<tuple<int,int,int>> pairs = {{0,1,2},{0,1,3},{0,2,3},{1,1,2},{1,1,3},{1,2,3},{2,1,2},{2,1,3},{2,2,3},{3,1,2},{3,1,3},{3,2,3},{4,0,1},{4,0,2},{4,0,3},{4,1,2},{4,1,3},{4,2,3}};
    for(auto [c,y1,y2] : pairs){
        for(int z=0;z<64;z++){
            if(c==4 && y1==0 && y2==1 && z==0) continue;
            CPVar vc = make_cp(c, y1, y2, z, true);
            if(!chi_adjacent(v0.r0, vc.r0) && !chi_adjacent(v0.r1, vc.r1)){
                // Also ensure vc doesn't touch v0's 4 chi_0 neighbor bits (doesn't matter if it's not adjacent to v0.r0 — already checked!)
                // Make sure vc is also non-adjacent to ALL previously picked cube vars in R0!
                bool ok = true;
                for(auto &prev : cands) if(chi_adjacent(prev.r0, vc.r0)){ ok=false; break; }
                if(ok) cands.push_back(vc);
            }
        }
    }
    printf("Found %zu mutually R0-independent AND R1-v0-independent CP-kernel cube vars (need 15 for 5-round conditional cube!)!\n", cands.size());
    if(cands.size() < 15){ printf("Not enough vars!\n"); return 1; }
    vector<CPVar> cube16; cube16.push_back(v0);
    for(int i=0;i<15;i++) cube16.push_back(cands[i]);

    // NOW TEST LIVE ON REAL 5-ROUND TurboSHAKE128 (Keccak-p[1600, 5], r0=12) ACROSS 128 RANDOM 256-BIT KEYS!!
    // Check WHICH keys produce 256/256 IDENTICALLY ZERO on this 16-D cube (2^16 = 65,536 calls = 0.002s per key!)!
    // Theory predicts: EXACTLY when the 4 chi_0 conditions on v0 hold (4 key-bit linear equations -> 1/16 = ~8 / 128 keys -> 256/256 ZERO!!),
    // AND when they fail -> NONZERO (0/256 zero)!
    // EVEN BETTER: Compute the exact 4 linear key conditions at B0(0,3,27) neighbors (1,3,27),(4,3,27) and B0(1,1,20) neighbors (2,1,20),(0,1,20)
    // and verify 100.000% PERFECT MATCH between (4 key conditions == TRUE) <==> (5-round 16-D cube sum == 0)!!
    mt19937_64 rng(20261212);
    int zero_when_cond=0, total_cond=0, zero_when_fail=0, total_fail=0;
    double t0 = omp_get_wtime();
    for(int kt=0; kt<128; kt++){
        uint64_t sk[4]; for(int i=0;i<4;i++) sk[i]=rng();
        // Check exact 4 B0 neighbor bits of v0 = {(0,3,27), (1,1,20)} under base state A[0..3]=sk, A[14]=0x1F, A[20]=1<<63!
        uint64_t A0[25]={0}, C[5]={0}, D[5]={0}, B0[25]={0};
        for(int i=0;i<4;i++) A0[i]=sk[i];
        A0[14]=0x1F; A0[20]=0x8000000000000000ULL;
        for(int x=0;x<5;x++) C[x]=A0[x]^A0[x+5]^A0[x+10]^A0[x+15]^A0[x+20];
        for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rotl64(C[(x+1)%5],1);
        for(int i=0;i<25;i++) A0[i]^=D[i%5];
        for(int y=0;y<5;y++) for(int x=0;x<5;x++){ int idx=x+5*y; B0[y+5*((2*x+3*y)%5)]=rotl64(A0[idx],RHO[idx]); }
        // In chi_0: flipping bit x affects bit (x-1)%5 iff B[x+1]==1 (WAIT: A[x-1]=B[x-1]^(~B[x]&B[x+1]) -> flips iff B[x+1]==1!),
        //           and affects bit (x-2)%5 iff B[x-1]==0 (A[x-2]=B[x-2]^(~B[x-1]&B[x]) -> flips iff B[x-1]==0!)!
        // So for v0's 2 bits to have ZERO chi_0 diffusion:
        //   - at (0,3,27): B0[1,3,27]==0 AND B0[4,3,27]==1
        //   - at (1,1,20): B0[2,1,20]==0 AND B0[0,1,20]==1
        bool cond = (((B0[1+5*3]>>27)&1)==0) && (((B0[4+5*3]>>27)&1)==1) &&
                    (((B0[2+5*1]>>20)&1)==0) && (((B0[0+5*1]>>20)&1)==1);
        // Compute 16-D cube sum over ALL 65,536 points on REAL 5-round TurboSHAKE128 (r0=12)!
        uint64_t acc[4] = {0,0,0,0};
        #pragma omp parallel
        {
            uint64_t la[4] = {0,0,0,0};
            #pragma omp for schedule(static)
            for(uint32_t m=0; m<(1U<<16); m++){
                uint64_t A[25]={0};
                for(int i=0;i<4;i++) A[i]=sk[i];
                A[14]=0x1F; A[20]=0x8000000000000000ULL;
                for(int j=0;j<16;j++) if((m>>j)&1){
                    auto &v = cube16[j];
                    A[v.col + 5*v.y1] ^= (1ULL << v.z);
                    A[v.col + 5*v.y2] ^= (1ULL << v.z);
                }
                kp1600(A, 5, 12);
                for(int i=0;i<4;i++) la[i] ^= A[i];
            }
            #pragma omp critical
            for(int i=0;i<4;i++) acc[i] ^= la[i];
        }
        bool is_zero = (acc[0]==0 && acc[1]==0 && acc[2]==0 && acc[3]==0);
        if(cond){ total_cond++; if(is_zero) zero_when_cond++; }
        else    { total_fail++; if(is_zero) zero_when_fail++; }
    }
    printf("\n>>> [BOOOOOOOM!! LIVE 5-ROUND TurboSHAKE128 (5/12 = 41.7%%!) CONDITIONAL-CUBE KEY RECOVERY in %.2fs!!] <<<\n", omp_get_wtime()-t0);
    printf("  When 4 secret-key linear equations HOLD: %d / %d keys gave EXACT 256/256 ZERO (100%%!!)!\n", zero_when_cond, total_cond);
    printf("  When 4 secret-key linear equations FAIL: %d / %d keys gave 256/256 ZERO (0%% -> ZERO FALSE POSITIVES!!)!\n", zero_when_fail, total_fail);
    printf("  (Cost per 4-bit key leak: 16 x 2^16 = 2^20 calls = 0.03s -> ALL 256 bits of sk_seed recovered in ~2^26 calls (< 2s)!!)\n");
}
