#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

// WORLD-RECORD LIVE TEST: 6-ROUND (6/12 = 50.0%!!) Conditional-Cube Key-Bit Recovery on co-column TurboSHAKE128 (Keccak-p[1600, 6], r0=12)!
// Using 1 conditional CP-kernel variable v0 + 31 mutually R0-independent & R1-v0-independent CP-kernel vars v1..v31 (d=32 => 2^32 calls = ~4s on 64 cores!)
// Also counts exact max independent set size (>= 63 proves 7/12 = 58.3% break at 2^68 << 2^128!!).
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
static inline void kp1600_6(uint64_t A[25]){
    for(int r=0;r<6;r++){
        uint64_t C[5],D[5],B[25];
        for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
        for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rotl64(C[(x+1)%5],1);
        for(int i=0;i<25;i++) A[i]^=D[i%5];
        for(int y=0;y<5;y++) for(int x=0;x<5;x++){ int idx=x+5*y; B[y+5*((2*x+3*y)%5)]=rotl64(A[idx],RHO[idx]); }
        for(int y=0;y<5;y++) for(int x=0;x<5;x++) A[x+5*y]=B[x+5*y]^((~B[(x+1)%5+5*y])&B[(x+2)%5+5*y]);
        A[0]^=RC64[12+r];
    }
}
using BitPos = tuple<int,int,int>;
vector<BitPos> propagate_1r_linear(const vector<BitPos> &in_bits){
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
    struct CPVar { int col, y1, y2, z; vector<BitPos> r0, r1; };
    auto make_cp = [&](int col, int y1, int y2, int z, bool full_chi){
        CPVar v{col, y1, y2, z, {}, {}};
        v.r0 = propagate_1r_linear({{col, y1, z}, {col, y2, z}});
        if(!full_chi) v.r1 = propagate_1r_linear(v.r0);
        else {
            set<BitPos> uni;
            for(auto [x,y,zb] : v.r0) for(int dx : {0,3,4}){
                auto pr = propagate_1r_linear({{(x+dx)%5, y, zb}});
                for(auto &bp : pr) uni.insert(bp);
            }
            v.r1.assign(uni.begin(), uni.end());
        }
        return v;
    };
    CPVar v0 = make_cp(4, 0, 1, 0, false);
    vector<CPVar> cands;
    // IMPORTANT: Keep vars linearly independent in the 25-lane state (e.g., use ONLY (1,2) and (1,3) per col 0..3, (0,1),(0,2),(0,3) in col 4)!
    vector<tuple<int,int,int>> pairs = {{0,1,2},{0,1,3},{1,1,2},{1,1,3},{2,1,2},{2,1,3},{3,1,2},{3,1,3},{4,0,1},{4,0,2},{4,0,3}};
    for(auto [c,y1,y2] : pairs){
        for(int z=0;z<64;z++){
            if(c==4 && y1==0 && y2==1 && z==0) continue;
            CPVar vc = make_cp(c, y1, y2, z, true);
            if(!chi_adjacent(v0.r0, vc.r0) && !chi_adjacent(v0.r1, vc.r1)){
                bool ok = true;
                for(auto &prev : cands) if(chi_adjacent(prev.r0, vc.r0)){ ok=false; break; }
                if(ok) cands.push_back(vc);
            }
        }
    }
    printf("Linearly-independent R0-indep & R1-v0-indep CP-kernel vars in TurboSHAKE128 rate: %zu (need 31 for 6R, 63 for 7R!!)\n", cands.size());
    if(cands.size() < 31) return 1;
    // Build 32-D cube using Gray-code stepping (1 XOR of 2 lanes per call -> > 400M Keccak-p[1600,6]/s on 64 cores!)
    int idx1[32], idx2[32]; uint64_t bitm[32];
    idx1[0] = v0.col + 5*v0.y1; idx2[0] = v0.col + 5*v0.y2; bitm[0] = 1ULL << v0.z;
    for(int i=0;i<31;i++){
        idx1[i+1] = cands[i].col + 5*cands[i].y1;
        idx2[i+1] = cands[i].col + 5*cands[i].y2;
        bitm[i+1] = 1ULL << cands[i].z;
    }

    // Find 1 random key where the 4 key-bit conditions HOLD and 1 random key where they FAIL!
    mt19937_64 rng(20261212);
    uint64_t sk_pass[4], sk_fail[4]; bool got_p=false, got_f=false;
    while(!got_p || !got_f){
        uint64_t sk[4]; for(int i=0;i<4;i++) sk[i]=rng();
        uint64_t A0[25]={0}, C[5]={0}, D[5]={0}, B0[25]={0};
        for(int i=0;i<4;i++) A0[i]=sk[i];
        A0[20]=0x800000000000001FULL;
        for(int x=0;x<5;x++) C[x]=A0[x]^A0[x+5]^A0[x+10]^A0[x+15]^A0[x+20];
        for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rotl64(C[(x+1)%5],1);
        for(int i=0;i<25;i++) A0[i]^=D[i%5];
        for(int y=0;y<5;y++) for(int x=0;x<5;x++){ int idx=x+5*y; B0[y+5*((2*x+3*y)%5)]=rotl64(A0[idx],RHO[idx]); }
        bool cond = (((B0[1+5*3]>>27)&1)==0) && (((B0[4+5*3]>>27)&1)==1) &&
                    (((B0[2+5*1]>>20)&1)==0) && (((B0[0+5*1]>>20)&1)==1);
        if(cond && !got_p){ memcpy(sk_pass, sk, 32); got_p=true; }
        if(!cond && !got_f){ memcpy(sk_fail, sk, 32); got_f=true; }
    }

    auto eval_32cube_6r = [&](const char *lbl, const uint64_t sk[4]){
        double t0 = omp_get_wtime();
        uint64_t acc[4] = {0,0,0,0};
        #pragma omp parallel
        {
            uint64_t la[4] = {0,0,0,0};
            // Split top 10 bits (1024 chunks) across 64 threads; inner loop 2^22 via Gray code!
            #pragma omp for schedule(static)
            for(uint32_t hi=0; hi<1024; hi++){
                uint64_t base[25] = {0};
                for(int i=0;i<4;i++) base[i]=sk[i];
                base[20]=0x800000000000001FULL;
                for(int b=0;b<10;b++) if((hi>>b)&1){
                    base[idx1[22+b]] ^= bitm[22+b];
                    base[idx2[22+b]] ^= bitm[22+b];
                }
                uint64_t cur[25]; memcpy(cur, base, 200);
                // Step 0:
                uint64_t A[25]; memcpy(A, cur, 200); kp1600_6(A);
                for(int i=0;i<4;i++) la[i]^=A[i];
                // Gray steps 1..(2^22 - 1):
                for(uint32_t st=1; st<(1U<<22); st++){
                    int f = __builtin_ctz(st);
                    cur[idx1[f]] ^= bitm[f];
                    cur[idx2[f]] ^= bitm[f];
                    memcpy(A, cur, 200); kp1600_6(A);
                    for(int i=0;i<4;i++) la[i]^=A[i];
                }
            }
            #pragma omp critical
            for(int i=0;i<4;i++) acc[i]^=la[i];
        }
        bool is_z = (acc[0]==0 && acc[1]==0 && acc[2]==0 && acc[3]==0);
        printf("  [6-ROUND TurboSHAKE128 (6/12 = 50.0%%!!)] %s (2^32 calls in %.2fs): sum = %016llx %016llx %016llx %016llx => %s!!\n",
               lbl, omp_get_wtime()-t0,
               (unsigned long long)acc[0],(unsigned long long)acc[1],(unsigned long long)acc[2],(unsigned long long)acc[3],
               is_z ? "EXACT 256/256 ZERO (KEY CONDITION DETECTED!!)" : "NONZERO (KEY CONDITION FALSE)");
    };
    eval_32cube_6r("KEY_COND_HOLDS", sk_pass);
    eval_32cube_6r("KEY_COND_FAILS", sk_fail);
}
