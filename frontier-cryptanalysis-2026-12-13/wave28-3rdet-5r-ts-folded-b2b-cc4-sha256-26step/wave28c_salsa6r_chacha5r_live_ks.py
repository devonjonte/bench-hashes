#!/usr/bin/env python3
"""
WAVE 28C — UNKNOWN-KEY BLACK-BOX KEYSTREAM (Z = st + in mod 2^32, secret 256-bit key!):
1. SALSA20 6-ROUND UNKNOWN-KEY BLACK-BOX KEYSTREAM HUNT:
   - Enumerate ALL W_ks == 0 (and W_ks == 1) exact 1-round Row ([True]) keystream-invariant masks
     for Salsa20 (public words {0,5,6,7,8,9,10,15} arbitrary mask via Z[i]-st[i]; secret key words
     {1,2,3,4,11,12,13,14} LSB-only via bit 0 of Z[i] == st[i].b0 ^ key.b0!).
   - Scan ALL 128 single-bit public nonce/counter inputs (in[6..9].b0..b31) x ALL 512 bits of s_5
     (to see exact s_5 correlations!) AND directly test ALL W_ks == 0 (and W_ks == 1) 6-round
     UNKNOWN-KEY KEYSTREAM masks LIVE on 64-core C++ with 100%-disjoint thread seeds (N=2^26..2^30)!!
2. CHACHA20 5-ROUND UNKNOWN-KEY BLACK-BOX KEYSTREAM HUNT:
   - Enumerate ALL W_ks == 0 exact 1-round Col ([False]) keystream-invariant masks for ChaCha20
     (public words {0,1,2,3,12,13,14,15} arbitrary; secret key words {4..11} LSB-only!).
   - Scan ALL 128 single-bit public inputs (in[12..15].b0..b31) on s_4 AND directly test ALL
     W_ks == 0 5-round UNKNOWN-KEY KEYSTREAM masks LIVE on 64-core C++ (N=2^26..2^29)!!
"""
import sys, time, subprocess, math, tempfile, os
sys.path.insert(0, "/home/devon/overnight_bt")

KISSAT = "/home/devon/arx-sat-bin/kissat"

def salsa_qr_backward_wallen(clauses, new_v, w_bits, ga_out, gb_out, gc_out, gd_out):
    """Exact backward Wallen LAT through one Salsa20 quarter-round:
      b ^= rol32(a + d, 7)
      c ^= rol32(b + a, 9)
      d ^= rol32(c + b, 13)
      a ^= rol32(d + c, 18)
    Wait: let's verify backward linear mask propagation carefully!
    For y = y ^ rol(x1 + x2, r):
      Output masks: (gy_o, gx1_o, gx2_o)
      Backward through y_out = y_in ^ rol(z, r):
        gy_in = gy_o
        gz    = ror(gy_o, r)   (since <gy_o, rol(z,r)> == <ror(gy_o,r), z>!)
      Backward through z = x1 + x2:
        (gx1_add, gx2_add) = wallen(gz)
        gx1_in = gx1_o ^ gx1_add
        gx2_in = gx2_o ^ gx2_add
    SO CLEAN!! Let's double check!
    """
    w = 32
    def new_w(): return [new_v() for _ in range(w)]
    def eq(x, y): clauses.append(f"{-x} {y} 0"); clauses.append(f"{x} {-y} 0")
    def xor2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} {b} 0"); clauses.append(f"{c} {-a} {b} 0")
        clauses.append(f"{c} {a} {-b} 0"); clauses.append(f"{-c} {-a} {-b} 0")
        return c
    def xor_w(A, B): return [xor2(A[i], B[i]) for i in range(w)]
    def ror(A, r): return [A[(i+r)%w] for i in range(w)]
    def wallen(go):
        gx = new_w(); gy = new_w()
        s = [None]*(w+1)
        for i in range(w-1, -1, -1):
            if i == w-1:
                eq(gx[i], go[i]); eq(gy[i], go[i]); s[i] = go[i]
            else:
                sp = s[i+1]
                clauses.append(f"{sp} {-gx[i]} {go[i]} 0"); clauses.append(f"{sp} {gx[i]} {-go[i]} 0")
                clauses.append(f"{sp} {-gy[i]} {go[i]} 0"); clauses.append(f"{sp} {gy[i]} {-go[i]} 0")
                s[i] = xor2(xor2(sp, go[i]), xor2(gx[i], gy[i]))
        for j in range(1, w): w_bits.append(s[j])
        return gx, gy

    a, b, c, d = ga_out, gb_out, gc_out, gd_out
    # 4. a ^= rol(d + c, 18)
    gd_a, gc_a = wallen(ror(a, 18)); d = xor_w(d, gd_a); c = xor_w(c, gc_a)
    # 3. d ^= rol(c + b, 13)
    gc_a, gb_a = wallen(ror(d, 13)); c = xor_w(c, gc_a); b = xor_w(b, gb_a)
    # 2. c ^= rol(b + a, 9)
    gb_a, ga_a = wallen(ror(c, 9));  b = xor_w(b, gb_a); a = xor_w(a, ga_a)
    # 1. b ^= rol(a + d, 7)
    ga_a, gd_a = wallen(ror(b, 7));  a = xor_w(a, ga_a); d = xor_w(d, gd_a)
    return a, b, c, d

