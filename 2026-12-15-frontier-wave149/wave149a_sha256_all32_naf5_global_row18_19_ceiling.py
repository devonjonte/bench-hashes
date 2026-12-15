import sys, os, math, json
sys.path.insert(0, os.path.expanduser("~/overnight_bt/hcf_tools/tools"))
from sha2_tail_auditor import M32, H, Y0, Z0, D19, S0, S1, ch, maj, rol, row20_spectrum, min_naf_weight

# Check ALL 32 tied (mult=112, NAF=5) D values (all with E17^F17 == 0x01084801) AND also all NAF=4 or NAF=6 top D's!
# Question: for ANY (e17, f17) with hw(e17^f17)=5 and Row20_mult=112, what is the MAXIMUM possible Row-19 probability
# over ALL possible (e16, f16) with minimal hw(e16^f16) (specifically hw(e16^f16) in {0, 1, 2})?!
n_reach, top64 = row20_spectrum(Y0, Z0, top_k=64)
print(f"Checking top 64 Row-20 spectrum candidates (out of {n_reach}):", flush=True)
best_rows = []
for sc, mult, nw, D, e17, f17 in top64:
    # For each xi in 0..3, find the distribution of ds19 = -(S1(y^Y0)-S1(y) + ch(y^Y0, xY, f17) - ch(y, xY, e17))!
    # Row 19 requires: (F16 - E16) == ds19 (since B16 - A16 == -Z0 cancels d20 = -Z0!).
    # So the best (E16, F16) picks dE16 = ds19 maximizing log2(r19_mult(dE16)) - hw_naf(dE16) (each bit in E16^F16 costs 1 bit at Row 18!!)!
    yr = (rol(S1(Y0), 6) | rol(S1(Y0), 11) | rol(S1(Y0), 25) | (e17 ^ f17)) & ~Y0 & M32
    yr_bits = [b for b in range(32) if (yr >> b) & 1]
    from collections import Counter
    d16_cnt = Counter()
    d16_xi  = {}
    for xi in range(4):
        xY = (0x40 if (xi & 1) else 0) | (0x100000 if (xi & 2) else 0)
        for m in range(1 << len(yr_bits)):
            y = 0x00100000 | sum((1 << yr_bits[j]) for j in range(len(yr_bits)) if (m >> j) & 1)
            d16 = (-(S1(y ^ Y0) - S1(y) + ch(y ^ Y0, xY, f17) - ch(y, xY, e17))) & M32
            d16_cnt[d16] += 1
            d16_xi.setdefault(d16, [0,0,0,0])[xi] += 1
    # Score each d16 by: log2(mult_R20) + log2(cnt_R19 / 2^|yr|) - (nw_17 + hw_naf(d16))!
    # Wait: at Row 18, ch(x, F17, F16) - ch(x, E17, E16) fixes bits on (E17^F17 | E16^F16) -> cost = hw(E17^F17 | E16^F16)!
    # Notice if E16^F16 OVERLAPS E17^F17 (0x01084801), YOU SAVE 1 FULL BIT AT ROW 18 FOR EVERY OVERLAPPING BIT!!
    # WHOA!! CHECK IF ANY d16 HAS BITS OVERLAPPING (e17 ^ f17)!!
    for d16, r19_m in d16_cnt.items():
        nw16 = min_naf_weight(d16)
        if nw16 > 3: continue
        # Check exact minimum union weight hw((e17^f17) | (e16^f16)) by minimal NAF representation of d16!
        # Simple check: if d16 has NAF<=3, enumerate its NAF mask!
        best_union_hw = nw + nw16
        # Check if d16 can be written as sum of <=3 signed powers of 2 overlapping e17^f17!
        # Even simpler: DP for minimal bits OUTSIDE (e17^f17) to represent d16!
        dp = {0: (0, 0, 0)}
        e17x = e17 ^ f17
        for i in range(32):
            bi = (d16 >> i) & 1; in17 = (e17x >> i) & 1
            ndp = {}
            for cin, (cost, ep, en) in dp.items():
                for s in (0, 1, -1):
                    v = bi + cin - s
                    if (v & 1) == 0:
                        co = v // 2
                        nc = cost + (0 if (s == 0 or in17) else 1)
                        if co not in ndp or nc < ndp[co][0]:
                            ndp[co] = (nc, ep | ((1<<i) if s==1 else 0), en | ((1<<i) if s==-1 else 0))
            dp = ndp
        extra16, f16_opt, e16_opt = min(dp.values(), key=lambda t: t[0])
        union_hw = nw + extra16
        # Joint Row-18 * Row-19 * Row-20 exact analytic score (log2 scale, higher = better!):
        # R18_ch ~ 2^-union_hw, R19 ~ r19_m / 2^(|yr|+4), R20 ~ mult
        j_score = math.log2(mult) + math.log2(r19_m) - len(yr_bits) - union_hw
        best_rows.append((j_score, mult, r19_m, len(yr_bits), nw, extra16, union_hw, D, e17, f17, d16, e16_opt, f16_opt, d16_xi[d16]))

best_rows.sort(reverse=True)
print("\n=== TOP 10 GLOBAL JOINT (R18 x R19 x R20) K_31 CANDIDATES (INCLUDING E16/E17 OVERLAP!!) ===", flush=True)
for i, r in enumerate(best_rows[:10]):
    js, m20, m19, ny, nw17, ex16, uhw, D, e17, f17, d16, e16, f16, xis = r
    print(f"  #{i}: jscore={js:+.3f} | m20={m20:3d} m19={m19:2d}/2^{ny} | hw17={nw17} extra16={ex16} UNION_HW={uhw} | D=0x{D:08x} d16=0x{d16:08x} (e16=0x{e16:08x}, f16=0x{f16:08x}) xis={xis}", flush=True)
# Compare against K_31-NAF5 baseline (D=0x00f7b7ff, d16=-0x1e00, union_hw=7, m20=112, m19=2, ny=9 -> jscore=log2(112)+1-9-7=-8.193!)
naf5_base = math.log2(112) + math.log2(2) - 9 - 7
print(f"\n[BASELINE K_31-NAF5 (R18..38 = 2^-67.771181)]: jscore = {naf5_base:+.3f}", flush=True)
print(f"[TOP NEW CANDIDATE GAIN OVER K_31-NAF5]: {best_rows[0][0] - naf5_base:+.3f} FULL BITS!!", flush=True)
json.dump({"baseline_jscore": round(naf5_base, 4), "top10": best_rows[:10]}, open("wave149a_RESULTS.json", "w"), indent=2)
print("WAVE149A_DONE", flush=True)
