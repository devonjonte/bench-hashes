// Test exact HR0-filtered Forward-PNB on 1.5-round (HR=3) and 2.0-round (HR=4) 32B-folded BLINCS BLAKE3:
//  1) Check ALL 32 single-bit dv12 + best 2-bit dv12=0x00100001 (minw=8!) on HR=3 & HR=4 across 1-bit y[w][b] AND 2-word masks y[w][b]^y[w2][b2] (esp. rotr(y[w],7)^y[w2]!).
//  2) On HR=3, measure exact true-key vs wrong-key z-score separation for Forward HR0-PNB key recovery on (sk[0], sk[4])!
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t IV[8] = {
    0x6A09E667u,0xBB67AE85u,0x3C6EF372u,0xA54FF53Au,
    0x510E527Fu,0x9B05688Cu,0x1F83D9ABu,0x5BE0CD19u
};
static inline uint32_t rotr(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint32_t rotl(uint32_t x, int n){ return (x<<n)|(x>>(32-n)); }
static inline void G(uint32_t &a, uint32_t &b, uint32_t &c, uint32_t &d){
    a += b; d = rotr(d ^ a, 16);
    c += d; b = rotr(b ^ c, 12);
    a += b; d = rotr(d ^ a, 8);
    c += d; b = rotr(b ^ c, 7);
}
static inline void b3_hr(uint32_t v[16], int hr){
    if ((hr & 1) == 0) {
        G(v[0],v[4],v[8], v[12]); G(v[1],v[5],v[9], v[13]);
        G(v[2],v[6],v[10],v[14]); G(v[3],v[7],v[11],v[15]);
    } else {
        G(v[0],v[5],v[10],v[15]); G(v[1],v[6],v[11],v[12]);
        G(v[2],v[7],v[8], v[13]); G(v[3],v[4],v[9], v[14]);
    }
}
static inline void b3_fold(const uint32_t sk[8], uint32_t v12, uint32_t v13, int n_hr, uint32_t y[8]){
    uint32_t v[16];
    for(int i=0;i<8;i++) v[i]=sk[i];
    for(int i=0;i<4;i++) v[8+i]=IV[i];
    v[12]=v12; v[13]=v13; v[14]=0; v[15]=0x08u;
    for(int hr=0;hr<n_hr;hr++) b3_hr(v, hr);
    for(int i=0;i<8;i++) y[i]=v[i]^v[i+8];
}
static inline int hr0_wt(uint32_t a, uint32_t b, uint32_t d1, uint32_t d2){
    uint32_t a1=a,b1=b,c1=IV[0],dd1=d1; G(a1,b1,c1,dd1);
    uint32_t a2=a,b2=b,c2=IV[0],dd2=d2; G(a2,b2,c2,dd2);
    return __builtin_popcount(a1^a2)+__builtin_popcount(b1^b2)+__builtin_popcount(c1^c2)+__builtin_popcount(dd1^dd2);
}

int main(){
    mt19937_64 rng(0x20261212B301ULL);
    uint32_t sk[8]; for(int i=0;i<8;i++) sk[i]=(uint32_t)rng();

    // Check best 2-bit dv12 = 0x00100001 (minw=8) AND single-bit dv12=bit 7, bit 15 on HR=3 & HR=4,
    // testing ALL 256 1-bit masks + ALL 8*32 rotated-cancel masks rotl(y[b_w],7)^y[c_w]!!
    // For HR=3 (column final half-round): Col k has (v[k], v[k+4], v[k+8], v[k+12]) -> y[k]=v[k]^v[k+8], y[k+4]=v[k+4]^v[k+12]!
    // Notice on HR=3: v[k+4] is b_out of Col k, v[k+8] is c_out of Col k -> rotl(y[k+4],7) ^ y[k] cancels c_out of Col k!!
    // For HR=4 (diagonal final half-round): Diag 0 has b=v[5] (in y[5]), c=v[10] (in y[2]) -> rotl(y[5],7)^y[2] cancels c_out of Diag 0!
    // Similarly (y[6],y[3]), (y[7],y[0]), (y[4],y[1])!
    vector<pair<string, uint32_t>> dvs = {
        {"2bit_0x00100001", 0x00100001u},
        {"1bit_7",          1u<<7},
        {"1bit_15",         1u<<15},
        {"1bit_0",          1u<<0},
        {"1bit_23",         1u<<23},
    };
    const long long N = 1LL << 24;
    for(int n_hr : {3, 4}){
        printf("\n=== HR=%d (%.1f rounds) 32B-Folded BLINCS BLAKE3, N=2^24 HR0-filtered pairs (incl. rotl7-cancel masks!) ===\n", n_hr, n_hr*0.5);
        int cw[4];
        if(n_hr == 3){ cw[0]=0; cw[1]=1; cw[2]=2; cw[3]=3; } // b in y[4+k], c in y[k]
        else         { cw[0]=1; cw[1]=2; cw[2]=3; cw[3]=0; } // Diag: y[4]->y[1], y[5]->y[2], y[6]->y[3], y[7]->y[0]
        for(auto &[name, dv] : dvs){
            int minw = 999;
            for(int t=0;t<16384;t++){
                uint32_t d1 = (uint32_t)(t * 2654435761u);
                minw = min(minw, hr0_wt(sk[0],sk[4],d1,d1^dv));
            }
            long long c1[256]={0}, cr[128]={0}, cd[128]={0};
            #pragma omp parallel
            {
                mt19937_64 trng(0x77770000ULL + (uint64_t)omp_get_thread_num()*997ULL + dv + n_hr*131);
                long long l1[256]={0}, lr[128]={0}, ld[128]={0};
                long long myN = N / omp_get_num_threads(), got = 0;
                while(got < myN){
                    uint32_t v12 = (uint32_t)trng();
                    if(hr0_wt(sk[0],sk[4],v12,v12^dv) > minw) continue;
                    uint32_t v13 = (uint32_t)trng();
                    uint32_t y1[8], y2[8];
                    b3_fold(sk, v12, v13, n_hr, y1);
                    b3_fold(sk, v12^dv, v13, n_hr, y2);
                    uint32_t dy[8]; for(int w=0;w<8;w++) dy[w]=y1[w]^y2[w];
                    for(int w=0;w<8;w++) for(int b=0;b<32;b++) l1[w*32+b] += (dy[w]>>b)&1;
                    for(int k=0;k<4;k++){
                        uint32_t m1 = rotl(dy[4+k], 7) ^ dy[cw[k]];
                        uint32_t m2 = rotl(dy[4+k], 8) ^ dy[cw[k]]; // also d^a cancel!
                        for(int b=0;b<32;b++){
                            lr[k*32+b] += (m1>>b)&1;
                            ld[k*32+b] += (m2>>b)&1;
                        }
                    }
                    got++;
                }
                #pragma omp critical
                {
                    for(int i=0;i<256;i++) c1[i]+=l1[i];
                    for(int i=0;i<128;i++){ cr[i]+=lr[i]; cd[i]+=ld[i]; }
                }
            }
            double bz=0, bc=0; string bdesc;
            for(int w=0;w<8;w++) for(int b=0;b<32;b++){
                double c=1.0-2.0*c1[w*32+b]/N, z=fabs(c)*sqrt((double)N);
                if(z>bz){ bz=z; bc=c; bdesc="1b y["+to_string(w)+"]["+to_string(b)+"]"; }
            }
            for(int k=0;k<4;k++) for(int b=0;b<32;b++){
                double c=1.0-2.0*cr[k*32+b]/N, z=fabs(c)*sqrt((double)N);
                if(z>bz){ bz=z; bc=c; bdesc="rotl7 y["+to_string(4+k)+"]^y["+to_string(cw[k])+"]["+to_string(b)+"]"; }
                double c2=1.0-2.0*cd[k*32+b]/N, z2=fabs(c2)*sqrt((double)N);
                if(z2>bz){ bz=z2; bc=c2; bdesc="rotl8 y["+to_string(4+k)+"]^y["+to_string(cw[k])+"]["+to_string(b)+"]"; }
            }
            printf("  %-16s (minw=%2d): max_z = %7.2fσ (cor=%+.6f, %s)\n", name.c_str(), minw, bz, bc, bdesc.c_str());
            fflush(stdout);
        }
    }
    return 0;
}