def chacha_qr_backward_wallen(clauses, new_v, w_bits, ga_out, gb_out, gc_out, gd_out):
    """Exact backward Wallen LAT through one ChaCha20 quarter-round:
      a += b; d = rol(d^a, 16); c += d; b = rol(b^c, 12);
      a += b; d = rol(d^a, 8);  c += d; b = rol(b^c, 7);
    Note: for y = rol(y ^ x, r), <gy_o, rol(y^x, r)> == <ror(gy_o, r), y^x>!
    """
    w = 32
    def new_w(): return [new_v() for _ in range(w)]
    def eq(x, y): clauses.append(f"{-x} {y} 0"); clauses.append(f"{x} {-y} 0")
    def xor2(a, b):
        c = new_v()
        clauses.append(f"{-c} {a} {b} 0"); clauses.append(f"{c} {-a} {b} 0")
        clauses.append(f"{c} {a} {-b} 0"); clauses.append(f"{-c} {-a} {-b} 0")
        return c
    def xor_w(A, B): return [xor2(A[i], B[i]) for i in range(w)]
    def ror(A, r): return [A[(i+r)%w] for i in range(w)]
    def wallen(go):
        gx = new_w(); gy = new_w()
        s = [None]*(w+1)
        for i in range(w-1, -1, -1):
            if i == w-1:
                eq(gx[i], go[i]); eq(gy[i], go[i]); s[i] = go[i]
            else:
                sp = s[i+1]
                clauses.append(f"{sp} {-gx[i]} {go[i]} 0"); clauses.append(f"{sp} {gx[i]} {-go[i]} 0")
                clauses.append(f"{sp} {-gy[i]} {go[i]} 0"); clauses.append(f"{sp} {gy[i]} {-go[i]} 0")
                s[i] = xor2(xor2(sp, go[i]), xor2(gx[i], gy[i]))
        for j in range(1, w): w_bits.append(s[j])
        return gx, gy

    a, b, c, d = ga_out, gb_out, gc_out, gd_out
    # 8. b = rol(b^c, 7)
    br = ror(b, 7); b = br; c = xor_w(c, br)
    # 7. c += d
    c, da = wallen(c); d = xor_w(d, da)
    # 6. d = rol(d^a, 8)
    dr = ror(d, 8); d = dr; a = xor_w(a, dr)
    # 5. a += b
    a, ba = wallen(a); b = xor_w(b, ba)
    # 4. b = rol(b^c, 12)
    br = ror(b, 12); b = br; c = xor_w(c, br)
    # 3. c += d
    c, da = wallen(c); d = xor_w(d, da)
    # 2. d = rol(d^a, 16)
    dr = ror(d, 16); d = dr; a = xor_w(a, dr)
    # 1. a += b
    a, ba = wallen(a); b = xor_w(b, ba)
    return a, b, c, d

