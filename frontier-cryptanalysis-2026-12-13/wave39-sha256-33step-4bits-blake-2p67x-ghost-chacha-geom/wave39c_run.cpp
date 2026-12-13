
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t ror32(uint32_t x, int n){ return (x>>n)|(x<<(32-n)); }
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static inline uint64_t splitmix64(uint64_t &s){
    uint64_t z=(s+=0x9e3779b97f4a7c15ULL); z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31);
}
static const uint32_t B3[][6]={   {257U,257U,3U,0U,259U,33554434U},
  {257U,257U,2U,0U,387U,33554435U},
  {71681U,402755585U,268435456U,4097U,32768U,256U},
  {1572889U,1146897U,65536U,1048577U,8U,268435456U},
  {2147483776U,2147483776U,1U,0U,2147483777U,16777217U},
  {16777217U,16777217U,33554432U,0U,50331649U,33685504U},
  {1146896U,1114137U,1U,65552U,524288U,4096U},
  {1572865U,1048593U,50331672U,1048576U,33554433U,33685504U},
  {16777217U,16777217U,33554432U,0U,41943041U,33751040U} };
static const uint64_t B2[][6]={   {65537ULL,65537ULL,131072ULL,0ULL,196609ULL,131074ULL},
  {9223512774343131136ULL,9223512774343131136ULL,1ULL,0ULL,9223512774343131137ULL,281474976710657ULL},
  {385ULL,1099511628033ULL,1649267638272ULL,256ULL,131073ULL,131074ULL},
  {281474976710657ULL,281474976710657ULL,3ULL,0ULL,281474976710659ULL,562949953421314ULL},
  {281474976710657ULL,281474976710657ULL,2ULL,0ULL,422212465065986ULL,844424930131970ULL},
  {65537ULL,65537ULL,196608ULL,0ULL,229377ULL,196610ULL} };
int main(){
    uint64_t N=1ULL<<24;
    printf("  BLAKE3 (32b) 0.5r Col W_ff==4 (pred single-trail = 0.062500, N=2^24, mx=my=0 vs rand mx,my):\n");
    for(int m=0; m<(int)(sizeof(B3)/sizeof(B3[0])); ++m){
        int64_t o0=0, or_=0;
        #pragma omp parallel reduction(+:o0,or_)
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x39CB300ULL ^ ((uint64_t)m<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0;it<N/nt;++it){
                uint64_t r1=splitmix64(rng), r2=splitmix64(rng), r3=splitmix64(rng);
                uint32_t a=(uint32_t)r1, b=(uint32_t)(r1>>32), c=(uint32_t)r2, d=(uint32_t)(r2>>32);
                int pin=__builtin_parity(a&B3[m][0])^__builtin_parity(b&B3[m][1])^__builtin_parity(c&B3[m][2])^__builtin_parity(d&B3[m][3]);
                // m=0
                { uint32_t aa=a,bb=b,cc=c,dd=d; aa+=bb; dd=ror32(dd^aa,16); cc+=dd; bb=ror32(bb^cc,12); aa+=bb; dd=ror32(dd^aa,8); cc+=dd; bb=ror32(bb^cc,7);
                   o0 += (pin ^ __builtin_parity((aa^cc)&B3[m][4]) ^ __builtin_parity((bb^dd)&B3[m][5])); }
                // fixed rand mx,my (single random key)
                { uint32_t aa=a,bb=b,cc=c,dd=d; aa+=bb+0x12345678U; dd=ror32(dd^aa,16); cc+=dd; bb=ror32(bb^cc,12); aa+=bb+0x9abcdef0U; dd=ror32(dd^aa,8); cc+=dd; bb=ror32(bb^cc,7);
                   or_ += (pin ^ __builtin_parity((aa^cc)&B3[m][4]) ^ __builtin_parity((bb^dd)&B3[m][5])); }
            }
        }
        double c0=1.0-2.0*(double)o0/N, cr=1.0-2.0*(double)or_/N;
        printf("    B3 #%d out=(%08x,%08x): m=0 emp=%+.6f (%.3fx) | fixed-m emp=%+.6f (%.3fx)\n", m, B3[m][4], B3[m][5], c0, fabs(c0)/0.0625, cr, fabs(cr)/0.0625);
    }
    printf("  BLAKE2b (64b) 0.5r Col W_ff==4 (pred single-trail = 0.062500, N=2^24, mx=my=0 vs fixed-m):\n");
    for(int m=0; m<(int)(sizeof(B2)/sizeof(B2[0])); ++m){
        int64_t o0=0, or_=0;
        #pragma omp parallel reduction(+:o0,or_)
        {
            int tid=omp_get_thread_num(), nt=omp_get_num_threads();
            uint64_t rng=(0x39CB200ULL ^ ((uint64_t)m<<40)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
            for(uint64_t it=0;it<N/nt;++it){
                uint64_t a=splitmix64(rng), b=splitmix64(rng), c=splitmix64(rng), d=splitmix64(rng);
                int pin=__builtin_parityll(a&B2[m][0])^__builtin_parityll(b&B2[m][1])^__builtin_parityll(c&B2[m][2])^__builtin_parityll(d&B2[m][3]);
                { uint64_t aa=a,bb=b,cc=c,dd=d; aa+=bb; dd=ror64(dd^aa,32); cc+=dd; bb=ror64(bb^cc,24); aa+=bb; dd=ror64(dd^aa,16); cc+=dd; bb=ror64(bb^cc,63);
                   o0 += (pin ^ __builtin_parityll((aa^cc)&B2[m][4]) ^ __builtin_parityll((bb^dd)&B2[m][5])); }
                { uint64_t aa=a,bb=b,cc=c,dd=d; aa+=bb+0x123456789abcdef0ULL; dd=ror64(dd^aa,32); cc+=dd; bb=ror64(bb^cc,24); aa+=bb+0xfedcba9876543210ULL; dd=ror64(dd^aa,16); cc+=dd; bb=ror64(bb^cc,63);
                   or_ += (pin ^ __builtin_parityll((aa^cc)&B2[m][4]) ^ __builtin_parityll((bb^dd)&B2[m][5])); }
            }
        }
        double c0=1.0-2.0*(double)o0/N, cr=1.0-2.0*(double)or_/N;
        printf("    B2 #%d out=(%016llx,%016llx): m=0 emp=%+.6f (%.3fx) | fixed-m emp=%+.6f (%.3fx)\n", m, (unsigned long long)B2[m][4], (unsigned long long)B2[m][5], c0, fabs(c0)/0.0625, cr, fabs(cr)/0.0625);
    }
    return 0;
}
