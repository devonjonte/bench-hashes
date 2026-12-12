# Research Ladder Notes: `SLINCS[SHA3/Keccak-f-rN]-short` (`|M| <= 64 B`, 24 Full Rounds)

**Date:** 2026-12-11  
**Target:** `SLINCS[SHA3/Keccak-f-rN]-short` — `BLINCS`/`SLINCS` (`|M| <= 64 B`, target security level $2^{128}$, $q_s \le 10^9$ signatures) instantiated with $N$-round `Keccak-f[1600]-rN` (`SHAKE256` / `SHA3-256` rate $r = 1088$ bits = 17 lanes, capacity $c = 512$ bits = 8 lanes).

---

## Complete Deterministic Forgery Ladder (`N = 1 .. 4` BROKEN LIVE; STOPPED AT `N = 5`)

**Discovery Effort (Gemini-4-Neon, `reasoning: xhigh`):** ~76k generated tokens (reasoning + code + tool calls) and ~16 minutes wall-clock time across 12 turns (`23:51–00:07 UTC`: ~15k / 2 min for `K_1`, ~61k / 14 min for `K_2..K_4` including live `x86-workhorse` C++ verification and 32-trial controls).

Unlike `BLAKE3` (whose 32-bit ARX additions saturate algebraic degree in 1 round), `Keccak-f[1600]` has algebraic degree 2 per round. While single-signature `D_msg` second-preimage inversion only succeeds at `N = 1`, `SLINCS`'s top hypertree layer (`Layer 2`: $2^{14}$ leaves $\times$ 35 WOTS+C chains) exposes **all $2^{19}$ raw `0x8 WOTS_PRF(sk_seed, tweak)` outputs** deterministically across $q_s \le 10^9$ signatures (each Layer-2 leaf is signed ~61,000 times, hitting digit 0 on every chain with probability $> 1 - 10^{-1700}$). This exposes a complete 19-dimensional contiguous cube (`chain_idx[0..4]` + `leaf_idx[6..19]` in tweak lane `A[4] = (4, 0)`), enabling live **full 256-bit `sk_seed` key recovery** (hence universal forgery on arbitrary messages!) through **`N = 4` rounds** via our **Iterative Cube-Bootstrap** algorithm.

### Step-by-Step Deterministic Algorithms (`K_1 .. K_4`)

1. **`N = 1` — Algorithm `K_1` (`O(1)`, `0.15 ms`/forgery, 1 signature, LIVE VERIFIED 100/100):**
   - On `D_msg = Keccak-f[1600]-r1(K_msg || M || pad)[0..3]` (512 free message bits in lanes `4..11`), flip bit 0 of the unconstrained 5th lane $Z_4$ of row $y = 0$, invert 5-bit $\chi$ bit-parallel in 2 steps (`inv_chi_row`) to obtain the exact 320-bit state $B_{0..4}$ before Round-0 $\chi$, and solve the resulting $320 \times 512$ GF(2) linear system (exact rank `320 / 320`). Reuses $\sigma$ verbatim.

2. **`N = 2` — Algorithm `K_2` (`O(1)`, `~2^{13}` work, `0.02 s` LIVE, `256/256` bits of `sk_seed` recovered):**
   - Collect exposed Layer-2 `0x8 WOTS_PRF` outputs. Sum over all $\binom{19}{2} = 171$ 2-D cubes (exact degree $\le 2$ on single-lane tweaks $\implies$ purely affine superpolys in `sk_seed`, `0` mismatches across 36 linearity triples) to recover `216 / 256` exact linear bits of `sk_seed`.
   - Substitute the 216-bit affine subspace into the 19 1-D cubes (`deg <= 2` in `sk_seed` collapses to linear) in Iteration 1, hitting exact rank **`256 / 256`** (`0 / 1,938` mismatches, recovered verbatim in `0.02 s`).

3. **`N = 3` — Algorithm `K_3` (`O(1)`, `~2^{18}` work, `0.02 s` LIVE, `256/256` bits of `sk_seed` recovered):**
   - On `A[4] = (4, 0)`, Round-0 $\chi$ couples bits only at conflict offsets `{9, 30, 34, 55}`, leaving 8 disjoint conflict pairs `{(0,9),(1,10),(2,11),(3,12),(4,13),(6,15),(7,16),(8,17)}` inside the 19 Layer-2 bits.
   - Because each pair forms a degree-2 term in only one Round-0 lane, the true degree at `N = 3` drops from 8 to **6** (`d = 7` is identically zero on all 256 output bits!). Summing over 5-D (`2 pairs + 1`) cubes in Iteration 0 and 4-D (`2 pairs`) cubes in Iteration 1 extracts `1,876` exact linear equations (`0` mismatches), hitting exact rank **`256 / 256`** in `0.02 s`.

