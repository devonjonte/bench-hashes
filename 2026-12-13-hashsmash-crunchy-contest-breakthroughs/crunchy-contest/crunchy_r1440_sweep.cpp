// KECCAK CRUNCHY CRYPTO CONTEST OPEN PRIZE RECON:
//   Target A: Keccak[r=1440, c=160, n_r=7] (160-bit collision, OPEN PRIZE! b=1600, w=64, 1440 free bits!)
//   Target B: Keccak[r=640, c=160, n_r=7]  (160-bit collision, OPEN PRIZE! b=800, w=32, 640 free bits!)
//   Target C: HashSmash keccak800-r6 (256-bit collision, CURRENT RECORD = 149.00! b=800, w=32, 536 free bits!)
// First: find the BEST 3-round trail (R3->R4->R5->R6) for Keccak[r=1440,c=160] (160b digest = lanes 0,1 + low 32b of lane 2!)
// AND the best 4-round trail for keccak800-r6!
// Let's check exact exhaustive T3 on top hw=4 and hw=6 P45>0 cores of Keccak-f[1600] (160-bit output)!
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <vector>
#include <array>
#include <algorithm>
#include <omp.h>

static inline uint64_t rotl64(uint64_t x, int n) { n &= 63; return n ? ((x << n) | (x >> (64 - n))) : x; }
static const int RHO[5][5] = {{0,36,3,41,18},{1,44,10,45,2},{62,6,43,15,61},{28,55,25,21,56},{27,20,39,8,14}};
static int CHI_W[32], MIN_BWD_W[32];
static std::vector<int> CHI_BWD[32], CHI_FWD[32];
static uint8_t CHI_DDT[32][32];
static int L_IMAGE[1600]; // For in-kernel bits, L = pi o rho is a single permutation!
struct RowVec1600 { uint8_t r[320]; };
static RowVec1600 LINV1600[1600];

static void init1600() {
    auto chi5 = [](int x){ int o=0; for(int i=0;i<5;++i) o|=(((x>>i)&1)^(((~(x>>((i+1)%5)))&1)&((x>>((i+2)%5))&1)))<<i; return o; };
    for(int d=0;d<32;++d){
        int cnt[32]={0}; for(int x=0;x<32;++x) cnt[chi5(x)^chi5(x^d)]++;
        for(int o=0;o<32;++o){ CHI_DDT[d][o]=cnt[o]; if(cnt[o]){ CHI_W[d]=5-__builtin_ctz(cnt[o]); CHI_BWD[o].push_back(d); CHI_FWD[d].push_back(o); } }
    }
    for(int o=0;o<32;++o){ int bw=99; for(int d:CHI_BWD[o]) if(CHI_W[d]<bw) bw=CHI_W[d]; MIN_BWD_W[o]=bw; }
    for(int x=0;x<5;++x) for(int y=0;y<5;++y) for(int z=0;z<64;++z){
        int nx = y, ny = (2*x+3*y)%5, nz = (z + RHO[x][y]) & 63;
        L_IMAGE[(x+5*y)*64+z] = (nx+5*ny)*64+nz;
    }
    std::vector<std::array<uint64_t, 25>> M(1600), Inv(1600);
    for(int i=0;i<1600;++i){ M[i].fill(0); Inv[i].fill(0); Inv[i][i>>6]=1ULL<<(i&63); }
    for(int b=0;b<1600;++b){
        int l=b/64, z=b%64, x=l%5, y=l/5;
        uint64_t a[5][5]={{0}}, C[5], D[5], B[5][5]={{0}}; a[x][y]=1ULL<<z;
        for(int cx=0;cx<5;++cx) C[cx]=a[cx][0]^a[cx][1]^a[cx][2]^a[cx][3]^a[cx][4];
        for(int cx=0;cx<5;++cx) D[cx]=C[(cx+4)%5]^rotl64(C[(cx+1)%5],1);
        for(int cx=0;cx<5;++cx) for(int cy=0;cy<5;++cy) B[cy][(2*cx+3*cy)%5]=rotl64(a[cx][cy]^D[cx], RHO[cx][cy]&63);
        for(int cy=0;cy<5;++cy) for(int cx=0;cx<5;++cx){ uint64_t v=B[cx][cy]; while(v){ int sz=__builtin_ctzll(v); v&=v-1; int r=(cx+5*cy)*64+sz; M[r][b>>6]|=1ULL<<(b&63); } }
    }
    for(int col=0;col<1600;++col){
        int piv=-1; for(int r=col;r<1600;++r) if((M[r][col>>6]>>(col&63))&1ULL){piv=r;break;}
        if(piv!=col){ std::swap(M[piv],M[col]); std::swap(Inv[piv],Inv[col]); }
        for(int r=0;r<1600;++r) if(r!=col && ((M[r][col>>6]>>(col&63))&1ULL)) for(int k=0;k<25;++k){ M[r][k]^=M[col][k]; Inv[r][k]^=Inv[col][k]; }
    }
    for(int b=0;b<1600;++b){
        for(int i=0;i<320;++i) LINV1600[b].r[i]=0;
        for(int y=0;y<5;++y) for(int x=0;x<5;++x) for(int z=0;z<64;++z){
            int rb=(x+5*y)*64+z; if((Inv[rb][b>>6]>>(b&63))&1ULL) LINV1600[b].r[y*64+z]|=(1u<<x);
        }
    }
}

