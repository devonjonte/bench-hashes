#include <bits/stdc++.h>
#include <omp.h>
using namespace std;

static const uint32_t IV[8] = {
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19
};
static const int PERM[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline uint32_t rotr(uint32_t x, int n){ return (x >> n) | (x << (32 - n)); }
static inline void G(uint32_t *v, int a, int b, int c, int d, uint32_t mx, uint32_t my){
    v[a] = v[a] + v[b] + mx; v[d] = rotr(v[d] ^ v[a], 16);
    v[c] = v[c] + v[d];      v[b] = rotr(v[b] ^ v[c], 12);
    v[a] = v[a] + v[b] + my; v[d] = rotr(v[d] ^ v[a], 8);
    v[c] = v[c] + v[d];      v[b] = rotr(v[b] ^ v[c], 7);
}
static inline void b3_r2_m0(const uint32_t cv[8], uint32_t tlo, uint32_t thi, uint32_t out[8]){
    uint32_t v[16];
    for(int i=0;i<8;i++) v[i]=cv[i];
    v[8]=IV[0]; v[9]=IV[1]; v[10]=IV[2]; v[11]=IV[3];
    v[12]=tlo; v[13]=thi; v[14]=0; v[15]=0x08;
    for(int r=0;r<2;r++){
        G(v,0,4,8,12,0,0);  G(v,1,5,9,13,0,0);  G(v,2,6,10,14,0,0); G(v,3,7,11,15,0,0);
        G(v,0,5,10,15,0,0); G(v,1,6,11,12,0,0); G(v,2,7,8,13,0,0);  G(v,3,4,9,14,0,0);
    }
    for(int i=0;i<8;i++) out[i] = v[i] ^ v[i+8];
}

int main(){
    // Exhaustive scan of ALL 64 single-bit flips in (t_lo, t_hi) for BLINCS m=0 2-round folded 0x8!
    // Check ALL 256 single output bits + ALL 256 2-bit masks (y[i][b]^y[(i+3)%8][(b-7)&31], y[i][b]^y[i][(b-7)&31]) at N = 2^23!
    uint64_t N = 1ULL << 23;
    uint32_t cv[8] = {0x12345678,0x9abcdef0,0xdeadbeef,0xcafebabe,0x01234567,0x89abcdef,0xfedcba98,0x76543210};
    double global_best_z = 0; int best_in=-1, best_out=-1, best_mode=-1;
    double best_cor = 0;

    for(int inbit=0; inbit<64; inbit++){
        long long cnt[512] = {0};
        uint32_t dlo = (inbit < 32) ? (1U << inbit) : 0;
        uint32_t dhi = (inbit >= 32) ? (1U << (inbit - 32)) : 0;
        #pragma omp parallel
        {
            long long lc[512]={0};
            uint64_t s = 0x517cc1b727220a95ULL ^ (omp_get_thread_num()+1)*0x94d049bb133111ebULL ^ inbit;
            auto next64 = [&](){ s += 0x9e3779b97f4a7c15ULL; uint64_t z=s; z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL; z=(z^(z>>27))*0x94d049bb133111ebULL; return z^(z>>31); };
            #pragma omp for schedule(static)
            for(uint64_t i=0;i<N;i++){
                uint64_t r = next64();
                uint32_t tlo = (uint32_t)r, thi = (uint32_t)(r >> 32);
                uint32_t o1[8], o2[8], d[8];
                b3_r2_m0(cv, tlo, thi, o1);
                b3_r2_m0(cv, tlo ^ dlo, thi ^ dhi, o2);
                for(int j=0;j<8;j++) d[j] = o1[j] ^ o2[j];
                for(int j=0;j<8;j++){
                    uint32_t x = d[j];
                    for(int b=0;b<32;b++) lc[j*32+b] += (x >> b) & 1;
                }
                // Also test W=6 optimal 1-HR folded masks y[j][b] ^ y[(j+3)&7][(b+25)&31] (i.e. b-7 mod 32):
                for(int j=0;j<8;j++){
                    uint32_t x = d[j] ^ rotr(d[(j+3)&7], 25); // wait: (b-7)&31 means shift right by (b-7) -> rotr(w, 25) puts bit (b-7) at bit b!
                    for(int b=0;b<32;b++) lc[256 + j*32+b] += (x >> b) & 1;
                }
            }
            #pragma omp critical
            for(int k=0;k<512;k++) cnt[k]+=lc[k];
        }
        double bz=0; int bo=-1;
        for(int k=0;k<512;k++){
            double z = fabs(2.0*cnt[k] - (double)N) / sqrt((double)N);
            if(z > bz){ bz = z; bo = k; }
        }
        if(bz > global_best_z){ global_best_z = bz; best_in = inbit; best_out = bo; best_cor = 1.0 - 2.0*cnt[bo]/N; }
        if(bz > 5.0){
            printf("  BLINCS m=0 HIT!! in=%s[%2d] -> mask#%3d (type=%d, y[%d][%2d]): z=%7.2f cor=%+.6f\n",
                   inbit<32?"tlo":"thi", inbit&31, bo, bo/256, (bo&255)/32, bo&31, bz, 1.0-2.0*cnt[bo]/N);
        }
    }
    printf("DONE ALL 64 bits x 512 masks on BLINCS m=0 2-round folded 0x8 (N=2^23): global max_z=%.2f (in=%d, out=%d, cor=%+.6f)\n",
           global_best_z, best_in, best_out, best_cor);
}
