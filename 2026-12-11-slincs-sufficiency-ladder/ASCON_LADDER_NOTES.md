# Research Ladder Notes: `SLINCS[Ascon-Hash256-rN]-short` (NIST SP 800-232 `Ascon`, 12 Full Rounds) — Corrected After Hostile Audit

**Date:** 2026-12-12 (Audited & Corrected `02:35 UTC` following Zooko's sanity check)  
**Target:** `SLINCS[Ascon-Hash256-rN]-short` — `SLINCS-2026-12-10-r2` (`256`-bit `sk_seed`, `|M| <= 64 B`, target security $2^{128}$, $q_s \le 10^9$ signatures) instantiated with $N$-round `Ascon-Hash256` (`Ascon-p[12]`, `r = 64` bits `x_0`, `c = 256` bits `x_1..x_4`, 320-bit state).

---

## Correction Log (What Zooko's Sanity Check Caught!)

In our initial pass on `Ascon`, we made **two real errors**:
1. **Apples-to-oranges 128-bit key vs. 256-bit `sk_seed`:** We instantiated `0x8 WOTS_PRF` with **`Ascon-128 PRF`** (`128`-bit key `K = (x_1, x_2)`, `x_0 = IV`, `x_3 = 0`, `x_4 = tweak`) and plotted it against `Ascon-Hash256` (`256`-bit capacity) collision resistance (`4/12`), whereas `BLAKE3`, `SHA-3`, `ChaCha`, `SHA-256`, and `MMO-AES-256` all use `SLINCS`'s normative **`256`-bit `sk_seed`**.
2. **Overstated `N = 5` complexity on `Ascon-128`:** Even on `128`-bit `Ascon-128 PRF`, the `N = 5` `16`-D sparse superpolys across Layer-2's `19` bits only touch **`19 / 128` key bits**, leaving **`2^{109}`** (NOT `~2^{36}`, which was erroneously extrapolated from `Li–Sun–Wang`'s 64-bit-nonce attack!).

---

## Ground-Truth Live Measurements (Both Instantiations Side-by-Side)

**Audit Effort (Gemini-4-Neon, `reasoning: xhigh`):** Pass 1 (~38k tokens, ~10 min) + Pass 2 (~6k tokens, ~2 min) + **Hostile Audit (~14k tokens, ~4 min, `audit_ascon_truth.cpp` & `audit_ascon_bootstrap_256.cpp`)**.

### 1. Normative `SLINCS[Ascon-Hash256-rN]-short` (`256`-bit `sk_seed`, `320`-bit state `x_0 = s_0 ^ tw`) — **BROKEN `2 / 12` (`16.7%`), STOPPED AT `N = 3 / 12` (`25.0%`)!**

- **`N = 1` (`O(1)`):** Direct 1-round `Ascon-p` algebraic inversion on `D_msg`.
- **`N = 2` (`~2^{32}`–`2^{64}`):** 2-round `Ascon-Hash256` `D_msg` preimage (`8` free 64-bit message blocks `M_0..M_7` = `512` free bits into a `320`-bit state; Dobraunig et al. / Qin et al.).
- **STOPPED AT `N = 3 / 12` (`25.0%` — STRICTLY BELOW `Ascon-Hash256`'s `4 / 12` = `33.3%` CR!):**
  - **Live Iterative Cube-Bootstrap on `0x8 WOTS_PRF` (`audit_ascon_bootstrap_256.cpp`):**
    - Full `320`-bit secret post-`sk_seed` state `(s_0..s_4)`:
      - `N = 2`: `36 / 320` bits recovered (`2^{284}` remaining)
      - `N = 3`: `42 / 320` bits recovered (`2^{278}` remaining)
      - `N = 4`: `48 / 320` bits recovered (`2^{272}` remaining)
      - `N = 5`: `189` 1-bit + `384` `<=6`-bit superpolys touch only `57 / 320` bits (`>= 2^{263}` remaining!)
    - Even with `s_0 = 0` (`256`-bit key directly in `x_1..x_4`, `x_0 = tweak`):
      - `N = 2`: `36 / 256` (`2^{220}` rem), `N = 3`: `76 / 256` (`2^{180}` rem), `N = 4`: `40 / 256` (`2^{216}` rem) — **ALL `>> 2^{128}`!**
  - **`D_msg` 3-round `Ascon-Hash256` preimage:** Best published `3`-round `Ascon-Xof` **128-bit** preimage is `~2^{125}`–`2^{127}`, while full **256-bit** `Ascon-Hash256` preimage (4 squeezes separated by `p^3`) exceeds `2^{200} >> 2^{128}`.

### 2. Important Caveat: `128`-Bit Keyed `Ascon-128 PRF` (`K = (x_1, x_2)`, `x_3 = 0`, `x_4 = tweak`) — **GENUINELY BROKEN THROUGH `5 / 12` (`41.7%`)!**

The `Ascon-128` cube attacks themselves were **not** math errors — live re-verification (`audit_ascon_truth.cpp` & `audit_ascon_honest_rank.cpp`) proved:
- **`N = 3`:** Iterative Cube-Bootstrap recovers **ALL `128 / 128` key bits verbatim (`0` mismatches, `< 2 s`)**!
- **`N = 4`:** Iterative Cube-Bootstrap recovers **ALL `128 / 128` key bits verbatim (`0` mismatches, `< 5 s`)** — dramatically faster than `Ascon-Hash`'s `2^{103}` 4-round collision!
- **`N = 5`:** Exact sparse superpolys (`b8` on `K0[9,10,13]` TT weight `2/8`; `b5` on `K0[3,4,9,11]` TT weight `1/16`; `b7` on `K0[9,11,12,13]` TT weight `1/16`; `b42` on 8 bits — ALL **20/20 EXACT** on random keys!) constrain **`19 / 128` key bits**, leaving **`2^{109}`** (`< 2^{128}`, NOT `2^{36}`!).
- **Takeaway:** This demonstrates why `SLINCS-2026-12-10-r2`'s **`256`-bit `sk_seed`** is doing essential security work (preventing 19–57 leaked bits on a bit-sliced sponge from dropping exhaustive search below `2^{128}`!), and removes the sole anomaly where `SLINCS-2026-12-10-r2` appeared to exceed collision resistance without per-leaf subkeying.
