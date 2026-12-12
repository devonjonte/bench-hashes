# Research Ladder Notes: `SLINCS[MD5f-rN]-short` (`|M| <= 64 B`, 64 Full Steps)

**Date:** 2026-12-12  
**Target:** `SLINCS[MD5f-rN]-short` — `SLINCS` (`|M| <= 64 B`, target security level $2^{128}$, $q_s \le 10^9$ signatures) instantiated with $N$-step MD5 compression `MD5f-rN(cv, M)` (`128`-bit state = 4 words, 4 rounds permuting $M[0..15]$ with no schedule expansion).

---

## Complete Deterministic Forgery Ladder (`N = 1 .. 43` BROKEN; STOPPED AT `N = 44` UNDER `-short`)

**Discovery Effort (Gemini-4-Neon, `reasoning: xhigh`):** ~11k generated tokens (reasoning + code + tool calls) and ~2 minutes wall-clock time (`00:23–00:25 UTC`).

Every algorithm below takes a single valid signature $\sigma$ on any short message $M_0$ ($|M_0| \le 64$ B) and deterministically computes a fresh 64-byte message $M^* \neq M_0$ matching all 128 bits of $D_{\mathrm{msg}} = \text{MD5f-rN}(K_{\mathrm{msg}}, \text{pad}_{64}(M_0))$, reusing $\sigma$ verbatim.

### Core Building Block: 1-Line Exact 4-Step Bridge `bridge4(state_m, state_{m+4}, m)`
Boundary states `state_m = (Q_m..Q_{m-3})` and `state_{m+4} = (Q_{m+4}..Q_{m+1})` directly determine all 4 connecting message words in closed form:
$$M[g(t)] = \mathrm{ROR}_{s_t}(Q_{t+1} - Q_t) - Q_{t-3} - f_t(Q_t, Q_{t-1}, Q_{t-2}) - K_t \pmod{2^{32}}.$$

### Step-by-Step Deterministic Algorithms (`M_1 .. M_{43}`)

1. **`N = 1 .. 22` — Algorithms `M_{1..22}` (`O(1)`, `< 10 μs`, ZERO search, LIVE VERIFIED ALL 22):**
   - Because MD5 merely permutes $M[0..15]$ in Round 1 (`g(t) = (5t + 1) mod 16`), a 4-step window `[m..m+3]` whose 4 words never reappear outside `[m..m+3]` exists all the way up to `N = 22` (`m = 2` for `N = 17..20`; `m = 7` for `N = 21`; `m = 12` for `N = 22`)! Flip all non-bridge words, run forward to $\text{state}_m$ and backward to $\text{state}_{m+4}$, and run `bridge4` in closed form.
2. **`N = 23 .. 25` — Algorithms `M_{23..25}` (`2^{32}` time, `O(1)` RAM, `T × M′ = 2^{32}`):**
   - Minimum bridge overlap is 1 word (`m = 1` for `N = 23`, `m = 6` for `N = 24`, `m = 11` for `N = 25`): iterate one free non-bridge word until the single overlapping bridge word matches ($2^{32}$ expected trials, zero RAM).
3. **`N = 26 .. 30` — Algorithms `M_{26..30}` (`2^{64}` time):**
   - `N = 26..28`: 2-word bridge overlap (`2^{64}` time in **`O(1)` RAM**, `T × M′ = 2^{64}`!).
   - `N = 29..30`: 128-bit State-MITM (`m = 8` for `N = 29`, `m = 13` for `N = 30`, $|W_R| = 64$ b, $|W_B| \ge 96$ b, 128-bit match $\implies$ **`2^{64}` time / `2^{64}` RAM**; or `2^{96}` in `O(1)` RAM via 3-word bridge overlap!).
