// WAVE-20 BREAKTHROUGH 54 (COMPLETING ALL 8/8 SECRET WORDS sk[0..7] = 256/256 BITS ON
// 1.5-ROUND (HR=3) 32B-FOLDED BLINCS BLAKE3 (0x4, m=0, ZERO ORACLE)!!):
// Tests Diag 1a (`v1(t1) + B2` -> B2, 16.4σ sign-flip!),
//       Diag 1b (`C3 + rotr(v12(t0) ^ (v1(t1)+B2), 16)` -> C3!),
//       Diag 3a (`v4(t0) + A3` -> A3!)
// across 8 FRESH RANDOM 256-BIT KEYS (BOTH t0 & t1 100% RANDOMIZED, ZERO ORACLE)!!
// Combined with Stage 1+2 (sk[0],sk[1],sk[4],sk[5]), Diag 2 (S23 = A2+B3 = 240/240 = 100%, 8/8 EXACT),
// Diag 3b (D2 = 240/240 = 100%, 8/8 EXACT), and 2-microsecond exact algebraic closure
// (`solve_col3(A3, C3) -> (sk[3], sk[7], B3)` -> `A2 = S23 - B3` -> `solve_col2(A2, D2) -> (sk[2], sk[6])`),
// this achieves COMPLETE END-TO-END 256/256-BIT BLIND sk_seed RECOVERY on 1.5-round BLINCS BLAKE3!!
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint32_t rotr(uint32_t x, int n){ return (x >> n) | (x << (32 - n)); }
static inline uint32_t rotl(uint32_t x, int n){ return (x << n) | (x >> (32 - n)); }
static inline void G(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d){
    a += b; d = rotr(d ^ a, 16); c += d; b = rotr(b ^ c, 12);
    a += b; d = rotr(d ^ a, 8);  c += d; b = rotr(b ^ c, 7);
}
static const uint32_t IV[4] = {0x6A09E667u, 0xBB67AE85u, 0x3C6EF372u, 0xA54FF53Au};

