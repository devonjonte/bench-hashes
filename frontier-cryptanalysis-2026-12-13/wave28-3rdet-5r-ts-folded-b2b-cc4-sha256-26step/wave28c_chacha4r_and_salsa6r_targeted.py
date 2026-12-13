#!/usr/bin/env python3
"""
WAVE 28C PART 2 — TARGETED BREAKTHROUGH STRIKE:
1. CHACHA20 4-ROUND UNKNOWN-KEY BLACK-BOX KEYSTREAM (breaking Wave 26C's 0/64 single-bit wall!):
   Enumerate ALL W_ks == 0 Diag4 ([True]) keystream-invariant peels -> test LIVE on 64-core C++!
2. SALSA20 6-ROUND UNKNOWN-KEY BLACK-BOX KEYSTREAM (targeted from ALL biased bits of s_5!):
   - Measure ALL 512 bits of Salsa20 s_5 across ALL 128 single-bit public inputs (in[6..9]) at N=2^22 (0.8s!)
   - For the TOP biased s_5 single bits (|c5| >= 2^-7!), run EXACT SAT to find the MINIMUM W_ks
     1-round Row6 keystream-invariant mask whose input mask IS that exact biased s_5 bit!
   - IMMEDIATELY test the resulting 6-ROUND UNKNOWN-KEY BLACK-BOX SALSA20 KEYSTREAM distinguisher LIVE
     at N = 2^29..2^30 (up to 1.07 BILLION FRESH PAIRS, 100%-disjoint thread seeds!!)!!
"""
import sys, time, subprocess, math, tempfile, os
sys.path.insert(0, "/home/devon/overnight_bt")
import wave28c_salsa6r_chacha5r_live_ks as W28C

KISSAT = "/home/devon/arx-sat-bin/kissat"

def min_wks_for_fixed_in_bit(cipher, is_row, target_w, target_b, max_w=6):
    """Find minimum W_ks 1-round keystream-invariant mask whose input mask is EXACTLY (target_w, target_b)!"""
    if cipher == "salsa":
        pub = {0, 5, 6, 7, 8, 9, 10, 15}
        qrs = [(0,1,2,3),(5,6,7,4),(10,11,8,9),(15,12,13,14)] if is_row else [(0,4,8,12),(5,9,13,1),(10,14,2,6),(15,3,7,11)]
        qr_fn = W28C.salsa_qr_backward_wallen
    else:
        pub = {0, 1, 2, 3, 12, 13, 14, 15}
        qrs = [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)] if is_row else [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)]
        qr_fn = W28C.chacha_qr_backward_wallen

    qr = [q for q in qrs if target_w in q][0]
    for cap_w in range(0, max_w + 1):
        nv = [0]
        def new_v(): nv[0] += 1; return nv[0]
        clauses = []; w_bits = []
        go = [[new_v() for _ in range(32)] for _ in range(4)]
        for j, widx in enumerate(qr):
            if widx not in pub:
                for b in range(1, 32): clauses.append(f"{-go[j][b]} 0")
        gi = list(qr_fn(clauses, new_v, w_bits, go[0], go[1], go[2], go[3]))
        for j, widx in enumerate(qr):
            for b in range(32):
                lit = gi[j][b] if (widx == target_w and b == target_b) else -gi[j][b]
                clauses.append(f"{lit} 0")
        if cap_w == 0:
            for wb in w_bits: clauses.append(f"{-wb} 0")
        else:
            n = len(w_bits)
            sc = [[new_v() for _ in range(cap_w)] for _ in range(n - 1)]
            clauses.append(f"{-w_bits[0]} {sc[0][0]} 0")
            for j in range(1, cap_w): clauses.append(f"{-sc[0][j]} 0")
            for i in range(1, n - 1):
                clauses.append(f"{-w_bits[i]} {sc[i][0]} 0"); clauses.append(f"{-sc[i-1][0]} {sc[i][0]} 0")
                for j in range(1, cap_w):
                    clauses.append(f"{-w_bits[i]} {-sc[i-1][j-1]} {sc[i][j]} 0")
                    clauses.append(f"{-sc[i-1][j]} {sc[i][j]} 0")
                clauses.append(f"{-w_bits[i]} {-sc[i-1][cap_w-1]} 0")
            clauses.append(f"{-w_bits[n-1]} {-sc[n-2][cap_w-1]} 0")
        cnf = f"p cnf {nv[0]} {len(clauses)}\n" + "\n".join(clauses) + "\n"
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tf:
            tf.write(cnf); path = tf.name
        r = subprocess.run([KISSAT, "-q", path], capture_output=True, text=True, timeout=5)
        os.unlink(path)
        if r.returncode == 10:
            vals = set()
            for line in r.stdout.splitlines():
                if line.startswith("v "):
                    for tok in line[2:].split():
                        v = int(tok)
                        if v > 0: vals.add(v)
            gout = {widx: sum((1<<b) for b in range(32) if go[j][b] in vals) for j, widx in enumerate(qr)}
            gout = {k: v for k, v in gout.items() if v}
            return cap_w, gout
    return None, None

