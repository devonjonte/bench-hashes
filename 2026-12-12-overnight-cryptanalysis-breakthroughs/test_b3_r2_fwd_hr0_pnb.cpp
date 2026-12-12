#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t IV[8] = {
    0x6A09E667u,0xBB67AE85u,0x3C6EF372u,0xA54FF53Au,
    0x510E527Fu,0x9B05688Cu,0x1F83D9ABu,0x5BE0CD19u
};
static inline uint32_t rotr(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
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
static inline int hr0_out_wt(uint32_t a, uint32_t b, uint32_t d1, uint32_t d2, uint32_t &da, uint32_t &db, uint32_t &dc, uint32_t &dd){
    uint32_t a1=a,b1=b,c1=IV[0],dd1=d1; G(a1,b1,c1,dd1);
    uint32_t a2=a,b2=b,c2=IV[0],dd2=d2; G(a2,b2,c2,dd2);
    da=a1^a2; db=b1^b2; dc=c1^c2; dd=dd1^dd2;
    return __builtin_popcount(da)+__builtin_popcount(db)+__builtin_popcount(dc)+__builtin_popcount(dd);
}

int main(){
    mt19937_64 rng(0x20261212B300ULL);
    uint32_t sk[8]; for(int i=0;i<8;i++) sk[i]=(uint32_t)rng();

    printf("=== Part A: Minimum achievable HR0 Col-0 output weight via (sk[0],sk[4]) filtering ===\n");
    for(int bit=0;bit<32;bit++){
        uint32_t dv = 1u << bit;
        int minw = 999, cnt_min = 0;
        uint32_t sda=0,sdb=0,sdc=0,sdd=0;
        for(int t=0;t<100000;t++){
            uint32_t d1 = (uint32_t)(t * 2654435761u);
            uint32_t da,db,dc,dd;
            int w = hr0_out_wt(sk[0],sk[4],d1,d1^dv,da,db,dc,dd);
            if(w < minw){ minw=w; cnt_min=1; sda=da; sdb=db; sdc=dc; sdd=dd; }
            else if(w == minw) cnt_min++;
        }
        if(minw <= 10){
            printf("  dv12=bit %2d: min HR0 out wt = %2d (hit %5d/100k = %.3f) | da=%08x db=%08x dc=%08x dd=%08x\n",
                   bit, minw, cnt_min, cnt_min/1e5, sda, sdb, sdc, sdd);
        }
    }
    // Check 2-bit dv12 too (can dd' cancel a'' carry?!)
    {
        int minw2 = 999; uint32_t bdv2=0, sda=0,sdb=0,sdc=0,sdd=0;
        for(int b1=0;b1<32;b1++) for(int b2=b1+1;b2<32;b2++){
            uint32_t dv = (1u<<b1)|(1u<<b2);
            for(int t=0;t<256;t++){
                uint32_t d1 = (uint32_t)(t * 2654435761u);
                uint32_t da,db,dc,dd;
                int w = hr0_out_wt(sk[0],sk[4],d1,d1^dv,da,db,dc,dd);
                if(w < minw2){ minw2=w; bdv2=dv; sda=da; sdb=db; sdc=dc; sdd=dd; }
            }
        }
        printf("  Best 2-bit dv12=%08x: min HR0 out wt = %d | da=%08x db=%08x dc=%08x dd=%08x\n", bdv2, minw2, sda,sdb,sdc,sdd);
    }

    vector<pair<string, uint32_t>> cands = {
        {"bit15 (d1 MSB)", 1u<<15},
        {"bit14",          1u<<14},
        {"bit27 (b1 MSB)", 1u<<27},
        {"bit3",           1u<<3},
        {"bit7",           1u<<7},
        {"bit31",          1u<<31},
        {"bit15^bit27",    (1u<<15)|(1u<<27)},
    };
    for(int n_hr : {3, 4}){
        printf("\n=== Part B: HR0-FILTERED 32B-Folded BLINCS BLAKE3 (n_hr=%d = %.1f rounds), N=2^23 filtered pairs ===\n", n_hr, n_hr*0.5);
        for(auto &[name, dv] : cands){
            int minw = 999;
            for(int t=0;t<8192;t++){
                uint32_t da,db,dc,dd;
                uint32_t d1 = (uint32_t)(t * 2654435761u);
                minw = min(minw, hr0_out_wt(sk[0],sk[4],d1,d1^dv,da,db,dc,dd));
            }
            const long long N = 1LL << 23;
            long long cnt1[256] = {0};
            long long cnt2[8][32] = {{0}};
            #pragma omp parallel
            {
                mt19937_64 trng(0x55AA0000ULL + (uint64_t)omp_get_thread_num()*1337ULL + dv + n_hr*77);
                long long l1[256] = {0}, l2[8][32] = {{0}};
                long long myN = N / omp_get_num_threads();
                long long got = 0;
                while(got < myN){
                    uint32_t v12 = (uint32_t)trng();
                    uint32_t da,db,dc,dd;
                    if(hr0_out_wt(sk[0],sk[4],v12,v12^dv,da,db,dc,dd) > minw) continue;
                    uint32_t v13 = (uint32_t)trng();
                    uint32_t y1[8], y2[8];
                    b3_fold(sk, v12, v13, n_hr, y1);
                    b3_fold(sk, v12^dv, v13, n_hr, y2);
                    for(int w=0;w<8;w++){
                        uint32_t d = y1[w]^y2[w];
                        uint32_t dx = d ^ (d>>1);
                        for(int b=0;b<32;b++){
                            l1[w*32+b] += (d>>b)&1;
                            if(b<31) l2[w][b] += (dx>>b)&1;
                        }
                    }
                    got++;
                }
                #pragma omp critical
                {
                    for(int i=0;i<256;i++) cnt1[i]+=l1[i];
                    for(int w=0;w<8;w++) for(int b=0;b<31;b++) cnt2[w][b]+=l2[w][b];
                }
            }
            double bestz=0, bestc=0; int bw=-1, bb=-1; string bkind;
            for(int w=0;w<8;w++) for(int b=0;b<32;b++){
                double c = 1.0 - 2.0*cnt1[w*32+b]/N;
                double z = fabs(c)*sqrt((double)N);
                if(z>bestz){ bestz=z; bestc=c; bw=w; bb=b; bkind="1-bit"; }
                if(b<31){
                    double c2 = 1.0 - 2.0*cnt2[w][b]/N;
                    double z2 = fabs(c2)*sqrt((double)N);
                    if(z2>bestz){ bestz=z2; bestc=c2; bw=w; bb=b; bkind="2-adj"; }
                }
            }
            printf("  %-16s (minw=%2d): max_z = %7.2fσ (cor=%+.6f, %s y[%d][%d])\n",
                   name.c_str(), minw, bestz, bestc, bkind.c_str(), bw, bb);
            fflush(stdout);
        }
    }
    return 0;
}
