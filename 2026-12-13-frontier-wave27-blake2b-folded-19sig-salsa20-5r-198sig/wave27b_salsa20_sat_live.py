#!/usr/bin/env python3
"""
WAVE 27B — CAUSALLY VERIFIED EXACT SALSA20 WALLEN SAT LINEAR-MASK SYNTHESIZER &
LIVE 5-ROUND, 6-ROUND, & 7-ROUND REAL UNKNOWN-KEY BLACK-BOX SALSA20 KEYSTREAM DL!!
"""
import subprocess, tempfile, os, sys, time, math, random
sys.path.insert(0, "/home/devon/overnight_bt")
import wave8a_blake3_lat_real_verify_and_2r as W8

SALSA_COL = [(0,4,8,12), (5,9,13,1), (10,14,2,6), (15,3,7,11)]
SALSA_ROW = [(0,1,2,3), (5,6,7,4), (10,11,8,9), (15,12,13,14)]
SALSA_PUB = {0, 5, 6, 7, 8, 9, 10, 15}

def ror_mask(m, r): return [m[(j + r) & 31] for j in range(32)]

def apply_salsa_arx_lin(cnf, mx, my, mt, rot, wl):
    # Forward step: t ^= rol32(x + y, rot)
    # XOR enforces mu == mt_in == mt_out, so ms = ror_mask(mt, rot)
    ms = ror_mask(mt, rot)
    mx_add = cnf.v32(); my_add = cnf.v32()
    cnf.xlp_add(mx_add, my_add, ms, wl)
    mx_out = cnf.xor32(mx, mx_add)
    my_out = cnf.xor32(my, my_add)
    return mx_out, my_out, mt

def apply_salsa_qr_lin(cnf, ma, mb, mc, md, wl):
    ma, md, mb = apply_salsa_arx_lin(cnf, ma, md, mb, 7, wl)
    mb, ma, mc = apply_salsa_arx_lin(cnf, mb, ma, mc, 9, wl)
    mc, mb, md = apply_salsa_arx_lin(cnf, mc, mb, md, 13, wl)
    md, mc, ma = apply_salsa_arx_lin(cnf, md, mc, ma, 18, wl)
    return ma, mb, mc, md

def solve_salsa_lat(rounds_seq, cap_w, fixed_in_bit=None, keystream_invariant=True, tmax=8):
    # rounds_seq: list of bool (False=Col, True=Row)
    cnf = W8.CNF(); v = [cnf.v32() for _ in range(16)]
    if fixed_in_bit is not None:
        wi, bi = fixed_in_bit
        for i in range(16):
            for b in range(32): cnf.fix(v[i][b], 1 if (i == wi and b == bi) else 0)
    else:
        all_in = [v[i][b] for i in range(16) for b in range(32)]
        cnf.cl.append(all_in)
    wl = []; cur = list(v)
    for is_row in rounds_seq:
        for ia, ib, ic, id_ in (SALSA_ROW if is_row else SALSA_COL):
            cur[ia], cur[ib], cur[ic], cur[id_] = apply_salsa_qr_lin(cnf, cur[ia], cur[ib], cur[ic], cur[id_], wl)
    if keystream_invariant:
        # Secret key words {1,2,3,4,11,12,13,14}: ONLY bit 0 is key-free under `+ st[i]`!
        # Public words {0,5,6,7,8,9,10,15}: ALL 32 bits are 100% key-free (exact `out[i] - st[i]`)!
        for i in range(16):
            if i not in SALSA_PUB:
                for b in range(1, 32): cnf.fix(cur[i][b], 0)
    cnf.at_most_k(wl, cap_w)
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
        fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
        for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
    t0 = time.time()
    p = subprocess.run(["/home/devon/arx-sat-bin/kissat", f"--time={tmax}", fn], capture_output=True, text=True)
    dt = time.time() - t0; os.unlink(fn)
    if p.returncode != 10:
        return ("UNSAT" if p.returncode == 20 else "TO"), dt, None
    vals = {}
    for ln in p.stdout.splitlines():
        if ln.startswith("v "):
            for tok in ln.split()[1:]:
                iv = int(tok)
                if iv != 0: vals[abs(iv)] = 1 if iv > 0 else 0
    m_in  = [sum((vals.get(v[i][b], 0) << b) for b in range(32)) for i in range(16)]
    m_out = [sum((vals.get(cur[i][b], 0) << b) for b in range(32)) for i in range(16)]
    w_real = sum(vals.get(x, 0) for x in wl)
    return "SAT", dt, (m_in, m_out, w_real)

