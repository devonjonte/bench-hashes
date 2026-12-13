#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t CONSTS[4]={0x61707865U,0x3320646eU,0x79622d32U,0x6b206574U};

static inline void chacha_qr(uint32_t x[16], int a, int b, int c, int d){
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],8);  x[c]+=x[d]; x[b]=rol32(x[b]^x[c],7);
}
static inline void chacha_iqr(uint32_t x[16], int a, int b, int c, int d){
    x[b]=ror32(x[b],7)^x[c]; x[c]-=x[d]; x[d]=ror32(x[d],8)^x[a]; x[a]-=x[b];
    x[b]=ror32(x[b],12)^x[c]; x[c]-=x[d]; x[d]=ror32(x[d],16)^x[a]; x[a]-=x[b];
}
static inline void chacha_r(uint32_t x[16], int nr){
    for(int r=0;r<nr;++r){
        if((r&1)==0){ chacha_qr(x,0,4,8,12); chacha_qr(x,1,5,9,13); chacha_qr(x,2,6,10,14); chacha_qr(x,3,7,11,15); }
        else        { chacha_qr(x,0,5,10,15); chacha_qr(x,1,6,11,12); chacha_qr(x,2,7,8,13); chacha_qr(x,3,4,9,14); }
    }
}
static inline void salsa_qr(uint32_t x[16], int a, int b, int c, int d){
    x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9); x[d]^=rol32(x[c]+x[b],13); x[a]^=rol32(x[d]+x[c],18);
}
static inline void salsa_iqr(uint32_t x[16], int a, int b, int c, int d){
    x[a]^=rol32(x[d]+x[c],18); x[d]^=rol32(x[c]+x[b],13); x[c]^=rol32(x[b]+x[a],9); x[b]^=rol32(x[a]+x[d],7);
}
static inline void salsa_r(uint32_t x[16], int nr){
    for(int r=0;r<nr;++r){
        if((r&1)==0){ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }
        else        { salsa_qr(x,0,1,2,3);  salsa_qr(x,5,6,7,4);  salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }
    }
}

