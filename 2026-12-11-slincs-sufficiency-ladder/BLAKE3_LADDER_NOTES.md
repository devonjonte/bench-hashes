# Research Ladder Notes: `BLINCS[BLAKE3f-rN]-short` (`|M| <= 64 B`)

**Date:** 2026-12-11  
**Target:** `BLINCS[BLAKE3f-rN]-short` — hardened `BLINCS` (`rev 2026-12-10-r2`, 32-byte folded output everywhere, 3-call `H_msg`, 48 B `PK = (P || root)`, `q_s <= 10^9`), rejecting `|M| > 64 B`, with every `BLAKE3` compression instantiated by $N$-round `BLAKE3f-rN`. Target security level: **$2^{128}$** classical compression-equivalents.

---

## Step `N = 1`: `BLINCS[BLAKE3f-r1]-short` — **BROKEN IN `O(1)` (~21 μs, 100% DETERMINISTIC)**

**Discovery Effort (Gemini-4-Neon, `reasoning: xhigh`):** ~40k generated tokens (reasoning + code + tool calls; ~37.5k on the 1-round TCR phase-transition warm-up + ~3k for `A_1`) and ~7 minutes wall-clock time (`22:10–22:18 UTC`).

### Deterministic Forging Algorithm `A_1` (`forge_blincs_r1_short.py`)
- **Queries:** 1 valid signature $\sigma = (R, \sigma_{\text{FORS}}, \sigma_{\text{HT}})$ on *any* short message $M_0$ ($0 \le |M_0| \le 64$ B).
- **Cost:** **~1 compression equivalent** (~150 32-bit arithmetic operations, **`~21 μs`**, zero loops, zero branching, zero RAM, **100% deterministic success**).
- **Mechanism (Exact Closed-Form Bijection onto All $2^{256}$ Preimages of 1-Round `BLAKE3f-r1`):**
  1. Compute $K_{\mathrm{msg}} = \text{BLAKE3f-r1}(P, \text{pad}_{64}(R), \texttt{0x1}{\ll}54, 32, 27)_{0..7}$ and $D_{\mathrm{msg}} = \text{BLAKE3f-r1}(K_{\mathrm{msg}}, \text{pad}_{64}(M_0), 0, |M_0|, 27)_{0..7}$, recording the final 16-word state $Z^{(0)}$ of $D_{\mathrm{msg}}$.
  2. Set `free8` $= (Z_0^{(0)} \oplus 1, Z_5^{(0)}, Z_{10}^{(0)}, Z_{15}^{(0)}, Z_1^{(0)}, Z_6^{(0)}, Z_{11}^{(0)}, Z_{12}^{(0)})$.
  3. Feed-forward $D_{\mathrm{msg}}[i] = Z_i \oplus Z_{i+8}$ uniquely determines the remaining 8 output words $(Z_8, Z_9, Z_2, Z_3, Z_4, Z_{13}, Z_{14}, Z_7)$.
  4. Invert all four diagonal calls $D_0..D_3$ backwards 5 lines (`inv_D_bc`) to obtain the exact required $(b, c)$ inputs $S_{4..11}$ and internal $(d_1, b_1)$ pairs, while leaving $(S_{0..3}, S_{12..15})$ unconstrained.
  5. Invert all four column calls $K_0..K_3$ in closed form from their required $(b_2, c_2) = (S_{4..7}, S_{8..11})$ outputs alone (`inv_G_from_bc`: $b_1 = \mathrm{ROL}(b_2,7)\oplus c_2$, $c_1 = \mathrm{ROL}(b_1,12)\oplus B$, $d_1 = c_1 - C$, $a_1 = \mathrm{ROL}(d_1,16)\oplus D$, $x = a_1 - A - B$, $d_2 = c_2 - c_1$, $a_2 = \mathrm{ROL}(d_2,8)\oplus d_1$, $y = a_2 - a_1 - b_1$), producing message words $w_{0..7}$ and states $S_{0..3}, S_{12..15}$ (using `blen = 64`).
  6. Compute $w_{8..15}$ directly from `finish_D_msg` ($a_1 = \mathrm{ROL}(d_1,16)\oplus D$, $x = a_1 - A - B$, $y = a_2 - a_1 - b_1$).
  7. Output $M^* = \mathrm{LE}(w_0\|\dots\|w_{15})$ (`|M*| = 64 B`, $M^* \neq M_0$) and reuse $\sigma$ verbatim. Because $\text{BLAKE3f-r1}(K_{\mathrm{msg}}, M^*, 0, 64, 27)_{0..7} = D_{\mathrm{msg}}$ identically on all 256 bits, $X^* = X$ on all 206 parsed selector bits and $(M^*, \sigma)$ verifies unconditionally.