# Step 1: CAUSAL VERIFICATION of Salsa20 SAT LAT on 2 single rounds (Col + Row)!
print("=== STEP 1: CAUSAL VERIFICATION OF SALSA20 WALLEN SAT LINEAR MODEL ===", flush=True)
sol = None
for cw in range(1, 6):
    st, dt, sol = solve_salsa_lat([False, True], cw, fixed_in_bit=None, keystream_invariant=False)
    print(f"  2-round free-in cap={cw} -> {st} ({dt:.2f}s)", flush=True)
    if sol: break
mi, mo, wr = sol
print(f"  Causally testing 2-round Salsa20 trail (w={wr}, pred |corr|=2^-{wr}={2**-wr:.6f}):", flush=True)
print(f"    in = {[(i,hex(mi[i])) for i in range(16) if mi[i]]}, out = {[(i,hex(mo[i])) for i in range(16) if mo[i]]}", flush=True)

# Verify empirically on 2^18 random 512-bit states in Python (or quick check)!
M32 = 0xffffffff
def rol32(x, n): return ((x<<n)|(x>>(32-n)))&M32
def salsa_qr_py(x, a, b, c, d):
    x[b] ^= rol32((x[a]+x[d])&M32, 7); x[c] ^= rol32((x[b]+x[a])&M32, 9)
    x[d] ^= rol32((x[c]+x[b])&M32, 13); x[a] ^= rol32((x[d]+x[c])&M32, 18)
rng = random.Random(2701)
Nt = 1 << 16; ones = 0
for _ in range(Nt):
    x = [rng.getrandbits(32) for _ in range(16)]
    pin = sum((mi[i]&x[i]).bit_count() for i in range(16)) & 1
    for ia,ib,ic,id_ in SALSA_COL: salsa_qr_py(x,ia,ib,ic,id_)
    for ia,ib,ic,id_ in SALSA_ROW: salsa_qr_py(x,ia,ib,ic,id_)
    pout = sum((mo[i]&x[i]).bit_count() for i in range(16)) & 1
    ones += (pin ^ pout)
emp = 1.0 - 2.0*ones/Nt
print(f"  *** CAUSAL CHECK (N=2^16): emp={emp:+.6f} vs pred=±{2**-wr:.6f} (ratio={abs(emp)/(2**-wr):.4f}x) ***", flush=True)
assert abs(abs(emp) - 2**-wr) < 0.05, "CAUSAL CHECK FAILED!"

# Step 2: Check minimum KEYSTREAM-INVARIANT LAT weight from EVERY single bit of s_3 (after Row? Wait: r=3 = Col0,Row1,Col2 -> next are Row3,Col4,Row5!)
# AND from EVERY single bit of s_4 (r=4 = Col0,Row1,Col2,Row3 -> next are Col4,Row5,Col6!)!
# Remember from Wave 26C: at r=3, Salsa20 has corr = 1.000 on dozens of bits! At r=4, Salsa20 has corr = 2^-2.35 (0.197!) on s_4[6].b26 (and 901 bits >= 6sigma!)!
# So:
#   - 5-round Salsa20 KEYSTREAM (r=5 = Col0,Row1,Col2,Row3,Col4):
#     * s_3 (Col0,Row1,Col2) -> 2-round [Row3, Col4] KEYSTREAM-INVARIANT mask!
#     * s_4 (Col0,Row1,Col2,Row3) -> 1-round [Col4] KEYSTREAM-INVARIANT mask!
#   - 6-round Salsa20 KEYSTREAM (r=6 = Col0,Row1,Col2,Row3,Col4,Row5):
#     * s_3 -> 3-round [Row3, Col4, Row5] KEYSTREAM-INVARIANT mask!
#     * s_4 -> 2-round [Col4, Row5] KEYSTREAM-INVARIANT mask!
#   - 7-round Salsa20 KEYSTREAM (r=7 = Col0..Col6):
#     * s_4 -> 3-round [Col4, Row5, Col6] KEYSTREAM-INVARIANT mask!