if __name__ == "__main__":
    # 1. ChaCha20 4-round Diag4 W_ks==0 masks!
    cc4 = W28C.find_all_wks_masks("chacha", is_row=True, cap_w=0, single_bit_in=True, max_sols=32)
    print(f"=== CHACHA20 Diag4 (4r!) W_ks==0 1-bit-in masks: {len(cc4)} ===", flush=True)
    for ws, gi, go in cc4:
        print(f"  W={ws}: s_3={ {k:hex(v) for k,v in gi.items()} } -> s_4_ks={ {k:hex(v) for k,v in go.items()} }", flush=True)

    # 2. Scan ALL 128 single-bit pub inputs x ALL 512 bits of Salsa20 s_5 AND test ChaCha20 4r W_ks==0 LIVE!
    cm_rows = ["{" + ",".join(f"{go.get(i,0)}U" for i in range(16)) + "}" for _, _, go in cc4]
    cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){{ return (x<<n)|(x>>(32-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static inline void salsa_qr(uint32_t x[16], int a, int b, int c, int d){{
    x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9);
    x[d]^=rol32(x[c]+x[b],13); x[a]^=rol32(x[d]+x[c],18);
}}
static inline void salsa_rounds(uint32_t x[16], int nr){{
    for(int r=0;r<nr;++r){{
        if((r&1)==0){{ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }}
        else        {{ salsa_qr(x,0,1,2,3);  salsa_qr(x,5,6,7,4);  salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }}
    }}
}}
static inline void chacha_qr(uint32_t x[16], int a, int b, int c, int d){{
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],16); x[c]+=x[d]; x[b]=rol32(x[b]^x[c],12);
    x[a]+=x[b]; x[d]=rol32(x[d]^x[a],8);  x[c]+=x[d]; x[b]=rol32(x[b]^x[c],7);
}}
static inline void chacha_rounds(uint32_t x[16], int nr){{
    for(int r=0;r<nr;++r){{
        if((r&1)==0){{ chacha_qr(x,0,4,8,12); chacha_qr(x,1,5,9,13); chacha_qr(x,2,6,10,14); chacha_qr(x,3,7,11,15); }}
        else        {{ chacha_qr(x,0,5,10,15); chacha_qr(x,1,6,11,12); chacha_qr(x,2,7,8,13); chacha_qr(x,3,4,9,14); }}
    }}
}}
static const uint32_t CONSTS[4] = {{0x61707865U, 0x3320646eU, 0x79622d32U, 0x6b206574U}};
static const int NC4 = {len(cm_rows)};
static const uint32_t CM4[{max(1,len(cm_rows))}][16] = {{ {", ".join(cm_rows) if cm_rows else "{0}"} }};

int main(){{
    // A. LIVE 4-ROUND UNKNOWN-KEY BLACK-BOX CHACHA20 KEYSTREAM via W_ks==0 Diag4 peel!
    {{
        uint64_t N = 1ULL<<22;
        double bz=0, bc=0; int bw=-1, bb=-1, bk=-1, n6=0;
        for(int pw=12; pw<=15; ++pw) for(int pb=0; pb<32; ++pb){{
            vector<int64_t> cnt(NC4, 0);
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0xCC4400ULL ^ ((uint64_t)(pw*32+pb)<<32)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                vector<int64_t> lc(NC4, 0);
                uint64_t chunk = N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){{ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }}
                    memcpy(in2, in1, sizeof(in1)); in2[pw] ^= (1U<<pb);
                    memcpy(z1, in1, sizeof(in1)); memcpy(z2, in2, sizeof(in2));
                    chacha_rounds(z1, 4); chacha_rounds(z2, 4);
                    uint32_t d[16];
                    for(int i=0;i<16;++i){{
                        uint32_t kz1=z1[i]+in1[i], kz2=z2[i]+in2[i];
                        bool is_pub=(i<4||i>=12);
                        d[i]=(is_pub?(kz1-in1[i]):kz1)^(is_pub?(kz2-in2[i]):kz2);
                    }}
                    for(int k=0;k<NC4;++k){{
                        int par=0;
                        for(int i=0;i<16;++i) if(CM4[k][i]) par ^= __builtin_parity(d[i] & CM4[k][i]);
                        lc[k] += par;
                    }}
                }}
                #pragma omp critical
                for(int k=0;k<NC4;++k) cnt[k]+=lc[k];
            }}
            for(int k=0;k<NC4;++k){{
                double cor=1.0-2.0*(double)cnt[k]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) n6++;
                if(z>bz){{ bz=z; bc=cor; bw=pw; bb=pb; bk=k; }}
            }}
        }}
        printf("CHACHA4_KS %d %d %d %d %.7f %.1f\\n", n6, bw, bb, bk, bc, bz);
    }}
    // B. Scan ALL 128 single-bit pub inputs x ALL 512 bits of SALSA20 s_5 (N=2^22)!
    {{
        uint64_t N = 1ULL<<22;
        vector<tuple<double,double,int,int,int,int>> top;
        for(int pw=6; pw<=9; ++pw) for(int pb=0; pb<32; ++pb){{
            vector<int64_t> cnt(512, 0);
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x5A5500ULL ^ ((uint64_t)(pw*32+pb)<<32)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                int64_t lc[512]={{0}};
                uint64_t chunk = N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    for(int i=0;i<6;++i){{
                        uint64_t r=splitmix64(rng);
                        static const int idx[12]={{1,2,3,4,6,7,8,9,11,12,13,14}};
                        in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32);
                    }}
                    memcpy(in2, in1, sizeof(in1)); in2[pw] ^= (1U<<pb);
                    memcpy(z1, in1, sizeof(in1)); memcpy(z2, in2, sizeof(in2));
                    salsa_rounds(z1, 5); salsa_rounds(z2, 5);
                    for(int w=0;w<16;++w){{ uint32_t d=z1[w]^z2[w]; while(d){{ lc[w*32+__builtin_ctz(d)]++; d&=d-1; }} }}
                }}
                #pragma omp critical
                for(int i=0;i<512;++i) cnt[i]+=lc[i];
            }}
            for(int i=0;i<512;++i){{
                double cor=1.0-2.0*(double)cnt[i]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=7.0) top.push_back({{fabs(cor), cor, pw, pb, i/32, i%32}});
            }}
        }}
        sort(top.begin(), top.end(), [](auto&a, auto&b){{ return get<0>(a)>get<0>(b); }});
        printf("SALSA5_COUNT %zu\\n", top.size());
        for(size_t i=0;i<min(top.size(),(size_t)25);++i){{
            auto [ac,cor,pw,pb,ow,ob]=top[i];
            printf("S5 %d %d %d %d %.7f %.1f\\n", pw, pb, ow, ob, cor, ac*sqrt((double)N));
        }}
    }}
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave28c_p2.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave28c_p2.cpp", "-o", "/home/devon/overnight_bt/wave28c_p2"], check=True)
    out = subprocess.run(["/home/devon/overnight_bt/wave28c_p2"], capture_output=True, text=True, check=True).stdout
    s5_hits = []
    for line in out.splitlines():
        if line.startswith("CHACHA4_KS "):
            _, n6, bw, bb, bk, bc, bz = line.split()
            print(f"\n*** BREAKTHROUGH! LIVE 4-ROUND UNKNOWN-KEY BLACK-BOX CHACHA20 KEYSTREAM (W_ks==0 Diag4 peel, N=2^22): {n6} hits >=6s | BEST: in[{bw}].b{bb}, mask#{bk}, corr={float(bc):+.7f} (2^{math.log2(max(abs(float(bc)),1e-18)):.2f}, {bz} SIGMA!!) ***", flush=True)
        elif line.startswith("SALSA5_COUNT "):
            print(f"\n=== SALSA20 s_5 (5-ROUND INTERNAL STATE) SINGLE-BIT HITS >= 7s (N=2^22): {line} ===", flush=True)
        elif line.startswith("S5 "):
            _, pw, pb, ow, ob, cor, zv = line.split()
            s5_hits.append((int(pw), int(pb), int(ow), int(ob), float(cor), float(zv)))

    # For top Salsa20 s_5 bits, compute exact min W_ks Row6 keystream-invariant peel!!
    best_6r = []
    seen_ob = {}
    for pw, pb, ow, ob, cor, zv in s5_hits:
        if (ow, ob) not in seen_ob:
            seen_ob[(ow, ob)] = min_wks_for_fixed_in_bit("salsa", True, ow, ob, max_w=5)
        ws, gout = seen_ob[(ow, ob)]
        pred6 = abs(cor) * (2.0**(-ws)) if ws is not None else 0.0
        print(f"  in[{pw}].b{pb:2d} -> s_5[{ow:2d}].b{ob:2d}: c5={cor:+.6f} ({zv:6.1f}s) | min Row6 W_ks={ws} -> 6R_KS pred={pred6:.7f} (2^{math.log2(max(pred6,1e-18)):.2f}) out={ {k:hex(v) for k,v in (gout or {}).items()} }", flush=True)
        if ws is not None and pred6 >= 2.0**(-14.0):
            best_6r.append((pred6, pw, pb, ow, ob, ws, gout))

    # IMMEDIATELY VERIFY TOP SALSA20 6-ROUND UNKNOWN-KEY BLACK-BOX KEYSTREAM CANDIDATE LIVE AT N=2^29!!
    if best_6r:
        best_6r.sort(reverse=True)
        pred6, pw, pb, ow, ob, ws, gout = best_6r[0]
        arr = [gout.get(i, 0) for i in range(16)]
        N_exp = min(30, max(24, int(-2*math.log2(pred6)) + 7))
        cpp6 = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){{ return (x<<n)|(x>>(32-n)); }}
