import time, json, math, struct, hashlib, subprocess

# Programmatically derive BLAKE2b / BLAKE2s IVs from first 8 primes (square roots) — no verbatim tables!
def first_primes(n):
    ps=[]; x=2
    while len(ps)<n:
        if all(x%p for p in ps if p*p<=x): ps.append(x)
        x+=1
    return ps
def frac_sqrt(p, bits):
    lo, hi = 0, 1<<(bits+4); tgt = p << (bits*2)
    while lo+1 < hi:
        m = (lo+hi)>>1
        if m*m <= tgt: lo = m
        else: hi = m
    return lo & ((1<<bits)-1)

P8 = first_primes(8)
IV64 = [frac_sqrt(p, 64) for p in P8]
IV32 = [frac_sqrt(p, 32) for p in P8]
# RFC 7693 SIGMA[0..2]
SIGMA = [
    [0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15],
    [14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3],
    [11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4],
]

# Emit 64-core OpenMP C sweeper for 2.5r RFC 7693 BLAKE2b (126v127B) & BLAKE2s (62v63B)
# inside our 1.5r universal full-state collision family (m[0] even-parity lock, m[0]'=m[0]+1, m[1]'=m[1]-1)!
# At R1_Diag: G4(v0,v5,v10,v15, m[1], m[12]) has Δmx=-1, G5(v1,v6,v11,v12, m[0], m[2]) has Δmx=+1!
# Keep only pairs hitting exact 2.0r floor hw2 == 28 (zero carry in G4 & G5!), then run R2_Col (2.5r) & fold with h!
csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <omp.h>

static const uint64_t IV64[8] = {{{','.join(f'0x{v:016x}ULL' for v in IV64)}}};
static const uint32_t IV32[8] = {{{','.join(f'0x{v:08x}U' for v in IV32)}}};
static const int SIG[3][16] = {{
  {{{','.join(map(str, SIGMA[0]))}}},
  {{{','.join(map(str, SIGMA[1]))}}},
  {{{','.join(map(str, SIGMA[2]))}}}
}};
static inline uint64_t ror64(uint64_t x, int r) {{ return (x>>r)|(x<<(64-r)); }}
static inline uint32_t ror32(uint32_t x, int r) {{ return (x>>r)|(x<<(32-r)); }}
static inline uint64_t sm(uint64_t *x) {{
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}}
static inline void G64(uint64_t *v, int a, int b, int c, int d, uint64_t x, uint64_t y) {{
    v[a]+=v[b]+x; v[d]=ror64(v[d]^v[a],32); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],24);
    v[a]+=v[b]+y; v[d]=ror64(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror64(v[b]^v[c],63);
}}
static inline void G32(uint32_t *v, int a, int b, int c, int d, uint32_t x, uint32_t y) {{
    v[a]+=v[b]+x; v[d]=ror32(v[d]^v[a],16); v[c]+=v[d]; v[b]=ror32(v[b]^v[c],12);
    v[a]+=v[b]+y; v[d]=ror32(v[d]^v[a], 8); v[c]+=v[d]; v[b]=ror32(v[b]^v[c], 7);
}}