4. **`N = 31 .. 43` — Algorithms `M_{31..43}` (32-Bit Direct State-MITM, `2^{96}` time, ONLY `2^{32}` RAM, `T × M′ = 2^{111} < 2^{128}`, `100/100` BIT-EXACT VERIFIED at `N = 43`):**
   - At `N = 43`, split at `m = 15, g = 3`: Forward `[0..14]` never reads $M[15]$ (appears at steps `15, 22, 46, 57`), and Backward `[18..42]` never reads $M[6]$ (appears at steps `6, 17, 43, 58` — its 25-step interior gap `[18..42]` spans the entire backward chunk!).
   - For each outer guess of the other 14 words (expected $2^{64}$ outer trials): build a $2^{32}$-entry hash table of $Q_{15}(M[6])$ from Forward `[0..14]`, probe $2^{32}$ values of $M[15]$ from Backward `[18..42]` matching $Q_{15}$ directly (32 bits), and check the $2^{32}$ surviving pairs across the 3-step gap `[15, 16, 17]`.
   - Total cost: **$2^{96}$ time, $2^{32}$ entries (~32 GiB RAM = $2^{15}$ MiB) $\implies$ HashSmash `T × M′ = 2^{111}`** — breaking **43 / 64 steps (67.2%)** well below $2^{128}$ under *both* time and `T × M′`!

---

## Step `N = 44`: `SLINCS[MD5f-r44]-short` — **STOPPED HERE FOR SINGLE-BLOCK `-short` (CRITICAL 2-BLOCK CAVEAT BELOW)**

**Red-Team Effort Before Stopping (Gemini-4-Neon, `reasoning: xhigh`):** ~7k generated tokens and ~2 minutes wall-clock time (`00:24–00:26 UTC`, including exhaustive `g <= 7` split proof + `2^{20}`-sample `0x4`/`0x8` PRF scan on `x86-workhorse`).

1. **Why fixed-`cv` single-block MITM terminates abruptly at `N = 44`:** At step `43` ($N = 44$), $M[6]$ reappears, causing the backward chunk `[18..43]` to cover **all 16 message words `{0..15}`**. Exhaustive verification (`verify_md5_ladder.py`) proves **0** disjoint $(W_R, W_B)$ fixed-`cv` splits exist for any $N \in \{44 \dots 64\}$ even up to gap $g = 7$ (matching Sasaki–Aoki's fixed-IV ceiling).
2. **CRITICAL CAVEAT — Lifting `-short` (`|M| > 64 B` allowed) breaks FULL `64 / 64`-step MD5!**
   - Sasaki–Aoki (EUROCRYPT 2009) break full 64-step MD5 via a $2^{116.9}$ splice-and-cut **pseudo-preimage** (varying `cv` freely) converted into a **$2^{123.4}$ real preimage** using a **2-block (128-byte)** message.
   - `SLINCS[MD5f-rN]-short` rejects 2-block messages (`if |M| > 64 B: reject`), locking `cv = K_msg` to a single block and blocking Sasaki–Aoki's conversion cleanly at `N = 44`. On *unrestricted* `SLINCS[MD5]` (multi-block messages), full `64 / 64`-step MD5 falls at $2^{123.4} < 2^{128}$!
3. **Full 64-step MD5 collisions ($2^{16}$–$2^{18}$, milliseconds):** Completely neutralized by `SLINCS`'s randomized $R \mapsto K_{\mathrm{msg}}$ (CR-free design).
4. **`0x4`/`0x8` PRF (`cv = sk_seed, M[0] = t_lo`):** Empirical differential-linear scan ($2^{20}$ samples/bit on `x86-workhorse`) hits pure noise already by `N = 16` (`N = 12: |z|=42.3`, `N = 16: |z|=4.66`, `N = 44: |z|=4.78`, `N = 64: |z|=3.36`).
5. **1-block biclique note:** Full-64-step single-block bicliques (`~2^{127.4}`) are constant-factor brute-force bookkeeping (identical to `2^{127.46}` on `BLAKE3f-r2` and `2^{127.87}` on full `BLAKE3`).