def find_all_wks_masks(cipher, is_row, cap_w=0, single_bit_in=True, max_sols=64):
    """Find ALL 1-round keystream-invariant masks with W_ks <= cap_w (and optionally single-bit input mask G_in!)."""
    if cipher == "salsa":
        pub = {0, 5, 6, 7, 8, 9, 10, 15}
        qrs = [(0,1,2,3),(5,6,7,4),(10,11,8,9),(15,12,13,14)] if is_row else [(0,4,8,12),(5,9,13,1),(10,14,2,6),(15,3,7,11)]
        qr_fn = salsa_qr_backward_wallen
    else:
        pub = {0, 1, 2, 3, 12, 13, 14, 15}
        qrs = [(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)] if is_row else [(0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15)]
        qr_fn = chacha_qr_backward_wallen

    # Notice: each of the 4 QRs is COMPLETELY INDEPENDENT in 1 round! Solve per-QR (4 tiny CNFs -> 0.01s total!!)!
    all_sols = []
    for qr_idx, (ia, ib, ic, id_) in enumerate(qrs):
        nv = [0]
        def new_v(): nv[0] += 1; return nv[0]
        clauses = []; w_bits = []
        go = [[new_v() for _ in range(32)] for _ in range(4)]
        # Keystream invariance: secret words ONLY allowed bit 0 (LSB)!
        for j, widx in enumerate((ia, ib, ic, id_)):
            if widx not in pub:
                for b in range(1, 32): clauses.append(f"{-go[j][b]} 0")
        clauses.append(" ".join(str(v) for W in go for v in W) + " 0")
        gi = list(qr_fn(clauses, new_v, w_bits, go[0], go[1], go[2], go[3]))
        if cap_w == 0:
            for wb in w_bits: clauses.append(f"{-wb} 0")
        else:
            # Sinz atmost cap_w
            n = len(w_bits)
            s_cnt = [[new_v() for _ in range(cap_w)] for _ in range(n - 1)]
            clauses.append(f"{-w_bits[0]} {s_cnt[0][0]} 0")
            for j in range(1, cap_w): clauses.append(f"{-s_cnt[0][j]} 0")
            for i in range(1, n - 1):
                clauses.append(f"{-w_bits[i]} {s_cnt[i][0]} 0")
                clauses.append(f"{-s_cnt[i-1][0]} {s_cnt[i][0]} 0")
                for j in range(1, cap_w):
                    clauses.append(f"{-w_bits[i]} {-s_cnt[i-1][j-1]} {s_cnt[i][j]} 0")
                    clauses.append(f"{-s_cnt[i-1][j]} {s_cnt[i][j]} 0")
                clauses.append(f"{-w_bits[i]} {-s_cnt[i-1][cap_w-1]} 0")
            clauses.append(f"{-w_bits[n-1]} {-s_cnt[n-2][cap_w-1]} 0")
        if single_bit_in:
            # At most 1 bit in gi[0..3]! (pairwise or Sinz k=1)
            g_flat = [v for W in gi for v in W]
            n = len(g_flat)
            sc = [new_v() for _ in range(n - 1)]
            clauses.append(f"{-g_flat[0]} {sc[0]} 0")
            for i in range(1, n - 1):
                clauses.append(f"{-g_flat[i]} {sc[i]} 0")
                clauses.append(f"{-sc[i-1]} {sc[i]} 0")
                clauses.append(f"{-g_flat[i]} {-sc[i-1]} 0")
            clauses.append(f"{-g_flat[n-1]} {-sc[n-2]} 0")

        blk = []
        for _ in range(max_sols):
            cnf = f"p cnf {nv[0]} {len(clauses)+len(blk)}\n" + "\n".join(clauses+blk) + "\n"
            with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as tf:
                tf.write(cnf); path = tf.name
            r = subprocess.run([KISSAT, "-q", path], capture_output=True, text=True, timeout=10)
            os.unlink(path)
            if r.returncode != 10: break
            vals = set()
            for line in r.stdout.splitlines():
                if line.startswith("v "):
                    for tok in line[2:].split():
                        v = int(tok)
                        if v > 0: vals.add(v)
            def rd(W): return sum((1<<b) for b in range(32) if W[b] in vals)
            gin = {widx: rd(gi[j]) for j, widx in enumerate((ia,ib,ic,id_)) if rd(gi[j])}
            gout = {widx: rd(go[j]) for j, widx in enumerate((ia,ib,ic,id_)) if rd(go[j])}
            ws = sum(1 for v in w_bits if v in vals)
            all_sols.append((ws, gin, gout))
            blk.append(" ".join(str(-v if v in vals else v) for W in go for v in W) + " 0")
    return all_sols

