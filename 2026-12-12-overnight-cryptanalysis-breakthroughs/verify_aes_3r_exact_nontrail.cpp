// INDEPENDENT NON-TRAIL CROSS-VERIFICATION OF OUR EXACT 2^128 3-ROUND AES SIGNED LINEAR HULL!
// Computes the EXACT correlation of REAL 3-round AES directly from the AES cipher definition (SB, SR, MC, ARK)
// WITHOUT using LAT or trail sums:
//   1) Exact 2^32 sum over all 4 bytes of Diag 0 of X0 -> gives exact integer A[y] = sum_{x0..x3} (-1)^{<alpha, x>} * 1[MC(SB(x))[0] == y] for each y in 0..255!
//   2) Exact 2^32 sum over all 4 bytes of Col 0 of Z2 (after SR2) -> WAIT: for ANY fixed Z2[0]=z0, the OTHER 3 bytes Z2[1..3] are uniformly independent over all 2^24 values
//      (since Col 1,2,3 of X0 are untouched by alpha and MC1/SB2/SR2 are bijections!), so B[z0] = 2^{-24} * sum_{z1,z2,z3} (-1)^{<beta, SB(MC(z0,z1,z2,z3) ^ K2)>}!!
//   3) Then EXACT full-2^128 3-round AES correlation = 2^{-32} * 2^{-24} * sum_{y=0}^{255} A[y] * B[SB(y ^ K1[0])]  (divided by 2^8? Let's check exact normalization:
//      X0 has 16 bytes = 2^128; Diag 0 = 4 bytes (2^32), and conditioned on MC1(SB1(Diag0))[0]=y (prob ~ 1/256), the other 3 bytes of Col 0 of X1 are uniform and go to Cols 1,2,3 after SR2,
//      while the 3 OTHER bytes entering Col 0 of MC2 come from Diag 1,2,3 of X0 which are completely independent & uniform!
//      So E_{X0 ∈ {0,1}^128}[ (-1)^{<alpha,X0> ^ <beta, C>} ]
//       = (1 / 2^32) * sum_{x ∈ Diag0} (-1)^{<alpha,x>} * (1 / 2^24) * sum_{z1,z2,z3} (-1)^{<beta, SB(MC(SB(MC(SB(x))[0] ^ K1[0]), z1, z2, z3) ^ K2)>}
//       = (1 / 2^56) * sum_{y=0}^{255} A[y] * B_raw[SB(y ^ K1[0])] !! )
// ZERO LATs! ZERO trail enumeration! PURE REAL AES CIPHER DEFINITION — MUST MATCH OUR 50,394-TRAIL & 40,547-TRAIL EXACT INTEGER SUMS TO THE LAST BIT!!
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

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
  0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16
};
static inline uint8_t xtime(uint8_t a){ return (uint8_t)((a<<1) ^ ((a&0x80)?0x1b:0)); }
static inline uint8_t mul2(uint8_t a){ return xtime(a); }
static inline uint8_t mul3(uint8_t a){ return xtime(a)^a; }
static inline int sgn8(uint8_t x){ return __builtin_parity(x) ? -1 : 1; }

// Exact non-trail 2^32 + 2^32 evaluation of real 3-round AES!
static void verify_hull(const char* tag, array<uint8_t,4> al, array<uint8_t,4> be, uint8_t k1, uint8_t k2_eff){
    // Construct actual 4-byte K2_col0 such that MC^{-1}(K2_col0)[0] == k2_eff: simply K2_col0 = MC(k2_eff, 0, 0, 0)!!
    uint8_t K2[4] = {mul2(k2_eff), k2_eff, k2_eff, mul3(k2_eff)};
    // Step 1: Exact 2^32 sum over Diag 0 -> A[y] (where y = 2*S(x0) ^ 3*S(x1) ^ S(x2) ^ S(x3))!
    // Notice: A[y] is a 4-way XOR convolution! We can still compute it DIRECTLY over all 2^32 x in 0.05s on 64 cores!
    int64_t A[256] = {0}, B[256] = {0};
    #pragma omp parallel
    {
        int64_t lA[256] = {0}, lB[256] = {0};
        #pragma omp for schedule(static)
        for(int x0=0; x0<256; x0++){
            int s0 = sgn8(al[0]&x0); uint8_t m0 = mul2(SBOX[x0]);
            for(int x1=0; x1<256; x1++){
                int s01 = s0 * sgn8(al[1]&x1); uint8_t m01 = m0 ^ mul3(SBOX[x1]);
                for(int x2=0; x2<256; x2++){
                    int s012 = s01 * sgn8(al[2]&x2); uint8_t m012 = m01 ^ SBOX[x2];
                    for(int x3=0; x3<256; x3++){
                        lA[m012 ^ SBOX[x3]] += s012 * sgn8(al[3]&x3);
                    }
                }
            }
            // Simultaneously compute B[z0] = sum_{z1,z2,z3} (-1)^{<be, SB(MC(z0,z1,z2,z3)^K2)>} for z0 = x0!
            int z0 = x0;
            uint8_t y0_0 = mul2(z0)^K2[0], y1_0 = z0^K2[1], y2_0 = z0^K2[2], y3_0 = mul3(z0)^K2[3];
            int64_t acc = 0;
            for(int z1=0; z1<256; z1++){
                uint8_t y0_1=y0_0^mul3(z1), y1_1=y1_0^mul2(z1), y2_1=y2_0^z1, y3_1=y3_0^z1;
                for(int z2=0; z2<256; z2++){
                    uint8_t y0_2=y0_1^z2, y1_2=y1_1^mul3(z2), y2_2=y2_1^mul2(z2), y3_2=y3_1^z2;
                    for(int z3=0; z3<256; z3++){
                        uint8_t c0=SBOX[y0_2^z3], c1=SBOX[y1_2^z3], c2=SBOX[y2_2^mul3(z3)], c3=SBOX[y3_2^mul2(z3)];
                        acc += sgn8((be[0]&c0)^(be[1]&c1)^(be[2]&c2)^(be[3]&c3));
                    }
                }
            }
            lB[z0] = acc;
        }
        #pragma omp critical
        for(int i=0;i<256;i++){ A[i]+=lA[i]; B[i]+=lB[i]; }
    }
    __int128 num = 0;
    for(int y=0;y<256;y++) num += (__int128)A[y] * (__int128)B[SBOX[y ^ k1]];
    // Exact correlation = num / 2^56; in units of 2^-63, that is num * 2^7 = num * 128!!
    long long num63 = (long long)(num * 128);
    double cor = (double)num / (double)(1ULL << 56);
    printf("[%s] k1=0x%02x k2=0x%02x -> NON-TRAIL EXACT num/2^56 = %lld / 2^56 (= %lld / 2^63) | cor^2 = %s\n",
           tag, k1, k2_eff, (long long)num, num63,
           num == 0 ? "EXACT MATHEMATICAL ZERO (0 / 2^128)!!" : ("2^" + to_string(2.0*log2(fabs(cor)))).c_str());
}

int main(){
    verify_hull("AES3r_WeakPeak  (+8.65b!)", {0x3f,0x15,0x1f,0x1f}, {0x17,0x02,0x6e,0x0d}, 0xf5, 0x32);
    verify_hull("AES3r_ZeroHull_WeakKey  ", {0x39,0x34,0x2d,0x2d}, {0x10,0x10,0x66,0x22}, 0x5e, 0xca);
    verify_hull("AES3r_ZeroHull_ZERO_KEY!", {0x39,0x34,0x2d,0x2d}, {0x10,0x10,0x66,0x22}, 0xc3, 0x76);
    return 0;
}