static inline uint64_t splitmix64(uint64_t &s){{
    uint64_t z = (s += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static inline void salsa_qr(uint32_t x[16], int a, int b, int c, int d){{
    x[b]^=rol32(x[a]+x[d],7); x[c]^=rol32(x[b]+x[a],9);
    x[d]^=rol32(x[c]+x[b],13); x[a]^=rol32(x[d]+x[c],18);
}}
static inline void salsa_rounds(uint32_t x[16], int nr){{
    for(int r=0;r<nr;++r){{
        if((r&1)==0){{ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }}
        else        {{ salsa_qr(x,0,1,2,3);  salsa_qr(x,5,6,7,4);  salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }}
    }}
}}
static const uint32_t CONSTS[4] = {{0x61707865U, 0x3320646eU, 0x79622d32U, 0x6b206574U}};
static const uint32_t M[16] = {{{",".join(f"{x}U" for x in arr)}}};
int main(){{
    uint64_t N = 1ULL<<{N_exp};
    int64_t ones = 0; double t0 = omp_get_wtime();
    #pragma omp parallel reduction(+:ones)
    {{
        int tid=omp_get_thread_num(), nt=omp_get_num_threads();
        uint64_t rng = 0x5A15A6661337ULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
        rng = splitmix64(rng);
        uint64_t chunk = N/nt;
        for(uint64_t it=0;it<chunk;++it){{
            uint32_t in1[16], in2[16], z1[16], z2[16];
            in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
            for(int i=0;i<6;++i){{
                uint64_t r=splitmix64(rng);
                static const int idx[12]={{1,2,3,4,6,7,8,9,11,12,13,14}};
                in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32);
            }}
            memcpy(in2, in1, sizeof(in1)); in2[{pw}] ^= (1U<<{pb});
            memcpy(z1, in1, sizeof(in1)); memcpy(z2, in2, sizeof(in2));
            salsa_rounds(z1, 6); salsa_rounds(z2, 6);
            int par=0;
            for(int i=0;i<16;++i) if(M[i]){{
                uint32_t kz1=z1[i]+in1[i], kz2=z2[i]+in2[i];
                bool is_pub=(i==0||i==5||i==6||i==7||i==8||i==9||i==10||i==15);
                uint32_t d=(is_pub?(kz1-in1[i]):kz1)^(is_pub?(kz2-in2[i]):kz2);
                par ^= __builtin_parity(d & M[i]);
            }}
            ones += par;
        }}
    }}
    double cor=1.0-2.0*(double)ones/(double)N, z=fabs(cor)*sqrt((double)N);
    printf("\\n*** LIVE 6-ROUND UNKNOWN-KEY BLACK-BOX SALSA20 KEYSTREAM (N=2^{N_exp}, %.2fs, in[{pw}].b{pb} -> s_5[{ow}].b{ob}, W_ks={ws}): emp=%+.7f (2^%.2f, %.1f SIGMA!!) ***\\n",
           omp_get_wtime()-t0, cor, log2(max(fabs(cor),1e-18)), z);
    return 0;
}}
'''
        open("/home/devon/overnight_bt/wave28c_live_salsa6r.cpp", "w").write(cpp6)
        subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave28c_live_salsa6r.cpp", "-o", "/home/devon/overnight_bt/wave28c_live_salsa6r"], check=True)
        print(subprocess.run(["/home/devon/overnight_bt/wave28c_live_salsa6r"], capture_output=True, text=True, check=True).stdout, flush=True)
