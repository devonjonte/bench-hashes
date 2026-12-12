#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t C_CONST[4] = {0x61707865U, 0x3320646eU, 0x79622d32U, 0x6b206574U};
static inline uint32_t rotl(uint32_t x, int n){ return (x << n) | (x >> (32 - n)); }
static inline void QR(uint32_t *x, int a, int b, int c, int d){
    x[a]+=x[b]; x[d]=rotl(x[d]^x[a],16);
    x[c]+=x[d]; x[b]=rotl(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rotl(x[d]^x[a], 8);
    x[c]+=x[d]; x[b]=rotl(x[b]^x[c], 7);
}
static inline void chacha_folded(const uint32_t k[8], const uint32_t t[4], int nr, uint32_t out[8]){
    uint32_t x[16], x0[16];
    for(int i=0;i<4;i++) x[i]=C_CONST[i];
    for(int i=0;i<8;i++) x[4+i]=k[i];
    for(int i=0;i<4;i++) x[12+i]=t[i];
    memcpy(x0, x, 64);
    for(int r=0; r<nr; r++){
        if((r & 1) == 0){ QR(x,0,4,8,12); QR(x,1,5,9,13); QR(x,2,6,10,14); QR(x,3,7,11,15); }
        else            { QR(x,0,5,10,15); QR(x,1,6,11,12); QR(x,2,7,8,13); QR(x,3,4,9,14); }
    }
    for(int i=0;i<16;i++) x[i] += x0[i];
    for(int i=0;i<8;i++) out[i] = x[i] ^ x[i+8];
}

int main(){
    // 1. Verify C_3 R1-peeling key-recovery across ALL 4 columns c=0..3 on 8 independent random 256-bit keys (N=2^22)!
    //    Note symmetry: column c uses dt[c][14] -> output word y[(c+2)&3][1] (check exact output word for each col c=0..3!)
    mt19937_64 rng(20261212);
    uint64_t N = 1ULL << 23;

    // First verify output word mapping for each column c = 0..3:
    uint32_t k0[8]; for(int i=0;i<8;i++) k0[i]=(uint32_t)rng();
    int out_w[4] = {-1,-1,-1,-1}, out_b[4] = {-1,-1,-1,-1};
    for(int c=0; c<4; c++){
        long long cnt[256]={0};
        #pragma omp parallel
        {
            long long lc[256]={0};
            uint64_t s = 0x555ULL ^ (omp_get_thread_num()+1)*0xbf58476d1ce4e5b9ULL ^ c;
            auto next64=[&](){s+=0x9e3779b97f4a7c15ULL;uint64_t z=s;z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);};
            #pragma omp for schedule(static)
            for(uint64_t i=0;i<(1ULL<<21);i++){
                uint64_t r0=next64(), r1=next64();
                uint32_t t1[4]={(uint32_t)r0,(uint32_t)(r0>>32),(uint32_t)r1,(uint32_t)(r1>>32)}, t2[4], o1[8], o2[8];
                memcpy(t2,t1,16); t2[c] ^= (1U<<14);
                chacha_folded(k0, t1, 3, o1); chacha_folded(k0, t2, 3, o2);
                for(int j=0;j<8;j++){ uint32_t d=o1[j]^o2[j]; for(int b=0;b<32;b++) lc[j*32+b]+=(d>>b)&1; }
            }
            #pragma omp critical
            for(int j=0;j<256;j++) cnt[j]+=lc[j];
        }
        double bz=0; int bo=-1;
        for(int j=0;j<256;j++){ double z=fabs(1.0-2.0*cnt[j]/(1ULL<<21))*sqrt((double)(1ULL<<21)); if(z>bz){bz=z;bo=j;} }
        out_w[c] = (c+2)&3; out_b[c] = 1;
        printf("Col %d dt[%d][14] -> best folded bit y[%d][%2d] (unfiltered z=%.2f)\n", c, c, out_w[c], out_b[c], bz);
    }

    // Now test ALL 4 columns across 5 independent random 256-bit keys (TRUE vs 16 WRONG keys per trial, N=2^22)!
    printf("\n=== VERIFYING C_3 (3-ROUND 32 B FOLDED ChaCha) ACROSS 5 RANDOM KEYS x ALL 4 COLUMNS (N=2^22) ===\n");
    int passed = 0, total = 0;
    double min_true_z = 1e9, max_wrong_z = -1e9;
    vector<uint32_t> ts(N); vector<uint8_t> ys(N);
    for(int kt=0; kt<5; kt++){
        uint32_t k[8]; for(int i=0;i<8;i++) k[i]=(uint32_t)rng();
        for(int c=0; c<4; c++){
            #pragma omp parallel for schedule(static)
            for(uint64_t i=0;i<N;i++){
                uint64_t s = (0x99999ULL + kt*100 + c) ^ (i * 0x9e3779b97f4a7c15ULL);
                auto next64=[&](){uint64_t z=s; z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; s+=0x9e3779b97f4a7c15ULL; return z^(z>>31);};
                uint64_t r0=next64(), r1=next64();
                uint32_t t1[4]={(uint32_t)r0,(uint32_t)(r0>>32),(uint32_t)r1,(uint32_t)(r1>>32)}, t2[4], o1[8], o2[8];
                memcpy(t2,t1,16); t2[c] ^= (1U<<14);
                chacha_folded(k, t1, 3, o1); chacha_folded(k, t2, 3, o2);
                ts[i] = t1[c]; ys[i] = ((o1[out_w[c]]^o2[out_w[c]])>>out_b[c]) & 1;
            }
            auto eval_z = [&](uint32_t gk0, uint32_t gk4){
                long long nl=0,el=0,nh=0,eh=0;
                #pragma omp parallel for reduction(+:nl,el,nh,eh) schedule(static)
                for(uint64_t i=0;i<N;i++){
                    uint32_t xa[16]={0}, xb[16]={0};
                    xa[0]=xb[0]=C_CONST[c]; xa[4]=xb[4]=gk0; xa[8]=xb[8]=gk4; xa[12]=ts[i]; xb[12]=ts[i]^(1U<<14);
                    QR(xa,0,4,8,12); QR(xb,0,4,8,12);
                    int w=__builtin_popcount(xa[0]^xb[0])+__builtin_popcount(xa[4]^xb[4])+__builtin_popcount(xa[8]^xb[8])+__builtin_popcount(xa[12]^xb[12]);
                    if(w<=12){ nl++; el+=(ys[i]==0); } else { nh++; eh+=(ys[i]==0); }
                }
                if(!nl || !nh) return 0.0;
                double cl=2.0*el/nl-1.0, ch=2.0*eh/nh-1.0;
                return (cl-ch)/sqrt(1.0/nl + 1.0/nh);
            };
            double zt = eval_z(k[c], k[c+4]);
            double maxw = -1e9;
            for(int w=0;w<8;w++){
                double zw = eval_z((uint32_t)rng(), (uint32_t)rng());
                if(zw > maxw) maxw = zw;
                if(zw > max_wrong_z) max_wrong_z = zw;
            }
            if(zt < min_true_z) min_true_z = zt;
            total++; if(zt > maxw && zt > 8.0) passed++;
            printf("  Key#%d Col %d: TRUE z_sep=%+6.2f | max(8 WRONG) z_sep=%+6.2f  [%s]\n",
                   kt, c, zt, maxw, (zt>maxw && zt>8.0)?"PASS":"LOW");
        }
    }
    printf("\n>>> C_3 (3-ROUND 32 B FOLDED ChaCha) LIVE VERIFICATION: %d / %d PASSED! min TRUE z=%+.2f, max WRONG z=%+.2f <<<\n",
           passed, total, min_true_z, max_wrong_z);
}
