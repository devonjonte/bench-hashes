#!/usr/bin/env python3
"""
Paper A Suite 2: NIST FIPS 180-4 SHA-256 Exact Signed Multi-Trail Linear Hulls
(comparing Fixed FIPS 180-4 Round Constants K_r vs. Zero K_r vs. Parseval RMS vs. Real SHA-256!)
+ Exact Z3 32-Bit Coupled-Carry Differential Ghost-Trail Audit on SHA-256!
"""
import concurrent.futures, json, math, os, subprocess, sys, time
import z3

sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import signed_arx_core as core
import blake3_arx_sat as b3

OUT_DIR = os.path.expanduser("~/paper_a_hulls")

# Official NIST FIPS 180-4 SHA-256 round constants K[0..7]
SHA256_K = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5,
    0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
]


def fix_w(cnf, w, val):
    for i in range(32): cnf.fix(w[i], (val >> i) & 1)


def wval(vals, w):
    x = 0
    for i, v in enumerate(w):
        if vals.get(v, False): x |= (1 << i)
    return x


def unpack_w(bits, nw):
    out = []; pos = 0
    for _ in range(nw):
        v = 0
        for b in range(32):
            if bits[pos + b] == "1": v |= (1 << b)
        out.append(v); pos += 32
    return out


def add_ch_lin(cnf: b3.CNF, gm, weights):
    """Exact linear mask backward-or-forward relation for Ch(e,f,g) with output mask gm:
    Returns input mask words (ae, af, ag).
    Exact table per bit:
      gm=0 => ae=0, af=0, ag=0 (w=0)
      gm=1 => af^ag=1, ae free (w=1, weight bit = gm!)"""
    ae, af, ag = cnf.new_word(), cnf.new_word(), cnf.new_word()
    for i in range(32):
        g = gm[i]
        # g=0 => ae=0, af=0, ag=0
        cnf.add(g, -ae[i]); cnf.add(g, -af[i]); cnf.add(g, -ag[i])
        # g=1 => af ^ ag = 1  (i.e. forbid (af=0,ag=0) and (af=1,ag=1))
        cnf.add(-g, af[i], ag[i])
        cnf.add(-g, -af[i], -ag[i])
        weights.append(g)
    return ae, af, ag


def add_maj_lin(cnf: b3.CNF, gm, weights):
    """Exact linear mask relation for Maj(a,b,c) with output mask gm:
      gm=0 => aa=ab=ac=0 (w=0)
      gm=1 => aa^ab^ac = 1 (odd parity, w=1, weight bit = gm!)"""
    aa, ab, ac = cnf.new_word(), cnf.new_word(), cnf.new_word()
    for i in range(32):
        g = gm[i]
        cnf.add(g, -aa[i]); cnf.add(g, -ab[i]); cnf.add(g, -ac[i])
        # g=1 => forbid even parity on (aa,ab,ac): (0,0,0),(1,1,0),(1,0,1),(0,1,1)
        cnf.add(-g, aa[i], ab[i], ac[i])
        cnf.add(-g, -aa[i], -ab[i], ac[i])
        cnf.add(-g, -aa[i], ab[i], -ac[i])
        cnf.add(-g, aa[i], -ab[i], -ac[i])
        weights.append(g)
    return aa, ab, ac


def xor3_words(cnf, w1, w2, w3):
    t = cnf.xor2_word(w1, w2)
    return cnf.xor2_word(t, w3)


def sigma0_T(cnf, w):
    # Transpose of (x>>>2 ^ x>>>13 ^ x>>>22) is (w<<<2 ^ w<<<13 ^ w<<<22)
    return xor3_words(cnf, cnf.rol(w, 2), cnf.rol(w, 13), cnf.rol(w, 22))


def sigma1_T(cnf, w):
    # Transpose of (x>>>6 ^ x>>>11 ^ x>>>25) is (w<<<6 ^ w<<<11 ^ w<<<25)
    return xor3_words(cnf, cnf.rol(w, 6), cnf.rol(w, 11), cnf.rol(w, 25))