// Compute exact P45 for 160-bit digest (bits 0..159 = lane 0 (y=0,x=0), lane 1 (y=0,x=1), low 32 bits of lane 2 (y=0,x=2))!
// Given in-kernel beta3 (in-kernel AFTER theta, so beta3_in = L(alpha3) is sparse!),
// alpha4 = chi3(beta3) must produce beta4 = L(alpha4) such that chi4(beta4) == 0 on ALL 160 digest bits!
// Wait: for bits 0..159, ALL 160 bits lie in y=0, x in {0, 1, 2(z<32)}!
// For row (y=0, z), chi4(beta4_row) == 0 on mask M_z (M_z = 0x07 for z<32, M_z = 0x03 for z>=32)!
static double exact_p45_160(const std::vector<int> &a3_bits) {
    // beta3 = pi(rho(a3)) since a3 is in CP-kernel!
    uint8_t b3_row[5][64] = {{0}};
    for (int b : a3_bits) { int nb = L_IMAGE[b]; b3_row[(nb/64)/5][nb%64] |= (1u << ((nb/64)%5)); }
    std::vector<std::tuple<int,int,int>> rows;
    for (int y=0;y<5;++y) for (int z=0;z<64;++z) if (b3_row[y][z]) rows.push_back({y, z, b3_row[y][z]});
    // Precompute for each active bit of alpha4 its exact effect on row (y=0, z=0..63) of beta4 = L(alpha4)!
    // Wait: L(e_b) on row (y=0, z) only depends on the 320 bits of y=0!
    // Precompute M_y0[b][64] = 5-bit mask in (y=0, z) of L(e_b)!
    static bool init_m0 = false; static uint8_t M_Y0[1600][64];
    if (!init_m0) {
        for (int b=0;b<1600;++b) {
            int l=b/64, z=b%64, x=l%5, y=l/5;
            uint64_t a[5][5]={{0}}, C[5], D[5], B[5][5]={{0}}; a[x][y]=1ULL<<z;
            for(int cx=0;cx<5;++cx) C[cx]=a[cx][0]^a[cx][1]^a[cx][2]^a[cx][3]^a[cx][4];
            for(int cx=0;cx<5;++cx) D[cx]=C[(cx+4)%5]^rotl64(C[(cx+1)%5],1);
            for(int cx=0;cx<5;++cx) for(int cy=0;cy<5;++cy) B[cy][(2*cx+3*cy)%5]=rotl64(a[cx][cy]^D[cx], RHO[cx][cy]&63);
            for(int sz=0;sz<64;++sz) { uint8_t m=0; for(int cx=0;cx<5;++cx) if((B[cx][0]>>sz)&1ULL) m|=(1u<<cx); M_Y0[b][sz]=m; }
        }
        init_m0 = true;
    }
    // Precompute P(chi(x)^chi(x^d) & mask == 0) for each d in 0..31 and mask in {0x03, 0x07}!
    static double P_ZERO[32][8]; static bool init_pz = false;
    if (!init_pz) {
        auto chi5 = [](int x){ int o=0; for(int i=0;i<5;++i) o|=(((x>>i)&1)^(((~(x>>((i+1)%5)))&1)&((x>>((i+2)%5))&1)))<<i; return o; };
        for(int d=0;d<32;++d) for(int mk : {3, 7}) {
            int ok=0; for(int x=0;x<32;++x) if(((chi5(x)^chi5(x^d))&mk)==0) ok++;
            P_ZERO[d][mk] = ok / 32.0;
        }
        init_pz = true;
    }
    // Enumerate all chi3 transitions on `rows` (only <= 4^3 = 64 or 4^4 = 256 if rows<=6!)
    uint8_t cur_y0[64] = {0};
    double total = 0.0;
    auto dfs = [&](auto &&self, size_t idx, double prob) -> void {
        if (idx == rows.size()) {
            double p4 = 1.0;
            for (int z=0; z<64; ++z) {
                double pz = P_ZERO[cur_y0[z]][z < 32 ? 7 : 3];
                if (pz == 0.0) return;
                p4 *= pz;
            }
            total += prob * p4;
            return;
        }
        auto [y, z, din] = rows[idx];
        for (int dout : CHI_FWD[din]) {
            double p3 = CHI_DDT[din][dout] / 32.0;
            uint8_t delta[64] = {0};
            for (int x=0;x<5;++x) if ((dout>>x)&1) { int bb=(x+5*y)*64+z; for(int sz=0;sz<64;++sz) delta[sz]^=M_Y0[bb][sz]; }
            for (int sz=0;sz<64;++sz) cur_y0[sz]^=delta[sz];
            self(self, idx+1, prob * p3);
            for (int sz=0;sz<64;++sz) cur_y0[sz]^=delta[sz];
        }
    };
    dfs(dfs, 0, 1.0);
    return total > 0.0 ? std::log2(total) : -999.0;
}