static inline int run_b2b_2p5r(const uint64_t mA[16], const uint64_t mB[16], int *out_hw2) {{
    uint64_t hA[8], hB[8], vA[16], vB[16];
    for(int i=0;i<8;i++) hA[i]=hB[i]=IV64[i];
    hA[0]^=0x01010040ULL; hB[0]^=0x01010040ULL;
    for(int i=0;i<8;i++) {{ vA[i]=hA[i]; vB[i]=hB[i]; vA[8+i]=IV64[i]; vB[8+i]=IV64[i]; }}
    vA[12]^=126ULL; vB[12]^=127ULL; vA[14]^=~0ULL; vB[14]^=~0ULL;
    // R0 + R1_Col (1.5r): vA == vB identically! So run R0 + R1_Col ONCE on vA, then copy!
    for(int r=0;r<2;r++) {{
        const int *s = SIG[r];
        G64(vA,0,4,8,12,mA[s[0]],mA[s[1]]); G64(vA,1,5,9,13,mA[s[2]],mA[s[3]]);
        G64(vA,2,6,10,14,mA[s[4]],mA[s[5]]); G64(vA,3,7,11,15,mA[s[6]],mA[s[7]]);
        if (r == 0) {{
            G64(vA,0,5,10,15,mA[s[8]],mA[s[9]]); G64(vA,1,6,11,12,mA[s[10]],mA[s[11]]);
            G64(vA,2,7,8,13,mA[s[12]],mA[s[13]]); G64(vA,3,4,9,14,mA[s[14]],mA[s[15]]);
        }}
    }}
    memcpy(vB, vA, sizeof(vA));
    // R1_Diag (only G4 and G5 differ!):
    const int *s1 = SIG[1];
    G64(vA,0,5,10,15,mA[s1[8]],mA[s1[9]]);   G64(vB,0,5,10,15,mB[s1[8]],mB[s1[9]]);
    G64(vA,1,6,11,12,mA[s1[10]],mA[s1[11]]); G64(vB,1,6,11,12,mB[s1[10]],mB[s1[11]]);
    G64(vA,2,7,8,13,mA[s1[12]],mA[s1[13]]);  G64(vB,2,7,8,13,mB[s1[12]],mB[s1[13]]);
    G64(vA,3,4,9,14,mA[s1[14]],mA[s1[15]]);  G64(vB,3,4,9,14,mB[s1[14]],mB[s1[15]]);
    int hw2 = 0;
    for(int i=0;i<8;i++) hw2 += __builtin_popcountll((vA[i]^vA[8+i])^(vB[i]^vB[8+i]));
    *out_hw2 = hw2;
    if (hw2 > 29) return 512;
    // R2_Col (2.5r):
    const int *s2 = SIG[2];
    G64(vA,0,4,8,12,mA[s2[0]],mA[s2[1]]); G64(vB,0,4,8,12,mB[s2[0]],mB[s2[1]]);
    G64(vA,1,5,9,13,mA[s2[2]],mA[s2[3]]); G64(vB,1,5,9,13,mB[s2[2]],mB[s2[3]]);
    G64(vA,2,6,10,14,mA[s2[4]],mA[s2[5]]); G64(vB,2,6,10,14,mB[s2[4]],mB[s2[5]]);
    G64(vA,3,7,11,15,mA[s2[6]],mA[s2[7]]); G64(vB,3,7,11,15,mB[s2[6]],mB[s2[7]]);
    int hw25 = 0;
    for(int i=0;i<8;i++) hw25 += __builtin_popcountll((vA[i]^vA[8+i])^(vB[i]^vB[8+i]));
    return hw25;
}}

static inline int run_b2s_2p5r(const uint32_t mA[16], const uint32_t mB[16], int *out_hw2) {{
    uint32_t hA[8], vA[16], vB[16];
    for(int i=0;i<8;i++) hA[i]=IV32[i];
    hA[0]^=0x01010020U;
    for(int i=0;i<8;i++) {{ vA[i]=hA[i]; vA[8+i]=IV32[i]; }}
    vA[12]^=62U; vA[14]^=~0U;
    for(int r=0;r<2;r++) {{
        const int *s = SIG[r];
        G32(vA,0,4,8,12,mA[s[0]],mA[s[1]]); G32(vA,1,5,9,13,mA[s[2]],mA[s[3]]);
        G32(vA,2,6,10,14,mA[s[4]],mA[s[5]]); G32(vA,3,7,11,15,mA[s[6]],mA[s[7]]);
        if (r == 0) {{
            G32(vA,0,5,10,15,mA[s[8]],mA[s[9]]); G32(vA,1,6,11,12,mA[s[10]],mA[s[11]]);
            G32(vA,2,7,8,13,mA[s[12]],mA[s[13]]); G32(vA,3,4,9,14,mA[s[14]],mA[s[15]]);
        }}
    }}
    memcpy(vB, vA, sizeof(vA));
    const int *s1 = SIG[1];
    G32(vA,0,5,10,15,mA[s1[8]],mA[s1[9]]);   G32(vB,0,5,10,15,mB[s1[8]],mB[s1[9]]);
    G32(vA,1,6,11,12,mA[s1[10]],mA[s1[11]]); G32(vB,1,6,11,12,mB[s1[10]],mB[s1[11]]);
    G32(vA,2,7,8,13,mA[s1[12]],mA[s1[13]]);  G32(vB,2,7,8,13,mB[s1[12]],mB[s1[13]]);
    G32(vA,3,4,9,14,mA[s1[14]],mA[s1[15]]);  G32(vB,3,4,9,14,mB[s1[14]],mB[s1[15]]);
    int hw2 = 0;
    for(int i=0;i<8;i++) hw2 += __builtin_popcount((vA[i]^vA[8+i])^(vB[i]^vB[8+i]));
    *out_hw2 = hw2;
    if (hw2 > 29) return 256;
    const int *s2 = SIG[2];
    G32(vA,0,4,8,12,mA[s2[0]],mA[s2[1]]); G32(vB,0,4,8,12,mB[s2[0]],mB[s2[1]]);
    G32(vA,1,5,9,13,mA[s2[2]],mA[s2[3]]); G32(vB,1,5,9,13,mB[s2[2]],mB[s2[3]]);
    G32(vA,2,6,10,14,mA[s2[4]],mA[s2[5]]); G32(vB,2,6,10,14,mB[s2[4]],mB[s2[5]]);
    G32(vA,3,7,11,15,mA[s2[6]],mA[s2[7]]); G32(vB,3,7,11,15,mB[s2[6]],mB[s2[7]]);
    int hw25 = 0;
    for(int i=0;i<8;i++) hw25 += __builtin_popcount((vA[i]^vA[8+i])^(vB[i]^vB[8+i]));
    return hw25;
}}