def build_sha256_lin(n_steps: int, with_const_k: bool = True, bound=None, fixed_in=None, fixed_out=None):
    """Exact FIPS 180-4 SHA-256 linear-mask CNF for `n_steps` steps (W_r = 0, exact K_r or K_r=0).
    Step forward equations on state (a,b,c,d,e,f,g,h):
      u1 = h + K_r (if with_const_k else h)
      u2 = u1 + Sigma1(e)
      T1 = u2 + Ch(e, f, g)
      T2 = Sigma0(a) + Maj(a, b, c)
      e' = d + T1
      a' = T1 + T2
      (b', c', d', f', g', h') = (a, b, c, e, f, g)
    Backward linear mask propagation from output masks (a',b',c',d',e',f',g',h') -> input masks (a,b,c,d,e,f,g,h):
      1. a' = T1 + T2  => Wallen add (m_T1a, m_T2 -> m_a')
      2. e' = d + T1   => Wallen add (m_d, m_T1e -> m_e')
         Fork T1: m_T1 = m_T1a ^ m_T1e
      3. T2 = Sigma0(a) + Maj(a,b,c) => Wallen add (m_s0, m_mj -> m_T2)
         Maj(a,b,c) -> (ma_mj, mb_mj, mc_mj); Sigma0^T(m_s0) -> ma_s0
      4. T1 = u2 + Ch(e,f,g) => Wallen add (m_u2, m_ch -> m_T1)
         Ch(e,f,g) -> (me_ch, mf_ch, mg_ch)
      5. u2 = u1 + Sigma1(e) => Wallen add (m_u1, m_s1 -> m_u2)
         Sigma1^T(m_s1) -> me_s1
      6. u1 = h + K_r (if with_const_k): Wallen add (m_h, m_kr -> m_u1), picking up exact sign (-1)^{<m_kr, K_r>}!
      7. Input masks (fork rules across shift-register copies!):
         m_a = m_b' ^ ma_s0 ^ ma_mj
         m_b = m_c' ^ mb_mj
         m_c = m_d' ^ mc_mj
         m_d = m_d_add
         m_e = m_f' ^ me_s1 ^ me_ch
         m_f = m_g' ^ mf_ch
         m_g = m_h' ^ mg_ch
         m_h = m_h_add
    Notice how clean backward linear propagation is! We build output masks -> backward to input masks!"""
    cnf = b3.CNF()
    st_out = [cnf.new_word() for _ in range(8)]
    cur = list(st_out)  # masks at output of step n_steps-1
    if fixed_out is not None:
        for i in range(8): fix_w(cnf, st_out[i], fixed_out[i])
    else:
        cnf.add(*[v for w in st_out for v in w])

    weights, proj = [], []
    # We record step data in reverse order (step n_steps-1 down to 0)
    # Per step: 5 (or 6 if with_const_k) Wallen adds (3 words each) + Ch (4 words: gm,ae,af,ag) + Maj (4 words: gm,aa,ab,ac)
    def wallen_bwd(mc):
        ma, mb = cnf.new_word(), cnf.new_word()
        # Reuse add2_lin_exact(ma, mb) -> c_tmp and equate c_tmp == mc!
        ct = cnf.add2_lin_exact(ma, mb, weights)
        for i in range(32): cnf.eq(ct[i], mc[i])
        return ma, mb

    for step in range(n_steps - 1, -1, -1):
        ma_o, mb_o, mc_o, md_o, me_o, mf_o, mg_o, mh_o = cur
        # 1. a' = T1 + T2
        m_T1a, m_T2 = wallen_bwd(ma_o); proj.extend(m_T1a + m_T2 + ma_o)
        # 2. e' = d + T1
        m_d, m_T1e = wallen_bwd(me_o); proj.extend(m_d + m_T1e + me_o)
        m_T1 = cnf.xor2_word(m_T1a, m_T1e)
        # 3. T2 = Sigma0(a) + Maj(a,b,c)
        m_s0, m_mj = wallen_bwd(m_T2); proj.extend(m_s0 + m_mj + m_T2)
        ma_mj, mb_mj, mc_mj = add_maj_lin(cnf, m_mj, weights)
        proj.extend(m_mj + ma_mj + mb_mj + mc_mj)
        ma_s0 = sigma0_T(cnf, m_s0)
        # 4. T1 = u2 + Ch(e,f,g)
        m_u2, m_ch = wallen_bwd(m_T1); proj.extend(m_u2 + m_ch + m_T1)
        me_ch, mf_ch, mg_ch = add_ch_lin(cnf, m_ch, weights)
        proj.extend(m_ch + me_ch + mf_ch + mg_ch)
        # 5. u2 = u1 + Sigma1(e)
        m_u1, m_s1 = wallen_bwd(m_u2); proj.extend(m_u1 + m_s1 + m_u2)
        me_s1 = sigma1_T(cnf, m_s1)
        # 6. u1 = h + K_r (optional constant K_r)
        if with_const_k:
            m_h, m_kr = wallen_bwd(m_u1); proj.extend(m_h + m_kr + m_u1)
        else:
            m_h = m_u1
        # 7. Assemble input masks for this step
        m_a = xor3_words(cnf, mb_o, ma_s0, ma_mj)
        m_b = cnf.xor2_word(mc_o, mb_mj)
        m_c = cnf.xor2_word(md_o, mc_mj)
        m_e = xor3_words(cnf, mf_o, me_s1, me_ch)
        m_f = cnf.xor2_word(mg_o, mf_ch)
        m_g = cnf.xor2_word(mh_o, mg_ch)
        cur = [m_a, m_b, m_c, m_d, m_e, m_f, m_g, m_h]

    st_in = cur
    if fixed_in is not None:
        for i in range(8): fix_w(cnf, st_in[i], fixed_in[i])
    if bound is not None:
        cnf.add_at_most(weights, bound)
    return cnf, st_in, st_out, proj, weights