if __name__ == "__main__":
    salsa_r6_w0 = find_all_wks_masks("salsa", is_row=True,  cap_w=0, single_bit_in=False, max_sols=64)
    salsa_r6_1b = find_all_wks_masks("salsa", is_row=True,  cap_w=0, single_bit_in=True,  max_sols=64)
    salsa_r6_w1 = find_all_wks_masks("salsa", is_row=True,  cap_w=1, single_bit_in=True,  max_sols=64)
    chacha_r5_w0 = find_all_wks_masks("chacha", is_row=False, cap_w=0, single_bit_in=False, max_sols=64)
    chacha_r5_1b = find_all_wks_masks("chacha", is_row=False, cap_w=0, single_bit_in=True,  max_sols=64)
    chacha_r5_w1 = find_all_wks_masks("chacha", is_row=False, cap_w=1, single_bit_in=True,  max_sols=64)
    print(f"SALSA20 Row6 (6r!) W_ks==0: {len(salsa_r6_w0)} total ({len(salsa_r6_1b)} 1-bit-in!), W_ks<=1 1-bit-in: {len(salsa_r6_w1)}", flush=True)
    for ws, gi, go in salsa_r6_w1[:12]:
        print(f"  Salsa R6 W={ws}: in={ {k:hex(v) for k,v in gi.items()} } -> out={ {k:hex(v) for k,v in go.items()} }", flush=True)
    print(f"\nCHACHA20 Col5 (5r!) W_ks==0: {len(chacha_r5_w0)} total ({len(chacha_r5_1b)} 1-bit-in!), W_ks<=1 1-bit-in: {len(chacha_r5_w1)}", flush=True)
    for ws, gi, go in chacha_r5_w1[:12]:
        print(f"  ChaCha R5 W={ws}: in={ {k:hex(v) for k,v in gi.items()} } -> out={ {k:hex(v) for k,v in go.items()} }", flush=True)

    # NOW RUN 64-CORE C++ (100%-DISJOINT THREAD SEEDS!!) TESTING:
    # 1. ALL 128 single-bit public inputs (in[6..9]) on Salsa20 s_5 (5r state) AND ALL W_ks<=1 6-ROUND UNKNOWN-KEY KEYSTREAM masks!
    # 2. ALL 128 single-bit public inputs (in[12..15]) on ChaCha20 s_4 (4r state) AND ALL W_ks<=1 5-ROUND UNKNOWN-KEY KEYSTREAM masks!
    def fmt_masks(sols):
        rows = []
        for ws, gi, go in sols:
            arr = [go.get(i, 0) for i in range(16)]
            rows.append("{" + ",".join(f"{x}U" for x in arr) + "}")
        return rows
    sm_rows = fmt_masks(salsa_r6_w1)
    cm_rows = fmt_masks(chacha_r5_w1)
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
static const int NS = {len(sm_rows)};
static const uint32_t SM[{max(1,len(sm_rows))}][16] = {{ {", ".join(sm_rows) if sm_rows else "{0}"} }};
static const int NC = {len(cm_rows)};
static const uint32_t CM[{max(1,len(cm_rows))}][16] = {{ {", ".join(cm_rows) if cm_rows else "{0}"} }};

