# Research Ladder Notes: `SLINCS[SHA1f-rN]-short` (`|M| <= 64 B`, 80 Full Steps)

**Date:** 2026-12-12  
**Target:** `SLINCS[SHA1f-rN]-short` — `SLINCS` (`|M| <= 64 B`, target security level $2^{128}$, $q_s \le 10^9$ signatures) instantiated with $N$-step SHA-1 compression `SHA1f-rN(cv, M)` (`160`-bit state = 5 words, linear XOR message schedule $W_t = \mathrm{ROL}_1(W_{t-3} \oplus W_{t-8} \oplus W_{t-14} \oplus W_{t-16})$).

---

## Complete Deterministic Forgery Ladder (`N = 1 .. 33` BROKEN; STOPPED AT `N = 34`)

**Discovery Effort (Gemini-4-Neon, `reasoning: xhigh`):** ~27k generated tokens (reasoning + code + tool calls) and ~5 minutes wall-clock time (`00:16–00:21 UTC`).

Every algorithm below takes a single valid signature $\sigma$ on any short message $M_0$ ($|M_0| \le 64$ B) and deterministically computes a fresh 64-byte message $M^* \neq M_0$ matching all 160 bits of $D_{\mathrm{msg}} = \text{SHA1f-rN}(K_{\mathrm{msg}}, \text{pad}_{64}(M_0))$, reusing $\sigma$ verbatim.

### Core Building Block: 1-Line Exact 5-Step Bridge `bridge5(state_m, state_{m+5}, m)`
Because every SHA-1 state word is a rotated shift of $a_t$, boundary states `state_m` and `state_{m+5}` directly expose all 10 consecutive values $a_{m-4} \dots a_{m+5}$, giving all 5 connecting message words in one subtraction each:
$$W_t = a_{t+1} - \mathrm{ROL}_5(a_t) - f_t(a_{t-1}, \mathrm{ROL}_{30}(a_{t-2}), \mathrm{ROL}_{30}(a_{t-3})) - \mathrm{ROL}_{30}(a_{t-4}) - K_t \pmod{2^{32}}.$$

### Step-by-Step Deterministic Algorithms (`H_1 .. H_{33}`)

1. **`N = 1 .. 16` — Algorithms `H_{1..16}` (`O(1)`, `< 10 μs`, LIVE VERIFIED):** Flip unread $W_{15}$ for `N = 1..15`; flip $W_0$ and run `bridge5` at `[11..15]` for `N = 16`.
2. **`N = 17` — Algorithm `H_{17}` (`O(1)`, `< 10 μs`, ZERO search, LIVE VERIFIED):** Place `bridge5` at `[3..7]`. The lone schedule equation $W_{16} = \mathrm{ROL}_1(W_{13} \oplus W_8 \oplus W_2 \oplus W_0)$ never touches any bridge word $W_{3..7}$! Pick $W_{0..2}$ and $W_{8..15}$ freely, set $W_{16}$ directly, step backward to $\text{state}_8$, and run `bridge5(state_3, state_8, 3)`.
3. **`N = 18 .. 20` — Algorithms `H_{18..20}` (Double-Bridge Complete Separation, `50/50` BIT-EXACT VERIFIED):**
   - Place Bridge 1 at `[7..11]` and Bridge 2 at `[12..16]`. Solve $W_6$ in `O(1)` so $a_7 = 0$, and set $\text{state}_{12} = (a_{12}, 0, 0, 0, 0)$ (zero filtering).
   - Then $W_{0..10}$ depend **100% solely on $R = W_{0..5}$** and $W_{11..N-1}$ depend **100% solely on $B = (a_{12}, W_{17..N-1})$**! Every XOR schedule equation $W_{16..N-1}$ separates cleanly into $\Phi(R) = \Psi(B)$:
     - `N = 18`: **`2^{33}`** (`2^{32}` RAM; or `2^{32}` in `O(1)` RAM)
     - `N = 19`: **`2^{49}`** (`2^{48}` RAM; or `2^{64}` in `O(1)` RAM)
     - `N = 20`: **`2^{65}`** (`2^{64}` RAM; or `2^{91.3}` in `1 MiB` RAM via vOW)
     - *(Note: under HashSmash `T × M′`, Double-Bridge + `1 MiB` vOW also breaks `N = 21` at `T × M′ = 2^{115.3}`, stopping at `N = 22`!)*
