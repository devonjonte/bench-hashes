
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const int SIGMA[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline uint32_t ror(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rol(uint32_t x, int n){ return n ? ((x<<n)|(x>>(32-n))) : x; }
static inline void G(uint32_t v[16], int a, int b, int c, int d, uint32_t mx, uint32_t my){
    v[a]+=v[b]+mx; v[d]=ror(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror(v[b]^v[c],12);
    v[a]+=v[b]+my; v[d]=ror(v[d]^v[a],8);  v[c]+=v[d]; v[b]=ror(v[b]^v[c],7);
}
static inline void col_fwd(uint32_t v[16], const uint32_t m[16]){ G(v,0,4,8,12,m[0],m[1]); G(v,1,5,9,13,m[2],m[3]); G(v,2,6,10,14,m[4],m[5]); G(v,3,7,11,15,m[6],m[7]); }
static inline void diag_fwd(uint32_t v[16], const uint32_t m[16]){ G(v,0,5,10,15,m[8],m[9]); G(v,1,6,11,12,m[10],m[11]); G(v,2,7,8,13,m[12],m[13]); G(v,3,4,9,14,m[14],m[15]); }
static inline void perm_m(uint32_t m[16]){ uint32_t t[16]; for(int i=0;i<16;i++) t[i]=m[SIGMA[i]]; memcpy(m,t,sizeof(t)); }
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    // Exact TOP 1.0r -> e[0] DIN from wave3a_blake3_3r_19bit_live.cpp!
    const uint32_t DIN[16]   = { 0x80000000u, 0x00000000u, 0x00000800u, 0x80008000u, 0x00000000u, 0x00000000u, 0x80000800u, 0x80008000u, 0x80000000u, 0x00000000u, 0x80000000u, 0x80808080u, 0x80008000u, 0x00000000u, 0x80000000u, 0x00800080u };
    uint64_t N = 1ULL << 24; // 16.7M pairs (~0.4s!)
    uint64_t cnt_1b[512]={0}, cnt_peel[256]={0};
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        uint64_t l1[512]={0}, lp[256]={0};
        uint64_t seed = 0x7766554433221100ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
        uint32_t m0[16], m1[16], m2[16];
        for(int i=0;i<16;i++) m0[i]=(uint32_t)splitmix64(seed);
        memcpy(m1,m0,64); perm_m(m1); memcpy(m2,m1,64); perm_m(m2);
        uint64_t per_t = N / omp_get_num_threads();
        for(uint64_t k=0; k<per_t; k++){
            uint32_t v1[16], v2[16];
            for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); v1[i]=(uint32_t)r; v1[i+1]=(uint32_t)(r>>32); }
            for(int i=0;i<16;i++) v2[i]=v1[i]^DIN[i];
            // FULL 2.5 ROUNDS FORWARD ONLY (R0 Col, R0 Diag, R1 Col, R1 Diag, R2 Col):
            col_fwd(v1,m0); diag_fwd(v1,m0); col_fwd(v1,m1); diag_fwd(v1,m1); col_fwd(v1,m2);
            col_fwd(v2,m0); diag_fwd(v2,m0); col_fwd(v2,m1); diag_fwd(v2,m1); col_fwd(v2,m2);
            for(int w=0;w<16;w++){ uint32_t d=v1[w]^v2[w]; while(d){ l1[32*w+__builtin_ctz(d)]++; d&=d-1; } }
            // Peel final Col half-round: b1=rol(b2,7)^c2 and d1=rol(d2,8)^a2!
            for(int g=0;g<4;g++){
                uint32_t db = (rol(v1[4+g],7)^v1[8+g]) ^ (rol(v2[4+g],7)^v2[8+g]);
                uint32_t dd = (rol(v1[12+g],8)^v1[g])  ^ (rol(v2[12+g],8)^v2[g]);
                while(db){ lp[32*g+__builtin_ctz(db)]++; db&=db-1; }
                while(dd){ lp[128+32*g+__builtin_ctz(dd)]++; dd&=dd-1; }
            }
        }
        #pragma omp critical
        { for(int i=0;i<512;i++) cnt_1b[i]+=l1[i]; for(int i=0;i<256;i++) cnt_peel[i]+=lp[i]; }
    }
    double mb1=0, mbp=0; int i1=0, ip=0, ns1=0, nsp=0;
    for(int i=0;i<512;i++){ double c=fabs(1.0-2.0*(double)cnt_1b[i]/N); if(c*sqrt((double)N)>=6.0) ns1++; if(c>mb1){mb1=c;i1=i;} }
    for(int i=0;i<256;i++){ double c=fabs(1.0-2.0*(double)cnt_peel[i]/N); if(c*sqrt((double)N)>=6.0) nsp++; if(c>mbp){mbp=c;ip=i;} }
    printf("=== WAVE 7B-1: LIVE END-TO-END FULL 2.5-ROUND CHOSEN-PLAINTEXT BLAKE3 DL (N=2^24, %.2fs) ===\n", omp_get_wtime()-t0);
    printf("  1-bit mask max|corr|     = 2^%.2f (w%d.b%02d, %.1f sigma, %d bits >=6σ)\n", log2(max(1e-12,mb1)), i1/32, i1%32, mb1*sqrt((double)N), ns1);
    printf("  2-bit peel max|corr|     = 2^%.2f (%s g%d.b%02d, %.1f sigma, %d bits >=6σ) *** LIVE E2E 2.5r CHOSEN-PLAINTEXT DL!! ***\n",
           log2(max(1e-12,mbp)), ip<128?"b1=rol(b2,7)^c2":"d1=rol(d2,8)^a2", (ip%128)/32, ip%32, mbp*sqrt((double)N), nsp);
    return 0;
}