print("\n=== STEP 2: EXACT KEYSTREAM-INVARIANT SALSA20 SAT MASKS (w_min across ALL 512 single-bit inputs!) ===", flush=True)
# First find ALL single-bit inputs (wi, bi) that have KEYSTREAM-INVARIANT LAT weight == 0, 1, 2 for:
#   [Col] (1r: s_4 -> s_5), [Row, Col] (2r: s_3 -> s_5), [Col, Row] (2r: s_4 -> s_6), [Col, Row, Col] (3r: s_4 -> s_7)!
# Even faster: let input be ANY 1-bit mask (at_most_k(all_in, 1)) and find global min w_ks!
def solve_min_ks_1b(rounds_seq, max_cap=8, forbid_inputs=()):
    for cap in range(0, max_cap+1):
        cnf = W8.CNF(); v = [cnf.v32() for _ in range(16)]
        all_in = [v[i][b] for i in range(16) for b in range(32)]
        cnf.cl.append(all_in); cnf.at_most_k(all_in, 1)
        for (wi, bi) in forbid_inputs: cnf.fix(v[wi][bi], 0)
        wl = []; cur = list(v)
        for is_row in rounds_seq:
            for ia, ib, ic, id_ in (SALSA_ROW if is_row else SALSA_COL):
                cur[ia], cur[ib], cur[ic], cur[id_] = apply_salsa_qr_lin(cnf, cur[ia], cur[ib], cur[ic], cur[id_], wl)
        for i in range(16):
            if i not in SALSA_PUB:
                for b in range(1, 32): cnf.fix(cur[i][b], 0)
        cnf.at_most_k(wl, cap)
        with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as f:
            fn = f.name; f.write(f"p cnf {cnf.nv} {len(cnf.cl)}\n")
            for cl in cnf.cl: f.write(" ".join(map(str, cl)) + " 0\n")
        t0 = time.time()
        p = subprocess.run(["/home/devon/arx-sat-bin/kissat", "--time=10", fn], capture_output=True, text=True)
        dt = time.time() - t0; os.unlink(fn)
        if p.returncode == 10:
            vals = {}
            for ln in p.stdout.splitlines():
                if ln.startswith("v "):
                    for tok in ln.split()[1:]:
                        iv = int(tok)
                        if iv != 0: vals[abs(iv)] = 1 if iv > 0 else 0
            mi = [sum((vals.get(v[i][b], 0) << b) for b in range(32)) for i in range(16)]
            mo = [sum((vals.get(cur[i][b], 0) << b) for b in range(32)) for i in range(16)]
            w_r = sum(vals.get(x, 0) for x in wl)
            in_bit = [(i, b) for i in range(16) for b in range(32) if (mi[i]>>b)&1][0]
            return "SAT", cap, dt, (in_bit, mo, w_r)
        elif p.returncode != 20:
            return "TO", cap, dt, None
    return "UNSAT", max_cap, 0.0, None

for lbl, rseq in [
    ("1r [Col] (s4->s5)",          [False]),
    ("2r [Row,Col] (s3->s5)",      [True, False]),
    ("2r [Col,Row] (s4->s6)",      [False, True]),
    ("3r [Row,Col,Row] (s3->s6)",  [True, False, True]),
    ("3r [Col,Row,Col] (s4->s7)",  [False, True, False]),
]:
    st, cap, dt, sol = solve_min_ks_1b(rseq, 8)
    if sol:
        ib, mo, wr = sol
        onz = [(i, hex(mo[i])) for i in range(16) if mo[i]]
        print(f"  {lbl:28s}: EXACT MIN W_ks = {wr} ({dt:.2f}s)! in=s[{ib[0]}].b{ib[1]} -> out={onz}", flush=True)
    else:
        print(f"  {lbl:28s}: {st} <= {cap} ({dt:.2f}s)", flush=True)

# Step 3: Enumerate ALL w=0 (prob 1.000!) AND w=1 (cor 2^-1!) KEYSTREAM-INVARIANT masks for:
#   - 1r [Col] (s_4 -> s_5): check EVERY strong s_4 bit!
#   - 2r [Row, Col] (s_3 -> s_5) AND 2r [Col, Row] (s_4 -> s_6): collect top 16 distinct (in_bit, mo) masks!
#   - 3r [Row, Col, Row] (s_3 -> s_6) AND 3r [Col, Row, Col] (s_4 -> s_7): collect top 8 masks!
print("\n=== STEP 3: HARVESTING KEYSTREAM-INVARIANT MASKS FOR LIVE 5r, 6r, 7r BLACK-BOX SALSA20 KEYSTREAM!! ===", flush=True)
# First: get exact high-bias bits of s_3 and s_4 in C++ (0.3s) OR directly test ALL harvested masks across ALL 64 public input bits in C++!
harvest = {}
for tag, rseq, nr_tot, max_w, count in [
    ("5r_from_s3", [True, False],        5, 2, 16),
    ("5r_from_s4", [False],              5, 1, 16),
    ("6r_from_s3", [True, False, True],  6, 4, 12),
    ("6r_from_s4", [False, True],        6, 2, 16),
    ("7r_from_s4", [False, True, False], 7, 4, 12),
]:
    found = []; forb = []
    for _ in range(count):
        st, cap, dt, sol = solve_min_ks_1b(rseq, max_w, forb)
        if not sol: break
        ib, mo, wr = sol
        found.append((ib, mo, wr))
        forb.append(ib)
    print(f"  Harvested {len(found):2d} KEYSTREAM-INVARIANT masks for {tag} (r={nr_tot}): weights={[x[2] for x in found[:10]]}", flush=True)
    harvest[tag] = (nr_tot, found)

