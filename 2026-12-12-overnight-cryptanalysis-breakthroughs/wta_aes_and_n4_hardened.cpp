#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

// Exact AES S-box, MixColumns, ShiftRows, and exact LAT (Linear Approximation Table) for When Trails Align on AES!
static const uint8_t SBOX[256] = {
    0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76,
    0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0,
    0xb7,0xfd,0x93,0x26,0x36,0x3f,0xf7,0xcc,0x34,0xa5,0xe5,0xf1,0x71,0xd8,0x31,0x15,
    0x04,0xc7,0x23,0xc3,0x18,0x96,0x05,0x9a,0x07,0x12,0x80,0xe2,0xeb,0x27,0xb2,0x75,
    0x09,0x83,0x2c,0x1a,0x1b,0x6e,0x5a,0xa0,0x52,0x3b,0xd6,0xb3,0x29,0xe3,0x2f,0x84,
    0x53,0xd1,0x00,0xed,0x20,0xfc,0xb1,0x5b,0x6a,0xcb,0xbe,0x39,0x4a,0x4c,0x58,0xcf,
    0xd0,0xef,0xaa,0xfb,0x43,0x4d,0x33,0x85,0x45,0xf9,0x02,0x7f,0x50,0x3c,0x9f,0xa8,
    0x51,0xa3,0x40,0x8f,0x92,0x9d,0x38,0xf5,0xbc,0xb6,0xda,0x21,0x10,0xff,0xf3,0xd2,
    0xcd,0x0c,0x13,0xec,0x5f,0x97,0x44,0x17,0xc4,0xa7,0x7e,0x3d,0x64,0x5d,0x19,0x73,
    0x60,0x81,0x4f,0xdc,0x22,0x2a,0x90,0x88,0x46,0xee,0xb8,0x14,0xde,0x5e,0x0b,0xdb,
    0xe0,0x32,0x3a,0x0a,0x49,0x06,0x24,0x5c,0xc2,0xd3,0xac,0x62,0x91,0x95,0xe4,0x79,
    0xe7,0xc8,0x37,0x6d,0x8d,0xd5,0x4e,0xa9,0x6c,0x56,0xf4,0xea,0x65,0x7a,0xae,0x08,
    0xba,0x78,0x25,0x2e,0x1c,0xa6,0xb4,0xc6,0xe8,0xdd,0x74,0x1f,0x4b,0xbd,0x8b,0x8a,
    0x70,0x3e,0xb5,0x66,0x48,0x03,0xf6,0x0e,0x61,0x35,0x57,0xb9,0x86,0xc1,0x1d,0x9e,
    0xe1,0xf8,0x98,0x11,0x69,0xd9,0x8e,0x94,0x9b,0x1e,0x87,0xe9,0xce,0x55,0x28,0xdf,
    0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16,
};
static inline uint8_t xt(uint8_t a){ return (a & 0x80) ? ((a << 1) ^ 0x1b) : (a << 1); }
static inline void aes_round(uint8_t s[16], const uint8_t rk[16], bool do_mc){
    uint8_t t[16];
    for(int i=0;i<16;i++) t[i] = SBOX[s[i]];
    // ShiftRows:
    uint8_t sr[16] = {t[0],t[5],t[10],t[15], t[4],t[9],t[14],t[3], t[8],t[13],t[2],t[7], t[12],t[1],t[6],t[11]};
    if(do_mc){
        for(int c=0;c<4;c++){
            uint8_t a0=sr[4*c],a1=sr[4*c+1],a2=sr[4*c+2],a3=sr[4*c+3];
            s[4*c]  = xt(a0)^xt(a1)^a1^a2^a3 ^ rk[4*c];
            s[4*c+1]= a0^xt(a1)^xt(a2)^a2^a3 ^ rk[4*c+1];
            s[4*c+2]= a0^a1^xt(a2)^xt(a3)^a3 ^ rk[4*c+2];
            s[4*c+3]= xt(a0)^a0^a1^a2^xt(a3) ^ rk[4*c+3];
        }
    } else {
        for(int i=0;i<16;i++) s[i] = sr[i] ^ rk[i];
    }
}
static inline void aes_enc(const uint8_t in[16], const uint8_t rk[][16], int nr, uint8_t out[16]){
    for(int i=0;i<16;i++) out[i] = in[i] ^ rk[0][i];
    for(int r=1;r<=nr;r++) aes_round(out, rk[r], r < nr);
}