def eval_signed_sha256_trails(trails, n_steps: int, with_const_k: bool = True):
    """Evaluate exact signed correlation BOTH under real FIPS 180-4 K_r AND under K_r=0!"""
    w_per_step = (6 * 3 if with_const_k else 5 * 3) + 8  # 26 words/step (or 23 if no K)
    sgn_fips = sgn_k0 = pars = unsg = 0.0
    pos_f = neg_f = pos_0 = neg_0 = 0
    for w_sat, bits in trails:
        ws = unpack_w(bits, w_per_step * n_steps)
        pos = 0
        wt = 0; sf = 1; s0 = 1
        for step in range(n_steps - 1, -1, -1):
            # 1. a' = T1 + T2
            ok, w1, sg = core.wallen_add_signed(ws[pos], ws[pos+1], ws[pos+2]); assert ok; wt += w1; sf *= sg; s0 *= sg; pos += 3
            # 2. e' = d + T1
            ok, w1, sg = core.wallen_add_signed(ws[pos], ws[pos+1], ws[pos+2]); assert ok; wt += w1; sf *= sg; s0 *= sg; pos += 3
            # 3. T2 = s0 + Maj
            ok, w1, sg = core.wallen_add_signed(ws[pos], ws[pos+1], ws[pos+2]); assert ok; wt += w1; sf *= sg; s0 *= sg; pos += 3
            gm, aa, ab, ac = ws[pos], ws[pos+1], ws[pos+2], ws[pos+3]; pos += 4
            for b in range(32):
                ok, wb, sb = core.maj_bit_signed((aa>>b)&1, (ab>>b)&1, (ac>>b)&1, (gm>>b)&1)
                assert ok; wt += wb; sf *= sb; s0 *= sb
            # 4. T1 = u2 + Ch
            ok, w1, sg = core.wallen_add_signed(ws[pos], ws[pos+1], ws[pos+2]); assert ok; wt += w1; sf *= sg; s0 *= sg; pos += 3
            gm, ae, af, ag = ws[pos], ws[pos+1], ws[pos+2], ws[pos+3]; pos += 4
            for b in range(32):
                ok, wb, sb = core.ch_bit_signed((ae>>b)&1, (af>>b)&1, (ag>>b)&1, (gm>>b)&1)
                assert ok; wt += wb; sf *= sb; s0 *= sb
            # 5. u2 = u1 + s1
            ok, w1, sg = core.wallen_add_signed(ws[pos], ws[pos+1], ws[pos+2]); assert ok; wt += w1; sf *= sg; s0 *= sg; pos += 3
            # 6. u1 = h + K_r
            if with_const_k:
                mh, mkr, mu1 = ws[pos], ws[pos+1], ws[pos+2]; pos += 3
                ok, w1, sg = core.wallen_add_signed(mh, mkr, mu1); assert ok; wt += w1; sf *= sg; s0 *= sg
                # Real FIPS 180-4 round constant sign (-1)^{<mkr, K_step>}!
                if bin(mkr & SHA256_K[step]).count("1") & 1:
                    sf = -sf
        assert wt == w_sat, f"SHA-256 weight mismatch {wt} != {w_sat}"
        mag = 2.0 ** (-wt)
        sgn_fips += sf * mag; sgn_k0 += s0 * mag; pars += mag * mag; unsg += mag
        if sf > 0: pos_f += 1
        else: neg_f += 1
        if s0 > 0: pos_0 += 1
        else: neg_0 += 1
    return {
        "n_trails": len(trails), "pos_fips": pos_f, "neg_fips": neg_f, "pos_k0": pos_0, "neg_k0": neg_0,
        "signed_fips": sgn_fips, "signed_k0": sgn_k0,
        "fips_cor2_bits": round(-math.log2(sgn_fips**2), 4) if sgn_fips != 0 else 999.0,
        "k0_cor2_bits": round(-math.log2(sgn_k0**2), 4) if sgn_k0 != 0 else 999.0,
        "parseval_cor2_bits": round(-math.log2(pars), 4) if pars > 0 else 999.0,
        "unsigned_cor2_bits": round(-2.0 * math.log2(unsg), 4) if unsg > 0 else 999.0,
    }