4. **`N = 4` — Algorithm `K_4` (Iterative Cube-Bootstrap, `~2^{29}` work, `3.62 s` LIVE, `256/256` bits of `sk_seed` recovered):**
   - At `N = 4`, the single-lane degree drops from 16 to **12** (`d = 13` is identically zero on all 256 output bits across 32/32 random keys!).
   - **Iteration 0:** Sum over all $\binom{8}{6} = 28$ 12-D `6-pair` cubes across 16 offsets of the remaining 7 Layer-2 bits (448 cubes, each costing $2^{12}$ XORs from the $2^{19}$ table). Verify affine superpolys with 36 random triples inside the current affine subspace (`FP < 2^{-36}`), extracting exact linear equations in `sk_seed` (`rank = 73 / 256`, `0` mismatches).
   - **Iterations 1–4 (Quadratic-to-Linear Bootstrap):** Restricting `sk_seed` to the current affine solution subspace collapses quadratic superpolys on both the 12-D `6-pair` cubes and the $\binom{8}{5} = 56$ 11-D `5-pair + 1` cubes into fresh exact linear equations:
     `rank: 0 -> 73 -> 189 -> 232 -> 239 -> 244 / 256` (`7,465` exact equations, **`0 / 7,465` mismatches!**).
   - **Final step:** Exhaustively check the remaining $2^{12} = 4,096$ candidates (`< 1 ms`) against two observed `0x8` outputs to recover **all 256 / 256 bits of `sk_seed` verbatim** (`forge_keccak_n234.cpp`, `3.62 s` end-to-end).

---

## Step `N = 5`: `SLINCS[SHA3/Keccak-f-r5]-short` — **STOPPED HERE (EXACT `\ker(\theta)` BARRIER)**

**Red-Team Effort Before Stopping (Gemini-4-Neon, `reasoning: xhigh`):** ~33k generated tokens (reasoning + scripts + tool calls) and ~7 minutes wall-clock time across 5 turns (`00:03–00:10 UTC`, including exhaustive Round-1 conditional-cube proof, 32-trial 19-D cube tests, and `2^{20}`-sample DL scans on `x86-workhorse`).

At **`N = 5` (`5 / 24` = `20.8%`)**, every attack surface hits a hard algebraic & diffusion wall:
1. **Why 6–7 round conditional cube attacks (`Huang et al. EUROCRYPT 2017`) collapse at `N = 5` (`\ker(\theta) \cap \text{tweak} = \{0\}`):**
   - Conditional cube attacks on 6–7 round Keccak-MAC require placing the conditional variable $v_0$ in the column-parity kernel $\ker(\theta)$ (two public lanes in the *same* column summing to 0) so $|L(v_0)| = 2$ and $|L^2(v_0)| = 22$.
   - In both `BLINCS` (`tweak` = 1 lane `A[4]`) and FIPS 205 `SLH-DSA-SHAKE-128s/f` (`keypair` in `A[4]` col 4, `chain` in `A[5]` col 0), no two varying tweak bits share a column. Every tweak bit has $|L(v_0)| = 11$ and $|L^2(v_0)| = 101$–$107$ active bits before Round-1 $\chi$.
   - Exhaustive check (`test_n5_full_redteam.py`) proves that **0** other tweak bits — even across all 64 bits of lane 4, across best-case lane 10, or across FIPS 205 `lane 4 + lane 5`, and even optimistically assuming all Round-0 $\chi$ diffusion of both $v_0$ and $v_j$ was killed — avoid multiplying $v_0$ in Round-1 $\chi$ (vs. $\ge 15$ compatible bits required for `N = 5`!).
2. **Unconditional cubes on `0x8 WOTS_PRF` saturate (`deg >= 20`):** Summing over all 19 Layer-2 bits (`d = 19`, 32 random key triples) yields `ZERO = 0 / 256`, `CONST = 0 / 256`, `TRUE-LIN = 0 / 256` (leaving dense degree $\ge 5$ nonlinear superpolys in 256 key bits). Higher-dimension cubes ($d \ge 20$) are unavailable: Layer 2 has only $2^{19.2}$ distinct tweaks total, Layer 1 ($2^{28}$ leaves) is missing ~79% of raw `0x8` outputs under $q_s \le 10^9$, and `0x4 FORS_PRF` exposes random tweaks across $2^{56}$ addresses.
3. **Differential-linear signals vanish before `N = 5`:** Empirical scan across all 19 tweak bits $\times$ 256 output bits ($2^{20}$ samples/bit on `x86-workhorse`): `N = 2: |z| = 1024 (cor = 1)`, `N = 3: |z| = 289.2 (cor = 0.282)`, `N = 4: max |z| = 3.69` (noise), `N = 5: max |z| = 4.40` (noise).
4. **`D_msg` (`512 -> 256`) & `0xB_top` (`128 -> 128`) preimages & 6-round `SHA3-256` collisions:**
   - Even with full 17 free rate lanes (1088 bits), best published Keccak-256 preimage attacks stop at 4 rounds (`~2^{250} >> 2^{128}`); at 5 rounds, zero sub-$2^{128}$ preimage attacks exist even for 128-bit truncated output (`0xB_top` has only 2 free lanes).
   - HashSmash's 6-round `SHA3-256` collision (`8fdd5183`, `2^{111.87}`) requires 17 free rate lanes and chosen-input 2-block chaining, both blocked by `SLINCS-short`'s 8-lane message cap and randomized $R \mapsto K_{\mathrm{msg}}$.
