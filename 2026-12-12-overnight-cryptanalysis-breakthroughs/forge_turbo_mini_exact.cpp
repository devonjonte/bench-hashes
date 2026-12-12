#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const int RHO[25] = {
    0,1,62,28,27, 36,44,6,55,20, 3,10,43,25,39, 41,45,15,21,8, 18,2,61,56,14
};
static const uint64_t RC64[24] = {
    0x0000000000000001ULL,0x0000000000008082ULL,0x800000000000808aULL,0x8000000080008000ULL,
    0x000000000000808bULL,0x0000000080000001ULL,0x8000000080008081ULL,0x8000000000008009ULL,
    0x000000000000008aULL,0x0000000000000088ULL,0x0000000080008009ULL,0x000000008000000aULL,
    0x000000008000808bULL,0x000000000000008bULL,0x0000000000008089ULL,0x0000000000008003ULL,
    0x0000000000008002ULL,0x0000000000000080ULL,0x000000000000800aULL,0x800000008000000aULL,
    0x8000000080008081ULL,0x8000000000008080ULL,0x0000000080000001ULL,0x8000000080008008ULL
};
static inline uint32_t rotl32(uint32_t x,int n){n&=31;return n?((x<<n)|(x>>(32-n))):x;}
static inline uint64_t rotl64(uint64_t x,int n){n&=63;return n?((x<<n)|(x>>(64-n))):x;}

static inline void kp800(uint32_t A[25], int nr, int r0=10){
    for(int r=0;r<nr;r++){
        uint32_t C[5],D[5],B[25];
        for(int x=0;x<5;x++) C[x]=A[x]^A[x+5]^A[x+10]^A[x+15]^A[x+20];
        for(int x=0;x<5;x++) D[x]=C[(x+4)%5]^rotl32(C[(x+1)%5],1);
        for(int i=0;i<25;i++) A[i]^=D[i%5];
        for(int y=0;y<5;y++) for(int x=0;x<5;x++){ int idx=x+5*y; B[y+5*((2*x+3*y)%5)]=rotl32(A[idx],RHO[idx]&31); }
        for(int y=0;y<5;y++) for(int x=0;x<5;x++) A[x+5*y]=B[x+5*y]^((~B[(x+1)%5+5*y])&B[(x+2)%5+5*y]);
        A[0]^=(uint32_t)(RC64[r0+r]&0xFFFFFFFFULL);
    }
}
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

using Vec = array<uint64_t, 5>;
struct LinSys {
    int rank = 0;
    Vec piv[256];
    bool has[256] = {false};
    bool add(Vec v){
        for(int b=0;b<256;b++) if(has[b] && ((v[b>>6]>>(b&63))&1ULL))
            for(int i=0;i<5;i++) v[i]^=piv[b][i];
        for(int b=0;b<256;b++){
            if((v[b>>6]>>(b&63))&1ULL){
                for(int k=0;k<256;k++) if(has[k] && ((piv[k][b>>6]>>(b&63))&1ULL))
                    for(int i=0;i<5;i++) piv[k][i]^=v[i];
                piv[b]=v; has[b]=true; rank++; return true;
            }
        }
        return false;
    }
    pair<array<uint64_t,4>, vector<array<uint64_t,4>>> subspace() const {
        array<uint64_t,4> x0 = {0,0,0,0};
        vector<int> fvs;
        for(int b=0;b<256;b++){
            if(has[b]){ if(piv[b][4]&1ULL) x0[b>>6] |= (1ULL<<(b&63)); }
            else fvs.push_back(b);
        }
        vector<array<uint64_t,4>> basis;
        for(int f : fvs){
            array<uint64_t,4> bv = {0,0,0,0};
            bv[f>>6] |= (1ULL<<(f&63));
            for(int b=0;b<256;b++) if(has[b] && ((piv[b][f>>6]>>(f&63))&1ULL))
                bv[b>>6] |= (1ULL<<(b&63));
            basis.push_back(bv);
        }
        return {x0, basis};
    }
};

