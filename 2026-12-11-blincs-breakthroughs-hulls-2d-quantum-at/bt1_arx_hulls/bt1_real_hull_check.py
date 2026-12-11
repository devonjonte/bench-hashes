#!/usr/bin/env python3
"""
Breakthrough 1.4: Multi-Trail Carry-Active BLAKE3f Hulls + Real-Cipher 32-Thread C Verification!
Tests single-trail vs. exact AllSAT hull vs. REAL BLAKE3f ARX cipher across G, HR=2, HR=3,
plus empirically verifies Fold128_Quad_HR3 (where Z3 found 80/80 ghost trails!) at N=2^28!
"""
import concurrent.futures, json, math, os, subprocess, sys, time

sys.path.insert(0, os.path.expanduser("~/breakthroughs/bt1_arx_hulls"))
import bt1_hull_enum as base
import bt1_folded_hulls as fh
import blake3_arx_sat as b3

OUT_DIR = os.path.expanduser("~/breakthroughs/bt1_arx_hulls")


def build_carry_active_g_diff(bit_pos: int, bound=None, fixed_in=None, fixed_out=None):
    cnf = b3.CNF()
    s0 = [cnf.new_word() for _ in range(4)]
    a, b, c, d = s0
    if fixed_in is not None:
        for i in range(4): base.fix_word(cnf, s0[i], fixed_in[i])
    else:
        base.fix_word(cnf, a, (1 << bit_pos))
        base.fix_word(cnf, b, 0); base.fix_word(cnf, c, 0); base.fix_word(cnf, d, 0)
    weights, proj = [], []
    a1 = cnf.add2_diff_exact(a, b, weights); proj.extend(a1)
    d1 = cnf.ror(cnf.xor2_word(d, a1), 16)
    c1 = cnf.add2_diff_exact(c, d1, weights); proj.extend(c1)
    b1 = cnf.ror(cnf.xor2_word(b, c1), 12)
    a2 = cnf.add2_diff_exact(a1, b1, weights); proj.extend(a2)
    d2 = cnf.ror(cnf.xor2_word(d1, a2), 8)
    c2 = cnf.add2_diff_exact(c1, d2, weights); proj.extend(c2)
    b2 = cnf.ror(cnf.xor2_word(b1, c2), 7)
    sout = [a2, b2, c2, d2]
    if fixed_out is not None:
        for i in range(4): base.fix_word(cnf, sout[i], fixed_out[i])
    if bound is not None: cnf.add_at_most(weights, bound)
    return cnf, s0, sout, proj, weights


def build_carry_active_hr_diff(num_hr: int, in_word: int, bit_pos: int, bound=None, fixed_in=None, fixed_dy=None):
    cnf = b3.CNF()
    s_init = [cnf.new_word() for _ in range(16)]
    state = list(s_init)
    if fixed_in is not None:
        for i in range(16): base.fix_word(cnf, s_init[i], fixed_in[i])
    else:
        for w in range(16):
            base.fix_word(cnf, s_init[w], (1 << bit_pos) if w == in_word else 0)
    weights, proj = [], []
    for hr in range(num_hr):
        step = base.DIAGS if (hr & 1) == 1 else base.COLS
        for a, b, c, d in step:
            state[a] = cnf.add2_diff_exact(state[a], state[b], weights); proj.extend(state[a])
            state[d] = cnf.ror(cnf.xor2_word(state[d], state[a]), 16)
            state[c] = cnf.add2_diff_exact(state[c], state[d], weights); proj.extend(state[c])
            state[b] = cnf.ror(cnf.xor2_word(state[b], state[c]), 12)
            state[a] = cnf.add2_diff_exact(state[a], state[b], weights); proj.extend(state[a])
            state[d] = cnf.ror(cnf.xor2_word(state[d], state[a]), 8)
            state[c] = cnf.add2_diff_exact(state[c], state[d], weights); proj.extend(state[c])
            state[b] = cnf.ror(cnf.xor2_word(state[b], state[c]), 7)
    dy = [cnf.xor2_word(state[i], state[i + 8]) for i in range(8)]
    if fixed_dy is not None:
        for i in range(8): base.fix_word(cnf, dy[i], fixed_dy[i])
    if bound is not None: cnf.add_at_most(weights, bound)
    return cnf, s_init, state, dy, proj, weights