- **Verification:** `forge_blincs_r1_short.py` verified **650 / 650** deterministic forgeries across every message length `0..64 B` (10 random keys/salts each).
- *(Warm-up structural note on `N = 1` smaller domains: `48 B -> 128 b` also falls in `1.06 ms` via independent 256-step byte-carry solvers on `D0`/`D1`, whereas `32 B -> 128 b` (`0xB`) and `16 B -> 128 b` (`0x5`/`0x9`) already lose closed-form inversion because `w8..w15 = 0` creates a complete $4\times 4$ coupling across `K` and `D`, stalling `kissat` at `>= 48` output bits.)*

---

## Step `N = 2`: `BLINCS[BLAKE3f-r2]-short` — **STOPPED HERE (NO GENUINE SUB-$2^{128}$ DETERMINISTIC FORGER FOUND AFTER MAJOR EFFORT)**

**Red-Team Effort Before Stopping (Gemini-4-Neon, `reasoning: xhigh`):** ~116k generated tokens (reasoning + scripts + tool calls) and ~25 minutes wall-clock time across 19 turns (`22:24–22:49 UTC`, including `x86-workhorse` SAT/Wallén/`2^{28}` DL scans).

Incrementing `N = 1 -> 2` adds Round 1 (`C0..C3`, `E0..E3`), reusing all 16 message words through `MSG_PERM`. Every attack surface of hardened `BLINCS[BLAKE3f-r2]-short` (`2026-12-10-r2`) was red-teamed systematically:

1. **Direct algebraic / SAT inversion of `D_msg` (`64 B -> 256 b`):**
   - `MSG_PERM` reuses every word `w0..w15` across both rounds, breaking `A_1`'s bijection immediately.
   - Concrete `kissat` second-preimage solving jumps from **`0.03s` for all 256 bits (`N = 1`)** to **`TIMEOUT > 25s` even at `16` output bits (`64 B -> 16 b` and `32 B -> 16 b`) at `N = 2`**.
   - Even best published MITM preimage attacks on 2-round BLAKE-256 (`256`-bit output) sit at `~2^{224}`–`2^{241} >> 2^{128}`.

2. **HashSmash `blake3-r2` (`2^{62.62}` 55 B vs. 63 B collision) on `D_msg`:**
   - Completely neutralized by `BLINCS`'s randomized salt $R \mapsto K_{\mathrm{msg}} = \text{B3Xof}_{32}(P, R, \texttt{0x1}{\ll}54)$, chosen by the signer *after* receiving $M_0$.
   - Without pre-knowing $K_{\mathrm{msg}}$, Lemma L (`K2` length cancellation) cannot hit `Fact P` (`C3` output masking, `~2^{-64}` condition on fixed $X_{3,7,11,15}$) or the remaining 128-bit residual (`2^{-128}`), giving `~2^{-192}` per query (`>> 2^{128}` to break).