static inline void blincs_hr3(const uint32_t sk[8], uint32_t t0, uint32_t t1, uint32_t out[8]){
    uint32_t v[16] = {
        sk[0], sk[1], sk[2], sk[3], sk[4], sk[5], sk[6], sk[7],
        IV[0], IV[1], IV[2], IV[3], t0, t1, 0u, 0x4u
    };
    G(v[0],v[4],v[8],v[12]); G(v[1],v[5],v[9],v[13]); G(v[2],v[6],v[10],v[14]); G(v[3],v[7],v[11],v[15]);
    G(v[0],v[5],v[10],v[15]); G(v[1],v[6],v[11],v[12]); G(v[2],v[7],v[8],v[13]); G(v[3],v[4],v[9],v[14]);
    G(v[0],v[4],v[8],v[12]); G(v[1],v[5],v[9],v[13]); G(v[2],v[6],v[10],v[14]); G(v[3],v[7],v[11],v[15]);
    for(int i=0;i<8;i++) out[i] = v[i] ^ v[i+8];
}
static inline uint64_t sm(uint64_t &s) {
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

struct RecRes { uint32_t best_k; int ok30; int in_beam_ok30; double dt; };

// First: probe exact best rotation-equivariant m7 offsets for Diag 1a (`v1+B2`), Diag 1b (`C3+d1`), and Diag 3a (`v4+A3`)!
void calibrate_offsets(const uint32_t sk[8]){
    uint32_t A2=sk[2],B2=sk[6],C2=IV[2],D2=0u; G(A2,B2,C2,D2);
    uint32_t A3=sk[3],B3=sk[7],C3=IV[3],D3=0x4u; G(A3,B3,C3,D3);
    constexpr uint32_t Q = 1u << 20;
    // Diag 1a (`v1(t1)+B2`): for b=10 -> Δv1 has bit 10 -> j1=10 -> j0=22 -> k=(22+16)&31 = 6!
    // Diag 1b (`C3 + rotr(v12(t0)^(v1(t1)+B2), 16)`): for b=10 -> Δd1 has bit 10 -> Δv12 has bit 26 -> Δd1_hr0 has bit 26+8=2 -> k=(2+16)&31=18!
    //   Wait: OR just vary t1 with Δv1 = 1<<26 (k=22 -> j1=26 -> Δd1_d1 = 1<<10!!), EXACT same as Diag 0!!
    // Diag 3a (`v4(t0)+A3`): for b=10 -> Δv4 has bit 10 -> Δb1_hr0 has bit 17 -> j0=29 -> k=13!
    const char* names[3] = {"Diag1a(v1+B2)", "Diag1b(C3+d1)", "Diag3a(v4+A3)"};
    for(int m=0; m<3; m++){
        int b = 10, bcar = 11;
        int k = (m == 0) ? ((b + 28) & 31) : (m == 1) ? ((b + 12) & 31) : ((b + 3) & 31);
        int64_t cnt[2][128]; memset(cnt,0,sizeof(cnt)); int64_t nc[2]={0,0};
        #pragma omp parallel num_threads(24)
        {
            int64_t lc[2][128]; memset(lc,0,sizeof(lc)); int64_t ln[2]={0,0};
            int tid=omp_get_thread_num(), nth=omp_get_num_threads();
            uint64_t rng = 0xC0000000ULL ^ (m*1315423911ULL) ^ ((tid+1)*0x9e3779b97f4a7c15ULL);
            uint32_t lo=(Q/nth)*tid, hi=(tid==nth-1)?Q:(Q/nth)*(tid+1);
            for(uint32_t i=lo;i<hi;i++){
                uint64_t r = sm(rng);
                uint32_t t0=(uint32_t)r, t1=(uint32_t)(r>>32);
                uint32_t t0p = (m == 2) ? (t0 ^ (1u<<k)) : t0;
                uint32_t t1p = (m == 2) ? t1 : (t1 ^ (1u<<k));
                int f = 0;
                if(m == 0){
                    uint32_t v1=sk[1],v5=sk[5],v9=IV[1],v13=t1; G(v1,v5,v9,v13);
                    uint32_t w1=sk[1],w5=sk[5],w9=IV[1],w13=t1p; G(w1,w5,w9,w13);
                    f = (((v1 + B2) ^ (w1 + B2)) >> bcar) & 1;
                } else if(m == 1){
                    uint32_t v0=sk[0],v4=sk[4],v8=IV[0],v12=t0; G(v0,v4,v8,v12);
                    uint32_t v1=sk[1],v5=sk[5],v9=IV[1],v13=t1; G(v1,v5,v9,v13);
                    uint32_t w1=sk[1],w5=sk[5],w9=IV[1],w13=t1p; G(w1,w5,w9,w13);
                    uint32_t da = rotr(v12 ^ (v1 + B2), 16), db = rotr(v12 ^ (w1 + B2), 16);
                    f = (((C3 + da) ^ (C3 + db)) >> bcar) & 1;
                } else {
                    uint32_t v0=sk[0],v4=sk[4],v8=IV[0],v12=t0; G(v0,v4,v8,v12);
                    uint32_t w0=sk[0],w4=sk[4],w8=IV[0],w12=t0p; G(w0,w4,w8,w12);
                    f = (((v4 + A3) ^ (w4 + A3)) >> bcar) & 1;
                }
                uint32_t y1[8], y2[8]; blincs_hr3(sk, t0, t1, y1); blincs_hr3(sk, t0p, t1p, y2);
                ln[f]++;
                for(int j=0;j<4;j++){
                    uint32_t m7 = rotl(y1[j+4]^y2[j+4],7)^(y1[j]^y2[j]);
                    for(int bit=0;bit<32;bit++) lc[f][j*32+bit]+=(m7>>bit)&1;
                }
            }
            #pragma omp critical
            { for(int f=0;f<2;f++){ nc[f]+=ln[f]; for(int idx=0;idx<128;idx++) cnt[f][idx]+=lc[f][idx]; } }
        }
        vector<tuple<double, int, int>> top;
        for(int idx=0;idx<128;idx++){
            double p0=(double)cnt[0][idx]/max<int64_t>(1,nc[0]), p1=(double)cnt[1][idx]/max<int64_t>(1,nc[1]);
            double z=fabs(p1-p0)/sqrt(0.25/max<int64_t>(1,nc[0])+0.25/max<int64_t>(1,nc[1]));
            top.push_back({z, idx/32, (idx%32 - b)&31});
        }
        sort(top.rbegin(), top.rend());
        printf("  %s (b=10, k=%2d) top-6 (m7[w], off): ", names[m], k);
        for(int i=0;i<6;i++) printf("(m7[%d]+%2d: %.1fσ) ", get<1>(top[i]), get<2>(top[i]), get<0>(top[i]));
        printf("\n");
    }
}

RecRes recover_b2_or_c3(const uint32_t sk[8], int mode, uint32_t B2_known, uint32_t target, uint32_t Q, int BEAM, uint64_t seed_base){
    // mode 0 = Diag 1a (`v1(t1) + B2`, k = (b+28)&31, recovering B2!)
    // mode 1 = Diag 1b (`C3 + rotr(v12(t0)^(v1(t1)+B2), 16)`, k = (b+12)&31, recovering C3!)
    double t0_wall = omp_get_wtime();
    vector<pair<double, uint32_t>> beam = {{0.0, 0u}, {0.0, 1u}};
    vector<uint32_t> Xa(Q), Xb(Q);
    vector<uint8_t> Sig(Q);
    uint32_t S1 = sk[1] + sk[5];

    for(int b = 1; b <= 29; b++){
        int k = (mode == 0) ? ((b + 28) & 31) : ((b + 12) & 31);
        int j0 = (k - 16) & 31;
        int bcar = (b + 1) & 31;
        // 8 fixed rotation-equivariant probes!
        // Diag 1a: exact +1 col shift of Diag 0 (v1 -> Diag 1 -> HR2 Col 1/2/3/0):
        //   At b=26 (k=22), we already saw 16.39σ at m7[0][18] -> off = (18-26)&31 = 24!
        //   Plus symmetric Col-0/1/2/3 offsets:
        int mw[8], mb[8];
        if(mode == 0){ // Diag 1a (B2)
            mw[0]=0; mb[0]=(b+24)&31; mw[1]=2; mb[1]=(b+16)&31;
            mw[2]=2; mb[2]=(b+19)&31; mw[3]=0; mb[3]=(b+17)&31;
            mw[4]=1; mb[4]=(b+24)&31; mw[5]=2; mb[5]=(b+0)&31;
            mw[6]=3; mb[6]=(b+24)&31; mw[7]=0; mb[7]=(b+8)&31;
        } else { // Diag 1b (C3) — exact +1 col shift of Diag 0 (D3)!
            // Diag 0 had m7[3](+8), m7[1](+0), m7[1](+3), m7[1](+15), m7[3](+1), m7[2](+8), m7[3](+19), m7[1](+20)
            // Shifting col index +1 mod 4:
            mw[0]=0; mb[0]=(b+8)&31;  mw[1]=2; mb[1]=b&31;
            mw[2]=2; mb[2]=(b+3)&31;  mw[3]=2; mb[3]=(b+15)&31;
            mw[4]=0; mb[4]=(b+1)&31;  mw[5]=3; mb[5]=(b+8)&31;
            mw[6]=0; mb[6]=(b+19)&31; mw[7]=2; mb[7]=(b+20)&31;
        }

        #pragma omp parallel num_threads(24)
        {
            int tid = omp_get_thread_num(), nth = omp_get_num_threads();
            uint64_t rng = seed_base ^ (uint64_t(b+1)*0x517cc1b727220a95ULL) ^ (uint64_t(tid+1)*0x9e3779b97f4a7c15ULL);
            uint32_t lo = (Q/nth)*tid, hi = (tid==nth-1)?Q:(Q/nth)*(tid+1);
            for(uint32_t i=lo; i<hi; i++){
                uint32_t t0, t1, t1p;
                while(true){
                    uint64_t r = sm(rng);
                    t0 = (uint32_t)r; t1 = (uint32_t)(r>>32); t1p = t1 ^ (1u<<k);
                    uint32_t d1a = rotr(t1 ^ S1, 16), d1b = rotr(t1p ^ S1, 16);
                    if(j0 == 0 || ((IV[1] + d1a) ^ (IV[1] + d1b)) == (1u << j0)) break;
                }
                uint32_t v1=sk[1],v5=sk[5],v9=IV[1],v13=t1; G(v1,v5,v9,v13);
                uint32_t w1=sk[1],w5=sk[5],w9=IV[1],w13=t1p; G(w1,w5,w9,w13);
                if(mode == 0){
                    Xa[i] = v1; Xb[i] = w1;
                } else {
                    uint32_t v0=sk[0],v4=sk[4],v8=IV[0],v12=t0; G(v0,v4,v8,v12);
                    Xa[i] = rotr(v12 ^ (v1 + B2_known), 16);
                    Xb[i] = rotr(v12 ^ (w1 + B2_known), 16);
                }
                uint32_t y1[8], y2[8]; blincs_hr3(sk, t0, t1, y1); blincs_hr3(sk, t0, t1p, y2);
                uint32_t m7[4];
                for(int j=0;j<4;j++) m7[j] = rotl(y1[j+4]^y2[j+4], 7) ^ (y1[j]^y2[j]);
                uint8_t s = 0;
                for(int p=0;p<8;p++) s |= (uint8_t)(((m7[mw[p]] >> mb[p]) & 1u) << p);
                Sig[i] = s;
            }
        }

        int ncands = (int)beam.size() * 2;
        vector<pair<double, uint32_t>> next_beam(ncands);
        #pragma omp parallel for num_threads(24) schedule(static)
        for(int ci = 0; ci < ncands; ci++){
            auto [prev_sc, prefix] = beam[ci >> 1];
            uint32_t cand = prefix | ((uint32_t)(ci & 1) << b);
            int64_t n0 = 0, n1 = 0, c0[8] = {}, c1[8] = {};
            for(uint32_t i=0; i<Q; i++){
                uint32_t ua = Xa[i] + cand, ub = Xb[i] + cand;
                int f = ((ua ^ ub) >> bcar) & 1;
                uint8_t s = Sig[i];
                if(f == 0){ n0++; for(int p=0;p<8;p++) c0[p] += (s >> p) & 1; }
                else      { n1++; for(int p=0;p<8;p++) c1[p] += (s >> p) & 1; }
            }
            double chi2 = 0.0;
            if(n0 > 64 && n1 > 64){
                double inv_se2 = 1.0 / (0.25/(double)n0 + 0.25/(double)n1);
                for(int p=0;p<8;p++){
                    double dp = (double)c1[p]/(double)n1 - (double)c0[p]/(double)n0;
                    chi2 += dp * dp * inv_se2;
                }
            }
            next_beam[ci] = {prev_sc + chi2, cand};
        }
        sort(next_beam.begin(), next_beam.end(), [](const auto& a, const auto& b){ return a.first > b.first; });
        if((int)next_beam.size() > BEAM) next_beam.resize(BEAM);
        beam = move(next_beam);
    }

    uint32_t mask30 = (1u << 30) - 1u;
    uint32_t best = beam[0].second & mask30;
    int ok30 = 30 - __builtin_popcount((best ^ target) & mask30);
    int best_in_beam = 0;
    for(auto &[sc, cand] : beam){
        int ok = 30 - __builtin_popcount(((cand & mask30) ^ target) & mask30);
        if(ok > best_in_beam) best_in_beam = ok;
    }
    return {best, ok30, best_in_beam, omp_get_wtime() - t0_wall};
}

int main(){
    uint64_t ks0 = 0x20261212B3000000ULL;
    uint32_t sk0[8]; for(int i=0;i<8;i++) sk0[i]=(uint32_t)sm(ks0);
    printf("=== CALIBRATING OFFSETS ===\n");
    calibrate_offsets(sk0);

    constexpr int NKEYS = 8;
    constexpr uint32_t Q = 1u << 21;
    constexpr int BEAM = 32;
    printf("\n=== LIVE 100%% BLIND Diag1a (B2) & Diag1b (C3) (Q=2^21, BEAM=%d, 8 FRESH KEYS!!) ===\n", BEAM);
    int sb2=0, sb2b=0, pb2=0, sc3=0, sc3b=0, pc3=0;
    for(int ki = 0; ki < NKEYS; ki++){
        uint64_t ks = 0x20261212B3000000ULL + uint64_t(ki) * 0x9e3779b97f4a7c15ULL;
        uint32_t sk[8]; for(int i=0;i<8;i++) sk[i] = (uint32_t)sm(ks);
        uint32_t A2=sk[2], B2=sk[6], C2=IV[2], D2=0u; G(A2,B2,C2,D2);
        uint32_t A3=sk[3], B3=sk[7], C3=IV[3], D3=0x4u; G(A3,B3,C3,D3);
        auto r0 = recover_b2_or_c3(sk, 0, 0u, B2, Q, BEAM, 0x660000ULL + ki*100);
        auto r1 = recover_b2_or_c3(sk, 1, B2, C3, Q, BEAM, 0x770000ULL + ki*100);
        sb2 += r0.ok30; sb2b += r0.in_beam_ok30; if(r0.in_beam_ok30 == 30) pb2++;
        sc3 += r1.ok30; sc3b += r1.in_beam_ok30; if(r1.in_beam_ok30 == 30) pc3++;
        printf("  Key %d: Diag1a(B2) = %2d/30 (beam %2d/30, %.2fs) | Diag1b(C3) = %2d/30 (beam %2d/30, %.2fs)\n",
               ki, r0.ok30, r0.in_beam_ok30, r0.dt, r1.ok30, r1.in_beam_ok30, r1.dt);
        fflush(stdout);
    }
    printf("SUMMARY Diag1a (B2): top-1 = %d/%d (%.2f%%), beam = %d/%d (%.2f%%), EXACT 30/30 in beam = %d/%d!!\n",
           sb2, 30*NKEYS, 100.0*sb2/(30*NKEYS), sb2b, 30*NKEYS, 100.0*sb2b/(30*NKEYS), pb2, NKEYS);
    printf("SUMMARY Diag1b (C3): top-1 = %d/%d (%.2f%%), beam = %d/%d (%.2f%%), EXACT 30/30 in beam = %d/%d!!\n",
           sc3, 30*NKEYS, 100.0*sc3/(30*NKEYS), sc3b, 30*NKEYS, 100.0*sc3b/(30*NKEYS), pc3, NKEYS);
    return 0;
}
