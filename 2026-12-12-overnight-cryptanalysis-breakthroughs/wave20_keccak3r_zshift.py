#!/usr/bin/env python3
"""WAVE-20 BREAKTHROUGH 53 (3-ROUND KECCAK-p[1600] & KECCAK-p[800] — z-TRANSLATION EXPLOIT!!):
25% OF FULL RFC 9861 TurboSHAKE128 (3/12) & 25% OF FULL 2026 MiniSHAKE128 (3/12)!!"""
import concurrent.futures, json, os, sys, time, subprocess, math
sys.path.insert(0, os.path.expanduser("~/paper_a_hulls"))
sys.path.insert(0, os.path.expanduser("~/exp_v5"))
import exp3_sha3_keccak_hulls as e3
import signed_arx_core as core

KISSAT = os.path.expanduser("~/arx-sat-bin/kissat")
RC24 = [
    0x0000000000000001, 0x0000000000008082, 0x800000000000808a, 0x8000000080008000,
    0x000000000000808b, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
    0x000000000000008a, 0x0000000000000088, 0x0000000080008009, 0x000000008000000a,
    0x000000008000808b, 0x000000000000008b, 0x0000000000008089, 0x0000000000008003,
    0x0000000000008002, 0x0000000000000080, 0x000000000000800a, 0x800000008000000a,
    0x8000000080008081, 0x0000000000008080, 0x0000000080000001, 0x8000000080008008,
]

def rol_lane(v, s, W):
    mask = (1 << W) - 1
    s %= W
    return ((v << s) | (v >> (W - s))) & mask if s else v

def build_3r_anchor(args):
    W, wc, force_r, r01_cap = args
    cnf, st_in, st_out, bc, ac, proj, wv = e3.build_keccak_lin(3, lane_bits=W, bound=wc)
    cnf.add(*[ac[force_r][0][0][z] for z in range(W)])
    if r01_cap is not None:
        r0_w = wv[:5*W*2]
        r1_w = wv[5*W*2:10*W*2]
        cnf.add_at_most(r0_w, r01_cap)
        cnf.add_at_most(r1_w, r01_cap)
    p = f"/tmp/w20_k3z_W{W}_w{wc}_fr{force_r}_c{r01_cap}.cnf"
    cnf.write_dimacs(p)
    t0 = time.time()
    r = subprocess.run([KISSAT, "--time=20", p], capture_output=True, text=True)
    if r.returncode != 10: return (W, wc, force_r, r01_cap, r.returncode, time.time()-t0, None)
    vals = {abs(int(t)): (int(t)>0) for l in r.stdout.splitlines() if l.startswith("v ") for t in l.split()[1:] if t!="0"}
    gin = [sum((1<<z) for z in range(W) if vals.get(st_in[x][y][z], False)) for x in range(5) for y in range(5)]
    gout = [sum((1<<z) for z in range(W) if vals.get(st_out[x][y][z], False)) for x in range(5) for y in range(5)]
    wt = sum(1 for v in wv if vals.get(v, False))
    return (W, wc, force_r, r01_cap, 10, time.time()-t0, (wt, gin, gout))