def run_carry_case(cfg):
    name = cfg["name"]
    t0 = time.monotonic()
    if cfg["kind"] == "g_diff":
        bp = cfg["bit"]
        opt_w, vals, objs = fh.solve_topdown(lambda b: build_carry_active_g_diff(bp, bound=b), 20, 1, 30)
        _, s0, sout, _, _ = objs
        din = [base.word_val(vals, w) for w in s0]
        dout = [base.word_val(vals, w) for w in sout]
        cnf2, _, _, proj2, w2 = build_carry_active_g_diff(bp, fixed_in=din, fixed_out=dout)
        shells, trails = base.run_allsat_shells(cnf2, proj2, w2, opt_w, opt_w + 10, 40000, 90.0, 200)
        summ = base.summarize_hull("diff", opt_w, shells)
        z3a = base.z3_audit_diff_trails("single_g", 0, din, dout, None, trails, max_check=80)
        res = {"name": name, "kind": "g_diff", "din": din, "dout": dout, "summary": summ, "shells": shells, "z3": z3a}
    else:
        nhr, iw, bp = cfg["num_hr"], cfg["in_word"], cfg["bit"]
        opt_w, vals, objs = fh.solve_topdown(
            lambda b: build_carry_active_hr_diff(nhr, iw, bp, bound=b), cfg["b_hi"], cfg["b_lo"], 35)
        if objs is None:
            return {"name": name, "kind": "error", "error": f"No SAT <= {cfg['b_hi']}"}
        _, s0, sout, dy_w, _, _ = objs
        din = [base.word_val(vals, w) for w in s0]
        dy = [base.word_val(vals, w) for w in dy_w]
        cnf2, _, _, _, proj2, w2 = build_carry_active_hr_diff(nhr, iw, bp, fixed_in=din, fixed_dy=dy)
        shells, trails = base.run_allsat_shells(cnf2, proj2, w2, opt_w, opt_w + cfg["dw"], 30000, 120.0, 200)
        summ = base.summarize_hull("diff", opt_w, shells)
        z3a = fh.z3_audit_folded("m0_free", nhr, 8, din, dy, None, trails, max_check=80)
        res = {"name": name, "kind": "hr_diff", "num_hr": nhr, "din": din, "dy": dy, "summary": summ, "shells": shells, "z3": z3a}
    print(f"[{name:18s}] opt_w={opt_w:2d} | {res['summary']} | z3={res['z3']} | {time.monotonic()-t0:.2f}s", flush=True)
    return res