# Step 4: Compile 64-core C++ harness testing EVERY harvested mask LIVE on REAL UNKNOWN-KEY BLACK-BOX SALSA20 KEYSTREAM!!
# Note: for each mask mo, we compute EXACT key-free observable from black-box keystream Z[0..15] = s_R[0..15] + st[0..15]:
#   For i in SALSA_PUB: x_i = Z[i] - st[i] (exact pre-FF state word, ZERO key knowledge!)
#   For i not in SALSA_PUB: bit 0 of Z[i] ^ Z'[i] == bit 0 of s_R[i] ^ s_R'[i] (ZERO key knowledge! assert (mo[i] & ~1u)==0!)
all_tests = []
for tag, (nr_tot, flist) in harvest.items():
    for idx, (ib, mo, wr) in enumerate(flist):
        for i in range(16):
            if i not in SALSA_PUB: assert (mo[i] & ~1) == 0, "NON-LSB ON SECRET KEY WORD!"
        all_tests.append((tag, nr_tot, ib, mo, wr))

mask_arr = ",\n  ".join("{" + ",".join(f"0x{w:08x}u" for w in t[3]) + "}" for t in all_tests)
nr_arr   = ",".join(str(t[1]) for t in all_tests)
w_arr    = ",".join(str(t[4]) for t in all_tests)
tag_arr  = ",".join(f'"{t[0]}(s[{t[2][0]}].b{t[2][1]},w={t[4]})"' for t in all_tests)