3. **Key-only universal forgery on `0xB_top` (`32 B -> 128 b`, `L || auth_{13}` -> `PK.root`) & `0x7`/`0xA` (`64 B -> 128 b`):**
   - **Direct MITM search** over all $2^8$ subsets of `w0..w7` and all 3 internal boundaries `HR = 1, 2, 3`: **`0` valid direct MITM pairs**.
   - **Backward-from-`Z` MITM on `64 B` (`w0..w15`):** Although 1,139 direct MITM word pairs exist at `HR = 2` (e.g., `R = [4,13]`, `B = [14,15]`, 9 match words = 288 bits), matching across the 512-bit state `X` requires fixing the `256`–`384` free bits of `Z` (`free8`), paying `2^{256}`–`2^{384}` extra search that destroys any speedup below `2^{128}`. And because `BLINCS[BLAKE3f-r2]-short` uses fixed `cv = P` on every single-block tree call (no multi-block chaining on `cv`), pseudo-preimages (`free cv`) cannot convert into real preimages.
   - **Explicit transparency on trivial constant-factor early-abort / biclique:** Fixing one valid fake Layer-2 subtree `L` (`w0..w3`) and `(w4, w5)` precomputes `K0, K1, K2` (`3` G-calls), and checking `o[0], o[2]` via `E0 + E2` early-aborts `E1 + E3` (`2` G-calls), costing **`11/16 × 2^{128} = 2^{127.46}`** full `BLAKE3f-r2` compressions (and a 1-half-round biclique shaves at most `~0.3` bits further to `~2^{127.2}`). Because the *exact same* trivial early-abort costs `51/56 × 2^{128} = 2^{127.87}` even on full 7-round `BLINCS`, this is a constant-factor bookkeeping optimization of brute force, not a genuine cryptanalytic break of `BLAKE3f-r2`.

4. **Secret-key recovery on `0x4 FORS_PRF` / `0x8 WOTS_PRF` (`m = 0`, key = `sk_seed`, 32-byte folded `y[0..7]`):**
   - **Critical architectural contrast:** Against *unhardened* draft `r1` (64-byte quad XOF), `N = 2` (and even `N = 2.5`) WAS broken (`289σ` zero-key `N = 2` distinguisher and `~2^{41}` PNB key recovery at `N = 2.5`). Hardening `0x4/0x8` to 32-byte folded output in `2026-12-10-r2` directly blocked this break!
   - **New 1.5-round discovery & why it stops short of `N = 2`:** Using Wallén linear SAT, we found the exact minimum-weight 1-half-round folded output mask `y[1][4] ^ y[4][29]` (`W = 6` vs. `W <= 5` UNSAT) and discovered a **`26.31σ` (`cor = -2^{-6.28}`) differential-linear distinguisher** on 1.5-round `D -> C -> E` (`dS[8][31] -> y[1][3] ^ y[4][28]`). However:
     - Adding *any* single-bit difference in `S[0]` (`dS[8][31] + dS[0][b]`, tested across all 32 bits `b = 0..31` at `N = 2^{22}`) completely extinguishes the signal (`0` hits `z > 5`), and in `K0` every pair `t_lo != t_lo'` unconditionally forces `ΔS[0] != 0`.
     - On full 2-round `0x4/0x8` (`K -> D -> C -> E`), testing all 128 rotated 2-bit folded masks at `N = 2^{28}` gives pure noise (`max z = 3.06`), and even peeling all 64 bits of `K0 = (v0, v4)` with zero-carry filtering gives pure noise (`max z = 3.04`).
     - Pure linear trails on `m = 0` satisfy `W_free(HR=4) >= 18` (`W >= 26` folded, needing `>= 2^{52}` data vs. `q_s <= 10^9` budget), and CBDP proves full algebraic degree saturation by `HR = 2` (`0/256` balanced bits at `HR = 3`).

**Stopping point:** **`N = 2`**. Ready to discuss with Zooko whether to (a) count trivial early-abort/biclique (`2^{127.2}` on `0xB_top`), (b) relax the budget/model (e.g., `N = 1.5` half-rounds `K -> D -> C`!), or (c) formalize the sharp `N = 1 -> N = 2` security cliff of hardened `BLINCS`!