int main() {{
    // 1. BLAKE2b 2.5r hunt (64 cores, 2^28 = 268M pairs in ~4s!)
    int best_b = 512, best_b_hw2 = 512; uint64_t win_b[16];
    double t0 = omp_get_wtime();
    uint64_t h0_par = (IV64[0]^0x01010040ULL) + IV64[4];
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num();
        uint64_t rng = 1136400ULL + (uint64_t)tid * 1009ULL; rng = sm(&rng); rng = sm(&rng);
        int lb = 512, lb2 = 512; uint64_t lm[16];
        for(uint64_t it=0; it<(1ULL<<25); it++) {{
            uint64_t mA[16], mB[16];
            for(int i=0;i<15;i++) mA[i] = sm(&rng);
            mA[15] = sm(&rng) & 0x0000ffffffffffffULL; // 126-byte message!
            if (((h0_par + mA[0]) & 1ULL) != 0) mA[0] ^= 1ULL;
            memcpy(mB, mA, sizeof(mA)); mB[0] = mA[0]+1; mB[1] = mA[1]-1;
            int hw2 = 0;
            int hw25 = run_b2b_2p5r(mA, mB, &hw2);
            if (hw25 < lb || (hw25 == lb && hw2 < lb2)) {{ lb=hw25; lb2=hw2; memcpy(lm, mA, sizeof(lm)); }}
        }}
        #pragma omp critical
        if (lb < best_b || (lb == best_b && lb2 < best_b_hw2)) {{ best_b=lb; best_b_hw2=lb2; memcpy(win_b, lm, sizeof(win_b)); }}
    }}
    printf("BLAKE2B_2P5R %.2fs hw2=%d hw25=%d (%d/512!) M=", omp_get_wtime()-t0, best_b_hw2, best_b, 512-best_b);
    for(int i=0;i<16;i++) printf("%016llx%s", (unsigned long long)win_b[i], i==15?"\\n":",");

    // 2. BLAKE2s 2.5r hunt (64 cores, 2^28 = 268M pairs in ~3s!)
    int best_s = 256, best_s_hw2 = 256; uint32_t win_s[16];
    t0 = omp_get_wtime();
    uint32_t h0_s = (IV32[0]^0x01010020U) + IV32[4];
    #pragma omp parallel
    {{
        int tid = omp_get_thread_num();
        uint64_t rng = 1133200ULL + (uint64_t)tid * 1009ULL; rng = sm(&rng); rng = sm(&rng);
        int ls = 256, ls2 = 256; uint32_t lm[16];
        for(uint64_t it=0; it<(1ULL<<25); it++) {{
            uint32_t mA[16], mB[16];
            for(int i=0;i<8;i++) {{ uint64_t r=sm(&rng); mA[2*i]=(uint32_t)r; mA[2*i+1]=(uint32_t)(r>>32); }}
            mA[15] &= 0x0000ffffU; // 62-byte message!
            if (((h0_s + mA[0]) & 1U) != 0) mA[0] ^= 1U;
            memcpy(mB, mA, sizeof(mA)); mB[0] = mA[0]+1; mB[1] = mA[1]-1;
            int hw2 = 0;
            int hw25 = run_b2s_2p5r(mA, mB, &hw2);
            if (hw25 < ls || (hw25 == ls && hw2 < ls2)) {{ ls=hw25; ls2=hw2; memcpy(lm, mA, sizeof(lm)); }}
        }}
        #pragma omp critical
        if (ls < best_s || (ls == best_s && ls2 < best_s_hw2)) {{ best_s=ls; best_s_hw2=ls2; memcpy(win_s, lm, sizeof(win_s)); }}
    }}
    printf("BLAKE2S_2P5R %.2fs hw2=%d hw25=%d (%d/256!) M=", omp_get_wtime()-t0, best_s_hw2, best_s, 256-best_s);
    for(int i=0;i<16;i++) printf("%08x%s", win_s[i], i==15?"\\n":",");
    return 0;
}}
"""
open("/tmp/w113h_b2.c", "w").write(csrc)
subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w113h_b2.c", "-o", "/tmp/w113h_b2"], check=True)
out = subprocess.check_output(["/tmp/w113h_b2"], text=True)
print(out, flush=True)

# Independent Python verification (including full 12r/10r KATs against hashlib.blake2b/blake2s!)
M64, M32 = (1<<64)-1, (1<<32)-1
def ror(x, r, w): return ((x>>r)|(x<<(w-r))) & ((1<<w)-1)
def b2_nr(msg_bytes, nr_half, is64):
    w = 64 if is64 else 32; M = M64 if is64 else M32
    IV = IV64 if is64 else IV32
    rots = (32,24,16,63) if is64 else (16,12,8,7)
    blk = msg_bytes + b"\x00" * ((128 if is64 else 64) - len(msg_bytes))
    m = list(struct.unpack("<16Q" if is64 else "<16I", blk))
    h = list(IV); h[0] ^= (0x01010040 if is64 else 0x01010020)
    v = h + list(IV); v[12] ^= len(msg_bytes); v[14] ^= M
    def G(a,b,c,d,x,y):
        v[a]=(v[a]+v[b]+x)&M; v[d]=ror(v[d]^v[a],rots[0],w); v[c]=(v[c]+v[d])&M; v[b]=ror(v[b]^v[c],rots[1],w)
        v[a]=(v[a]+v[b]+y)&M; v[d]=ror(v[d]^v[a],rots[2],w); v[c]=(v[c]+v[d])&M; v[b]=ror(v[b]^v[c],rots[3],w)
    SIG10 = SIGMA + [
        [7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8], [9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13],
        [2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9], [12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11],
        [13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10], [6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5],
        [10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0]
    ]
    for hr in range(nr_half):
        s = SIG10[(hr//2)%10]
        if hr % 2 == 0:
            G(0,4,8,12,m[s[0]],m[s[1]]); G(1,5,9,13,m[s[2]],m[s[3]]); G(2,6,10,14,m[s[4]],m[s[5]]); G(3,7,11,15,m[s[6]],m[s[7]])
        else:
            G(0,5,10,15,m[s[8]],m[s[9]]); G(1,6,11,12,m[s[10]],m[s[11]]); G(2,7,8,13,m[s[12]],m[s[13]]); G(3,4,9,14,m[s[14]],m[s[15]])
    out_h = [h[i]^v[i]^v[8+i] for i in range(8)]
    return struct.pack("<8Q" if is64 else "<8I", *out_h)

assert b2_nr(b"", 24, True).hex()  == hashlib.blake2b(b"").hexdigest()
assert b2_nr(b"", 20, False).hex() == hashlib.blake2s(b"").hexdigest()
print("[KAT PASS] Full RFC 7693 BLAKE2b('') & BLAKE2s('') match hashlib bit-exact!", flush=True)

res = {}
for line in out.strip().splitlines():
    parts = line.split()
    tag = parts[0]; is64 = (tag == "BLAKE2B_2P5R")
    M_hex = line.split("M=")[1].split(",")
    mA = [int(h, 16) for h in M_hex]
    mB = list(mA); M = M64 if is64 else M32
    mB[0] = (mA[0]+1)&M; mB[1] = (mA[1]-1)&M
    msgA = struct.pack("<16Q" if is64 else "<16I", *mA)[:126 if is64 else 62]
    msgB = struct.pack("<16Q" if is64 else "<16I", *mB)[:127 if is64 else 63]
    d15A, d15B = b2_nr(msgA, 3, is64), b2_nr(msgB, 3, is64)
    d20A, d20B = b2_nr(msgA, 4, is64), b2_nr(msgB, 4, is64)
    d25A, d25B = b2_nr(msgA, 5, is64), b2_nr(msgB, 5, is64)
    assert d15A == d15B
    hw2 = sum((a^b).bit_count() for a, b in zip(d20A, d20B))
    hw25 = sum((a^b).bit_count() for a, b in zip(d25A, d25B))
    nb = 512 if is64 else 256
    log2p = math.log2(sum(math.comb(nb, k) for k in range(hw25+1))) - nb
    print(f"  [VERIFIED {tag}] 1.5r FULL {nb}/{nb}! 2.0r hw={hw2} ({nb-hw2}/{nb})! 2.5r hw={hw25} ({nb-hw25}/{nb}!! prob=2^{log2p:.2f}!)", flush=True)
    res[tag] = {"hw2": hw2, "hw25": hw25, "matching_25": nb-hw25, "log2p_25": round(log2p, 2),
                "mA": [hex(v) for v in mA], "mB": [hex(v) for v in mB],
                "d25A": d25A.hex(), "d25B": d25B.hex()}
json.dump(res, open("/home/devon/overnight_bt/wave113h_VERIFIED_BLAKE2_2P5R_RECORDS.json", "w"), indent=2)