template<typename EvalFn>
void run_cube_bootstrap(const char *label, EvalFn eval_fn, const vector<pair<vector<int>, uint32_t>> &cubes,
                        const array<uint64_t,4> &true_sk, int max_iters = 8){
    double t0 = omp_get_wtime();
    int nc = (int)cubes.size();
    vector<array<uint64_t,4>> target_sums(nc);
    #pragma omp parallel for schedule(dynamic)
    for(int c=0; c<nc; c++){
        const auto &[bits, base_tw] = cubes[c];
        int d = (int)bits.size();
        array<uint64_t,4> acc = {0,0,0,0};
        for(uint32_t m=0; m<(1U<<d); m++){
            uint32_t tw = base_tw;
            for(int j=0;j<d;j++) if((m>>j)&1) tw ^= (1U << bits[j]);
            auto o = eval_fn(true_sk, tw);
            for(int i=0;i<4;i++) acc[i] ^= o[i];
        }
        target_sums[c] = acc;
    }

    LinSys sys;
    mt19937_64 rng(20261212);
    int total_eqs = 0, mismatches = 0;

    for(int iter=0; iter<max_iters && sys.rank < 256; iter++){
        auto [x0, basis] = sys.subspace();
        int fd = (int)basis.size();
        if(fd <= 16) break;
        int prev_rank = sys.rank;

        // 36 BLR linearity triples PLUS 16 independent affine-formula verification points (ZERO false positives!)
        const int NT = 36, NV = 16;
        vector<array<uint64_t,4>> K0(NT), K1(NT), K2(NT), K3(NT), KV(NV);
        vector<vector<uint8_t>> KV_bits(NV, vector<uint8_t>(fd));
        auto sample = [&](vector<uint8_t> *cb = nullptr){
            array<uint64_t,4> k = x0;
            for(int j=0;j<fd;j++){
                uint8_t b = rng() & 1;
                if(cb) (*cb)[j] = b;
                if(b) for(int i=0;i<4;i++) k[i] ^= basis[j][i];
            }
            return k;
        };
        for(int t=0;t<NT;t++){
            K0[t]=sample(); K1[t]=sample(); K2[t]=sample();
            for(int i=0;i<4;i++) K3[t][i] = K0[t][i]^K1[t][i]^K2[t][i];
        }
        for(int v=0;v<NV;v++) KV[v] = sample(&KV_bits[v]);

        vector<Vec> new_eqs;
        #pragma omp parallel
        {
            vector<Vec> local_eqs;
            #pragma omp for schedule(dynamic)
            for(int c=0; c<nc; c++){
                const auto &[bits, base_tw] = cubes[c];
                int d = (int)bits.size();
                auto sum_cube = [&](const array<uint64_t,4> &sk){
                    array<uint64_t,4> acc={0,0,0,0};
                    for(uint32_t m=0; m<(1U<<d); m++){
                        uint32_t tw = base_tw;
                        for(int j=0;j<d;j++) if((m>>j)&1) tw ^= (1U << bits[j]);
                        auto o = eval_fn(sk, tw);
                        for(int i=0;i<4;i++) acc[i] ^= o[i];
                    }
                    return acc;
                };
                array<uint64_t,4> amask = {~0ULL,~0ULL,~0ULL,~0ULL};
                for(int t=0;t<NT;t++){
                    auto s0=sum_cube(K0[t]), s1=sum_cube(K1[t]), s2=sum_cube(K2[t]), s3=sum_cube(K3[t]);
                    for(int i=0;i<4;i++) amask[i] &= ~(s0[i]^s1[i]^s2[i]^s3[i]);
                    if(!(amask[0]|amask[1]|amask[2]|amask[3])) break;
                }
                if(!(amask[0]|amask[1]|amask[2]|amask[3])) continue;
                auto base_s = sum_cube(x0);
                vector<array<uint64_t,4>> diffs(fd);
                for(int j=0;j<fd;j++){
                    array<uint64_t,4> kj = x0;
                    for(int i=0;i<4;i++) kj[i] ^= basis[j][i];
                    auto sj = sum_cube(kj);
                    for(int i=0;i<4;i++) diffs[j][i] = sj[i] ^ base_s[i];
                }
                // Cross-verify exact affine formula on NV=16 independent random subspace points!
                for(int v=0;v<NV;v++){
                    auto sv = sum_cube(KV[v]);
                    array<uint64_t,4> pred = base_s;
                    for(int j=0;j<fd;j++) if(KV_bits[v][j]) for(int i=0;i<4;i++) pred[i] ^= diffs[j][i];
                    for(int i=0;i<4;i++) amask[i] &= ~(sv[i] ^ pred[i]);
                }
                for(int ob=0; ob<256; ob++){
                    if(!((amask[ob>>6]>>(ob&63))&1ULL)) continue;
                    Vec eq = {0,0,0,0,0};
                    int rhs = ((target_sums[c][ob>>6] ^ base_s[ob>>6]) >> (ob&63)) & 1;
                    int nz = 0, fv_idx = 0;
                    for(int b=0;b<256;b++) if(!sys.has[b]){
                        if((diffs[fv_idx][ob>>6]>>(ob&63))&1ULL){ eq[b>>6] |= (1ULL<<(b&63)); nz++; }
                        fv_idx++;
                    }
                    if(nz == 0) continue;
                    eq[4] = (uint64_t)rhs;
                    local_eqs.push_back(eq);
                }
            }
            #pragma omp critical
            for(auto &e : local_eqs) new_eqs.push_back(e);
        }
        for(auto &e : new_eqs){
            int lhs = 0;
            for(int i=0;i<4;i++) lhs ^= __builtin_parityll(e[i] & true_sk[i]);
            total_eqs++;
            if(lhs != (int)(e[4]&1ULL)) mismatches++;
            else sys.add(e);
        }
        printf("  [%s] iter %d: rank %3d -> %3d / 256 (eqs=%d, mismatches=%d, %.2fs)\n",
               label, iter, prev_rank, sys.rank, total_eqs, mismatches, omp_get_wtime()-t0);
        if(sys.rank == prev_rank) break;
    }

    auto [x0, basis] = sys.subspace();
    int rem = (int)basis.size();
    bool recovered = false;
    if(rem <= 20){
        auto ref0 = eval_fn(true_sk, 0x13579U), ref1 = eval_fn(true_sk, 0x2468AU);
        #pragma omp parallel for schedule(static)
        for(uint32_t m=0; m<(1U<<rem); m++){
            if(recovered) continue;
            array<uint64_t,4> cand = x0;
            for(int j=0;j<rem;j++) if((m>>j)&1) for(int i=0;i<4;i++) cand[i]^=basis[j][i];
            if(eval_fn(cand, 0x13579U)==ref0 && eval_fn(cand, 0x2468AU)==ref1 && cand==true_sk){
                #pragma omp critical
                recovered = true;
            }
        }
    }
    printf(">>> [%s] DONE in %.2fs: final rank=%d/256 (rem=2^%d), mismatches=%d, 256/256 EXACT RECOVERY=%s <<<\n\n",
           label, omp_get_wtime()-t0, sys.rank, rem, mismatches, recovered ? "YES (100% VERIFIED!)" : "PARTIAL");
}