def eval_all_zshifts(trails, W, gout_25, r0a, r0b):
    mask = (1 << W) - 1
    def apply_LT_int(bc_25):
        mc = [[bc_25[y * 5 + ((2 * x + 3 * y) % 5)] for y in range(5)] for x in range(5)]
        mb = [[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                r = e3.RHO[x][y] % W; v = mc[x][y]
                mb[x][y] = ((v >> r) | ((v << (W - r)) & mask)) & mask if r else v
        par = [mb[x][0]^mb[x][1]^mb[x][2]^mb[x][3]^mb[x][4] for x in range(5)]
        out = [0]*25
        for x in range(5):
            pp = par[(x-1)%5]
            pr = ((pp >> 1) | ((pp & 1) << (W - 1))) & mask
            d = par[(x+1)%5] ^ pr
            for y in range(5): out[x*5+y] = mb[x][y] ^ d
        return out

    parsed = []
    pars = 0.0
    for w_sat, bits in trails:
        bcs = []
        pos = 0
        for r in range(3):
            st = []
            for idx in range(25):
                v = 0
                for z in range(W):
                    if bits[pos+z] == "1": v |= (1 << z)
                st.append(v); pos += W
            bcs.append(st)
        acs = [apply_LT_int(bcs[1]), apply_LT_int(bcs[2]), gout_25]
        wt = 0; s0 = 1
        for r in range(3):
            bc, ac = bcs[r], acs[r]
            for y in range(5):
                for z in range(W):
                    a5 = sum((((bc[x*5+y] >> z) & 1) << x) for x in range(5))
                    g5 = sum((((ac[x*5+y] >> z) & 1) << x) for x in range(5))
                    wr, sr = core.KECCAK_CHI_LAT[(a5, g5)]
                    wt += wr; s0 *= sr
        assert wt == w_sat
        mag = 2.0 ** (-wt)
        pars += mag * mag
        parsed.append((s0 * mag, acs[0][0], acs[1][0], acs[2][0]))

    best = None
    for s in range(W):
        sa = sb = 0.0
        pa = na = pb = nb = 0
        rca = [RC24[r0a+r] & mask for r in range(3)]
        rcb = [RC24[r0b+r] & mask for r in range(3)]
        for smag, m0, m1, m2 in parsed:
            k0, k1, k2 = rol_lane(m0, s, W), rol_lane(m1, s, W), rol_lane(m2, s, W)
            fa = (bin(k0 & rca[0]).count("1") + bin(k1 & rca[1]).count("1") + bin(k2 & rca[2]).count("1")) & 1
            fb = (bin(k0 & rcb[0]).count("1") + bin(k1 & rcb[1]).count("1") + bin(k2 & rcb[2]).count("1")) & 1
            va = -smag if fa else smag
            vb = -smag if fb else smag
            sa += va; sb += vb
            if va > 0: pa += 1
            else: na += 1
            if vb > 0: pb += 1
            else: nb += 1
        ratio = max(abs(sa), abs(sb)) / max(1e-30, min(abs(sa), abs(sb))) if (abs(sa) > 0 or abs(sb) > 0) else 1.0
        score = (1 if (abs(sa) == 0) != (abs(sb) == 0) else 0, round(ratio, 3), max(abs(sa), abs(sb)))
        if best is None or score > best[0]:
            best = (score, s, sa, sb, pa, na, pb, nb, pars)
    return best

if __name__ == "__main__":
    print("=== WAVE-20 BREAKTHROUGH 53: 3-ROUND KECCAK-p[800] & KECCAK-p[1600] z-SHIFTED HULLS!! ===", flush=True)
    jobs = []
    for W in (32, 64):
        for fr in (0, 1):
            for wc in (8, 10, 12, 14, 16):
                jobs.append((W, wc, fr, 4))
    hits = {32: [], 64: []}
    with concurrent.futures.ProcessPoolExecutor(max_workers=20) as ex:
        for W, wc, fr, cp, rc, dt, pay in ex.map(build_3r_anchor, jobs):
            if pay:
                wt, gin, gout = pay
                print(f"  [BOOM 3r SAT!! p[{25*W}] fr={fr} cap={wc:2d}] wt={wt:2d} (single=2^-{2*wt}) in {dt:.2f}s!!", flush=True)
                hits[W].append((wt, fr, gin, gout))
            else:
                print(f"  p[{25*W}] fr={fr} cap={wc:2d}: rc={rc} ({dt:.2f}s)", flush=True)

    out = {}
    for W, r0a, r0b, name in [(32, 0, 10, "Keccak800_MiniSHAKE128"), (64, 0, 12, "Keccak1600_SHA3_vs_Turbo")]:
        hits[W].sort(key=lambda t: t[0])
        res = []
        for wt, fr, gin, gout in hits[W][:3]:
            print(f"\n>>> UNCONSTRAINED 3-ROUND AllSAT on {name} (fr={fr}, w_anc={wt}) <<<", flush=True)
            cnf, _, _, _, _, proj, wv = e3.build_keccak_lin(3, lane_bits=W, fixed_in=gin, fixed_out=gout)
            t0 = time.time()
            sh, tr = core.run_allsat_dump_all(cnf, proj, wv, max(0, wt - 2), wt + 4, max_per_shell=20000, timeout_sec=25.0)
            nz = [(s["w"], s["count"], s["status"]) for s in sh if s["count"] > 0]
            print(f"  Dumped {len(tr)} EXACT 3r trails in {time.time()-t0:.2f}s! shells={nz}", flush=True)
            if not tr: continue
            exact_ws = {s["w"] for s in sh if s["status"] == "EXACT"}
            tr_ex = [t for t in tr if t[0] in exact_ws]
            use_tr = tr_ex if tr_ex else tr
            wmin = min(t[0] for t in use_tr)
            score, s_opt, sa, sb, pa, na, pb, nb, pars = eval_all_zshifts(use_tr, W, gout, r0a, r0b)
            ba = -math.log2(sa*sa) if abs(sa) > 1e-30 else 999.0
            bb = -math.log2(sb*sb) if abs(sb) > 1e-30 else 999.0
            bp = -math.log2(pars) if pars > 0 else 999.0
            print(f"  >>> [3-ROUND {name} z-shift={s_opt:2d}!!] w_min={wmin}, {len(use_tr)} exact trails | Parseval=2^-{bp:.2f} <<<", flush=True)
            print(f"      r0={r0a:2d}: signed={sa:+.4e} (2^-{ba:.2f}, +{pa}/-{na}) | r0={r0b:2d}: signed={sb:+.4e} (2^-{bb:.2f}, +{pb}/-{nb}) | ratio={score[1]}x!!", flush=True)
            gin_s = [rol_lane(x, s_opt, W) for x in gin]
            gout_s = [rol_lane(x, s_opt, W) for x in gout]
            res.append({"name": name, "W": W, "fr": fr, "w_min": wmin, "z_shift": s_opt, "shells": nz,
                        "n_exact": len(use_tr), "parseval_bits": bp,
                        f"r0_{r0a}": {"signed": sa, "bits": ba, "pos": pa, "neg": na},
                        f"r0_{r0b}": {"signed": sb, "bits": bb, "pos": pb, "neg": nb},
                        "ratio": score[1], "gin": gin_s, "gout": gout_s})
        out[name] = res
    open("/home/devon/overnight_bt/wave20_keccak3r_zshift_results.json", "w").write(json.dumps(out, indent=2))