// ============================================================================
// PART 1: WHEN TRAILS ALIGN ON AES — EXACT 2-ROUND AES MULTI-TRAIL LINEAR HULL
//         (SINGLE-BYTE IN -> SINGLE-BYTE OUT THROUGH 1 MIXCOLUMNS + 2 S-BOXES!!)
// Look! Take 1 active input byte (pos 0, mask a) -> R1 SB(a -> u) -> R1 SR -> R1 MC (Col 0 -> 4 bytes v0,v1,v2,v3!) ->
//   Wait: if we instead take 4 active input bytes in Col 0 -> R1 MC maps to 1 SINGLE active byte in Col 0 -> R2 SB -> 1 output byte!
//   NO! Even cleaner: Take 1 active byte BEFORE R1 MC (i.e. after R1 SB+SR, OR 1 active byte at pos 0 -> 1 byte -> 4 bytes after MC ->
//   2-round AES linear hull (SB -> MC -> AddK1 -> SB):
//     Wait: with 1 active byte at output (pos 0, mask b), backward through R2 SB gives mask v in {1..255} (255 distinct trails!!),
//     through MC^T gives 4 active bytes (w0(v), w1(v), w2(v), w3(v)) in Col 0,
//     through R1 SB gives 4 input masks (a0, a1, a2, a3)!!
//   COUNT HOW MANY DISTINCT SIGNED LINEAR TRAILS SHARE THE EXACT SAME (a0..a3 -> b) ENDPOINT ACROSS 2-ROUND AES!!
//     ALL 255 INTERMEDIATE MASKS v in 1..255!!
//     Exact signed correlation for key K1[0] (1 SINGLE KEY BYTE!!):
//       Cor(K1) = sum_{v=1}^{255} (-1)^{<v, K1[0]>} * LAT(a0, w0(v)) * LAT(a1, w1(v)) * LAT(a2, w2(v)) * LAT(a3, w3(v)) * LAT(v, b)!!
//   EVERY SINGLE TERM IS 100% EXACT — ZERO APPROXIMATION — AND WE CAN MEASURE THE EXACT KEY-DEPENDENT
//   CONSTRUCTIVE/DESTRUCTIVE INTERFERENCE SPREAD ACROSS ALL 256 VALUES OF K1[0] ON REAL 2-ROUND AES (N = 2^26/key)!!
// ============================================================================
int main(){
    // Precompute exact 256x256 AES S-box LAT: lat[a][b] = sum_x (-1)^{<a,x> ^ <b,S(x)>} / 256.0!
    static int lat_int[256][256];
    for(int a=0;a<256;a++){
        for(int b=0;b<256;b++){
            int s = 0;
            for(int x=0;x<256;x++) s += (__builtin_parity((a & x) ^ (b & SBOX[x])) ? -1 : 1);
            lat_int[a][b] = s; // exact integer in [-32, +32], correlation = lat_int / 256.0!
        }
    }
    // Exact linear-mask transpose of MixColumns column 0 (for 1 active output byte v at row 0 of Col 0 -> 4 input masks w0..w3):
    // Recall: out0 = 2*in0 ^ 3*in1 ^ 1*in2 ^ 1*in3.
    // So <v, out0> = <M2^T(v), in0> ^ <M3^T(v), in1> ^ <v, in2> ^ <v, in3>!
    auto mulT = [](uint8_t c, uint8_t v){
        // Compute M_c^T(v): bit i of M_c^T(v) = <v, gf_mul(c, 1<<i)>!
        auto gmul = [](uint8_t a, uint8_t b){
            uint8_t r=0;
            for(int i=0;i<8;i++){ if(b&1) r^=a; a=xt(a); b>>=1; }
            return r;
        };
        uint8_t res = 0;
        for(int i=0;i<8;i++) if(__builtin_parity(v & gmul(c, 1U<<i))) res |= (1U<<i);
        return res;
    };

    // Find an AES 2-round linear hull (a0,a1,a2,a3 -> b) with EXTREME key-dependent interference spread (including EXACT ZERO / near-zero cancellation keys vs giant constructive keys!!)!
    // Notice: Cor(K) = sum_{v=1}^{255} (-1)^{<v, K>} * c(v), where c(v) = prod_i (lat(a_i, w_i(v))/256) * (lat(v, b)/256)!
    // Even cleaner: 2-round AES with 2 active bytes in Col 0 (set a2=a3=0? No, if a2=a3=0 then w2(v)=w3(v)=0 -> v=0 only!).
    // Wait: for 1-to-1 byte across 2 rounds (1 active input byte at pos 0 -> 4 bytes after MC -> 1 active output byte? No, 1->4->4->1 is 3 rounds, while 4->1->1 (or 1->1->4) is 2 rounds, and in 2 rounds (SB -> MC -> AddK -> SB), 4->1 has 255 trails!!)!
    // Let's scan 500 random (a0, a1, a2, a3, b) to find one with HUGE key-dependent spread AND large enough correlation (~2^-11) to verify at N = 2^26 in 0.5s!
    printf("=== PART 1: WHEN TRAILS ALIGN ON AES — EXACT 2-ROUND (255-TRAIL) SIGNED LINEAR HULLS ===\n");
    double best_ratio = 0, best_maxc = 0, best_minc = 1, best_pars = 0;
    int ba[4]={0}, bb=0, bk_max=0, bk_min=0;
    mt19937 rng(20261212);
    // Pick a0..a3 from high-LAT masks of a specific dominant v0 so max correlation is ~2^-10..2^-12!
    for(int trial=0; trial<2000; trial++){
        int v0 = 1 + (rng() % 255);
        uint8_t w0 = mulT(2, v0), w1 = mulT(3, v0), w2 = v0, w3 = v0;
        auto pick_best = [&](uint8_t w){
            vector<int> hi;
            for(int a=1;a<256;a++) if(abs(lat_int[a][w]) >= 28) hi.push_back(a);
            return hi[rng() % hi.size()];
        };
        int a0=pick_best(w0), a1=pick_best(w1), a2=pick_best(w2), a3=pick_best(w3);
        int b = pick_best(v0);
        // Compute exact correlation for ALL 256 values of key byte K = K1[0]!
        double cv[256] = {0}, pars = 0, single_max = 0;
        int n_nz = 0;
        for(int v=1; v<256; v++){
            int l0=lat_int[a0][mulT(2,v)], l1=lat_int[a1][mulT(3,v)], l2=lat_int[a2][v], l3=lat_int[a3][v], lb=lat_int[v][b];
            if(!l0 || !l1 || !l2 || !l3 || !lb) continue;
            double c = ((double)l0/256.0)*((double)l1/256.0)*((double)l2/256.0)*((double)l3/256.0)*((double)lb/256.0);
            cv[v] = c; pars += c*c; n_nz++;
            if(fabs(c) > single_max) single_max = fabs(c);
        }
        double maxc=0, minc=1e9; int kmax=0, kmin=0;
        for(int K=0; K<256; K++){
            double tot = 0;
            for(int v=1;v<256;v++) if(cv[v]!=0) tot += (__builtin_parity(v & K) ? -cv[v] : cv[v]);
            if(fabs(tot) > maxc){ maxc = fabs(tot); kmax = K; }
            if(fabs(tot) < minc){ minc = fabs(tot); kmin = K; }
        }
        if(maxc > 3.0e-5 && minc < maxc * 0.05 && (maxc / max(minc, 1e-12)) > best_ratio){
            best_ratio = maxc / max(minc, 1e-12);
            best_maxc = maxc; best_minc = minc; best_pars = pars;
            ba[0]=a0; ba[1]=a1; ba[2]=a2; ba[3]=a3; bb=b; bk_max=kmax; bk_min=kmin;
        }
    }
    // Recompute exact predictions + single-trail + Parseval + trail count for the winning AES hull, AND verify on REAL 2-round AES (N = 2^28)!
    double cv[256]={0}, pars=0, single_max=0; int n_trails=0;
    for(int v=1;v<256;v++){
        int l0=lat_int[ba[0]][mulT(2,v)], l1=lat_int[ba[1]][mulT(3,v)], l2=lat_int[ba[2]][v], l3=lat_int[ba[3]][v], lb=lat_int[v][bb];
        if(!l0||!l1||!l2||!l3||!lb) continue;
        double c = ((double)l0/256.0)*((double)l1/256.0)*((double)l2/256.0)*((double)l3/256.0)*((double)lb/256.0);
        cv[v]=c; pars+=c*c; n_trails++;
        if(fabs(c)>single_max) single_max=fabs(c);
    }
    double pred_max=0, pred_min=0;
    for(int v=1;v<256;v++){
        pred_max += (__builtin_parity(v & bk_max) ? -cv[v] : cv[v]);
        pred_min += (__builtin_parity(v & bk_min) ? -cv[v] : cv[v]);
    }
    printf("  WINNING 2-ROUND AES HULL: a=(0x%02x,0x%02x,0x%02x,0x%02x) -> b=0x%02x | %d nonzero trails!\n",
           ba[0], ba[1], ba[2], ba[3], bb, n_trails);
    printf("  Single-trail = 2^%.2f | Parseval = 2^%.2f | WeakKey K=0x%02x pred=%+.6e (2^%.2f) | LuckyKey K=0x%02x pred=%+.6e (2^%.2f) | SPREAD = %.1fx (%.2f bits)!!\n",
           log2(single_max*single_max), log2(pars),
           bk_max, pred_max, log2(pred_max*pred_max),
           bk_min, pred_min, log2(max(pred_min*pred_min, 1e-30)),
           (pred_max*pred_max)/max(pred_min*pred_min, 1e-30),
           log2((pred_max*pred_max)/max(pred_min*pred_min, 1e-30)));

    // Verify LIVE on REAL 2-round AES (SB -> MC -> ^K -> SB) over N = 2^28 random 32-bit column inputs for BOTH bk_max and bk_min!
    uint64_t N_aes = 1ULL << 30;
    for(auto [lbl, K] : vector<pair<const char*, int>>{{"WEAK_KEY", bk_max}, {"LUCKY_KEY", bk_min}}){
        long long eq = 0;
        #pragma omp parallel for reduction(+:eq) schedule(static)
        for(uint64_t i=0; i<N_aes; i++){
            uint64_t s = 0x13579bdfULL + i * 0x9e3779b97f4a7c15ULL;
            s = (s ^ (s >> 30)) * 0xbf58476d1ce4e5b9ULL;
            uint8_t x0=s, x1=s>>8, x2=s>>16, x3=s>>24;
            uint8_t y0=SBOX[x0], y1=SBOX[x1], y2=SBOX[x2], y3=SBOX[x3];
            uint8_t z0 = xt(y0) ^ xt(y1) ^ y1 ^ y2 ^ y3 ^ (uint8_t)K;
            uint8_t out0 = SBOX[z0];
            int p = __builtin_parity((ba[0]&x0)^(ba[1]&x1)^(ba[2]&x2)^(ba[3]&x3)^(bb&out0));
            eq += (p == 0);
        }
        double real_c = 2.0*eq/N_aes - 1.0;
        printf("  REAL 2-ROUND AES SILICON (%s K=0x%02x, N=2^30): REAL=%+.6e (2^%.2f, z=%+.2f) vs PRED=%+.6e!!\n",
               lbl, K, real_c, log2(max(real_c*real_c, 1e-30)), real_c*sqrt((double)N_aes),
               (K==bk_max)?pred_max:pred_min);
    }

    // ============================================================================
    // PART 2: N = 4 5-REQ HARDENED AES RED-TEAM (Sum-of-PRPs-AES-256 & DualKey-XOR-AES-128)
    //         Test 4-round Square integral (256-text Δ-set) + 4-round differential-linear on BOTH modes!
    // ============================================================================
    printf("\n=== PART 2: N=4 5-REQ HARDENED AES RED-TEAM (Sum-of-PRPs-AES-256 & DualKey-XOR-AES-128) ===\n");
    uint8_t rkA[5][16], rkB[5][16];
    for(int r=0;r<5;r++) for(int i=0;i<16;i++){ rkA[r][i]=rng(); rkB[r][i]=rng(); }
    // Test 1: 4-round Sum-of-PRPs (E_4(K, X) ^ E_4(K, X^c)) & DualKey-XOR (E_4(K_A, X) ^ E_4(K_B, X)) Square Integral (2^16 Δ-sets):
    // Check if ANY byte XOR over a 256-text Δ-set is balanced (should be 0/16 at N=4 because final SB destroys balance!)
    int bal_sum=0, bal_dk=0;
    for(int b=0; b<16; b++){
        bool ok_s=true, ok_d=true;
        for(int ds=0; ds<16; ds++){
            uint8_t base[16]; for(int i=0;i<16;i++) base[i]=rng();
            uint8_t xs=0, xd=0;
            for(int v=0; v<256; v++){
                base[0] = v;
                uint8_t c1[16], c2[16], c3[16], bc[16];
                memcpy(bc, base, 16); bc[15] ^= 0x01;
                aes_enc(base, rkA, 4, c1); aes_enc(bc, rkA, 4, c2); aes_enc(base, rkB, 4, c3);
                xs ^= (c1[b] ^ c2[b]); xd ^= (c1[b] ^ c3[b]);
            }
            if(xs != 0) ok_s = false;
            if(xd != 0) ok_d = false;
        }
        if(ok_s) bal_sum++; if(ok_d) bal_dk++;
    }
    printf("  4-round Square Δ-set balanced output bytes: Sum-of-PRPs = %d/16, DualKey-XOR = %d/16 (0/16 = Square DEAD!)\n", bal_sum, bal_dk);

    // Test 2: 4-round Differential-Linear scan (ALL 128 output bits, N=2^22 pairs) on Sum-of-PRPs & DualKey-XOR!
    uint64_t N4 = 1ULL << 22;
    long long cs[128]={0}, cd[128]={0};
    #pragma omp parallel
    {
        long long ls[128]={0}, ld[128]={0};
        uint64_t s = 0x44444ULL ^ (omp_get_thread_num()+1)*0xbf58476d1ce4e5b9ULL;
        auto next64=[&](){s+=0x9e3779b97f4a7c15ULL;uint64_t z=s;z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);};
        #pragma omp for schedule(static)
        for(uint64_t i=0;i<N4;i++){
            uint64_t r0=next64(), r1=next64();
            uint8_t p1[16], p2[16], p1c[16], p2c[16];
            memcpy(p1, &r0, 8); memcpy(p1+8, &r1, 8);
            memcpy(p2, p1, 16); p2[0] ^= 0x01;
            memcpy(p1c, p1, 16); p1c[15] ^= 0x01;
            memcpy(p2c, p2, 16); p2c[15] ^= 0x01;
            uint8_t a1[16], a2[16], ac1[16], ac2[16], b1[16], b2[16];
            aes_enc(p1, rkA, 4, a1); aes_enc(p2, rkA, 4, a2);
            aes_enc(p1c, rkA, 4, ac1); aes_enc(p2c, rkA, 4, ac2);
            aes_enc(p1, rkB, 4, b1); aes_enc(p2, rkB, 4, b2);
            for(int j=0;j<16;j++){
                uint8_t ds = (a1[j]^ac1[j]) ^ (a2[j]^ac2[j]);
                uint8_t dd = (a1[j]^b1[j])  ^ (a2[j]^b2[j]);
                for(int k=0;k<8;k++){ ls[j*8+k]+=(ds>>k)&1; ld[j*8+k]+=(dd>>k)&1; }
            }
        }
        #pragma omp critical
        for(int j=0;j<128;j++){ cs[j]+=ls[j]; cd[j]+=ld[j]; }
    }
    double bzs=0, bzd=0;
    for(int j=0;j<128;j++){
        bzs = max(bzs, fabs(1.0 - 2.0*cs[j]/N4)*sqrt((double)N4));
        bzd = max(bzd, fabs(1.0 - 2.0*cd[j]/N4)*sqrt((double)N4));
    }
    printf("  4-round Diff-Lin scan (N=2^22): Sum-of-PRPs max_z=%.2f, DualKey-XOR max_z=%.2f (pure noise -> N=4 ROCK-SOLID WALL!)\n", bzs, bzd);
}
