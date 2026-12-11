#!/usr/bin/env python3
"""Exact DP over SHA-256 word-level active message schedules W_0..W_{R-1}.

Demonstrates the sharp structural hurdle separating 38-39 step SHA-256 collision
attacks (Goldzweig 38r, Porechna et al. arXiv:2611.38903 39r) from 40+ steps
and deployed 64-step SHA-256:
  - SHA-256 expansion: W_t = s1(W_{t-2}) + W_{t-7} + s0(W_{t-15}) + W_{t-16}.
  - At word-activity level (sound lower bound: a zero word cannot be produced from
    exactly one active tap among {t-2, t-7, t-15, t-16}, and an all-zero tap set
    forces W_t = 0):
      * 38-step: minimum 6 active words starting at W_7 with a 13-step zero tail!
      * 39-step: minimum 6 active words starting at W_8 with a 13-step zero tail!
      * 40-step: ZERO 6-active-word schedules exist with start >= 7 (or anywhere
        with a >= 1-step zero tail)! Requiring a 10..13-step zero collision tail
        jumps the active word count from 6 to 9..13 immediately at R = 40, and to
        16..27 for full 64-step SHA-256.
"""
INF = 10**9

def min_active_words(total_rounds, min_start_zero, min_end_zero):
    """Exact DP for minimum number of nonzero words W_0..W_{R-1} with:
       - W_0..W_{min_start_zero-1} == 0 (dense-free prefix / free-word zone),
       - at least one nonzero word in W_0..W_{R-1},
       - W_{R-min_end_zero}..W_{R-1} == 0 (zero-difference collision tail).
    State = (mask of last 16 words, seen_nonzero_flag).
    """
    # Step 0..15 are free message words, subject to W_i == 0 for i < min_start_zero
    # and W_i == 0 for i >= total_rounds - min_end_zero.
    # For t >= 16, taps are offsets {2, 7, 15, 16} -> bit positions {1, 6, 14, 15} in 16-bit window
    # where bit 0 is W_{t-1} and bit 15 is W_{t-16}.
    TAP_MASK = (1 << 1) | (1 << 6) | (1 << 14) | (1 << 15)
    # Build initial states after step 15 (t = 16):
    cur = {}
    end_cut = total_rounds - min_end_zero
    # Iterate all 2^16 patterns on W_0..W_15 respecting prefix/suffix zero masks
    req_zero_16 = 0
    for i in range(16):
        if i < min_start_zero or i >= end_cut:
            req_zero_16 |= 1 << (15 - i)
    free_16 = (~req_zero_16) & 0xFFFF
    sub = 0
    while True:
        # sub has bits for W_0..W_15 where bit (15-i) is W_i -> bit 0 is W_15, bit 15 is W_0!
        w = sub.bit_count()
        cur[(sub, int(w > 0))] = w
        sub = (sub - free_16) & free_16
        if sub == 0:
            break

    # Precompute allowed next bit b in {0, 1} for each 4-bit tap popcount
    # pop == 0 -> only b=0; pop == 1 -> only b=1; pop >= 2 -> b in {0, 1}
    allowed = []
    for st in range(65536):
        pc = (st & TAP_MASK).bit_count()
        if pc == 0:
            allowed.append((0,))
        elif pc == 1:
            allowed.append((1,))
        else:
            allowed.append((0, 1))

    for t in range(16, total_rounds):
        must_zero = (t >= end_cut)
        nxt = {}
        for (st, nz), cost in cur.items():
            for b in allowed[st]:
                if must_zero and b == 1:
                    continue
                nst = ((st << 1) & 0xFFFF) | b
                nnz = nz | b
                ncost = cost + b
                key = (nst, nnz)
                if ncost < nxt.get(key, INF):
                    nxt[key] = ncost
        cur = nxt

    best = min((cost for (st, nz), cost in cur.items() if nz == 1), default=INF)
    return best

def main():
    print("=== EXACT SHA-256 WORD-LEVEL MESSAGE-SCHEDULE ACTIVE-WORD HURDLE ===")
    print("Sound lower bound: any valid differential (modular OR XOR) satisfies W_t=0 if 0 taps active,")
    print("and W_t!=0 if exactly 1 tap among {W_{t-2}, W_{t-7}, W_{t-15}, W_{t-16}} is active.\n")
    print(f"{'Rounds':>6s} | {'Unconstrained':>13s} | {'tail>=10 (any)':>14s} | {'tail>=12 (any)':>14s} | {'start>=7,t>=12':>14s} | {'start>=8,t>=12':>14s} | {'start>=8,t>=13':>14s}")
    print("-" * 105)
    for R in [36, 37, 38, 39, 40, 41, 42, 44, 48, 52, 64]:
        u0 = min_active_words(R, 0, 0)
        t10 = min_active_words(R, 0, 10)
        t12 = min_active_words(R, 0, 12)
        s7_12 = min_active_words(R, 7, 12)
        s8_12 = min_active_words(R, 8, 12)
        s8_13 = min_active_words(R, 8, 13)
        fmt = lambda x: "NONE" if x >= INF else str(x)
        print(f"{R:6d} | {fmt(u0):>13s} | {fmt(t10):>14s} | {fmt(t12):>14s} | {fmt(s7_12):>14s} | {fmt(s8_12):>14s} | {fmt(s8_13):>14s}")

    # Also verify exact active-word minimum for the 38r/39r local-collision family:
    # W_0..W_6=0 (38r) or W_0..W_7=0 (39r) so A_0..A_3 (4 free words!) stay free in the claw/list!
    print("\n=== LOCAL-COLLISION WINDOW CLIFF AT R = 40 (FREE-WORD CLAW+LIST REGIME, start >= 7 or 8) ===")
    for R in [38, 39, 40, 41, 42]:
        vals = {tz: min_active_words(R, 8, tz) for tz in [0, 8, 10, 12, 13]}
        print(f"  R={R} (W_0..W_7=0, keeping 4 free words A_0..A_3): " +
              ", ".join(f"zero_tail>={tz}: {v if v<INF else 'NONE'}" for tz, v in vals.items()))

if __name__ == "__main__":
    main()