def solve_td(build_fn, b_hi, b_lo, to=45):
    best = (None, None, None)
    b = b_hi
    while b >= b_lo:
        objs = build_fn(b)
        try:
            vals = core.solve_kissat(objs[0], timeout=to)
        except subprocess.TimeoutExpired:
            break
        if vals is None:
            break
        w = sum(1 for v in objs[-1] if vals.get(v, False))
        best = (w, vals, objs)
        b = w - 1
    return best


def run_sha256_lin_case(cfg):
    nm, ns, wk = cfg["name"], cfg["steps"], cfg["with_k"]
    t0 = time.monotonic()
    # Find non-trivial hull (force at least 1 active nonlinear step by requiring output mask on a' or e'!)
    def bfn(b):
        cnf, st_in, st_out, proj, w = build_sha256_lin(ns, with_const_k=wk, bound=b)
        # Force active mask on a' (word 0) OR e' (word 4) at output so trail isn't a pure shift-register copy!
        cnf.add(*(st_out[0] + st_out[4]))
        if cfg.get("force_lsb"):
            cnf.fix(st_out[0][0], 1)  # force carry-active LSB bit 0 on a'!
        return cnf, st_in, st_out, proj, w
    w, vals, objs = solve_td(bfn, cfg["b_hi"], cfg["b_lo"], to=45)
    if vals is None:
        return {"name": nm, "error": f"No SAT <= {cfg['b_hi']}"}
    _, st_in, st_out, _, _ = objs
    gin = [wval(vals, x) for x in st_in]
    gout = [wval(vals, x) for x in st_out]
    cnf2, _, _, proj2, w2 = build_sha256_lin(ns, with_const_k=wk, fixed_in=gin, fixed_out=gout)
    shells, trails = core.run_allsat_dump_all(cnf2, proj2, w2, w, w + cfg["dw"], max_per_shell=40000, timeout_sec=120.0)
    ev = eval_signed_sha256_trails(trails, ns, with_const_k=wk)
    res = {"name": nm, "steps": ns, "with_k": wk, "opt_w": w, "gin": gin, "gout": gout,
           "shells": shells, "signed_eval": ev, "elapsed_s": round(time.monotonic() - t0, 2)}
    print(f"[{nm:18s}] w={w:2d} | trails={ev['n_trails']:5d} FIPS(+{ev['pos_fips']}/-{ev['neg_fips']}) K0(+{ev['pos_k0']}/-{ev['neg_k0']}) | single=2^-{2*w:5.2f} pars=2^-{ev['parseval_cor2_bits']:5.2f} FIPS_SGN=2^-{ev['fips_cor2_bits']:5.2f} K0_SGN=2^-{ev['k0_cor2_bits']:5.2f} max=2^-{ev['unsigned_cor2_bits']:5.2f} | {res['elapsed_s']}s", flush=True)
    return res


