import time, subprocess, json

M32 = 0xffffffff
def ror(x, r): return ((x>>r)|(x<<(32-r)))&M32
def s0(x): return ror(x,7)^ror(x,18)^(x>>3)
def s1(x): return ror(x,17)^ror(x,19)^(x>>10)

basis = []
for w_idx in range(16):
    for b in range(32):
        W = [0]*40; W[w_idx] = 1 << b
        for i in range(16, 40):
            W[i] = s1(W[i-2]) ^ W[i-7] ^ s0(W[i-15]) ^ W[i-16]
        basis.append(W)

def gf2_nullspace(R, zero_words):
    piv = {}
    for wi in zero_words:
        if wi >= R: continue
        for b in range(32):
            row = 0
            for k in range(512):
                if (basis[k][wi] >> b) & 1: row |= (1 << k)
            while row:
                hb = row.bit_length() - 1
                if hb in piv: row ^= piv[hb]
                else: piv[hb] = row; break
    piv_cols = sorted(piv.keys())
    for c in piv_cols:
        for c2 in piv_cols:
            if c2 != c and ((piv[c2] >> c) & 1): piv[c2] ^= piv[c]
    free_cols = [k for k in range(512) if k not in piv]
    vecs = []
    for fc in free_cols:
        v = 1 << fc
        for pc, prow in piv.items():
            if (prow >> fc) & 1: v |= (1 << pc)
        W = [0]*40
        for k in range(512):
            if (v >> k) & 1:
                for i in range(40): W[i] ^= basis[k][i]
        vecs.append(W)
    return vecs

# Sweep ALL 2^32 nonzero vectors of each 32-dim R=40 trailing-zero GF(2) subspace on 64 cores using Gray code!!
# Minimize BOTH:
#   (a) total Hamming weight across W[L .. s-1], AND
#   (b) expanded tail Hamming weight across W[16 .. s-1] (which governs Steps 16..39 probability!!)!
configs = [
    ("R40_L6_s31_q9",  40, 6, 31),
    ("R40_L5_s30_q10", 40, 5, 30),
    ("R40_L4_s29_q11", 40, 4, 29),
    ("R40_L3_s28_q12", 40, 3, 28),
]

all_res = {}
for name, R, L, s in configs:
    vecs = gf2_nullspace(R, list(range(L)) + list(range(s, R)))
    dim = len(vecs); nw = s - L; exp_off = 16 - L
    assert dim == 32, f"Expected dim=32, got {dim}"
    # Pack basis[32][nw] into C and sweep ALL 2^32 - 1 nonzero vectors in ~1.5s on 64 cores!
    arr_str = ",\n".join("{" + ",".join(f"0x{v[L+j]:08x}U" for j in range(nw)) + "}" for v in vecs)
    csrc = f"""
#include <stdint.h>
#include <stdio.h>
#include <omp.h>
static const int NW = {nw}, EXP_OFF = {exp_off};
static const uint32_t B[32][{nw}] = {{
{arr_str}
}};
int main() {{
    int best_tot = 999999, best_exp = 999999, best_nz_exp = 999;
    uint32_t m_tot = 0, m_exp = 0, m_nz = 0;
    double t0 = omp_get_wtime();
    // Split top 10 bits (1024 chunks) across 64 threads; inner 22 bits walked by Gray code (1 XOR per word!)
    #pragma omp parallel
    {{
        int lt = 999999, le = 999999, lnz = 999;
        uint32_t lmt = 0, lme = 0, lmnz = 0;
        #pragma omp for schedule(dynamic, 1)
        for (uint32_t hi = 0; hi < 1024U; hi++) {{
            uint32_t cur[{nw}];
            for (int j = 0; j < NW; j++) cur[j] = 0;
            for (int b = 0; b < 10; b++) if ((hi >> b) & 1U) for (int j = 0; j < NW; j++) cur[j] ^= B[22 + b][j];
            uint32_t g_prev = 0;
            for (uint32_t step = 0; step < (1U << 22); step++) {{
                uint32_t g = step ^ (step >> 1);
                if (step > 0) {{
                    int bit = __builtin_ctz(g ^ g_prev);
                    for (int j = 0; j < NW; j++) cur[j] ^= B[bit][j];
                }}
                g_prev = g;
                uint32_t mask = (hi << 22) | g;
                if (mask == 0) continue;
                int wt = 0, we = 0, nze = 0;
                for (int j = 0; j < EXP_OFF; j++) wt += __builtin_popcount(cur[j]);
                for (int j = EXP_OFF; j < NW; j++) {{
                    int p = __builtin_popcount(cur[j]);
                    we += p; if (p) nze++;
                }}
                wt += we;
                if (wt < lt) {{ lt = wt; lmt = mask; }}
                if (we < le || (we == le && wt < 999999 && we < 999999 && nze < lnz)) {{
                    if (we < le) {{ le = we; lme = mask; }}
                }}
                if (nze < lnz || (nze == lnz && we < 999999 && nze < 5)) {{
                    if (nze < lnz) {{ lnz = nze; lmnz = mask; }}
                }}
            }}
        }}
        #pragma omp critical
        {{
            if (lt < best_tot) {{ best_tot = lt; m_tot = lmt; }}
            if (le < best_exp) {{ best_exp = le; m_exp = lme; }}
            if (lnz < best_nz_exp) {{ best_nz_exp = lnz; m_nz = lmnz; }}
        }}
    }}
    printf("DONE %.2fs | min_tot=%d(0x%08x) | min_exp=%d(0x%08x) | min_nz_exp=%d(0x%08x)\\n",
           omp_get_wtime()-t0, best_tot, m_tot, best_exp, m_exp, best_nz_exp, m_nz);
    return 0;
}}
"""
    open("/tmp/w121f.c", "w").write(csrc)
    subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "/tmp/w121f.c", "-o", "/tmp/w121f"], check=True)
    out = subprocess.check_output(["/tmp/w121f"], text=True).strip()
    print(f"\n=== [{name}: L={L} s={s} q_trail={40-s} EXHAUSTIVE ALL 2^32-1 VECTORS] ===\n  {out}", flush=True)
    import re
    ms = dict(re.findall(r"(min_\w+)=\d+\(0x([0-9a-f]+)\)", out))
    for k, hx in ms.items():
        mask = int(hx, 16)
        W = [0]*40
        for b in range(32):
            if (mask >> b) & 1:
                for i in range(40): W[i] ^= vecs[b][i]
        nz = [(i, W[i].bit_count(), f"0x{W[i]:08x}") for i in range(40) if W[i] != 0]
        exp_hw = sum(W[i].bit_count() for i in range(16, s))
        tot_hw = sum(W[i].bit_count() for i in range(L, s))
        print(f"    {k:10s}: tot_hw={tot_hw:3d}, exp_hw={exp_hw:3d}, nz_exp={sum(1 for i in range(16,s) if W[i])}/{s-16} -> {nz[:12]}{'...' if len(nz)>12 else ''}", flush=True)
        all_res[f"{name}_{k}"] = {"L": L, "s": s, "tot_hw": tot_hw, "exp_hw": exp_hw, "nz": nz}

json.dump(all_res, open("/home/devon/overnight_bt/wave121f_EXHAUSTIVE_2P32_R40_GF2_MINIMA.json", "w"), indent=2)