def run_c_verification(carry_res, prev_hulls):
    lin_hr3 = next(r for r in prev_hulls if r["name"] == "Lin_free_HR3")
    diff_hr2 = next(r for r in prev_hulls if r["name"] == "Fold256_free_HR2")
    diff_hr3 = next(r for r in prev_hulls if r["name"] == "Fold256_free_HR3")
    quad_hr2 = next(r for r in prev_hulls if r["name"] == "Fold128_Quad_HR2")
    quad_hr3 = next(r for r in prev_hulls if r["name"] == "Fold128_Quad_HR3")

    def c_arr(lst):
        return "{" + ",".join(f"{(int(x,16) if isinstance(x,str) else x):#010x}u" for x in lst) + "}"

    g_cases = [r for r in carry_res if r["kind"] == "g_diff"]
    hr_cases = [r for r in carry_res if r["kind"] == "hr_diff" and r["summary"]["eff_hull_bits"] <= 26.0]

    lines = [r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <omp.h>
static inline uint32_t rotr32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static const uint8_t MP[16] = {2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8};
static inline uint64_t splitmix64(uint64_t *x) {
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static inline void G4(uint32_t *a, uint32_t *b, uint32_t *c, uint32_t *d) {
    *a += *b; *d = rotr32(*d ^ *a, 16); *c += *d; *b = rotr32(*b ^ *c, 12);
    *a += *b; *d = rotr32(*d ^ *a,  8); *c += *d; *b = rotr32(*b ^ *c,  7);
}
static inline void b3_m0(uint32_t s[16], int nhr) {
    for (int hr = 0; hr < nhr; hr++) {
        if ((hr & 1) == 0) { G4(&s[0],&s[4],&s[8],&s[12]); G4(&s[1],&s[5],&s[9],&s[13]); G4(&s[2],&s[6],&s[10],&s[14]); G4(&s[3],&s[7],&s[11],&s[15]); }
        else               { G4(&s[0],&s[5],&s[10],&s[15]); G4(&s[1],&s[6],&s[11],&s[12]); G4(&s[2],&s[7],&s[8],&s[13]); G4(&s[3],&s[4],&s[9],&s[14]); }
    }
}
static inline void Gm(uint32_t s[16], int a, int b, int c, int d, uint32_t mx, uint32_t my) {
    s[a]+=s[b]+mx; s[d]=rotr32(s[d]^s[a],16); s[c]+=s[d]; s[b]=rotr32(s[b]^s[c],12);
    s[a]+=s[b]+my; s[d]=rotr32(s[d]^s[a], 8); s[c]+=s[d]; s[b]=rotr32(s[b]^s[c], 7);
}
static void b3_msg(uint32_t s[16], const uint32_t mi[16], int nhr) {
    uint32_t m[16], nm[16]; memcpy(m, mi, 64);
    for (int hr = 0; hr < nhr; hr++) {
        if ((hr&1)==0) { Gm(s,0,4,8,12,m[0],m[1]); Gm(s,1,5,9,13,m[2],m[3]); Gm(s,2,6,10,14,m[4],m[5]); Gm(s,3,7,11,15,m[6],m[7]); }
        else { Gm(s,0,5,10,15,m[8],m[9]); Gm(s,1,6,11,12,m[10],m[11]); Gm(s,2,7,8,13,m[12],m[13]); Gm(s,3,4,9,14,m[14],m[15]);
               for(int i=0;i<16;i++) nm[i]=m[MP[i]]; memcpy(m,nm,64); }
    }
}
static inline int pop32(uint32_t x) { return __builtin_popcount(x); }
static void test_g(const char *nm, const uint32_t din[4], const uint32_t dout[4], double w_s, double w_h) {
    const int64_t N = 1LL << 28; int64_t hits = 0;
    #pragma omp parallel reduction(+:hits)
    {
        uint64_t st = 0x1000ULL + omp_get_thread_num()*997ULL + (uint64_t)din[0];
        int64_t ch = N / omp_get_max_threads();
        for (int64_t n = 0; n < ch; n++) {
            uint64_t r1 = splitmix64(&st), r2 = splitmix64(&st);
            uint32_t a=r1, b=r1>>32, c=r2, d=r2>>32;
            uint32_t A=a^din[0], B=b^din[1], C=c^din[2], D=d^din[3];
            G4(&a,&b,&c,&d); G4(&A,&B,&C,&D);
            if (((a^A)==dout[0]) && ((b^B)==dout[1]) && ((c^C)==dout[2]) && ((d^D)==dout[3])) hits++;
        }
    }
    double p = (double)hits / N;
    printf("  %-18s | single=2^-%5.2f hull=2^-%5.2f | REAL=2^-%5.2f (hits=%lld/%lld, ratio_to_hull=%.4f)\n",
           nm, w_s, w_h, p>0?-log2(p):99.0, (long long)hits, (long long)N, p>0?p*pow(2.0,w_h):0.0);
}
static void test_hr_diff(const char *nm, int nhr, const uint32_t din[16], const uint32_t dy[8], double w_s, double w_h) {
    const int64_t N = 1LL << 28; int64_t hits = 0;
    #pragma omp parallel reduction(+:hits)
    {
        uint64_t st = 0x2000ULL + omp_get_thread_num()*1009ULL + nhr*77;
        int64_t ch = N / omp_get_max_threads();
        for (int64_t n = 0; n < ch; n++) {
            uint32_t s0[16], s1[16];
            for (int i=0;i<8;i++) { uint64_t r=splitmix64(&st); s0[2*i]=r; s0[2*i+1]=r>>32; }
            for (int i=0;i<16;i++) s1[i] = s0[i] ^ din[i];
            b3_m0(s0, nhr); b3_m0(s1, nhr);
            int ok = 1;
            for (int i=0;i<8;i++) if (((s0[i]^s0[i+8])^(s1[i]^s1[i+8])) != dy[i]) { ok=0; break; }
            hits += ok;
        }
    }
    double p = (double)hits / N;
    printf("  %-18s | single=2^-%5.2f hull=2^-%5.2f | REAL=2^-%5.2f (hits=%lld/%lld, ratio_to_hull=%.4f)\n",
           nm, w_s, w_h, p>0?-log2(p):99.0, (long long)hits, (long long)N, p>0?p*pow(2.0,w_h):0.0);
}
static void test_quad(const char *nm, int nhr, const uint32_t dmsg[16], double w_s, double w_h) {
    const int64_t N = 1LL << 28; int64_t hits = 0;
    #pragma omp parallel reduction(+:hits)
    {
        uint64_t st = 0x3000ULL + omp_get_thread_num()*1013ULL + nhr*99;
        int64_t ch = N / omp_get_max_threads();
        for (int64_t n = 0; n < ch; n++) {
            uint32_t s0[16], s1[16], m0[16], m1[16];
            for (int i=0;i<8;i++) { uint64_t r=splitmix64(&st); s0[2*i]=r; s0[2*i+1]=r>>32; }
            memcpy(s1, s0, 64);
            for (int i=0;i<8;i++) { uint64_t r=splitmix64(&st); m0[2*i]=r; m0[2*i+1]=r>>32; }
            for (int i=0;i<16;i++) m1[i] = m0[i] ^ dmsg[i];
            b3_msg(s0, m0, nhr); b3_msg(s1, m1, nhr);
            int ok = 1;
            for (int i=0;i<4;i++) if (((s0[i]^s0[i+8])^(s1[i]^s1[i+8])) != 0) { ok=0; break; }
            hits += ok;
        }
    }
    double p = (double)hits / N;
    printf("  %-18s | single=2^-%5.2f hull=2^-%5.2f | REAL_128b_COLL=2^-%5.2f (hits=%lld/%lld)\n",
           nm, w_s, w_h, p>0?-log2(p):99.0, (long long)hits, (long long)N);
}
static void test_lin(const char *nm, int nhr, const uint32_t gin[16], const uint32_t gout[16], double c2_s, double c2_p) {
    const int64_t N = 1LL << 28; int64_t zeros = 0;
    #pragma omp parallel reduction(+:zeros)
    {
        uint64_t st = 0x4000ULL + omp_get_thread_num()*1021ULL;
        int64_t ch = N / omp_get_max_threads();
        for (int64_t n = 0; n < ch; n++) {
            uint32_t s[16]; int p = 0;
            for (int i=0;i<8;i++) { uint64_t r=splitmix64(&st); s[2*i]=r; s[2*i+1]=r>>32; }
            for (int i=0;i<16;i++) p ^= pop32(s[i] & gin[i]);
            b3_m0(s, nhr);
            for (int i=0;i<16;i++) p ^= pop32(s[i] & gout[i]);
            if ((p & 1) == 0) zeros++;
        }
    }
    double c = fabs(2.0*(double)zeros/N - 1.0);
    double c2 = c * c;
    printf("  %-18s | single=2^-%5.2f parseval=2^-%5.2f | REAL_cor2=2^-%5.2f (|cor|=%.5e, z=%.2f, ratio=%.4f)\n",
           nm, c2_s, c2_p, c2>0?-log2(c2):99.0, c, c*sqrt((double)N), c2>0?c2*pow(2.0,c2_p):0.0);
}
int main(void) {
    omp_set_num_threads(32);
    printf("\n=== REAL-CIPHER BLAKE3f VERIFICATION OF EXACT AllSAT HULLS (N=2^28 each, 32 threads) ===\n");
"""]
    for r in g_cases:
        lines.append(f'    {{ uint32_t di[4]={c_arr(r["din"])}, do_[4]={c_arr(r["dout"])}; test_g("{r["name"]}", di, do_, {r["summary"]["w_min"]}, {r["summary"]["eff_hull_bits"]}); }}')
    for r in hr_cases:
        lines.append(f'    {{ uint32_t di[16]={c_arr(r["din"])}, dy[8]={c_arr(r["dy"])}; test_hr_diff("{r["name"]}", {r["num_hr"]}, di, dy, {r["summary"]["w_min"]}, {r["summary"]["eff_hull_bits"]}); }}')
    for r in [diff_hr2, diff_hr3]:
        lines.append(f'    {{ uint32_t di[16]={c_arr(r["din"])}, dy[8]={c_arr(r["dy"])}; test_hr_diff("{r["name"]}", {r["num_hr"]}, di, dy, {r["summary"]["w_min"]}, {r["summary"]["eff_hull_bits"]}); }}')
    for r in [quad_hr2, quad_hr3]:
        lines.append(f'    {{ uint32_t dm[16]={c_arr(r["dmsg"])}; test_quad("{r["name"]}", {r["num_hr"]}, dm, {r["summary"]["w_min"]}, {r["summary"]["eff_hull_bits"]}); }}')
    lines.append(f'    {{ uint32_t gi[16]={c_arr(lin_hr3["din"])}, go[16]={c_arr(lin_hr3["dout"])}; test_lin("{lin_hr3["name"]}", 3, gi, go, {lin_hr3["summary"]["single_cor2_bits"]}, {lin_hr3["summary"]["parseval_cor2_bits"]}); }}')
    lines.append("    return 0;\n}\n")

    c_path = os.path.join(OUT_DIR, "bt1_real_hull_check.c")
    bin_path = os.path.join(OUT_DIR, "bt1_real_hull_check")
    with open(c_path, "w") as f:
        f.write("\n".join(lines))
    subprocess.check_call(["gcc", "-O3", "-march=native", "-fopenmp", c_path, "-lm", "-o", bin_path])
    out = subprocess.check_output([bin_path], text=True)
    print(out, flush=True)
    return out


def main():
    cases = [
        {"name": "G_carry_b0",      "kind": "g_diff",  "bit": 0},
        {"name": "G_carry_b4",      "kind": "g_diff",  "bit": 4},
        {"name": "G_carry_b15",     "kind": "g_diff",  "bit": 15},
        {"name": "HR2_carry_w0b0",  "kind": "hr_diff", "num_hr": 2, "in_word": 0,  "bit": 0,  "b_hi": 65, "b_lo": 4, "dw": 8},
        {"name": "HR2_carry_w12b0", "kind": "hr_diff", "num_hr": 2, "in_word": 12, "bit": 0,  "b_hi": 65, "b_lo": 15, "dw": 8},
        {"name": "HR2_carry_w12b15","kind": "hr_diff", "num_hr": 2, "in_word": 12, "bit": 15, "b_hi": 65, "b_lo": 15, "dw": 8},
    ]
    with concurrent.futures.ProcessPoolExecutor(max_workers=6) as ex:
        carry_res = list(ex.map(run_carry_case, cases))
    prev_hulls = json.load(open(os.path.join(OUT_DIR, "bt1_folded_hulls.json")))
    c_out = run_c_verification(carry_res, prev_hulls)
    with open(os.path.join(OUT_DIR, "bt1_carry_verify.json"), "w") as f:
        json.dump({"carry_hulls": carry_res, "c_output": c_out}, f, indent=2)


if __name__ == "__main__":
    main()