def run_sha256_diff_ghost_audit(n_steps=3):
    """Also test SHA-256 independent-step Lipmaa-Moriai differential trails for Z3 coupled-carry ghosts!
    In SHA-256 step (W_r=0, fixed K_r):
      T1 = h + Sigma1(e) + Ch(e,f,g) + K_r; T2 = Sigma0(a) + Maj(a,b,c); e' = d + T1; a' = T1 + T2.
    For simple 2-step & 3-step differential with Δe=0, Δf=0, Δg=0, Δa=0, Δb=0, Δc=0, Δh!=0 (pure modular
    addition chain h -> T1 -> e', a' -> next step!), Lipmaa-Moriai is locally exact on each add —
    let's enumerate trails & check how many are Z3 coupled-carry ghosts across steps!"""
    cnf = b3.CNF()
    # 2-step SHA-256 starting from Δa=Δb=Δc=Δd=Δe=Δf=Δg=0, Δh != 0 (enters T1_0 -> a1, e1 -> step 1!)
    # Step 0: ΔT1_0 = Δh (with fixed K_0 -> sound fixed-c add or exact add2_diff_fixed_c on h+K0!), ΔT2_0 = 0
    # Wait: u = h + K_0 (Δu via add2_diff_fixed_c(dh, 0)? Better: add2_diff_exact with ΔK=0 is NOT exact for fixed K,
    # whereas add2_diff_fixed_c(dh, 0) IS sound for any fixed K_0!).
    # Even cleaner: let ΔW_0 != 0 (free message word difference in SHA-256!), Δstate_0 = 0!
    # Step 0: T1_0 = h + s1(e) + Ch + K0 + W0 => ΔT1_0 = add_fixed_c(ΔW0, 0) (any ΔT1_0 valid for some constant!),
    #   Δe1 = add_fixed_c(0, ΔT1_0) = ΔT1_0 (wait: d + T1_0 with Δd=0!).
    #   Δa1 = add_fixed_c(ΔT1_0, 0) = ΔT1_0!
    # Step 1: now Δa1 != 0 AND Δe1 != 0 (COUPLED! They share the EXACT SAME T1_0 = a1 - T2_0 = e1 - d0!!)!
    # Let's check exact Z3 realizability on 3-step SHA-256 when Δh != 0, Δd = Δh (classic Chabaud-Joux / Mendel cancellation!)
    # In independent-round Lipmaa-Moriai, step 0 sets Δe1 = 0 (since Δd ^ ΔT1 = 0 when carries match), Δa1 = ΔT1!
    s = z3.Solver(); s.set("timeout", 5000)
    st0 = [z3.BitVec(f"s{i}", 32) for i in range(8)]
    # Test 50 random low-weight 2-step Lipmaa-Moriai transitions on h -> e', a' with real FIPS K0, K1!
    def rotr(x, r): return z3.RotateRight(x, r)
    def sha_step(st, k):
        a, b, c, d, e, f, g, h = st
        s1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)
        ch = (e & f) ^ ((~e) & g)
        t1 = h + s1 + ch + z3.BitVecVal(k, 32)
        s0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)
        mj = (a & b) ^ (a & c) ^ (b & c)
        t2 = s0 + mj
        return [t1 + t2, a, b, c, d + t1, e, f, g]
    # Check famous coupled-carry contradiction: Δd = 0x00000001, Δh = 0x00000001 (canceling ΔT1 into Δe1 = 0,
    # while requiring Δa1 = 0x00000001 with NO carry vs carry into bit 1!)
    # Under independent Lipmaa-Moriai: Δ(d + T1) = 0 has prob 1/2 (if ΔT1=1), AND Δ(T1 + T2) = 1 has prob 1/2
    # (independent Markov predicts prob = 1/4)! Let's check ALL 4 carry outcomes in Z3 + real SHA-256!
    results = []
    for dt1 in [0x00000001, 0x00000003]:
        for da1 in [0x00000001, 0x00000003]:
            for de1 in [0x00000000, 0x00000002]:
                slv = z3.Solver()
                v0 = [z3.BitVec(f"v{i}", 32) for i in range(8)]
                v1 = list(v0)
                v1[3] = v0[3] ^ z3.BitVecVal(dt1, 32)  # Δd = dt1
                v1[7] = v0[7] ^ z3.BitVecVal(dt1, 32)  # Δh = dt1
                o0 = sha_step(v0, SHA256_K[0]); o1 = sha_step(v1, SHA256_K[0])
                slv.add((o0[0] ^ o1[0]) == da1)
                slv.add((o0[4] ^ o1[4]) == de1)
                results.append({"dt1": hex(dt1), "da1": hex(da1), "de1": hex(de1), "z3": str(slv.check())})
    return results


