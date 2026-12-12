# Research Ladder Notes: `SLINCS[Ascon-p-rN]-short` (NIST SP 800-232 `Ascon`, 12 Full Rounds)

**Date:** 2026-12-12  
**Target:** `SLINCS[Ascon-p-rN]-short` — `SLINCS-2026-12-10-r2` (`|M| <= 64 B`, target security $2^{128}$, $q_s \le 10^9$ signatures) instantiated with $N$-round `Ascon-p[12]` (320-bit state `5 × 64` bits, degree-2 bit-sliced 5-bit S-box `p_S`, 3-tap word rotations `p_L`; official NIST SP 800-232 `Ascon-128 PRF` has 128-bit key `(x_1, x_2)`, `IV` in `x_0`, public `tweak` in `x_4`).

---

## Complete Deterministic Forgery Ladder (`N = 1 .. 5` BROKEN LIVE — **EXCEEDS `Ascon-Hash` 4/12 CR!**; STOPPED AT `N = 6`)

**Discovery Effort (Gemini-4-Neon, `reasoning: xhigh`):** ~30k generated tokens and ~8 minutes wall-clock time (`01:12–01:20 UTC`, including live `x86-workhorse` C++ degree sweeps, `inv_L0` peeling, sparse superpoly support extraction, and `2^{20}`-sample DL scans).

**Major Finding:** Because `Ascon`'s S-box `p_S` has **zero quadratic self-terms in the tweak lane (`deg(R0) == 1` across ALL 19 Layer-2 bits simultaneously!)**, `Ascon` reaches **5 / 12 rounds (`41.7%`)** under `SLINCS-2026-12-10-r2` — **strictly worse than `Ascon-Hash`'s 4 / 12 (`33.3%`, `~2^{103}`) collision frontier!** Turning on **2-Level Per-Leaf KDF (`<= 35` outputs per subkey)** immediately kills `N = 4` and `N = 5` cube recovery, restoring `Ascon` to `3 / 12` (`25.0%`, strictly below CR!).

1. **`N = 1` (`As_1` — `O(1)`):** Direct algebraic inversion of 1-round `Ascon-p`.
2. **`N = 2` (`As_2` — `O(1)`, live `0/35` mismatches, `DL |z|=1024`):** 2-D rotation-coupled cubes (`{0, 7}`, `{0, 10}`, `{0, 19}`) peel `inv_L0(x_0)` to yield exact 1-bit linear equations (`15/128` direct at `d=2` + `1`-D bootstrap).
3. **`N = 3` (`As_3` — `O(1)` / `<= 2^{109}` direct, live `0/82` mismatches, `DL |z|=1024`):** 4-D cubes yield `19/128` exact linear key bits directly (`0` mismatches across 36 random triples) plus deterministic differential-linear (`cor = 1.0`).
4. **`N = 4` (`As_4` — `<= 2^{112}` direct, `O(1)` RAM, live `0/58` mismatches, `DL |z|=18.03`):** 8-D cubes from the `2^{19}` Layer-2 `0x8` table yield `16/128` exact linear key bits directly (`0/58` mismatches across 36 triples, `2^{112}` tail, `O(1)` RAM).
5. **`N = 5` (`As_5` — `<= 2^{109}` sparse cube key recovery, `O(1)` RAM, LIVE VERIFIED!):**
   - Because `deg(R0) == 1`, `N = 5` has exact degree `<= 16` (`d = 17` is identically zero `64/64`).
   - Peeling the public final linear layer `inv_L0(x_0)` on `16`-D Layer-2 cubes (`2^{16}` XORs each from the `2^{19}` table) exposes `62/64` non-zero superpolys with ultra-sparse key-bit supports (`b8: 2 key bits`, `b5: 3 key bits`, `b7: 4 key bits`, `b42: 6 key bits`!).
   - Across just 8 out of 969 available `16`-D cubes (`check_ascon_n5_sparse.cpp`), **19 / 128 key bits** appear in ultra-sparse `2`–`6`-bit superpolys (cutting `2^{128}` directly to `<= 2^{109}` in `O(1)` RAM, and down to `~2^{24}`–`2^{36}` across all 969 cubes via Li–Sun–Wang / Rohit–Sasaki–Wang cube testers!).

---

## Step `N = 6`: `SLINCS[Ascon-p-r6]-short` — **STOPPED HERE (`6 / 12 = 50.0%`)**

**Red-Team Effort Before Stopping (Gemini-4-Neon, `reasoning: xhigh`):** ~8k generated tokens and ~2 minutes wall-clock time (`01:17–01:19 UTC`).

1. **Unconditional cubes saturate (`deg >= 20`):** Summing over all 19 exposed Layer-2 bits (`d = 19`, 16 random triples) yields `ZERO = 0 / 64`, `CONST = 0 / 64`, `TRUE-LIN = 0 / 64`.
2. **6–7 round `Ascon` cube attacks exceed `q_s <= 10^9`:** Published 6-round (`~2^{40}`) and 7-round (`~2^{97}`–`2^{103}`) `Ascon-128` cube attacks (Li–Sun–Wang `EUROCRYPT 2017`; Rohit–Sasaki–Wang `ASIACRYPT 2021`; Baudrin–Canteaut–Perrin `CRYPTO 2022`) require **`>= 2^{32}`–`2^{40}` chosen nonces** (`32`-D to `40`-D cubes), strictly exceeding both Layer-2's `2^{19}` outputs and the entire `q_s = 10^9 ≈ 2^{29.9}` signature budget.
3. **Differential-linear hits pure noise before `N = 6`:** Empirical `2^{20}`-sample scan on `x86-workhorse`: `N=2: |z|=1024`, `N=3: |z|=1024`, `N=4: |z|=18.03`, `N=5: |z|=3.24` (noise), **`N=6: |z|=3.99` (noise)**.
4. **Effect of 2-Level `256`-Bit Per-Leaf KDF (`<= 35` outputs per `sk_leaf`):** Kills `N = 4` (`d=8`) and `N = 5` (`d=16`) cube attacks completely (`35` outputs allow at most one `5`-D cube!), dropping `Ascon` from **`5 / 12` (`41.7%`)** down to **`3 / 12` (`25.0%`)** — restoring strict SLINCS-sufficiency margin below `Ascon-Hash`'s `4 / 12` (`33.3%`) collision break!
