#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint64_t RC[24] = {
    0x1ULL,0x8082ULL,0x800000000000808aULL,0x8000000080008000ULL,0x808bULL,0x80000001ULL,
    0x8000000080008081ULL,0x8000000000008009ULL,0x8aULL,0x88ULL,0x80008009ULL,0x8000000aULL,
    0x8000808bULL,0x800000000000008bULL,0x8000000000008089ULL,0x8000000000008003ULL,
    0x8000000000008002ULL,0x8000000000000080ULL,0x800aULL,0x800000008000000aULL,
    0x8000000080008081ULL,0x8000000000008080ULL,0x80000001ULL,0x8000000080008008ULL
};
static inline uint64_t rol(uint64_t x, int n){ return n ? ((x<<n)|(x>>(64-n))) : x; }
static inline void kp_1r(uint64_t A[25], int r){
    uint64_t C0=A[0]^A[5]^A[10]^A[15]^A[20], C1=A[1]^A[6]^A[11]^A[16]^A[21], C2=A[2]^A[7]^A[12]^A[17]^A[22], C3=A[3]^A[8]^A[13]^A[18]^A[23], C4=A[4]^A[9]^A[14]^A[19]^A[24];
    uint64_t D0=C4^rol(C1,1), D1=C0^rol(C2,1), D2=C1^rol(C3,1), D3=C2^rol(C4,1), D4=C3^rol(C0,1);
    uint64_t b0=A[0]^D0, b10=rol(A[1]^D1,1), b20=rol(A[2]^D2,62), b5=rol(A[3]^D3,28), b15=rol(A[4]^D4,27);
    uint64_t b16=rol(A[5]^D0,36), b1=rol(A[6]^D1,44), b11=rol(A[7]^D2,6), b21=rol(A[8]^D3,55), b6=rol(A[9]^D4,20);
    uint64_t b7=rol(A[10]^D0,3), b17=rol(A[11]^D1,10), b2=rol(A[12]^D2,43), b12=rol(A[13]^D3,25), b22=rol(A[14]^D4,39);
    uint64_t b23=rol(A[15]^D0,41), b8=rol(A[16]^D1,45), b18=rol(A[17]^D2,15), b3=rol(A[18]^D3,21), b13=rol(A[19]^D4,8);
    uint64_t b14=rol(A[20]^D0,18), b24=rol(A[21]^D1,2), b9=rol(A[22]^D2,61), b19=rol(A[23]^D3,56), b4=rol(A[24]^D4,14);
    A[0]=b0^((~b1)&b2)^RC[r]; A[1]=b1^((~b2)&b3); A[2]=b2^((~b3)&b4); A[3]=b3^((~b4)&b0); A[4]=b4^((~b0)&b1);
    A[5]=b5^((~b6)&b7); A[6]=b6^((~b7)&b8); A[7]=b7^((~b8)&b9); A[8]=b8^((~b9)&b5); A[9]=b9^((~b5)&b6);
    A[10]=b10^((~b11)&b12); A[11]=b11^((~b12)&b13); A[12]=b12^((~b13)&b14); A[13]=b13^((~b14)&b10); A[14]=b14^((~b10)&b11);
    A[15]=b15^((~b16)&b17); A[16]=b16^((~b17)&b18); A[17]=b17^((~b18)&b19); A[18]=b18^((~b19)&b15); A[19]=b19^((~b15)&b16);
    A[20]=b20^((~b21)&b22); A[21]=b21^((~b22)&b23); A[22]=b22^((~b23)&b24); A[23]=b23^((~b24)&b20); A[24]=b24^((~b20)&b21);
}
static inline bool mask4(const uint64_t A[25]){
    uint64_t C0=A[0]^A[5]^A[10]^A[15]^A[20], C1=A[1]^A[6]^A[11]^A[16]^A[21], C2=A[2]^A[7]^A[12]^A[17]^A[22], C3=A[3]^A[8]^A[13]^A[18]^A[23], C4=A[4]^A[9]^A[14]^A[19]^A[24];
    uint64_t D1=C0^rol(C2,1), D4=C3^rol(C0,1);
    uint64_t b1=rol(A[6]^D1,44), b4=rol(A[24]^D4,14), b15=rol(A[4]^D4,27), b17=rol(A[11]^D1,10);
    return ((b1&1ULL)==0) && ((b4&1ULL)==1) && (((b17>>36)&1ULL)==0) && (((b15>>36)&1ULL)==1);
}
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    uint64_t N = 1ULL << 26;
    uint64_t cnt[2][1344]; memset(cnt, 0, sizeof(cnt));
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        uint64_t lc[2][1344]; memset(lc, 0, sizeof(lc));
        uint64_t seed = 0x21c02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
        uint64_t per_t = N / omp_get_num_threads(), got = 0;
        while(got < per_t){
            uint64_t A1[25]={0}, A2[25]={0};
            for(int i=0;i<20;i++) A1[i]=splitmix64(seed);
            A1[20] = (splitmix64(seed) & 0x00FFFFFFFFFFFFFFULL) | (0x9fULL << 56);
            if(!mask4(A1)) continue;
            got++; memcpy(A2, A1, 200); A2[0]^=1ULL; A2[5]^=1ULL;
            for(int r=0; r<5; r++){
                kp_1r(A1, 12+r); kp_1r(A2, 12+r);
                if(r>=3){
                    int idx = r-3;
                    for(int w=0;w<21;w++){ uint64_t d=A1[w]^A2[w]; while(d){ lc[idx][64*w+__builtin_ctzll(d)]++; d&=d-1; } }
                }
            }
        }
        #pragma omp critical
        for(int idx=0;idx<2;idx++) for(int i=0;i<1344;i++) cnt[idx][i]+=lc[idx][i];
    }
    printf("=== WAVE 21C: LIVE `4/12` & `5/12`-ROUND 4-BIT-MASKED RFC 9861 `TurboSHAKE128` `DL` (ALL 1,344 RATE BITS!, N=2^26, %.2fs) ===\n", omp_get_wtime()-t0);
    for(int idx=0;idx<2;idx++){
        double mb=0; int bi=0, ns=0;
        for(int i=0;i<1344;i++){ double v=fabs(1.0-2.0*(double)cnt[idx][i]/N); if(v*sqrt((double)N)>=6.0) ns++; if(v>mb){mb=v;bi=i;} }
        printf("  TurboSHAKE128 r=%d/12: max|corr|=2^%6.2f (%7.1fσ, L%02d.b%02d, %3d/1344 >=6σ) %s\n",
               idx+4, log2(max(1e-12,mb)), mb*sqrt((double)N), bi/64, bi%64, ns,
               mb*sqrt((double)N)>=6.0 ? "*** LIVE TurboSHAKE128 DL!! ***" : "");
    }
    return 0;
}