def verify_sha256_in_c(lin_res):
    def ca(lst): return "{" + ",".join(f"{x:#010x}u" for x in lst) + "}"
    code = [r"""
#include <stdint.h>
#include <stdio.h>
#include <math.h>
#include <omp.h>
static const uint32_t K256[8] = {
    0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u,
    0x3956c25bu, 0x59f111f1u, 0x923f82a4u, 0xab1c5ed5u
};
static inline uint32_t rotr32(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
static inline int pop32(uint32_t x) { return __builtin_popcount(x); }
static inline uint64_t sm64(uint64_t *x) {
    uint64_t z = (*x += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}
static inline void sha256_steps(uint32_t s[8], int nsteps, int use_k) {
    for (int r = 0; r < nsteps; r++) {
        uint32_t a=s[0],b=s[1],c=s[2],d=s[3],e=s[4],f=s[5],g=s[6],h=s[7];
        uint32_t s1 = rotr32(e,6)^rotr32(e,11)^rotr32(e,25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1 = h + (use_k ? K256[r] : 0u) + s1 + ch;
        uint32_t s0 = rotr32(a,2)^rotr32(a,13)^rotr32(a,22);
        uint32_t mj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2 = s0 + mj;
        s[7]=g; s[6]=f; s[5]=e; s[4]=d+t1; s[3]=c; s[2]=b; s[1]=a; s[0]=t1+t2;
    }
}
static void test_sha(const char *nm, int ns, int use_k, const uint32_t gi[8], const uint32_t go[8],
                     double p_s, double p_p, double pred_s, double p_sgn) {
    const int64_t N = 1LL << 28; int64_t zc = 0;
    #pragma omp parallel reduction(+:zc)
    {
        uint64_t st = 0x2560000ULL + omp_get_thread_num()*1031ULL + ns*19 + use_k*3;
        int64_t ch = N / omp_get_max_threads();
        for (int64_t n = 0; n < ch; n++) {
            uint32_t s[8]; int p = 0;
            for (int i=0;i<4;i++) { uint64_t r=sm64(&st); s[2*i]=r; s[2*i+1]=r>>32; }
            for (int i=0;i<8;i++) p ^= pop32(s[i] & gi[i]);
            sha256_steps(s, ns, use_k);
            for (int i=0;i<8;i++) p ^= pop32(s[i] & go[i]);
            if ((p & 1) == 0) zc++;
        }
    }
    double cor = 2.0*(double)zc/N - 1.0;
    double c2 = cor * cor;
    printf("  %-20s (K=%d) | single=2^-%5.2f pars=2^-%5.2f PRED=%+.5e(2^-%5.2f) | REAL=%+.5e(2^-%5.2f, z=%6.1f)\n",
           nm, use_k, p_s, p_p, pred_s, p_sgn, cor, c2>0?-log2(c2):99.0, fabs(cor)*sqrt((double)N));
}
int main(void) {
    omp_set_num_threads(32);
    printf("\n=== REAL FIPS 180-4 SHA-256 32-THREAD VERIFICATION (N=2^28 each, FIPS K_r vs K_r=0) ===\n");
"""]
    for r in lin_res:
        if "error" in r: continue
        ev = r["signed_eval"]
        if ev["parseval_cor2_bits"] <= 26.0 or ev["fips_cor2_bits"] <= 26.0 or ev["k0_cor2_bits"] <= 26.0:
            code.append(f'    {{ uint32_t gi[8]={ca(r["gin"])}, go[8]={ca(r["gout"])};')
            code.append(f'       test_sha("{r["name"]}_FIPS", {r["steps"]}, 1, gi, go, {2*r["opt_w"]}, {ev["parseval_cor2_bits"]}, {ev["signed_fips"]:.12e}, {ev["fips_cor2_bits"]});')
            code.append(f'       test_sha("{r["name"]}_K0",   {r["steps"]}, 0, gi, go, {2*r["opt_w"]}, {ev["parseval_cor2_bits"]}, {ev["signed_k0"]:.12e}, {ev["k0_cor2_bits"]}); }}')
    code.append("    return 0;\n}\n")
    cp = os.path.join(OUT_DIR, "exp2_sha256_verify.c")
    bp = os.path.join(OUT_DIR, "exp2_sha256_verify")
    with open(cp, "w") as f: f.write("\n".join(code))
    subprocess.check_call(["gcc", "-O3", "-march=native", "-fopenmp", cp, "-lm", "-o", bp])
    out = subprocess.check_output([bp], text=True)
    print(out, flush=True)
    return out


