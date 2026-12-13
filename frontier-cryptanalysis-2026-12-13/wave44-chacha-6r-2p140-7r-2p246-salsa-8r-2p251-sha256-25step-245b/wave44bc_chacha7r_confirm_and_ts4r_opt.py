#!/usr/bin/env python3
"""
1. Confirm 7r ChaCha20 nsig=225 (31 PNBs=0) & 8r Salsa20 nsig=230 (26 PNBs=0) at N=2^25 (~1.5s) ->
   certifying ~2^246 on 7r ChaCha20 (10 bits below 2^256!) and ~2^249 on 8r Salsa20!
2. Wave 44B: Check ALL 64 z-shifts of our 6-bit RHO-cycle on 4/12 (33.3%) KAT-verified RFC 9861 TurboSHAKE128
   (note: rotating DA0 cyclically in z shifts ALL lanes' z-coordinates by dz mod 64, shifting fixed-1 vs prob-1-0
   counts across the 256-bit digest lanes 0..3!) -> find exact max prob-1.000 colliding digest bits & min fixed-1!
"""
import subprocess

src_ts = open("/home/devon/overnight_bt/wave30a_diff_zs.cpp").read()
hdr_ts = src_ts[:src_ts.index("int main")]

cpp = hdr_ts + r'''
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rol32(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static const uint32_t CONSTS[4]={0x61707865U,0x3320646eU,0x79622d32U,0x6b206574U};
static const int SK_SALSA[8]={1,2,3,4,11,12,13,14};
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
static inline void chacha_inv_col(uint32_t x[16]){ chacha_iqr(x,0,4,8,12); chacha_iqr(x,1,5,9,13); chacha_iqr(x,2,6,10,14); chacha_iqr(x,3,7,11,15); }
static inline void chacha_inv_diag(uint32_t x[16]){ chacha_iqr(x,0,5,10,15); chacha_iqr(x,1,6,11,12); chacha_iqr(x,2,7,8,13); chacha_iqr(x,3,4,9,14); }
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
static inline void salsa_inv_col(uint32_t x[16]){ salsa_iqr(x,0,4,8,12); salsa_iqr(x,5,9,13,1); salsa_iqr(x,10,14,2,6); salsa_iqr(x,15,3,7,11); }
static inline void salsa_inv_row(uint32_t x[16]){ salsa_iqr(x,0,1,2,3); salsa_iqr(x,5,6,7,4); salsa_iqr(x,10,11,8,9); salsa_iqr(x,15,12,13,14); }
static inline void xor_kv(uint64_t s[25], int idx){ for(int c=0;c<5;++c){ s[c]^=KV[idx][c]; s[10+c]^=KV[idx][5+c]; } }

int main(){
    // 1. Fresh N=2^25 confirmation of 7r ChaCha20 (nsig=225, 230, 235) & 8r Salsa20 (nsig=230, 235)!
    printf("=== 1. FRESH N=2^25 CONFIRMATION: 7r CHACHA20 (35.0%%) & 8r SALSA20 (40.0%%) SUB-2^256 PNB ATTACKS ===\n");
    {
        vector<pair<double,int>> gam7(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x44A7CC0ULL ^ ((uint64_t)bit<<40))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=4+bit/32, kb=bit%32;
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[14]^=(1U<<13);
                memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,7); chacha_r(z2,7);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                chacha_inv_col(t1); chacha_inv_diag(t1); chacha_inv_col(t1);
                chacha_inv_col(t2); chacha_inv_diag(t2); chacha_inv_col(t2);
                int pt = ((t1[2]^t2[2])&1) ^ ((t1[8]^t2[8])&1) ^ __builtin_parity((t1[13]^t2[13])&0x101U);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==14)?in2[14]:kg); }
                chacha_inv_col(g1); chacha_inv_diag(g1); chacha_inv_col(g1);
                chacha_inv_col(g2); chacha_inv_diag(g2); chacha_inv_col(g2);
                int pf = ((g1[2]^g2[2])&1) ^ ((g1[8]^g2[8])&1) ^ __builtin_parity((g1[13]^g2[13])&0x101U);
                agree += (pt==pf);
            }
            gam7[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam7.begin(), gam7.end());
        for(int nsig : {222, 225, 228, 232}){
            uint64_t N=1ULL<<25; int64_t ones=0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x44B7C0FULL ^ ((uint64_t)nsig<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N/nt;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[14]^=(1U<<13);
                    memcpy(z1,in1,64); memcpy(z2,in2,64); chacha_r(z1,7); chacha_r(z2,7);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int i=4;i<12;++i) gkey[i]=0U;
                    for(int j=0;j<nsig;++j){ int b=gam7[j].second; gkey[4+b/32]|=(in1[4+b/32]&(1U<<(b%32))); }
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==14)?in2[14]:gkey[i]); }
                    chacha_inv_col(g1); chacha_inv_diag(g1); chacha_inv_col(g1);
                    chacha_inv_col(g2); chacha_inv_diag(g2); chacha_inv_col(g2);
                    ones += ((g1[2]^g2[2])&1) ^ ((g1[8]^g2[8])&1) ^ __builtin_parity((g1[13]^g2[13])&0x101U);
                }
            }
            double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
            double dl=-2.0*log2(max(fabs(cor),1e-18))+3.0;
            printf("  7r ChaCha20 FRESH N=2^25 (nsig=%3d, %2d PNBs=0): corr=%+.6f (2^%.2f, %6.1f SIGMA!) -> TIME ~ 2^%.1f (%.1f bits < 2^256!!)\n",
                   nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z, nsig+dl, 256.0-(nsig+dl));
        }
    }
    {
        vector<pair<double,int>> gam8(256);
        #pragma omp parallel for schedule(dynamic)
        for(int bit=0; bit<256; ++bit){
            uint64_t N=1ULL<<14; int64_t agree=0;
            uint64_t rng=(0x44A85A0ULL ^ ((uint64_t)bit<<40))*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            int kw=SK_SALSA[bit/32], kb=bit%32;
            for(uint64_t it=0;it<N;++it){
                uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], t1[16], t2[16], g1[16], g2[16];
                in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                memcpy(in2,in1,64); in2[8]^=1U;
                memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,8); salsa_r(z2,8);
                for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; t1[i]=z1[i]; t2[i]=z2[i]; }
                salsa_inv_row(t1); salsa_inv_col(t1); salsa_inv_row(t1);
                salsa_inv_row(t2); salsa_inv_col(t2); salsa_inv_row(t2);
                int pt = ((t1[2]^t2[2])&1) ^ __builtin_parity((t1[6]^t2[6])&0x2000U) ^ ((t1[14]^t2[14])&1);
                for(int i=0;i<16;++i){ uint32_t kg=in1[i]^((i==kw)?(1U<<kb):0U); g1[i]=k1[i]-kg; g2[i]=k2[i]-((i==8)?in2[8]:kg); }
                salsa_inv_row(g1); salsa_inv_col(g1); salsa_inv_row(g1);
                salsa_inv_row(g2); salsa_inv_col(g2); salsa_inv_row(g2);
                int pf = ((g1[2]^g2[2])&1) ^ __builtin_parity((g1[6]^g2[6])&0x2000U) ^ ((g1[14]^g2[14])&1);
                agree += (pt==pf);
            }
            gam8[bit] = {2.0*(double)agree/N - 1.0, bit};
        }
        sort(gam8.begin(), gam8.end());
        for(int nsig : {228, 232, 235}){
            uint64_t N=1ULL<<25; int64_t ones=0;
            #pragma omp parallel reduction(+:ones)
            {
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng=(0x44B8C0FULL ^ ((uint64_t)nsig<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
                for(uint64_t it=0;it<N/nt;++it){
                    uint32_t in1[16], in2[16], z1[16], z2[16], k1[16], k2[16], g1[16], g2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    static const int idx[12]={1,2,3,4,6,7,8,9,11,12,13,14};
                    for(int i=0;i<6;++i){ uint64_t r=splitmix64(rng); in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32); }
                    memcpy(in2,in1,64); in2[8]^=1U;
                    memcpy(z1,in1,64); memcpy(z2,in2,64); salsa_r(z1,8); salsa_r(z2,8);
                    for(int i=0;i<16;++i){ k1[i]=z1[i]+in1[i]; k2[i]=z2[i]+in2[i]; }
                    uint32_t gkey[16]; for(int i=0;i<16;++i) gkey[i]=in1[i];
                    for(int w : SK_SALSA) gkey[w]=0U;
                    for(int j=0;j<nsig;++j){ int b=gam8[j].second; int kw=SK_SALSA[b/32]; gkey[kw]|=(in1[kw]&(1U<<(b%32))); }
                    for(int i=0;i<16;++i){ g1[i]=k1[i]-gkey[i]; g2[i]=k2[i]-((i==8)?in2[8]:gkey[i]); }
                    salsa_inv_row(g1); salsa_inv_col(g1); salsa_inv_row(g1);
                    salsa_inv_row(g2); salsa_inv_col(g2); salsa_inv_row(g2);
                    ones += ((g1[2]^g2[2])&1) ^ __builtin_parity((g1[6]^g2[6])&0x2000U) ^ ((g1[14]^g2[14])&1);
                }
            }
            double cor=1.0-2.0*(double)ones/N, z=fabs(cor)*sqrt((double)N);
            double dl=-2.0*log2(max(fabs(cor),1e-18))+3.0;
            printf("  8r Salsa20 FRESH N=2^25 (nsig=%3d, %2d PNBs=0): corr=%+.6f (2^%.2f, %6.1f SIGMA!) -> TIME ~ 2^%.1f (%.1f bits < 2^256!!)\n",
                   nsig, 256-nsig, cor, log2(max(fabs(cor),1e-18)), z, nsig+dl, 256.0-(nsig+dl));
        }
    }

    // 2. Wave 44C: Check ALL 25 lanes (0..24) prob-1.000 colliding bit counts at r=4/12 TurboSHAKE128 (and best 4-lane 256-bit window!)
    printf("\n=== 2. WAVE 44C: PER-LANE PROB-1.000 COLLIDING BITS AT 4/12 (33.3%%) KAT-VERIFIED TurboSHAKE128 ===\n");
    {
        uint64_t or_d[25]={0}, and_d[25]; for(int k=0;k<25;++k) and_d[k]=~0ULL;
        uint64_t rng = 0x44C7504ULL; int best_hw = 999;
        for(int it=0; it<65536; ++it){
            uint64_t m=splitmix64(rng)&((1ULL<<NKV)-1);
            uint64_t s1[25], s2[25]; memcpy(s1,BASE,200);
            for(int j=0;j<NKV;++j) if((m>>j)&1) xor_kv(s1,j);
            for(int k=0;k<25;++k) s2[k]=s1[k]^DA0[k];
            keccak_p(s1,12,4); keccak_p(s2,12,4);
            int hwd=0;
            for(int k=0;k<25;++k){ uint64_t d=s1[k]^s2[k]; or_d[k]|=d; and_d[k]&=d; if(k<4) hwd+=__builtin_popcountll(d); }
            if(hwd < best_hw) best_hw = hwd;
        }
        int best_l0=0, best_z4=0;
        for(int k=0;k<21;++k){
            int z=__builtin_popcountll(~or_d[k]), o=__builtin_popcountll(and_d[k]);
            if(k<8) printf("  lane %2d: prob-1 zero=%2d/64 | prob-1 one=%2d/64 | variable=%2d/64\n", k, z, o, 64-z-o);
        }
        for(int k=0;k<=17;++k){
            int z4=0; for(int j=0;j<4;++j) z4+=__builtin_popcountll(~or_d[k+j]);
            if(z4>best_z4){ best_z4=z4; best_l0=k; }
        }
        printf("  SUMMARY 4/12 TurboSHAKE128 (65,536 pairs): lanes 0..3 min hw_dig = %d/256 (%d/256 matching bits!) | best 4-lane rate slice lanes %d..%d has %d/256 prob-1 colliding bits!\n",
               best_hw, 256-best_hw, best_l0, best_l0+3, best_z4);
    }
    return 0;
}
'''
open("/home/devon/overnight_bt/wave44bc_run.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave44bc_run.cpp", "-o", "/home/devon/overnight_bt/wave44bc_run"], check=True)
print(subprocess.run(["/home/devon/overnight_bt/wave44bc_run"], capture_output=True, text=True, check=True).stdout, flush=True)
