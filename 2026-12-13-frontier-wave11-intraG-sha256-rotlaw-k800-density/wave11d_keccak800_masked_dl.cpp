/*
 * WAVE 11D — `H4` (`Keccak[800]`, r=544, c=256, w=32, pad=0x81):
 * Live 4-bit-masked 2-bit CP-kernel `(0,0)[0] ^ (0,1)[0]` `DL` at `r = 3, 4, 5` (`N = 2^26` accepted pairs, ~1s)!
 * Direct apples-to-apples lane-width (`w=32` vs `w=64`) comparison with Wave 10A's `129.7σ` `SHA3-256-r4` `DL`!
 */
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static const uint32_t RC32[6] = {0x00000001u,0x00008082u,0x0000808au,0x80008000u,0x0000808bu,0x80000001u};
static inline uint32_t rol32(uint32_t x, int n){ n&=31; return n ? ((x<<n)|(x>>(32-n))) : x; }
static inline void k800_1r(uint32_t A[25], int r){
    uint32_t C0=A[0]^A[5]^A[10]^A[15]^A[20], C1=A[1]^A[6]^A[11]^A[16]^A[21], C2=A[2]^A[7]^A[12]^A[17]^A[22], C3=A[3]^A[8]^A[13]^A[18]^A[23], C4=A[4]^A[9]^A[14]^A[19]^A[24];
    uint32_t D0=C4^rol32(C1,1), D1=C0^rol32(C2,1), D2=C1^rol32(C3,1), D3=C2^rol32(C4,1), D4=C3^rol32(C0,1);
    uint32_t b0=A[0]^D0, b10=rol32(A[1]^D1,1), b20=rol32(A[2]^D2,30), b5=rol32(A[3]^D3,28), b15=rol32(A[4]^D4,27);
    uint32_t b16=rol32(A[5]^D0,4), b1=rol32(A[6]^D1,12), b11=rol32(A[7]^D2,6), b21=rol32(A[8]^D3,23), b6=rol32(A[9]^D4,20);
    uint32_t b7=rol32(A[10]^D0,3), b17=rol32(A[11]^D1,10), b2=rol32(A[12]^D2,11), b12=rol32(A[13]^D3,25), b22=rol32(A[14]^D4,7);
    uint32_t b23=rol32(A[15]^D0,9), b8=rol32(A[16]^D1,13), b18=rol32(A[17]^D2,15), b3=rol32(A[18]^D3,21), b13=rol32(A[19]^D4,8);
    uint32_t b14=rol32(A[20]^D0,18), b24=rol32(A[21]^D1,2), b9=rol32(A[22]^D2,29), b19=rol32(A[23]^D3,24), b4=rol32(A[24]^D4,14);
    A[0]=b0^((~b1)&b2)^RC32[r]; A[1]=b1^((~b2)&b3); A[2]=b2^((~b3)&b4); A[3]=b3^((~b4)&b0); A[4]=b4^((~b0)&b1);
    A[5]=b5^((~b6)&b7); A[6]=b6^((~b7)&b8); A[7]=b7^((~b8)&b9); A[8]=b8^((~b9)&b5); A[9]=b9^((~b5)&b6);
    A[10]=b10^((~b11)&b12); A[11]=b11^((~b12)&b13); A[12]=b12^((~b13)&b14); A[13]=b13^((~b14)&b10); A[14]=b14^((~b10)&b11);
    A[15]=b15^((~b16)&b17); A[16]=b16^((~b17)&b18); A[17]=b17^((~b18)&b19); A[18]=b18^((~b19)&b15); A[19]=b19^((~b15)&b16);
    A[20]=b20^((~b21)&b22); A[21]=b21^((~b22)&b23); A[22]=b22^((~b23)&b24); A[23]=b23^((~b24)&b20); A[24]=b24^((~b20)&b21);
}
static inline bool check_mask4(const uint32_t A[25]){
    uint32_t C0=A[0]^A[5]^A[10]^A[15]^A[20], C1=A[1]^A[6]^A[11]^A[16]^A[21], C2=A[2]^A[7]^A[12]^A[17]^A[22], C3=A[3]^A[8]^A[13]^A[18]^A[23], C4=A[4]^A[9]^A[14]^A[19]^A[24];
    uint32_t D1=C0^rol32(C2,1), D4=C3^rol32(C0,1);
    uint32_t b1=rol32(A[6]^D1,12), b4=rol32(A[24]^D4,14), b15=rol32(A[4]^D4,27), b17=rol32(A[11]^D1,10);
    // b0[0] active -> b1[0]=0, b4[0]=1; b16[4] active (36%32=4!) -> b17[4]=0, b15[4]=1!
    return ((b1&1u)==0) && ((b4&1u)==1) && (((b17>>4)&1u)==0) && (((b15>>4)&1u)==1);
}
static inline uint64_t splitmix64(uint64_t &x){ uint64_t z=(x+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); }

int main(){
    uint64_t N = 1ULL << 26;
    uint64_t cnt[2][256]; memset(cnt, 0, sizeof(cnt));
    double t0 = omp_get_wtime();
    #pragma omp parallel
    {
        uint64_t lc[2][256]; memset(lc, 0, sizeof(lc));
        uint64_t seed = 0x11d02026ULL ^ (uint64_t)(omp_get_thread_num()*1000033);
        uint64_t per_t = N / omp_get_num_threads(), got = 0;
        while(got < per_t){
            uint32_t A1[25]={0}, A2[25]={0};
            for(int i=0;i<16;i+=2){ uint64_t r=splitmix64(seed); A1[i]=(uint32_t)r; A1[i+1]=(uint32_t)(r>>32); }
            A1[16] = ((uint32_t)splitmix64(seed) & 0x00FFFFFFu) | (0x81u << 24);
            if(!check_mask4(A1)) continue;
            got++; memcpy(A2, A1, sizeof(A1)); A2[0]^=1u; A2[5]^=1u;
            for(int r=0;r<5;r++){
                k800_1r(A1, r); k800_1r(A2, r);
                if(r>=3){
                    int idx = r-3;
                    for(int w=0;w<8;w++){ uint32_t d=A1[w]^A2[w]; while(d){ lc[idx][32*w+__builtin_ctz(d)]++; d&=d-1; } }
                }
            }
        }
        #pragma omp critical
        for(int idx=0;idx<2;idx++) for(int i=0;i<256;i++) cnt[idx][i]+=lc[idx][i];
    }
    printf("=== WAVE 11D: 4-BIT-MASKED 2-BIT CP-KERNEL `Keccak[800]` (w=32) `DL` (N=2^26, %.2fs) ===\n", omp_get_wtime()-t0);
    for(int idx=0;idx<2;idx++){
        double mb=0; int bi=0, ns=0;
        for(int i=0;i<256;i++){ double c=fabs(1.0-2.0*(double)cnt[idx][i]/N); if(c*sqrt((double)N)>=6.0) ns++; if(c>mb){mb=c;bi=i;} }
        printf("  r=%d: max|corr|=2^%6.2f (L%d.b%02d, %7.1fσ, %3d/256 >=6σ) %s\n",
               idx+4, log2(max(1e-12,mb)), bi/32, bi%32, mb*sqrt((double)N), ns,
               mb*sqrt((double)N) >= 6.0 ? "*** LIVE Keccak[800] DL!! ***" : "");
    }
    return 0;
}
