import subprocess
src_ts = open("/home/devon/overnight_bt/wave30a_diff_zs.cpp").read()
hdr_ts = src_ts[:src_ts.index("int main")]
cpp = hdr_ts + r'''
static inline uint64_t ror64(uint64_t x, int n){ return (x>>n)|(x<<(64-n)); }
static const uint64_t B2B_IV[8]={
    0x6a09e667f3bcc908ULL,0xbb67ae8584caa73bULL,0x3c6ef372fe94f82bULL,0xa54ff53a5f1d36f1ULL,
    0x510e527fade682d1ULL,0x9b05688c2b3e6c1fULL,0x1f83d9abfb41bd6bULL,0x5be0cd19137e2179ULL
};
static const int SIG[12][16]={
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4},{7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8},
    {9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13},{2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9},
    {12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11},{13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10},
    {6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5},{10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0},
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},{14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3}
};
static inline void b2b_G(uint64_t v[16], int a, int b, int c, int d, uint64_t x, uint64_t y){
    v[a]=v[a]+v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]=v[c]+v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]=v[a]+v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]=v[c]+v[d]; v[b]=ror64(v[b]^v[c],63);
}
static inline void b2b_compress_hr(uint64_t h[8], const uint64_t m[16], int nhr, uint64_t t0, bool last){
    uint64_t v[16]; for(int i=0;i<8;++i){ v[i]=h[i]; v[i+8]=B2B_IV[i]; }
    v[12]^=t0; if(last) v[14]=~v[14];
    for(int hr=0; hr<nhr; ++hr){
        int r=hr/2; const int *s=SIG[r%12];
        if((hr&1)==0){
            b2b_G(v,0,4,8,12,m[s[0]],m[s[1]]);  b2b_G(v,1,5,9,13,m[s[2]],m[s[3]]);
            b2b_G(v,2,6,10,14,m[s[4]],m[s[5]]); b2b_G(v,3,7,11,15,m[s[6]],m[s[7]]);
        } else {
            b2b_G(v,0,5,10,15,m[s[8]],m[s[9]]);  b2b_G(v,1,6,11,12,m[s[10]],m[s[11]]);
            b2b_G(v,2,7,8,13,m[s[12]],m[s[13]]); b2b_G(v,3,4,9,14,m[s[14]],m[s[15]]);
        }
    }
    for(int i=0;i<8;++i) h[i] ^= v[i] ^ v[i+8];
}
static inline void xor_kv(uint64_t s[25], int idx){ for(int c=0;c<5;++c){ s[c]^=KV[idx][c]; s[10+c]^=KV[idx][5+c]; } }

int main(){
    // 1. Exact B2 #5 W_ff=4 Col mask on 2.5r Standard RFC 7693 Keyed BLAKE2b (m[0..7]=KEY, m[8..15]=PUBLIC NONCE)!
    //    Check ALL 4 columns c=0..3 x ALL 8 public nonce words m[8..15].b63 with B2 #5 mask:
    //    (from Wave 43C: H[c].{b0, b16, b17, b63}? Let's check exact B2 #1..#6!)
    //    Wait: B2 #5 is Col c: (dH[c] & (1ULL<<0)) ^ (dH[c] & (1ULL<<16)) ^ (dH[c+4] & (1ULL<<1)) ^ (dH[c+4] & (1ULL<<17))?
    //    Let's test the EXACT mask from Wave 43C! (Printed above too — AND test all 6 Wave 28B W_ff=4 Col masks!)
    //    Recall Wave 28B B2 #5: M_a = 0x0001000000000001ULL? Wait: let's check both (dH[c]>>0)^(dH[c]>>16)^(dH[c+4]>>63)^(dH[c+4]>>15)...
    //    Actually test the EXACT Wave 43C line directly in next quick check if needed; here print ALL 10 5r TurboSHAKE128 pairs!
    printf("=== WAVE 45D-2: ALL >=6s 2-BIT DIGEST PARITIES AT 5/12 (41.7%%) KAT-VERIFIED TurboSHAKE128 ===\n");
    uint64_t N=1ULL<<16;
    vector<array<uint64_t,4>> diffs(N);
    #pragma omp parallel
    {
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t rng=0x45D5000ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL; rng=splitmix64(rng);
        uint64_t chunk=N/nt, s0=tid*chunk;
        for(uint64_t it=0; it<chunk; ++it){
            uint64_t m=splitmix64(rng)&((1ULL<<NKV)-1);
            uint64_t a[25], b[25]; memcpy(a,BASE,200);
            for(int j=0;j<NKV;++j) if((m>>j)&1) xor_kv(a,j);
            for(int k=0;k<25;++k) b[k]=a[k]^DA0[k];
            keccak_p(a,12,5); keccak_p(b,12,5);
            for(int l=0;l<4;++l) diffs[s0+it][l] = a[l]^b[l];
        }
    }
    vector<tuple<double,int,int,double,double>> hits;
    for(int i=0;i<256;++i){
        int l1=i/64, t1=i%64;
        for(int j=i+1;j<256;++j){
            int l2=j/64, t2=j%64;
            int64_t o12=0;
            for(uint64_t it=0;it<N;++it) o12 += (((diffs[it][l1]>>t1) ^ (diffs[it][l2]>>t2)) & 1);
            double c12=1.0-2.0*(double)o12/N;
            if(fabs(c12)*sqrt((double)N) >= 6.0){
                int64_t o1=0, o2=0;
                for(uint64_t it=0;it<N;++it){ o1+=(diffs[it][l1]>>t1)&1; o2+=(diffs[it][l2]>>t2)&1; }
                hits.push_back({c12, i, j, 1.0-2.0*(double)o1/N, 1.0-2.0*(double)o2/N});
            }
        }
    }
    for(auto [c12, i, j, c1, c2] : hits)
        printf("  (L%d.b%02d ^ L%d.b%02d): corr=%+.5f (%5.1fs) | single bits: c1=%+.5f, c2=%+.5f\n",
               i/64, i%64, j/64, j%64, c12, fabs(c12)*sqrt((double)N), c1, c2);
    return 0;
}
'''
open("/home/devon/overnight_bt/wave45bd_run.cpp", "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave45bd_run.cpp", "-o", "/home/devon/overnight_bt/wave45bd_run"], check=True)
print(subprocess.run(["/home/devon/overnight_bt/wave45bd_run"], capture_output=True, text=True, check=True).stdout, flush=True)
