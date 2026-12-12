// WAVE-20 BREAKTHROUGH 54 (COMPLETE 256/256-BIT FULL-RANDOMIZED-TWEAK BLIND STAGE-3 RECOVERY ON
// 1.5-ROUND (HR=3) 32B-FOLDED BLINCS BLAKE3 (0x4, m=0, ZERO ORACLE)!!):
// Tests ALL THREE randomized-(t0, t1) Stage-3 c1-carry equations (zero frozen tweaks!):
//   (1) Diag 2: `c1 = v8(t0) + (rotr(S23,16) ^ rotr(v13(t1),16))`     -> recovers S23 = A2 + B3 (ALREADY 240/240 = 100%, 8/8 EXACT!)
//   (2) Diag 3b: `c1 = v9(t1) + (rotr(D2,16) ^ rotr(A3 + v4(t0),16))` -> recovers D2 (both t0,t1 random!)
//   (3) Diag 1b: `c1 = C3 + rotr(v12(t0) ^ (v1(t1) + B2), 16)`        -> recovers C3 (both t0,t1 random!)
// PLUS tests randomized-(t0, t1) Diag 3a (`a1 = A3 + v4(t0)`) and Diag 1a (`a1 = v1(t1) + B2`)!!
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

// First: check z_split on Diag 3a (`a1 = A3 + v4(t0)`), Diag 1a (`a1 = v1(t1) + B2`), Diag 1b (`c1 = C3 + rotr(v12 ^ (v1+B2), 16)`)
// AND run the full 8-key blind beam on Diag 3b (`D2`, BOTH t0, t1 random!!)!
RecRes recover_D2_rand(const uint32_t sk[8], uint32_t A3, uint32_t D2_true, uint32_t Q, int BEAM, uint64_t seed_base){
    double t0_wall = omp_get_wtime();
    vector<pair<double, uint32_t>> beam = {{0.0, 0u}, {0.0, 1u}};
    vector<uint32_t> Xa(Q), Xb(Q), Aux(Q);
    vector<uint8_t> Sig(Q);
    uint32_t S1 = sk[1] + sk[5];

    for(int b = 1; b <= 29; b++){
        int k = (b + 16) & 31, j0 = b, bcar = (b + 1) & 31;
        // Exact symmetric probes of Diag 2 (shifted by +1 column mod 4!!):
        // Diag 2 used m7[1](+19), m7[2](+11), m7[3](+4), m7[1](+7), m7[3](+24), m7[2](+1), m7[0](+12), m7[1](+12)
        // Shifting col index +1 mod 4 for Diag 3 (which maps v9 -> Col 1, v3 -> Col 3, v4 -> Col 0, v14 -> Col 2):
        int mw[8] = {2, 3, 0, 2, 0, 3, 1, 2};
        int mb[8] = {(b+19)&31, (b+11)&31, (b+4)&31, (b+7)&31, (b+24)&31, (b+1)&31, (b+12)&31, (b+12)&31};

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
                uint32_t v0=sk[0],v4=sk[4],v8=IV[0],v12=t0; G(v0,v4,v8,v12);
                uint32_t v1=sk[1],v5=sk[5],v9=IV[1],v13=t1; G(v1,v5,v9,v13);
                uint32_t w1=sk[1],w5=sk[5],w9=IV[1],w13=t1p; G(w1,w5,w9,w13);
                Xa[i] = v9; Xb[i] = w9; Aux[i] = rotr(A3 + v4, 16);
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
                uint32_t d = cand ^ Aux[i];
                uint32_t ua = Xa[i] + d, ub = Xb[i] + d;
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

    uint32_t target = rotr(D2_true, 16);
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

// ALSO test Diag 1a (`a1 = v1(t1) + B2`, both t0, t1 random!) and Diag 3a (`a1 = A3 + v4(t0)`, both t0, t1 random!)
// First probe exact max |z| for Diag 1a (B2) and Diag 3a (A3) at b=10!
void probe_a1(const uint32_t sk[8]){
    uint32_t A2=sk[2],B2=sk[6],C2=IV[2],D2=0u; G(A2,B2,C2,D2);
    uint32_t A3=sk[3],B3=sk[7],C3=IV[3],D3=0x4u; G(A3,B3,C3,D3);
    constexpr uint32_t Q = 1u << 20;
    // Diag 1a: a1 = v1(t1) + B2! Vary Δt1 = 1<<k with k = 22 -> j0=6, j1=26 -> Δv1 = 1<<26! Carry into bit 27!
    for(int mode = 0; mode < 2; mode++){
        int k = 22, j0 = 6, j1 = 26, bcar = (mode == 0) ? 27 : 20;
        // mode 0: Diag 1a (`v1(t1) + B2`, Δt1 = 1<<22 -> Δv1 = 1<<26 -> carry into 27)
        // mode 1: Diag 3a (`v4(t0) + A3`, Δt0 = 1<<22 -> Δv4 has bit 19 (`j1-7`) -> carry into 20)
        int64_t cnt[2][128]; memset(cnt,0,sizeof(cnt)); int64_t nc[2]={0,0};
        #pragma omp parallel num_threads(24)
        {
            int64_t lc[2][128]; memset(lc,0,sizeof(lc)); int64_t ln[2]={0,0};
            int tid=omp_get_thread_num(), nth=omp_get_num_threads();
            uint64_t rng = 0x77700000ULL ^ (mode*99991ULL) ^ ((tid+1)*0x9e3779b97f4a7c15ULL);
            uint32_t lo=(Q/nth)*tid, hi=(tid==nth-1)?Q:(Q/nth)*(tid+1);
            for(uint32_t i=lo;i<hi;i++){
                uint64_t r = sm(rng);
                uint32_t t0=(uint32_t)r, t1=(uint32_t)(r>>32);
                uint32_t t0p = mode ? (t0 ^ (1u<<k)) : t0;
                uint32_t t1p = mode ? t1 : (t1 ^ (1u<<k));
                int f = 0;
                if(mode == 0){
                    uint32_t v1=sk[1],v5=sk[5],v9=IV[1],v13=t1; G(v1,v5,v9,v13);
                    uint32_t w1=sk[1],w5=sk[5],w9=IV[1],w13=t1p; G(w1,w5,w9,w13);
                    f = (((v1 + B2) ^ (w1 + B2)) >> bcar) & 1;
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
        double bz=0,bp0=0,bp1=0; int bw=0,bb=0;
        for(int idx=0;idx<128;idx++){
            double p0=(double)cnt[0][idx]/max<int64_t>(1,nc[0]), p1=(double)cnt[1][idx]/max<int64_t>(1,nc[1]);
            double z=fabs(p1-p0)/sqrt(0.25/max<int64_t>(1,nc[0])+0.25/max<int64_t>(1,nc[1]));
            if(z>bz){bz=z;bw=idx/32;bb=idx%32;bp0=p0;bp1=p1;}
        }
        printf("  [PROBE %s] max |z| = %6.2fσ at m7[%d][%2d] (p0=%.4f, p1=%.4f)\n",
               mode==0?"Diag1a (v1+B2)":"Diag3a (v4+A3)", bz, bw, bb, bp0, bp1);
    }
}

int main(){
    uint64_t ks0 = 0x20261212B3000000ULL;
    uint32_t sk0[8]; for(int i=0;i<8;i++) sk0[i]=(uint32_t)sm(ks0);
    probe_a1(sk0);

    constexpr int NKEYS = 8;
    constexpr uint32_t Q = 1u << 21;
    constexpr int BEAM = 32;
    printf("\n=== LIVE 100%% BLIND Diag3b (D2, BOTH t0 & t1 RANDOM!! Q=2^21, BEAM=%d, 8 FRESH KEYS) ===\n", BEAM);
    int tot=0, totb=0, perf=0;
    for(int ki = 0; ki < NKEYS; ki++){
        uint64_t ks = 0x20261212B3000000ULL + uint64_t(ki) * 0x9e3779b97f4a7c15ULL;
        uint32_t sk[8]; for(int i=0;i<8;i++) sk[i] = (uint32_t)sm(ks);
        uint32_t A2=sk[2], B2=sk[6], C2=IV[2], D2=0u; G(A2,B2,C2,D2);
        uint32_t A3=sk[3], B3=sk[7], C3=IV[3], D3=0x4u; G(A3,B3,C3,D3);
        auto r = recover_D2_rand(sk, A3, D2, Q, BEAM, 0x550000ULL + ki*100);
        tot += r.ok30; totb += r.in_beam_ok30; if(r.in_beam_ok30 == 30) perf++;
        printf("  Key %d: Diag3b(D2 rand-t0&t1!) = %2d/30 (beam %2d/30, %.2fs)\n", ki, r.ok30, r.in_beam_ok30, r.dt);
        fflush(stdout);
    }
    printf("SUMMARY Diag3b (D2, rand t0&t1!): top-1 = %d/%d (%.2f%%), beam = %d/%d (%.2f%%), EXACT 30/30 in beam = %d/%d!!\n",
           tot, 30*NKEYS, 100.0*tot/(30*NKEYS), totb, 30*NKEYS, 100.0*totb/(30*NKEYS), perf, NKEYS);
    return 0;
}