int main(){
    // 0. Causal check: RFC 8439 Sec 2.3.2 ChaCha20 KAT + exact inverse check!
    {
        uint32_t st[16]={0x61707865,0x3320646e,0x79622d32,0x6b206574,
                         0x03020100,0x07060504,0x0b0a0908,0x0f0e0d0c,
                         0x13121110,0x17161514,0x1b1a1918,0x1f1e1d1c,
                         0x00000001,0x09000000,0x4a000000,0x00000000};
        uint32_t x[16]; memcpy(x,st,64); chacha_r(x,20);
        assert((x[0]+st[0])==0xe4e7f110U && (x[15]+st[15])==0x4e3c50a2U);
        // Check chacha_inv_col(chacha_r(s, 5)) == chacha_r(s, 4)!
        uint32_t a[16], b[16]; memcpy(a,st,64); memcpy(b,st,64);
        chacha_r(a,4); chacha_r(b,5);
        chacha_iqr(b,0,4,8,12); chacha_iqr(b,1,5,9,13); chacha_iqr(b,2,6,10,14); chacha_iqr(b,3,7,11,15);
        assert(memcmp(a,b,64)==0);
        // Check salsa_inv_row(salsa_r(s, 6)) == salsa_r(s, 5)!
        memcpy(a,st,64); memcpy(b,st,64); salsa_r(a,5); salsa_r(b,6);
        salsa_iqr(b,0,1,2,3); salsa_iqr(b,5,6,7,4); salsa_iqr(b,10,11,8,9); salsa_iqr(b,15,12,13,14);
        assert(memcmp(a,b,64)==0);
        printf("KAT + EXACT INVERSE CHECKS PASSED (ChaCha20 & Salsa20)!\n\n");
    }

    // Check why Salsa20 5r corr in wave41_run was +0.00027 vs Wave 27B's -0.0967!
    // Wait: in Wave 27B (and wave32bcd_run.cpp!), d6 = ((z1[6]+in1[6])-in1[6])^..., and in[8].b0!
    // Check ALL 4 public nonce words in[6..9].b0 on Salsa20 5r with {6:0x2000, 10:1, 14:1}!
    {
        uint64_t N=1ULL<<18;
        for(int iw=6; iw<=9; ++iw){
            int64_t ones=0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x41B5A50ULL ^ ((uint64_t)iw<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N/nt;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[iw]^=1U;
                    memcpy(z1,in1,64); memcpy(z2,in2,64);
                    salsa_r(z1,5); salsa_r(z2,5);
                    ones += __builtin_parity((z1[6]^z2[6])&0x2000U) ^ ((z1[10]^z2[10])&1) ^ ((z1[14]^z2[14])&1);
                }
            }
            printf("  Salsa20 5r diagnostic in[%d].b0 -> {6:0x2000,10:1,14:1}: corr=%+.5f (%.1f sigma)\n",
                   iw, 1.0-2.0*(double)ones/N, fabs(1.0-2.0*(double)ones/N)*sqrt((double)N));
        }
    }

    // ================= 1. LIVE BLIND SECRET-KEY RECOVERY ON REAL RFC 8439 5-ROUND CHACHA20!! =================
    // Look at the 16 significant key bits (gamma < 0.50) from Wave 41B on 5r ChaCha20:
    // Actually let's measure EXACT gamma_i AND exact joint backward correlation eps_a on 5r ChaCha20,
    // AND ALSO notice: in Col5, g_4 = {2:1, 8:1, 13:0x101} ONLY DEPENDS ON COLUMNS 0, 1, 2 (specifically
    // word 2 is in Col 2: (2,6,10,14); word 8 is in Col 0: (0,4,8,12); word 13 is in Col 1: (1,5,9,13)!)
    // EVEN BETTER: Col 0 ONLY needs t1[8].b0, Col 1 ONLY needs t1[13].{b0,b8}, Col 2 ONLY needs t1[2].b0!
    // Let's recover the TOP 12 SIGNIFICANT SECRET KEY BITS (2^12 = 4,096 candidates!) BLIND across 10 RANDOM SECRET KEYS
    // using ONLY black-box 5r ChaCha20 keystream pairs (setting all other 244 key bits to ZERO!!)!
    {
        printf("\n=== 1. LIVE BLIND SECRET-KEY RECOVERY ON REAL RFC 8439 5-ROUND CHACHA20 (10 RANDOM KEYS, ALL 244 PNBs = 0!!) ===\n");
        // The 12 most significant key bits (gamma < 0.30):
        // k[9].b7, k[6].b6, k[6].b18, k[10].b11, k[5].b14, k[5].b6, k[9].b6, k[5].b13, k[10].b10, k[5].b12, k[9].b5, k[6].b5
        // Wait: let's check gamma of ALL 256 bits first & pick the exact bottom-12 (and bottom-16) automatically!
        // Actually we already know the exact 12 lowest-gamma bits AND check exact eps_a when fixing those 12 (or 16) bits to true & setting ALL 240 others to 0!
        static const int SIG16[16][2] = {
            {9,7},{6,6},{6,18},{10,11},{5,14},{5,6},{9,6},{5,13},
            {10,10},{5,12},{9,5},{6,5},{6,17},{10,9},{5,5},{6,16}
        };
        // First measure eps_joint with ONLY those 12 vs 16 bits true and ALL other 244/240 key bits ZERO!
        for(int nsig : {12, 16}){
            uint64_t N = 1ULL<<22; int64_t ones = 0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x41BC5E0ULL ^ ((uint64_t)nsig<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N/nt;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[14]^=(1U<<13);
                    memcpy(z1,in1,64); memcpy(z2,in2,64);
                    chacha_r(z1,5); chacha_r(z2,5);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    // Build attacker guess: public words exact, ALL 256-nsig PNBs = 0, ONLY nsig sig bits = true key!
                    uint32_t gkey[16]; for(int i=0;i<4;++i) gkey[i]=in1[i]; for(int i=4;i<12;++i) gkey[i]=0U; for(int i=12;i<16;++i) gkey[i]=in1[i];
                    for(int j=0;j<nsig;++j){ int w=SIG16[j][0], b=SIG16[j][1]; gkey[w] |= (in1[w] & (1U<<b)); }
                    uint32_t t1[16], t2[16];
                    for(int i=0;i<16;++i){ t1[i]=k1[i]-gkey[i]; t2[i]=k2[i]-((i==14)?in2[14]:gkey[i]); }
                    chacha_iqr(t1,0,4,8,12); chacha_iqr(t1,1,5,9,13); chacha_iqr(t1,2,6,10,14);
                    chacha_iqr(t2,0,4,8,12); chacha_iqr(t2,1,5,9,13); chacha_iqr(t2,2,6,10,14);
                    ones += (((t1[2]^t2[2])&1) ^ ((t1[8]^t2[8])&1) ^ __builtin_parity((t1[13]^t2[13])&0x101U));
                }
            }
            double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
            printf("  5r ChaCha20 JOINT BACKWARD BIAS (nsig=%2d true, %d PNBs=0, N=2^22): corr=%+.6f (2^%.2f, %7.1f SIGMA!!)\n",
                   nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z);
        }

        // NOW EXECUTE ACTUAL BLIND SECRET-KEY RECOVERY OF 12 KEY BITS (2^12 = 4,096 CANDIDATES) ACROSS 10 COMPLETELY RANDOM 256-BIT KEYS!!
        // Uses ONLY N_pairs = 2^19 (524,288) chosen-nonce black-box 5r ChaCha20 keystream pairs per key!
        const int N_KEYB = 12;
        const int NP = 1 << 19; // 524,288 pairs -> z ~ 0.008 * 724 ~ 6+ sigma!
        int exact_keys = 0, tot_bits_right = 0;
        double t_all = omp_get_wtime();
        for(int trial = 0; trial < 10; ++trial){
            uint64_t krng = 0x41B5C4A0ULL ^ (uint64_t)(trial+1)*0xd1b54a32d192ed03ULL; krng=splitmix64(krng);
            uint32_t TRUE_K[8]; for(int i=0;i<8;++i) TRUE_K[i]=(uint32_t)splitmix64(krng);
            uint32_t true_sig = 0;
            for(int j=0;j<N_KEYB;++j) if((TRUE_K[SIG16[j][0]-4] >> SIG16[j][1]) & 1) true_sig |= (1U<<j);

            // Generate NP black-box keystream pairs (only storing words in Col 0, 1, 2!)
            struct Pair { uint32_t k1[16], k2[16], pub[4]; };
            vector<Pair> data(NP);
            #pragma omp parallel
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x41B00001ULL ^ ((uint64_t)trial<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                int lo = tid*(NP/nt), hi = (tid==nt-1)?NP:(tid+1)*(NP/nt);
                for(int idx=lo; idx<hi; ++idx){
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<8;++i) in1[4+i]=TRUE_K[i];
                    for(int i=0;i<4;++i) in1[12+i]=data[idx].pub[i]=(uint32_t)splitmix64(rng);
                    memcpy(in2,in1,64); in2[14]^=(1U<<13);
                    memcpy(z1,in1,64); memcpy(z2,in2,64);
                    chacha_r(z1,5); chacha_r(z2,5);
                    for(int i=0;i<16;++i){ data[idx].k1[i]=z1[i]+in1[i]; data[idx].k2[i]=z2[i]+in2[i]; }
                }
            }
            // Blind attacker scores ALL 2^12 = 4,096 candidates for the 12 significant key bits (all other 244 key bits = 0!)
            double best_sc = -1e9, true_sc = 0; int best_cand = -1, rank_true = 1;
            vector<double> scores(1<<N_KEYB);
            #pragma omp parallel for schedule(static)
            for(int cand=0; cand<(1<<N_KEYB); ++cand){
                uint32_t gk[8]={0};
                for(int j=0;j<N_KEYB;++j) if((cand>>j)&1) gk[SIG16[j][0]-4] |= (1U<<SIG16[j][1]);
                int64_t ones = 0;
                for(int idx=0; idx<NP; ++idx){
                    const auto &P = data[idx];
                    // Only invert Col 0 (0,4,8,12), Col 1 (1,5,9,13), Col 2 (2,6,10,14)!
                    auto inv_bit = [&](const uint32_t K[16], bool flip14){
                        uint32_t x[16];
                        for(int i=0;i<4;++i) x[i]=K[i]-CONSTS[i];
                        for(int i=0;i<8;++i) x[4+i]=K[4+i]-gk[i];
                        for(int i=0;i<4;++i) x[12+i]=K[12+i]-(P.pub[i]^((flip14 && i==2)?(1U<<13):0U));
                        chacha_iqr(x,0,4,8,12); chacha_iqr(x,1,5,9,13); chacha_iqr(x,2,6,10,14);
                        return (x[2]&1) ^ (x[8]&1) ^ __builtin_parity(x[13]&0x101U);
                    };
                    ones += (inv_bit(P.k1, false) ^ inv_bit(P.k2, true));
                }
                scores[cand] = 1.0 - 2.0*(double)ones/NP; // known positive sign (+0.023)!
            }
            true_sc = scores[true_sig];
            for(int cand=0; cand<(1<<N_KEYB); ++cand){
                if(scores[cand] > best_sc){ best_sc = scores[cand]; best_cand = cand; }
                if(scores[cand] > true_sc) rank_true++;
            }
            int right = N_KEYB - __builtin_popcount((uint32_t)(best_cand ^ true_sig));
            tot_bits_right += right;
            if(best_cand == (int)true_sig) exact_keys++;
            printf("  Key #%d: true=0x%03x (sc=%+.5f, rank=%3d/4096) | recovered=0x%03x (sc=%+.5f) | %2d/%d bits exact!\n",
                   trial, true_sig, true_sc, rank_true, best_cand, best_sc, right, N_KEYB);
        }
        printf("  *** SUMMARY 5r CHACHA20 LIVE BLIND KEY RECOVERY (10 random keys, %.2fs): EXACT 12/12 KEYS=%d/10 | BITS=%d/%d (%.1f%%) ***\n",
               omp_get_wtime()-t_all, exact_keys, tot_bits_right, 10*N_KEYB, 100.0*tot_bits_right/(10*N_KEYB));
    }
    return 0;
}