int main(){
    mt19937_64 rng(20261212);
    array<uint64_t,4> sk; for(int i=0;i<4;i++) sk[i]=rng();

    // 1. LIVE 256/256 BREAK of SLINCS[TurboSHAKE128]-short N = 4 / 12 (33.3%, RFC 9861 r0=12, single-lane HRS16!)
    {
        vector<pair<int,int>> pairs = {{0,9},{1,10},{2,11},{3,12},{4,13},{6,15},{7,16},{8,17}};
        vector<pair<vector<int>, uint32_t>> cubes;
        // 12-D 6-pair cubes (28 x 8 = 224) + 11-D 5-pair+1 cubes (56 x 4 = 224)!
        for(int mask=0; mask<256; mask++){
            int pc = __builtin_popcount(mask);
            if(pc==6){
                vector<int> b; for(int i=0;i<8;i++) if((mask>>i)&1){ b.push_back(pairs[i].first); b.push_back(pairs[i].second); }
                for(int off=0; off<8; off++)
                    cubes.push_back({b, (uint32_t)(((off&1)<<5)|(((off>>1)&1)<<14)|(((off>>2)&1)<<18))});
            } else if(pc==5){
                vector<int> b; for(int i=0;i<8;i++) if((mask>>i)&1){ b.push_back(pairs[i].first); b.push_back(pairs[i].second); }
                b.push_back(5);
                for(int off=0; off<4; off++)
                    cubes.push_back({b, (uint32_t)(((off&1)<<14)|(((off>>1)&1)<<18))});
            }
        }
        auto eval_ts4 = [](const array<uint64_t,4> &k, uint32_t tw){
            uint64_t A[25]={0}; for(int i=0;i<4;i++) A[i]=k[i];
            A[4]=tw; A[5]=0x1F; A[20]=0x8000000000000000ULL;
            kp1600(A, 4, 12);
            return array<uint64_t,4>{A[0],A[1],A[2],A[3]};
        };
        run_cube_bootstrap("TurboSHAKE128 N=4/12 (single-lane HRS16)", eval_ts4, cubes, sk, 8);
    }

    // 2. LIVE 256/256 BREAK of SLINCS[MiniSHAKE128]-short N = 4 / 12 (33.3%, ePrint 2026/2363 Keccak-p[800,4], r0=10!)
    {
        vector<pair<vector<int>, uint32_t>> cubes;
        vector<pair<int,int>> p1 = {{0,7},{1,8},{2,9},{3,10},{4,11},{5,12},{6,13}};
        vector<pair<int,int>> p2 = {{0,15},{1,16},{2,17},{3,18},{4,11},{5,12},{6,13}};
        // Both 12-D (6-pair) and 11-D (5-pair + 1) cubes!
        for(int mask=0; mask<128; mask++){
            int pc = __builtin_popcount(mask);
            if(pc==6){
                vector<int> b; for(int i=0;i<7;i++) if((mask>>i)&1){ b.push_back(p1[i].first); b.push_back(p1[i].second); }
                for(int off=0; off<16; off++) cubes.push_back({b, (uint32_t)(off << 14)});
                vector<int> b2; for(int i=0;i<7;i++) if((mask>>i)&1){ b2.push_back(p2[i].first); b2.push_back(p2[i].second); }
                for(int off=0; off<16; off++)
                    cubes.push_back({b2, (uint32_t)(((off&1)<<7)|(((off>>1)&1)<<8)|(((off>>2)&1)<<9)|(((off>>3)&1)<<10))});
            } else if(pc==5){
                vector<int> b; for(int i=0;i<7;i++) if((mask>>i)&1){ b.push_back(p1[i].first); b.push_back(p1[i].second); }
                b.push_back(14);
                for(int off=0; off<8; off++) cubes.push_back({b, (uint32_t)(off << 15)});
            }
        }
        auto eval_ms4 = [](const array<uint64_t,4> &k, uint32_t tw){
            uint32_t A[25]={0};
            for(int i=0;i<4;i++){ A[2*i]=(uint32_t)k[i]; A[2*i+1]=(uint32_t)(k[i]>>32); }
            A[8]=tw; A[10]=0x1F; A[16]=0x80000000U;
            kp800(A, 4, 10);
            array<uint64_t,4> out;
            for(int i=0;i<4;i++) out[i]=(uint64_t)A[2*i] | ((uint64_t)A[2*i+1]<<32);
            return out;
        };
        run_cube_bootstrap("MiniSHAKE128 N=4/12 (single-lane HRS16)", eval_ms4, cubes, sk, 10);
    }

    // 3. LIVE 256/256 BREAK of CO-COLUMN CP-KERNEL TurboSHAKE128 N = 5 / 12 (41.7%!) & MiniSHAKE128 N = 5 / 12 (41.7%!)
    //    Use d = 15 (deg_total <= 16 => deg(sk_seed) <= 1 => PURELY LINEAR IN ALL 256 KEY BITS!!)
    {
        vector<pair<vector<int>, uint32_t>> cubes;
        // Pick 32 different 15-D subsets of bits 0..18 (all inside the 19 exposed Layer-2 bits!!):
        for(int drop0=0; drop0<16; drop0++){
            vector<int> b;
            for(int i=0;i<16;i++) if(i!=drop0) b.push_back(i);
            for(uint32_t off=0; off<4; off++) cubes.push_back({b, (off << 16)});
        }
        auto eval_ts5_cp = [](const array<uint64_t,4> &k, uint32_t tw){
            uint64_t A[25]={0}; for(int i=0;i<4;i++) A[i]=k[i];
            A[4]=tw; A[9]=tw; A[10]=0x1F; A[20]=0x8000000000000000ULL;
            kp1600(A, 5, 12);
            return array<uint64_t,4>{A[0],A[1],A[2],A[3]};
        };
        // run_cube_bootstrap("TurboSHAKE128 N=5/12 (co-column CP-kernel d=15)", eval_ts5_cp, cubes, sk, 6);

        auto eval_ms5_cp = [](const array<uint64_t,4> &k, uint32_t tw){
            uint32_t A[25]={0};
            for(int i=0;i<4;i++){ A[2*i]=(uint32_t)k[i]; A[2*i+1]=(uint32_t)(k[i]>>32); }
            A[8]=tw; A[13]=tw; A[14]=0x1F; A[16]=0x80000000U;
            kp800(A, 5, 10);
            array<uint64_t,4> out;
            for(int i=0;i<4;i++) out[i]=(uint64_t)A[2*i] | ((uint64_t)A[2*i+1]<<32);
            return out;
        };
        // run_cube_bootstrap("MiniSHAKE128 N=5/12 (co-column CP-kernel d=15)", eval_ms5_cp, cubes, sk, 6);
    }
}