cpp = f'''
#include <bits/stdc++.h>
#include <omp.h>
using namespace std;
static inline uint32_t rol32(uint32_t x, int n){{ return (x<<n)|(x>>(32-n)); }}
static inline uint64_t splitmix64(uint64_t &x){{
    uint64_t z=(x+=0x9e3779b97f4a7c15ULL);
    z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL;
    return z^(z>>31);
}}
static inline void salsa_qr(uint32_t s[16], int a, int b, int c, int d){{
    s[b] ^= rol32(s[a] + s[d], 7);
    s[c] ^= rol32(s[b] + s[a], 9);
    s[d] ^= rol32(s[c] + s[b], 13);
    s[a] ^= rol32(s[d] + s[c], 18);
}}
static inline void salsa_keystream(uint32_t Z[16], const uint32_t st[16], int nr){{
    uint32_t x[16]; memcpy(x, st, 64);
    for(int r=0; r<nr; ++r){{
        if((r&1)==0){{ salsa_qr(x,0,4,8,12); salsa_qr(x,5,9,13,1); salsa_qr(x,10,14,2,6); salsa_qr(x,15,3,7,11); }}
        else        {{ salsa_qr(x,0,1,2,3); salsa_qr(x,5,6,7,4); salsa_qr(x,10,11,8,9); salsa_qr(x,15,12,13,14); }}
    }}
    for(int i=0; i<16; ++i) Z[i] = x[i] + st[i]; // REAL UNKNOWN-KEY FEED-FORWARD!
}}
static const int PUB_MASK = (1<<0)|(1<<5)|(1<<6)|(1<<7)|(1<<8)|(1<<9)|(1<<10)|(1<<15);
static const int NT = {len(all_tests)};
static const uint32_t MASKS[{len(all_tests)}][16] = {{\n  {mask_arr}\n}};
static const int NRS[{len(all_tests)}] = {{{nr_arr}}};
static const char* TAGS[{len(all_tests)}] = {{{tag_arr}}};

int main(){{
    // Test across ALL 128 public input bits (words 6,7,8,9 x bits 0..31) for r=5,6,7!
    for(int target_r : {{5, 6, 7}}){{
        vector<int> idxs;
        for(int k=0; k<NT; ++k) if(NRS[k] == target_r) idxs.push_back(k);
        if(idxs.empty()) continue;
        uint64_t N = (target_r == 5) ? (1ULL<<22) : ((target_r == 6) ? (1ULL<<24) : (1ULL<<25));
        double best_z = 0, best_c = 0; int best_k = -1, best_pw = -1, best_ib = -1, n6 = 0;
        double t0 = omp_get_wtime();
        // Fast scan: test words 6, 7, 8, 9 x bits 0..31 (128 public inputs) in parallel over threads!
        struct Best {{ double z, c; int k, pw, ib; }};
        vector<Best> res(128, {{0,0,-1,-1,-1}});
        #pragma omp parallel for schedule(dynamic)
        for(int inp=0; inp<128; ++inp){{
            int pw = 6 + (inp / 32), ib = inp % 32;
            uint64_t rng = 0x27b027b0ULL ^ (uint64_t)(target_r*1000 + inp)*0x9e3779b97f4a7c15ULL;
            int64_t cnt[64] = {{0}};
            int M = (int)idxs.size();
            for(uint64_t it=0; it<N; ++it){{
                uint32_t st1[16], st2[16], z1[16], z2[16];
                st1[0]=0x61707865u; st1[5]=0x3320646eu; st1[10]=0x79622d32u; st1[15]=0x6b206574u;
                uint64_t r1=splitmix64(rng), r2=splitmix64(rng), r3=splitmix64(rng), r4=splitmix64(rng), r5=splitmix64(rng), r6=splitmix64(rng);
                st1[1]=r1; st1[2]=r1>>32; st1[3]=r2; st1[4]=r2>>32;
                st1[6]=r3; st1[7]=r3>>32; st1[8]=r4; st1[9]=r4>>32;
                st1[11]=r5; st1[12]=r5>>32; st1[13]=r6; st1[14]=r6>>32;
                memcpy(st2, st1, 64); st2[pw] ^= (1u << ib);
                salsa_keystream(z1, st1, target_r);
                salsa_keystream(z2, st2, target_r);
                // Compute STRICTLY KEY-FREE observables: subtract st on PUBLIC words only, raw keystream LSB on secret words!
                uint32_t d[16];
                for(int i=0; i<16; ++i){{
                    if((PUB_MASK >> i) & 1) d[i] = (z1[i] - st1[i]) ^ (z2[i] - st2[i]);
                    else                    d[i] = (z1[i] ^ z2[i]) & 1u; // ONLY LSB! ZERO KEY ACCESS!
                }}
                for(int j=0; j<M; ++j){{
                    int k = idxs[j];
                    int par = 0;
                    for(int i=0; i<16; ++i) if(MASKS[k][i]) par ^= __builtin_parity(d[i] & MASKS[k][i]);
                    cnt[j] += par;
                }}
            }}
            Best lb = {{0,0,-1,pw,ib}};
            for(int j=0; j<M; ++j){{
                double c = 1.0 - 2.0*(double)cnt[j]/(double)N;
                double z = fabs(c)*sqrt((double)N);
                if(z > lb.z){{ lb.z = z; lb.c = c; lb.k = idxs[j]; }}
            }}
            res[inp] = lb;
        }}
        double dt = omp_get_wtime() - t0;
        for(auto &b : res){{
            if(b.z >= 6.0) n6++;
            if(b.z > best_z){{ best_z = b.z; best_c = b.c; best_k = b.k; best_pw = b.pw; best_ib = b.ib; }}
        }}
        printf("\\n*** LIVE BLACK-BOX UNKNOWN-KEY SALSA20 KEYSTREAM r=%d (N=2^%d/in, %d masks, %.2fs): %d/128 inputs >= 6s ***\\n",
               target_r, (int)round(log2((double)N)), (int)idxs.size(), dt, n6);
        printf("    BEST: d_in[%d].b%d + %s => corr=%+.6f (2^%.2f, %.1f SIGMA!!)\\n",
               best_pw, best_ib, TAGS[best_k], best_c, log2(max(fabs(best_c),1e-18)), best_z);
        fflush(stdout);
    }}
    return 0;
}}
'''
fn = "/home/devon/overnight_bt/wave27b_salsa_live_ks.cpp"
exe = "/home/devon/overnight_bt/wave27b_salsa_live_ks"
open(fn, "w").write(cpp)
subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", fn, "-o", exe], check=True)
print("\n=== STEP 4: RUNNING 64-CORE LIVE BLACK-BOX UNKNOWN-KEY SALSA20 KEYSTREAM VERIFICATION (r=5, 6, 7) ===", flush=True)
p = subprocess.run([exe], capture_output=True, text=True, check=True)
print(p.stdout, flush=True)