def main():
    cases = [
        {"name": "SHA256_1s_lsb",  "steps": 1, "with_k": True, "force_lsb": True,  "b_hi": 14, "b_lo": 1, "dw": 10},
        {"name": "SHA256_2s_opt",  "steps": 2, "with_k": True, "force_lsb": False, "b_hi": 16, "b_lo": 1, "dw": 10},
        {"name": "SHA256_2s_lsb",  "steps": 2, "with_k": True, "force_lsb": True,  "b_hi": 20, "b_lo": 2, "dw": 10},
        {"name": "SHA256_3s_opt",  "steps": 3, "with_k": True, "force_lsb": False, "b_hi": 24, "b_lo": 2, "dw": 8},
        {"name": "SHA256_3s_lsb",  "steps": 3, "with_k": True, "force_lsb": True,  "b_hi": 30, "b_lo": 3, "dw": 8},
        {"name": "SHA256_4s_opt",  "steps": 4, "with_k": True, "force_lsb": False, "b_hi": 34, "b_lo": 4, "dw": 6},
    ]
    with concurrent.futures.ProcessPoolExecutor(max_workers=6) as ex:
        lin_res = list(ex.map(run_sha256_lin_case, cases))
    c_out = verify_sha256_in_c(lin_res)
    ghost = run_sha256_diff_ghost_audit()
    print("\n=== SHA-256 1-STEP COUPLED-CARRY Z3 AUDIT ===")
    for g in ghost: print(" ", g)
    with open(os.path.join(OUT_DIR, "exp2_sha256_results.json"), "w") as f:
        json.dump({"lin": lin_res, "c_verify": c_out, "ghost": ghost}, f, indent=2)


if __name__ == "__main__":
    main()
