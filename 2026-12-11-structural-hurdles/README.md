# Structural Hurdle Proofs: Why 39-Step SHA-256 Does Not Extend to 40 Steps and Why 2-Round BLAKE3 Does Not Extend to 3 Rounds

**Date:** 2026-12-11  
**Author:** Devon Jonte (`devonjonte`)  
**Companion archive:** [`2026-12-11-sha256-carrier`](../2026-12-11-sha256-carrier/) (exact rational solution to `arXiv:2611.38903` Open Problem #1; [Issue #4](https://github.com/devonjonte/bench-hashes/issues/4))

## Purpose

Recent reduced-round breakthroughs — Goldzweig's real 38-step SHA-256 collision (`ePrint 2026/2913`, 53 GPU-hours), Porechna et al.'s 39-step SHA-256 attack (`arXiv:2611.38903`, $2^{98.7} \to 2^{86.6}$ in 1 MiB RAM), and the 2-round `BLAKE3` attack (`2^{62.62}` on HashSmash) — raise an urgent practical question for people relying on deployed **SHA-256** (64 steps) and **BLAKE3** (7 rounds, including **`BLINCS`**):

> *Do these reduced-round attacks extend smoothly one more round (39 $\to$ 40 steps in SHA-256; 2 $\to$ 3 rounds in BLAKE3), or do they hit a sharp mathematical cliff?*

This archive provides **machine-checked proofs** — combining **6 pure Lean 4.34.1 theorems** (`HurdleProofs.lean`, 0 `sorry`, 0 `native_decide`), **exhaustive $2^{40}$ dynamic programming & $\mathbb{F}_2$ rank analysis**, and **8 `drat-trim`-verified SAT UNSAT certificates** — proving that **both** hit immediate structural walls on the very next step/round.

---

## Hurdle 1: Why 39-Step SHA-256 Attacks Do Not Extend to 40 Steps

Every known 38- and 39-step SHA-256 collision attack (Goldzweig `[7,8,10,15,23,24]`, Mendel/Porechna `[8,9,10,11,12,16,17,24,26]`, and `[8,9,11,16,24,25]`) sits trapped inside a **two-sided structural vise** created by SHA-256's lag-16 message expansion $W_t = \sigma_1(W_{t-2}) + W_{t-7} + \sigma_0(W_{t-15}) + W_{t-16}$:

1. **Unconditional Re-ignition at Step 40 (`t = 39`) — Lean 4 Theorems `sha256_s0_injective` & `sha256_r39_reignites_at_step40`:**
   - $\sigma_0$ is an exact $\mathbb{F}_2$-bijection on $\{0,1\}^{32}$ (minimal polynomial $x^{32} + x^{20} + x^{14} + x^{12} + x^{10} + x^4 + x^2 + 1$; explicit 7-term inverse $\sigma_0^{-1} = \sigma_0^{31} \oplus \sigma_0^{19} \oplus \sigma_0^{13} \oplus \sigma_0^{11} \oplus \sigma_0^9 \oplus \sigma_0^3 \oplus \sigma_0$, proved in pure Lean 4).
   - On every 39-step collision of the Mendel/Porechna schedule, $W_{23}' = W_{23}$, $W_{32}' = W_{32}$, $W_{37}' = W_{37}$, and $W_{24}' \neq W_{24}$ ($\Delta W_{24} = \texttt{0x03010000}$). Therefore $\Delta W_{39} = \sigma_0(W_{24}') - \sigma_0(W_{24}) \neq 0$ **with probability 1**. Since a 39-step collision arrives at step 39 with zero state difference, step 39 outputs $\Delta A_{39} = \Delta E_{39} = \Delta W_{39} \neq 0$: **100% of 39-step collisions diverge at step 40.**

2. **The Two-Sided Vise (`s <= 8` vs. `s >= 9`) — Lean 4 Theorem `sha256_shift_boundary_obstruction` + Exhaustive $2^{40}$ DP:**
   - **Front vise (`s <= 8`):** Indices `0..15` are unconstrained message words; the recurrence begins at `t = 16`. Starting the perturbation at `s <= 8` puts the `-7` echo at `s + 7 <= 15` (still inside the free block, dodging the recurrence!) while leaving up to 4 free state words (`A_0..A_3` for `s = 8`). Shifting right to `s = 9` crosses the block boundary (`9 + 7 = 16`) and **unconditionally forces** $\Delta W_{16} \neq 0$ (`sha256_shift_boundary_obstruction`).
   - **Back vise (`R <= 39`):** Leaving `s <= 8` leaves an echo at $W_{24}$ (`8 + 16`), which unconditionally re-ignites at $t = 24 + 15 = 39$ (step 40).
   - **Exhaustive $2^{40}$ consequence (`sha256_r40_hurdle_complete.py`):**
     - **Option A — Keep low active words (`<= 8`) and a collision tail (`tail >= 12`):** Every surviving 40-step schedule (`10` total, min `w = 7`: `[0,9,10,12,17,25,26]`, `[1,9,10,12,17,25,26]`, `[2,10,11,13,18,26,27]`) must activate $W_0$, $W_1$, or $W_2$ (`s <= 2`) to cancel $W_{16}/W_{17}$. This leaves **ZERO free state words** (`m = 0`), destroying both Goldzweig's `(A_0, E_4, E_5)` solver and Porechna et al.'s 4-free-word claw+list engine.
     - **Option B — Keep free state words (`s >= 8`, 4 free words) and `tail >= 12`:** Minimum total active words jump **`6` (R=38, 39) $\to$ `11` (R=40)**, and active words inside the uncontrolled tail (`t >= 18`) jump **`2` (`[24, 26]`) $\to$ `7` (`[19..24, 27]`)**! Even relaxing to `s >= 5, tail >= 11` yields a **single** 9-word schedule `[9,10,14,17,19,25,26,27,28]` with **5** active words in `t >= 18` (4 consecutive: `W_25..28`), which is algebraically impossible over $\mathbb{F}_2$ (`dim = 0`).

3. **Exact $\mathbb{F}_2$ Rank Collapse & `drat-trim` Modular XDP Cliffs (`sha256_r40_xdp_hurdle.py`):**
   - Over $\mathbb{F}_2$ with `W_0..W_7 = 0` (`s = 8`, ZERO intermediate constraints!), maximum nonzero zero-tail drops by **4 full steps in a single round**: from **`t = 12` (`dim = 2` at R=39)** down to **`t = 8` (`dim = 0` for all `t >= 9` at R=40)**; for `s = 9`, nullity is `0` for every `t >= 8`.
   - Over **full nonlinear 32-bit modular arithmetic** (exact Lipmaa–Moriai XDP, charging *only* message-schedule additions at `t >= 18` or `t >= 24`, with **zero** charge for steps `0..17` and **zero** charge for all 40 compression rounds):
     - Unconstrained `R=40, s=8, tail=12` (`W_0..7=0, W_28..39=0`): **`tail_w(t>=18) <= 45` `drat-trim` VERIFIED UNSAT**.
     - Unconstrained `R=40, s=9, tail=12` (`W_0..8=0, W_28..39=0`): **`tail_w(t>=18) <= 45` `drat-trim` VERIFIED UNSAT**.
     - Unique `w=9, s=9, tail=11` schedule `[9,10,14,17,19,25,26,27,28]`: **`tail_w(t>=18) <= 50` AND `tail_w(t>=24) <= 50` `drat-trim` VERIFIED UNSAT**.
     - Unique `w=11, s=10, tail=12` schedule `[10,12,13,15,19..24,27]`: **`tail_w(t>=18) <= 60` `drat-trim` VERIFIED UNSAT**.
   - Full deployed **64-step SHA-256** requires $\ge 14$ active words even unconstrained and sits **25 steps beyond** this 40-step cliff.

---

## Hurdle 2: Why 2-Round BLAKE3 Attacks (`2^{62.62}`) Do Not Extend to 3 Rounds

The HashSmash 2-round `BLAKE3` attack (`time_log2 = 62.62`) relies on **three 2-round-only algebraic shortcuts**:
1. **`K2` length cancellation in Round 0:** Using 55- vs. 63-byte blocks ($\Delta v_{14} = 8$) and setting $w_4' = ((K + w_4) \oplus 8) - K$, $w_5' = w_5 + w_4 - w_4'$ cancels $\Delta v_{14}$ inside `K2`, leaving **zero state difference after Round 0 ($\Delta X = 0$)** with only $(w_4, w_5)$ differing.
2. **Pinned `C3` output masking in Round 1:** `w4` enters `C3` (`G(3,7,11,15,w4,w13)`), where 6 pinned constants keep $\Delta Y[7] = \Delta Y[15] = 0$, leaving only `Y[3], Y[11]` active.
3. **128-bit probability-1 half-collision after Round 1 diagonals:** Only `E1` (reading `Y[11], w5`) and `E3` (reading `Y[3]`) see any difference; `E0` and `E2` stay identical, so **4 of 8 digest words (`o[0,2,5,7]` = 128 bits!) collide with probability 1**, while 8 free words invert Rounds 0–1 triangularly.

**All three shortcuts shatter completely at Round 3 (6 half-rounds):**

1. **`K2` Is the Unique Round-0 Cancellation Channel — Lean 4 Theorem `blake3_G_injective_in_msg`:**
   - For fixed state inputs $(a,b,c,d)$, `blake3_G(a,b,c,d,x,y)` is strictly injective in $(x,y)$ (proved in pure Lean 4). No other Round-0 column call (`K0, K1, K3`) or diagonal call (`D0..D3` from $\Delta S = 0$) can absorb a message difference into zero output difference.

2. **Complete Destruction of the 128-Bit Half-Collision in Round 2 — Lean 4 Theorems `blake3_G_y_diff_activates_all_four_outputs` & `blake3_r2_placement_w4_w5`:**
   - Under `MSG_PERM^2`, `w4` lands in slot 1 (`R2_Col0.y`, second message word of Column 0) and `w5` lands in slot 9 (`R2_Diag0.y`).
   - First, `blake3-r2`'s active Round-1 outputs `{1,3,4,6,9,11,12,14}` already hit **all 4/4 Round-2 columns**.
   - Second, **even under a miraculous total Round-1 state collision ($\Delta Z_{R1} = 0$)**, pure Lean 4 Theorem `blake3_G_y_diff_activates_all_four_outputs` proves that $\Delta w_4 \neq 0$ in the `y` slot of `R2_Col0` **unconditionally forces all four outputs `(v0, v4, v8, v12)` nonzero with probability 1**, which feed directly into **all 4 Round-2 diagonals** (`v0 -> R2_E0`, `v12 -> R2_E1`, `v8 -> R2_E2`, `v4 -> R2_E3`), activating **all 8/8 output digest words (`0 / 8` probability-1 colliding words vs. `4 / 8 = 128` bits at Round 2)**!
   - Meanwhile, Round 2 reuses the **same 16 already-spent message words `w0..w15`** across 8 additional `G` calls — adding zero new degrees of freedom to triangular inversion.

3. **Machine-Checked `drat-trim` Differential Weight Separation (2 Rounds vs. 3 Rounds, `blake3_r3_hurdle.py`):**
   - **2-round `BLAKE3` (`single_blk_free_r0`, standard IV, Round 0 uncharged, all 16 `dm` + `dlen` free):** `w <= 7` UNSAT, **`w = 8` SAT** (`12.38s`).
   - **3-round `BLAKE3` (`k2_cancel`, extending `blake3-r2`'s `ΔX_R0 = 0, (Δw4, Δw5) != 0` family to Round 2 full 256-bit collision):** **`w <= 40` `drat-trim` VERIFIED UNSAT** (`74.64s`).
   - **3-round `BLAKE3` (`single_blk_free_r0`, ANY single-block `(dm_0..15, dlen)` from standard IV with Round 0 uncharged):** **`w <= 10` `drat-trim` VERIFIED UNSAT** (`15.52s`, exceeding the 2-round minimum of `8`; and note the crucial contrast with unconstrained `free_r0`, where `dm[13] = 0x80000000` achieves `w = 8` only by forging an impossible Round-0 output state that real Round 0 from standard IV cannot reach because `w13` in `D2` hits all 4 Round-1 columns!).
   - Deployed **7-round `BLAKE3`** (used in **`BLINCS`**) adds **4 more full rounds (8 half-rounds)** past this 3-round wall, where our `Study V9` `drat-trim` lower bound already certifies `D_{14,coll} >= 128` bits for 256-bit zero-output collisions (`m = 0`).

---

## Verified `drat-trim` Certificate Digest Ledger (Run on `x86-workhorse`)

All 8 UNSAT proofs passed `drat-trim` (`s VERIFIED`). Deterministic CNF generators are included in this directory; dual digests of the exact verified `.cnf` and `.drat` artifacts are pinned below:

| Certificate | Claim Proved (`s VERIFIED`) | CNF SHA-256 / BLAKE3 | DRAT SHA-256 / BLAKE3 |
| :--- | :--- | :--- | :--- |
| `sha256_UNCON_R40_s8_t12_w45` | Unconstrained SHA-256 R=40 (`s=8, t=12`) `tail_w(t>=18) >= 46` | `0602df01...18c80` / `7ccc41ee...c2fbb` | `3cfd881e...09801` / `7039220a...9daba` |
| `sha256_UNCON_R40_s9_t12_w45` | Unconstrained SHA-256 R=40 (`s=9, t=12`) `tail_w(t>=18) >= 46` | `b26b379b...15977` / `0eaa0c1c...5285fd` | `7880633d...2aa70` / `0f835c68...2466b` |
| `sha256_r40_w9_s9_t24_w50` | Unique R=40 `w=9, s=9, t=11` `tail_w(t>=24) >= 51` | `09414e9f...63a76` / `ad708106...18621` | `0de5058f...c7585` / `8a220e08...a9b25` |
| `r40_w9_s9_t11_w50` | Unique R=40 `w=9, s=9, t=11` `tail_w(t>=18) >= 51` | `ae277932...59cc3` / `bf399ecd...8f3ae` | `73e5adb7...caa17` / `1ec1f0fc...a2527` |
| `r40_w11_s10_t12_w60` | Unique R=40 `w=11, s=10, t=12` `tail_w(t>=18) >= 61` | `7eba376b...eeeb2` / `e17a113d...4140e` | `fd20d49c...e09db` / `e2d51bce...7a5cb` |
| `b3_r3_k2_cancel_w40` | BLAKE3 R=3 `K2`-canceled (`ΔX_R0=0`) full 256b coll `w >= 41` | `5fb1ce71...72654e` / `41992059...923e0` | `8f7e9e5d...e0908` / `ba4b5f1d...9b18f` |
| `b3_r3_single_blk_free_r0_w10` | BLAKE3 R=3 single-block (Round 0 free!) full 256b coll `w >= 11` | `b7001870...5a7a` / `e73b88d6...1128` | `329cb529...42a0` / `f671c9f9...183c` |
| `b3_r3_free_r0_dm_nz_w4` | BLAKE3 R=3 arbitrary `ΔX_R0`, `dm != 0` full 256b coll `w >= 5` | `103b1984...d8c1` / `6dd6de29...cd6ab` | `2e19eb19...dba6` / `7812d8d4...22933` |

## Commands to Reproduce

```bash
lean HurdleProofs.lean
python3 sha256_r40_hurdle_complete.py
python3 blake3_r3_hurdle.py
sha256sum -c SHA256SUMS && b3sum -c BLAKE3SUMS
```