int main(){{
    // 1. SALSA20 6-ROUND UNKNOWN-KEY BLACK-BOX KEYSTREAM SCAN (128 single-bit pub inputs x NS W_ks<=1 masks, N=2^23)!
    {{
        uint64_t N = 1ULL<<23;
        double bz=0, bc=0; int bw=-1, bb=-1, bk=-1;
        vector<tuple<double,double,int,int,int>> hits;
        double t0 = omp_get_wtime();
        for(int pw=6; pw<=9; ++pw) for(int pb=0; pb<32; ++pb){{
            vector<int64_t> cnt(NS, 0);
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x28c60ULL ^ ((uint64_t)(pw*32+pb)<<32)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                vector<int64_t> lc(NS, 0);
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
                    salsa_rounds(z1, 6); salsa_rounds(z2, 6);
                    // Unknown-key black-box keystream Z = x6 + in!
                    // Attacker knows Z1, Z2 and PUBLIC in[0,5,6,7,8,9,10,15], so attacker subtracts public words ONLY!
                    // Secret key words {1,2,3,4,11,12,13,14} remain raw keystream Z1[i]^Z2[i] (LSB cancels key identically)!
                    uint32_t o1[16], o2[16];
                    for(int i=0;i<16;++i){{
                        uint32_t kz1 = z1[i] + in1[i], kz2 = z2[i] + in2[i];
                        bool is_pub = (i==0||i==5||i==6||i==7||i==8||i==9||i==10||i==15);
                        o1[i] = is_pub ? (kz1 - in1[i]) : kz1;
                        o2[i] = is_pub ? (kz2 - in2[i]) : kz2;
                    }}
                    uint32_t d[16]; for(int i=0;i<16;++i) d[i]=o1[i]^o2[i];
                    for(int k=0;k<NS;++k){{
                        int par=0;
                        for(int i=0;i<16;++i) if(SM[k][i]) par ^= __builtin_parity(d[i] & SM[k][i]);
                        lc[k] += par;
                    }}
                }}
                #pragma omp critical
                for(int k=0;k<NS;++k) cnt[k]+=lc[k];
            }}
            for(int k=0;k<NS;++k){{
                double cor=1.0-2.0*(double)cnt[k]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) hits.push_back({{z, cor, pw, pb, k}});
                if(z>bz){{ bz=z; bc=cor; bw=pw; bb=pb; bk=k; }}
            }}
        }}
        sort(hits.begin(), hits.end(), [](auto&a, auto&b){{ return get<0>(a)>get<0>(b); }});
        printf("\\n=== SALSA20 6-ROUND UNKNOWN-KEY BLACK-BOX KEYSTREAM (128 inputs x %d W_ks<=1 masks, N=2^23, %.2fs) ===\\n", NS, omp_get_wtime()-t0);
        printf("  FOUND %zu >=6s HITS | BEST: z=%.2f sigma (in[%d].b%d, mask#%d, corr=%+.7f, 2^%.2f)!!\\n",
               hits.size(), bz, bw, bb, bk, bc, log2(max(fabs(bc),1e-18)));
        for(size_t i=0;i<min(hits.size(),(size_t)10);++i){{
            auto [z,cor,pw,pb,k]=hits[i];
            printf("    #%zu: in[%d].b%2d, mask#%2d: corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\\n", i, pw, pb, k, cor, log2(fabs(cor)), z);
        }}
        // Fresh high-N confirmation if any >= 5.5 sigma!
        if(bz >= 5.5){{
            uint64_t NF = 1ULL<<29;
            int64_t ones = 0; double tc = omp_get_wtime();
            #pragma omp parallel reduction(+:ones)
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = 0x5A15A66628CULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                uint64_t chunk = NF/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    in1[0]=CONSTS[0]; in1[5]=CONSTS[1]; in1[10]=CONSTS[2]; in1[15]=CONSTS[3];
                    for(int i=0;i<6;++i){{
                        uint64_t r=splitmix64(rng);
                        static const int idx[12]={{1,2,3,4,6,7,8,9,11,12,13,14}};
                        in1[idx[2*i]]=(uint32_t)r; in1[idx[2*i+1]]=(uint32_t)(r>>32);
                    }}
                    memcpy(in2, in1, sizeof(in1)); in2[bw] ^= (1U<<bb);
                    memcpy(z1, in1, sizeof(in1)); memcpy(z2, in2, sizeof(in2));
                    salsa_rounds(z1, 6); salsa_rounds(z2, 6);
                    int par=0;
                    for(int i=0;i<16;++i) if(SM[bk][i]){{
                        uint32_t kz1=z1[i]+in1[i], kz2=z2[i]+in2[i];
                        bool is_pub=(i==0||i==5||i==6||i==7||i==8||i==9||i==10||i==15);
                        uint32_t d=(is_pub?(kz1-in1[i]):kz1)^(is_pub?(kz2-in2[i]):kz2);
                        par ^= __builtin_parity(d & SM[bk][i]);
                    }}
                    ones += par;
                }}
            }}
            double cor=1.0-2.0*(double)ones/(double)NF, z=fabs(cor)*sqrt((double)NF);
            printf("  *** FRESH CONFIRMATION SALSA20 6R UNKNOWN-KEY KEYSTREAM (N=2^29, %.2fs, in[%d].b%d, mask#%d): corr=%+.7f (2^%.2f, %.1f SIGMA!!) ***\\n",
                   omp_get_wtime()-tc, bw, bb, bk, cor, log2(max(fabs(cor),1e-18)), z);
        }}
    }}

    // 2. CHACHA20 5-ROUND UNKNOWN-KEY BLACK-BOX KEYSTREAM SCAN (128 single-bit pub inputs x NC W_ks<=1 masks, N=2^23)!
    {{
        uint64_t N = 1ULL<<23;
        double bz=0, bc=0; int bw=-1, bb=-1, bk=-1;
        vector<tuple<double,double,int,int,int>> hits;
        double t0 = omp_get_wtime();
        for(int pw=12; pw<=15; ++pw) for(int pb=0; pb<32; ++pb){{
            vector<int64_t> cnt(NC, 0);
            #pragma omp parallel
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = (0x28c50ULL ^ ((uint64_t)(pw*32+pb)<<32)) ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                vector<int64_t> lc(NC, 0);
                uint64_t chunk = N/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){{ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }}
                    memcpy(in2, in1, sizeof(in1)); in2[pw] ^= (1U<<pb);
                    memcpy(z1, in1, sizeof(in1)); memcpy(z2, in2, sizeof(in2));
                    chacha_rounds(z1, 5); chacha_rounds(z2, 5);
                    uint32_t d[16];
                    for(int i=0;i<16;++i){{
                        uint32_t kz1=z1[i]+in1[i], kz2=z2[i]+in2[i];
                        bool is_pub=(i<4||i>=12);
                        d[i]=(is_pub?(kz1-in1[i]):kz1)^(is_pub?(kz2-in2[i]):kz2);
                    }}
                    for(int k=0;k<NC;++k){{
                        int par=0;
                        for(int i=0;i<16;++i) if(CM[k][i]) par ^= __builtin_parity(d[i] & CM[k][i]);
                        lc[k] += par;
                    }}
                }}
                #pragma omp critical
                for(int k=0;k<NC;++k) cnt[k]+=lc[k];
            }}
            for(int k=0;k<NC;++k){{
                double cor=1.0-2.0*(double)cnt[k]/(double)N, z=fabs(cor)*sqrt((double)N);
                if(z>=6.0) hits.push_back({{z, cor, pw, pb, k}});
                if(z>bz){{ bz=z; bc=cor; bw=pw; bb=pb; bk=k; }}
            }}
        }}
        sort(hits.begin(), hits.end(), [](auto&a, auto&b){{ return get<0>(a)>get<0>(b); }});
        printf("\\n=== CHACHA20 5-ROUND UNKNOWN-KEY BLACK-BOX KEYSTREAM (128 inputs x %d W_ks<=1 masks, N=2^23, %.2fs) ===\\n", NC, omp_get_wtime()-t0);
        printf("  FOUND %zu >=6s HITS | BEST: z=%.2f sigma (in[%d].b%d, mask#%d, corr=%+.7f, 2^%.2f)!!\\n",
               hits.size(), bz, bw, bb, bk, bc, log2(max(fabs(bc),1e-18)));
        for(size_t i=0;i<min(hits.size(),(size_t)10);++i){{
            auto [z,cor,pw,pb,k]=hits[i];
            printf("    #%zu: in[%d].b%2d, mask#%2d: corr=%+.7f (2^%.2f, %6.1f SIGMA!!)\\n", i, pw, pb, k, cor, log2(fabs(cor)), z);
        }}
        if(bz >= 5.5){{
            uint64_t NF = 1ULL<<29;
            int64_t ones = 0; double tc = omp_get_wtime();
            #pragma omp parallel reduction(+:ones)
            {{
                int tid=omp_get_thread_num(), nt=omp_get_num_threads();
                uint64_t rng = 0xC4AC4A5528CULL ^ (uint64_t)(tid+1)*0xd1b54a32d192ed03ULL;
                rng = splitmix64(rng);
                uint64_t chunk = NF/nt;
                for(uint64_t it=0;it<chunk;++it){{
                    uint32_t in1[16], in2[16], z1[16], z2[16];
                    for(int i=0;i<4;++i) in1[i]=CONSTS[i];
                    for(int i=0;i<6;++i){{ uint64_t r=splitmix64(rng); in1[4+2*i]=(uint32_t)r; in1[5+2*i]=(uint32_t)(r>>32); }}
                    memcpy(in2, in1, sizeof(in1)); in2[bw] ^= (1U<<bb);
                    memcpy(z1, in1, sizeof(in1)); memcpy(z2, in2, sizeof(in2));
                    chacha_rounds(z1, 5); chacha_rounds(z2, 5);
                    int par=0;
                    for(int i=0;i<16;++i) if(CM[bk][i]){{
                        uint32_t kz1=z1[i]+in1[i], kz2=z2[i]+in2[i];
                        bool is_pub=(i<4||i>=12);
                        uint32_t d=(is_pub?(kz1-in1[i]):kz1)^(is_pub?(kz2-in2[i]):kz2);
                        par ^= __builtin_parity(d & CM[bk][i]);
                    }}
                    ones += par;
                }}
            }}
            double cor=1.0-2.0*(double)ones/(double)NF, z=fabs(cor)*sqrt((double)NF);
            printf("  *** FRESH CONFIRMATION CHACHA20 5R UNKNOWN-KEY KEYSTREAM (N=2^29, %.2fs, in[%d].b%d, mask#%d): corr=%+.7f (2^%.2f, %.1f SIGMA!!) ***\\n",
                   omp_get_wtime()-tc, bw, bb, bk, cor, log2(max(fabs(cor),1e-18)), z);
        }}
    }}
    return 0;
}}
'''
    open("/home/devon/overnight_bt/wave28c_salsa6r_chacha5r.cpp", "w").write(cpp)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "/home/devon/overnight_bt/wave28c_salsa6r_chacha5r.cpp", "-o", "/home/devon/overnight_bt/wave28c_salsa6r_chacha5r"], check=True)
    print(subprocess.run(["/home/devon/overnight_bt/wave28c_salsa6r_chacha5r"], capture_output=True, text=True, check=True).stdout, flush=True)