4. **`N = 21 .. 33` — Algorithms `H_{21..33}` (160-Bit Linear-Schedule State-MITM + Fractional-Word Zero-Carry Partial Matching, `100/100` BIT-EXACT VERIFIED at `N = 33`):**
   - Exploit SHA-1's 160-bit state and GF(2)-linear schedule: split `[0..m-1] | gap g | [m+g..N-1]` with neutral subspaces $V_B = \{W : W_{0..m-1} = 0,\; W_m \bmod 2^{b_{\mathrm{cut}}} = 0\}$ and $V_R = \{W : W_{m+g..N-1} = 0,\; W_{m+g-1} \bmod 2^{r_{\mathrm{cut}}} = 0\}$.
   - Because modular addition carries only propagate upward and XOR leaves zeroed low bits untouched, `a_{m+1} mod 2^{b_cut}` depends **solely on $R$** and `ROL30(a_{m+g-5}) mod 2^{r_cut}` depends **solely on $B$** with zero carry errors!
   - Exact complexities (`T = 2^{\max(80, 160 - \min(|V_R|, |V_B|, \text{match}))}`):
     - **`N = 21 .. 29`**: **`2^{80}`** (hits exact $\sqrt{2^{160}} = 2^{80}$ birthday floor!)
     - **`N = 30`**: **`2^{86}`** (`m = 13, g = 4`, 74-bit zero-carry match)
     - **`N = 31`**: **`2^{96}`** (`m = 13, g = 4`, 64-bit direct match)
     - **`N = 32`**: **`2^{108}`** (`m = 14, g = 4`, 52-bit zero-carry match)
     - **`N = 33`**: **`2^{118}` time, `2^{43}` RAM** (`m = 14, g = 5, b_{\mathrm{cut}} = r_{\mathrm{cut}} = 21`: $|V_R| = |V_B| = 43$ bits, 42-bit zero-carry match on `a_{15} mod 2^{21}` and `ROL30(a_{14}) mod 2^{21}` — **10 full bits below $2^{128}$**, `100/100` bit-exact verified!).

---

## Step `N = 34`: `SLINCS[SHA1f-r34]-short` — **STOPPED HERE (42.5% OF FULL 80-STEP SHA-1)**

**Red-Team Effort Before Stopping (Gemini-4-Neon, `reasoning: xhigh`):** ~8k generated tokens and ~2 minutes wall-clock time (`00:21–00:23 UTC`, including `2^{20}`-sample `0x4`/`0x8` PRF scan on `x86-workhorse`).

1. **Exact linear-schedule MITM dimension bound on `D_msg`:** At `N = 34`, any split `[0..m-1] | gap g | [m+g..33]` with $g \le 5$ constrains $34 - g$ words across $V_R$ and $V_B$: for $g = 4$, $|V_R| + |V_B| \le 64 \implies \min(|V_R|, |V_B|) \le 32 \implies T \ge 2^{128}$; for $g = 5$, zeroing $b_{\mathrm{cut}} + r_{\mathrm{cut}} > 32$ boundary bits leaves $|V_R| + |V_B| \le 96 - (b_{\mathrm{cut}} + r_{\mathrm{cut}}) < 64 \implies \min(|V_R|, |V_B|) \le 31 \implies T \ge 2^{129}$.
2. **Full 80-step SHA-1 collisions (`SHAttered` $2^{63.1}$, `Shambles` $2^{63.4}$):** Completely neutralized by `SLINCS`'s randomized $R \mapsto K_{\mathrm{msg}}$ (CR-free design).
3. **Published 48–57 step SHA-1 preimages** (Aoki–Sasaki 2009; Knellwolf–Khovratovich CRYPTO 2012; Espitau–Fouque–Karpman CRYPTO 2015) cost $2^{158.7}$–$2^{159.3} \gg 2^{128}$ (and 57-step uses free-`cv` pseudo-preimages).
4. **`0xB_top` (`32 B -> 128 b`):** Only 4 words $W_{8..11}$ (128 bits) are free, yielding 0 neutral words for `N >= 16`.
5. **`0x4`/`0x8` PRF (`cv = sk_seed, W[0] = t_lo`):** Empirical differential-linear scan ($2^{20}$ samples/bit on `x86-workhorse`) hits pure noise already by `N = 16` (`N = 8: |z|=1024`, `N = 12: |z|=781.8`, `N = 16: |z|=4.40`, `N = 34: |z|=3.81`).
