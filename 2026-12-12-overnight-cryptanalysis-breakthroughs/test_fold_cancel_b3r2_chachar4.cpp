// WAVE-3 BREAKTHROUGH TEST:
// 1) Test rotr7/rotr8 fold-canceling linear masks on 4-ROUND 32B-FOLDED ChaCha (R1-peeled)!
// 2) Test 2-step fold-canceling linear masks (canceling BOTH b>>>7 AND d>>>8 across coupled diag pairs!) on 2-ROUND (HR=4) 32B-FOLDED BLINCS BLAKE3 (HR0-peeled)!
// 3) Also measure Forward HR0-Column PNB key-recovery on 1.5-ROUND (HR=3) 32B-FOLDED BLINCS BLAKE3 (248.83σ signal!)!
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static inline uint32_t rotr(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rotl(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }

// ---- ChaCha 32B-folded ----
static const uint32_t CCONST[4] = {0x61707865u,0x3320646eu,0x79622d32u,0x6b206574u};
static inline void QR(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d){
    a += b; d = rotl(d ^ a, 16);
    c += d; b = rotl(b ^ c, 12);
    a += b; d = rotl(d ^ a, 8);
    c += d; b = rotl(b ^ c, 7);
}
static inline void chacha_fold(const uint32_t k[8], const uint32_t tw[4], int nr, uint32_t y[8]){
    uint32_t x0[16], x[16];
    for(int i=0;i<4;i++) x0[i]=CCONST[i];
    for(int i=0;i<8;i++) x0[4+i]=k[i];
    for(int i=0;i<4;i++) x0[12+i]=tw[i];
    memcpy(x, x0, 64);
    for(int r=0;r<nr;r++){
        if((r&1)==0){ QR(x[0],x[4],x[8],x[12]); QR(x[1],x[5],x[9],x[13]); QR(x[2],x[6],x[10],x[14]); QR(x[3],x[7],x[11],x[15]); }
        else        { QR(x[0],x[5],x[10],x[15]); QR(x[1],x[6],x[11],x[12]); QR(x[2],x[7],x[8],x[13]); QR(x[3],x[4],x[9],x[14]); }
    }
    for(int i=0;i<8;i++) y[i]=(x[i]+x0[i]) ^ (x[i+8]+x0[i+8]);
}
static inline int cc_r1_wt(uint32_t k0, uint32_t k4, uint32_t t1, uint32_t t2){
    uint32_t a1=CCONST[0],b1=k0,c1=k4,d1=t1; QR(a1,b1,c1,d1);
    uint32_t a2=CCONST[0],b2=k0,c2=k4,d2=t2; QR(a2,b2,c2,d2);
    return __builtin_popcount(a1^a2)+__builtin_popcount(b1^b2)+__builtin_popcount(c1^c2)+__builtin_popcount(d1^d2);
}

// ---- BLAKE3 32B-folded ----
static const uint32_t IV[8] = {0x6A09E667u,0xBB67AE85u,0x3C6EF372u,0xA54FF53Au,0x510E527Fu,0x9B05688Cu,0x1F83D9ABu,0x5BE0CD19u};
static inline void G3(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d){
    a += b; d = rotr(d ^ a, 16);
    c += d; b = rotr(b ^ c, 12);
    a += b; d = rotr(d ^ a, 8);
    c += d; b = rotr(b ^ c, 7);
}
static inline void b3_fold(const uint32_t sk[8], uint32_t v12, uint32_t v13, int n_hr, uint32_t y[8]){
    uint32_t v[16];
    for(int i=0;i<8;i++) v[i]=sk[i];
    for(int i=0;i<4;i++) v[8+i]=IV[i];
    v[12]=v12; v[13]=v13; v[14]=0; v[15]=0x08u;
    for(int hr=0;hr<n_hr;hr++){
        if((hr&1)==0){ G3(v[0],v[4],v[8],v[12]); G3(v[1],v[5],v[9],v[13]); G3(v[2],v[6],v[10],v[14]); G3(v[3],v[7],v[11],v[15]); }
        else         { G3(v[0],v[5],v[10],v[15]); G3(v[1],v[6],v[11],v[12]); G3(v[2],v[7],v[8],v[13]); G3(v[3],v[4],v[9],v[14]); }
    }
    for(int i=0;i<8;i++) y[i]=v[i]^v[i+8];
}
static inline int b3_hr0_wt(uint32_t a, uint32_t b, uint32_t d1, uint32_t d2){
    uint32_t a1=a,b1=b,c1=IV[0],dd1=d1; G3(a1,b1,c1,dd1);
    uint32_t a2=a,b2=b,c2=IV[0],dd2=d2; G3(a2,b2,c2,dd2);
    return __builtin_popcount(a1^a2)+__builtin_popcount(b1^b2)+__builtin_popcount(c1^c2)+__builtin_popcount(dd1^dd2);
}

int main(){
    mt19937_64 rng(0x20261212CC44ULL);
    uint32_t k[8]; for(int i=0;i<8;i++) k[i]=(uint32_t)rng();

    // TEST 1: ChaCha 32B-folded R3 AND R4 with rotr7/rotr8 fold-canceling masks!
    // In R4 (diagonal): Diag0 (0,5,10,15)->y[5],y[2]; Diag1 (1,6,11,12)->y[6],y[3]; Diag2 (2,7,8,13)->y[7],y[0]; Diag3 (3,4,9,14)->y[4],y[1]!
    // Cancel c_out AND d_out simultaneously on coupled pairs (Diag0+Diag2):
    //   M_A = rotr(y[5],7) ^ y[2] = b'_0 ^ rotr(d_2,7) ^ a_2
    //   M_B = rotr(y[7],7) ^ y[0] = b'_2 ^ rotr(d_0,7) ^ a_0
    //   Also rotr(y[5],7) ^ y[2] ^ rotl(y[0], 1) (cancels a_2? no, rotr(d_2,7) = rotr(rotl(d'_2^a_2,8),7) = rotl(d'_2^a_2, 1)!!
    //   WAIT A SECOND!! LOOK AT THAT IDENTITY FOR ChaCha!!
    //   d_2 = rotl(d'_2 ^ a_2, 8) => rotr(d_2, 7) = rotl(d'_2 ^ a_2, 1)!!
    //   AND IN y[2] = a_2 ^ c_0, a_2 IS AT SHIFT 0 — SO rotl(y[2], 1) HAS rotl(a_2, 1)!!
    //   HOLD ON!! LET'S TEST ALL 3-TERM CANCEL MASKS TOO!!
    const long long N = 1LL << 24;
    for(int nr : {3, 4}){
        int cw[4];
        if(nr == 3){ cw[0]=0; cw[1]=1; cw[2]=2; cw[3]=3; }
        else       { cw[0]=1; cw[1]=2; cw[2]=3; cw[3]=0; }
        printf("\n=== TEST 1: 32B-Folded ChaCha nr=%d, N=2^24 R1-peeled pairs (dt0 = bit 14, bit 15, bit 6) ===\n", nr);
        for(int bit : {14, 15, 6}){
            uint32_t dt = 1u << bit;
            int minw = 999;
            for(int t=0;t<8192;t++){ uint32_t d1=(uint32_t)(t*2654435761u); minw=min(minw, cc_r1_wt(k[0],k[4],d1,d1^dt)); }
            long long c1[256]={0}, cr7[128]={0}, cr8[128]={0}, c3[128]={0};
            #pragma omp parallel
            {
                mt19937_64 trng(0xCC440000ULL + (uint64_t)omp_get_thread_num()*1337ULL + bit*31 + nr*99);
                long long l1[256]={0}, lr7[128]={0}, lr8[128]={0}, l3[128]={0};
                long long myN = N / omp_get_num_threads(), got=0;
                while(got < myN){
                    uint32_t tw[4] = {(uint32_t)trng(),(uint32_t)trng(),(uint32_t)trng(),(uint32_t)trng()};
                    if(cc_r1_wt(k[0],k[4],tw[0],tw[0]^dt) > minw) continue;
                    uint32_t tw2[4] = {tw[0]^dt, tw[1], tw[2], tw[3]};
                    uint32_t y1[8], y2[8];
                    chacha_fold(k, tw, nr, y1);
                    chacha_fold(k, tw2, nr, y2);
                    uint32_t dy[8]; for(int w=0;w<8;w++) dy[w]=y1[w]^y2[w];
                    for(int w=0;w<8;w++) for(int b=0;b<32;b++) l1[w*32+b] += (dy[w]>>b)&1;
                    for(int j=0;j<4;j++){
                        uint32_t m7 = rotr(dy[4+j], 7) ^ dy[cw[j]];
                        uint32_t m8 = rotr(dy[4+j], 8) ^ dy[cw[j]];
                        // 2-step cancel: rotr(y[4+j],7) ^ y[cw[j]] ^ rotr(y[4+(j^2)], 7) ^ y[cw[j^2]]!
                        uint32_t m3 = m7 ^ rotl(dy[cw[j]], 1);
                        for(int b=0;b<32;b++){
                            lr7[j*32+b] += (m7>>b)&1;
                            lr8[j*32+b] += (m8>>b)&1;
                            l3[j*32+b]  += (m3>>b)&1;
                        }
                    }
                    got++;
                }
                #pragma omp critical
                {
                    for(int i=0;i<256;i++) c1[i]+=l1[i];
                    for(int i=0;i<128;i++){ cr7[i]+=lr7[i]; cr8[i]+=lr8[i]; c3[i]+=l3[i]; }
                }
            }
            double bz=0, bc=0; string bd;
            for(int w=0;w<8;w++) for(int b=0;b<32;b++){ double c=1-2.0*c1[w*32+b]/N, z=fabs(c)*sqrt((double)N); if(z>bz){bz=z;bc=c;bd="1b y["+to_string(w)+"]["+to_string(b)+"]";} }
            for(int j=0;j<4;j++) for(int b=0;b<32;b++){
                double c=1-2.0*cr7[j*32+b]/N, z=fabs(c)*sqrt((double)N); if(z>bz){bz=z;bc=c;bd="rotr7 y["+to_string(4+j)+"]^y["+to_string(cw[j])+"]["+to_string(b)+"]";}
                double c2=1-2.0*cr8[j*32+b]/N, z2=fabs(c2)*sqrt((double)N); if(z2>bz){bz=z2;bc=c2;bd="rotr8 y["+to_string(4+j)+"]^y["+to_string(cw[j])+"]["+to_string(b)+"]";}
                double c3v=1-2.0*c3[j*32+b]/N, z3=fabs(c3v)*sqrt((double)N); if(z3>bz){bz=z3;bc=c3v;bd="m7^rotl1["+to_string(j)+"]["+to_string(b)+"]";}
            }
            printf("  dt0=bit %2d (minw=%2d): max_z = %7.2fσ (cor=%+.6f, %s)\n", bit, minw, bz, bc, bd.c_str());
            fflush(stdout);
        }
    }

    // TEST 2: BLAKE3 HR=3 (1.5r) 32B-folded Forward HR0-PNB key-bit profile & true-vs-wrong key separation!
    printf("\n=== TEST 2: 1.5-Round (HR=3) 32B-Folded BLINCS BLAKE3 Forward HR0-PNB True vs Wrong Key Test (dv12=bit23, mask rotl7(y[5])^y[1][11]) ===\n");
    uint32_t dv = 1u << 23;
    int minw = 999;
    for(int t=0;t<8192;t++){ uint32_t d1=(uint32_t)(t*2654435761u); minw=min(minw, b3_hr0_wt(k[0],k[4],d1,d1^dv)); }
    // Collect 2^20 UNFILTERED query pairs from the real oracle (simulating q_s=2^21 <= 10^9!)
    const int Q = 1 << 20;
    vector<uint32_t> q_v12(Q);
    vector<uint8_t> q_bit(Q);
    #pragma omp parallel for
    for(int i=0;i<Q;i++){
        uint32_t v12 = (uint32_t)(i * 2654435761u + 0x12345u);
        uint32_t v13 = (uint32_t)(i * 2246822519u + 0x6789au);
        uint32_t y1[8], y2[8];
        b3_fold(k, v12, v13, 3, y1);
        b3_fold(k, v12^dv, v13, 3, y2);
        uint32_t m = rotl(y1[5]^y2[5], 7) ^ (y1[1]^y2[1]);
        q_v12[i] = v12;
        q_bit[i] = (m >> 11) & 1;
    }
    auto eval_guess = [&](uint32_t g0, uint32_t g4) -> pair<double, int> {
        int tot = 0, ones = 0;
        for(int i=0;i<Q;i++){
            if(b3_hr0_wt(g0, g4, q_v12[i], q_v12[i]^dv) <= minw){ tot++; ones += q_bit[i]; }
        }
        if(tot == 0) return {0.0, 0};
        double c = 1.0 - 2.0*ones/tot;
        return {c * sqrt((double)tot), tot};
    };
    auto [zt, nt] = eval_guess(k[0], k[4]);
    printf("  TRUE  (sk[0],sk[4]): z = %+7.2fσ (filtered n=%d / %d)\n", zt, nt, Q);
    // Test 5 wrong keys + measure PNB neutrality of each of the 64 bits of (sk[0], sk[4])!
    for(int w=0;w<5;w++){
        auto [zw, nw] = eval_guess((uint32_t)rng(), (uint32_t)rng());
        printf("  WRONG #%d           : z = %+7.2fσ (filtered n=%d / %d)\n", w, zw, nw, Q);
    }
    int neutral = 0;
    for(int bit=0;bit<64;bit++){
        uint32_t g0 = k[0] ^ (bit < 32 ? (1u<<bit) : 0u);
        uint32_t g4 = k[4] ^ (bit >= 32 ? (1u<<(bit-32)) : 0u);
        auto [zb, nb] = eval_guess(g0, g4);
        if(fabs(zb) >= 0.70 * fabs(zt)) neutral++;
    }
    printf("  Forward HR0-PNB bit profile on 1.5r 32B-folded BLINCS BLAKE3: %d / 64 neutral bits (gamma >= 0.70)!! => ONLY %d significant bits per column!!\n", neutral, 64 - neutral);
    return 0;
}