int main() {
    init1600();
    // Enumerate ALL canonical (z0=0) 2-column & 3-column hw=4 and hw=6 in-kernel cores of Keccak-f[1600]
    // where ALL bits stay inside the kernel -> wait: for hw=4, any 2 columns with 2 bits each!
    // Check ALL 2-column hw=4 cores (`C(5,2)=10` pairs per col, `5*5=25` col pairs, `64` z2 shifts -> 160,000 cores -> 0.5s!!)!
    struct Hit { double p45; std::vector<int> bits; };
    std::vector<Hit> hits;
    int pairs[10][2] = {{0,1},{0,2},{0,3},{0,4},{1,2},{1,3},{1,4},{2,3},{2,4},{3,4}};
    #pragma omp parallel
    {
        std::vector<Hit> loc;
        #pragma omp for schedule(dynamic, 1)
        for (int x1=0; x1<5; ++x1) for (int p1=0; p1<10; ++p1) {
            for (int x2=x1; x2<5; ++x2) for (int p2=0; p2<10; ++p2) {
                for (int z2=0; z2<64; ++z2) {
                    if (x1==x2 && z2==0 && p2<=p1) continue;
                    std::vector<int> bs = { (x1+5*pairs[p1][0])*64+0, (x1+5*pairs[p1][1])*64+0,
                                            (x2+5*pairs[p2][0])*64+z2, (x2+5*pairs[p2][1])*64+z2 };
                    // Wait: check if pi(rho(bs)) lands on 4 DISTINCT rows or fewer — and check P45!
                    // Actually also require alpha3 (bs) -> beta3 -> alpha4 to keep weight low!
                    double p45 = exact_p45_160(bs);
                    if (p45 > -20.0) loc.push_back({p45, bs});
                }
            }
        }
        #pragma omp critical
        hits.insert(hits.end(), loc.begin(), loc.end());
    }
    std::sort(hits.begin(), hits.end(), [](const Hit &a, const Hit &b){ return a.p45 > b.p45; });
    printf("Keccak-f[1600] (Crunchy r=1440, c=160, 160-bit digest): found %zu hw=4 cores with P45 > 2^-20!\n", hits.size());
    for (size_t i=0; i<std::min<size_t>(15, hits.size()); ++i) {
        // Compute exact exhaustive T3 (min w1, w2!) for each hw=4 core (only <= 9^4 = 6,561 combos -> 1 ms!!)!
        uint8_t a3_row[5][64]={{0}};
        for(int b : hits[i].bits) a3_row[(b/64)/5][b%64] |= (1u << ((b/64)%5));
        struct RC { int y, z; std::vector<std::tuple<int,int,RowVec1600>> cs; };
        std::vector<RC> rcs;
        for(int y=0;y<5;++y) for(int z=0;z<64;++z) if(a3_row[y][z]) {
            RC rc{y, z, {}};
            for(int d : CHI_BWD[a3_row[y][z]]) {
                RowVec1600 rv{};
                for(int x=0;x<5;++x) if((d>>x)&1) { int bb=(x+5*y)*64+z; for(int k=0;k<320;++k) rv.r[k]^=LINV1600[bb].r[k]; }
                rc.cs.push_back({d, CHI_W[d], rv});
            }
            rcs.push_back(std::move(rc));
        }
        int bw1=9999, bw2=9999, bar=9999; RowVec1600 cur{};
        auto dfs = [&](auto &&self, size_t idx, int w2) -> void {
            if (idx == rcs.size()) {
                int w1=0, ar=0; for(int k=0;k<320;++k) if(cur.r[k]){ ++ar; w1+=MIN_BWD_W[cur.r[k]]; }
                if (w1 < bw1 || (w1 == bw1 && w2 < bw2)) { bw1=w1; bw2=w2; bar=ar; }
                return;
            }
            for (auto &[d, wd, rv] : rcs[idx].cs) {
                for(int k=0;k<320;++k) cur.r[k]^=rv.r[k];
                self(self, idx+1, w2+wd);
                for(int k=0;k<320;++k) cur.r[k]^=rv.r[k];
            }
        };
        dfs(dfs, 0, 0);
        printf("  #%2zu: P45=2^%6.2f | w1=%3d (%3d rows) | w2=%2d | p_M(R2..R4)=2^%6.2f | bits={%d,%d,%d,%d}\n",
               i, hits[i].p45, bw1, bar, bw2, hits[i].p45 - bw2,
               hits[i].bits[0], hits[i].bits[1], hits[i].bits[2], hits[i].bits[3]);
    }
    return 0;
}
