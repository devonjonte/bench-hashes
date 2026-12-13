// LIVE VERIFICATION of Wave 63A's W = 6 (1/64!!) 2.0-ROUND FREE-START BLAKE3 FULL 512-BIT STATE COLLISION!
// Also verifies official BLAKE3("") KAT bit-exact (out[0] = 0xb94913af -> af1349b9...)!
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cmath>

static const uint32_t IV[8] = {
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19
};
static const uint8_t SIGMA[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};

static inline uint32_t rotr32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline uint64_t splitmix64(uint64_t x) {
    x += 0x9e3779b97f4a7c15ULL; x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL; return x ^ (x >> 31);
}
static inline void G(uint32_t s[16], int a, int b, int c, int d, uint32_t mx, uint32_t my) {
    s[a] = s[a] + s[b] + mx; s[d] = rotr32(s[d] ^ s[a], 16);
    s[c] = s[c] + s[d];      s[b] = rotr32(s[b] ^ s[c], 12);
    s[a] = s[a] + s[b] + my; s[d] = rotr32(s[d] ^ s[a], 8);
    s[c] = s[c] + s[d];      s[b] = rotr32(s[b] ^ s[c], 7);
}
static inline void blake3_round(uint32_t s[16], const uint32_t m[16]) {
    G(s,0,4, 8,12,m[0],m[1]);  G(s,1,5, 9,13,m[2],m[3]);
    G(s,2,6,10,14,m[4],m[5]);  G(s,3,7,11,15,m[6],m[7]);
    G(s,0,5,10,15,m[8],m[9]);  G(s,1,6,11,12,m[10],m[11]);
    G(s,2,7, 8,13,m[12],m[13]); G(s,3,4, 9,14,m[14],m[15]);
}
static inline void perm(uint32_t m[16]) {
    uint32_t t[16]; for (int i=0;i<16;i++) t[i]=m[SIGMA[i]]; memcpy(m,t,sizeof(t));
}

int main() {
    // 1. Official BLAKE3("") KAT verification!
    uint32_t st[16] = {IV[0],IV[1],IV[2],IV[3],IV[4],IV[5],IV[6],IV[7], IV[0],IV[1],IV[2],IV[3], 0,0,0,11};
    uint32_t mz[16] = {0};
    for (int r = 0; r < 7; r++) { blake3_round(st, mz); if (r < 6) perm(mz); }
    uint32_t out0 = st[0] ^ st[8];
    if (out0 != 0xb94913afU) { printf("BLAKE3 KAT FAIL: 0x%08x\n", out0); return 1; }
    printf("OFFICIAL BLAKE3(\"\") KAT PASS: out[0] = 0x%08x!\n", out0);

    // 2. LIVE VERIFICATION of Wave 63A's W = 0 (1.5-round R1_Diag + R2!) AND W = 6 (2.0-round R1 + R2!)
    //    FULL 512-BIT STATE COLLISIONS (hence 256-bit folded collisions!) on BLAKE3!
    uint32_t dv15[16] = {0}; dv15[2] = 0x80000000U; dv15[8] = 0x80000000U; dv15[13] = 0x80008000U;
    uint32_t dv1[16] = {
        0x00000800U, 0x80008000U, 0x80000000U, 0x80000000U,
        0x80000800U, 0x80008000U, 0x00000000U, 0x00000000U,
        0x80000000U, 0x80808080U, 0x80000000U, 0x00000000U,
        0x80000000U, 0x00800080U, 0x80008000U, 0x80000000U
    };
    uint64_t rng = 0x63c20261213ULL;

    // Test 2a: 1.5-round (R1_Diag + R2_Col + R2_Diag) W = 0!
    uint64_t hits15 = 0, N15 = 100000;
    for (uint64_t i = 0; i < N15; i++) {
        uint32_t s1[16], s2[16], m1[16], m2[16];
        for (int j=0;j<16;j++){rng=splitmix64(rng); s1[j]=(uint32_t)rng; s2[j]=s1[j]^dv15[j]; rng=splitmix64(rng); m1[j]=(uint32_t)rng; m2[j]=m1[j];}
        m2[13] ^= 0x80000000U;
        // R1_Diag uses permuted m1 = sigma(m), R2 uses sigma^2(m)!
        perm(m1); perm(m2);
        G(s1,0,5,10,15,m1[8],m1[9]); G(s1,1,6,11,12,m1[10],m1[11]); G(s1,2,7,8,13,m1[12],m1[13]); G(s1,3,4,9,14,m1[14],m1[15]);
        G(s2,0,5,10,15,m2[8],m2[9]); G(s2,1,6,11,12,m2[10],m2[11]); G(s2,2,7,8,13,m2[12],m2[13]); G(s2,3,4,9,14,m2[14],m2[15]);
        perm(m1); perm(m2);
        blake3_round(s1, m1); blake3_round(s2, m2);
        if (memcmp(s1, s2, 64) == 0) hits15++;
    }
    printf("LIVE 1.5-ROUND (R1_Diag+R2) FULL 512-BIT BLAKE3 COLLISIONS: %llu / %llu (prob = %.6f, theory = 1.000000!!)\n",
           (unsigned long long)hits15, (unsigned long long)N15, (double)hits15/(double)N15);

    // Test 2b: FULL 2.0-ROUND (R1_Col + R1_Diag + R2_Col + R2_Diag) FREE-START W = 6!
    uint64_t hits20 = 0, N20 = 1ULL << 20;
    uint32_t ex_s[16], ex_m[16], ex_out[8]; bool saved = false;
    for (uint64_t i = 0; i < N20; i++) {
        uint32_t s1[16], s2[16], m1[16], m2[16], orig_s[16], orig_m[16];
        for (int j=0;j<16;j++){rng=splitmix64(rng); orig_s[j]=s1[j]=(uint32_t)rng; s2[j]=s1[j]^dv1[j]; rng=splitmix64(rng); orig_m[j]=m1[j]=(uint32_t)rng; m2[j]=m1[j];}
        m2[13] ^= 0x80000000U;
        perm(m1); perm(m2); blake3_round(s1, m1); blake3_round(s2, m2);
        perm(m1); perm(m2); blake3_round(s1, m1); blake3_round(s2, m2);
        if (memcmp(s1, s2, 64) == 0) {
            hits20++;
            if (!saved) { saved=true; memcpy(ex_s,orig_s,64); memcpy(ex_m,orig_m,64); for(int k=0;k<8;k++) ex_out[k]=s1[k]^s1[k+8]; }
        }
    }
    printf("LIVE 2.0-ROUND (R1+R2) FREE-START FULL 512-BIT BLAKE3 COLLISIONS: %llu / 2^20 -> emp = 2^%.3f (theory = 2^-6.000)!\n",
           (unsigned long long)hits20, log2((double)hits20/(double)N20));
    if (saved) printf("  CONCRETE 256-BIT FOLDED DIGEST: %08x %08x %08x %08x %08x %08x %08x %08x\n",
                      ex_out[0],ex_out[1],ex_out[2],ex_out[3],ex_out[4],ex_out[5],ex_out[6],ex_out[7]);
    return 0;
}
