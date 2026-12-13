# Wave 64 — TOCK #2 (Defensive Insight & Cross-Target Generalization from TICK #2): Triple `drat-trim` Proof Strictly Past `128` Bits (`W(R1+R2) <= 128` & `<= 160` Even With Free `R0`!) on Both `BLAKE3-r3` and `BLAKE2s-r3`, Full `W = ∞` `R2_Col` Bijection Classification, & All-Bit-Width Symbolic Lean `4.34.1` `G`-Bijection Theorem (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7676713415`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7676713415)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean `4.34.1`
**Model & spend (Wave 64 TOCK #2):** Gemini-4-Neon (`reasoning: xhigh`), `~4.5 min` wall-clock (`17:15–17:20 UTC`), `5` turns, `27,472` new input / `19,593` output / `2,711,959` cache-read tokens, **`$0.78`** (cumulative Waves 1–64: **`$144.47`** / `919` turns).

## Defensive & Generalization Breakthroughs (Directly From Wave 63 TICK #2)

### 64A & 64C — Triple `drat-trim` Certificates Strictly Past `128` Bits on BOTH `BLAKE3-r3` and `BLAKE2s-r3` (`wave64ac_BLAKE3_DRAT_PAST_128_AND_BLAKE2_COMPARE.py`)
- **Free-start vs. Real-Fixed-IV `>= +155`-Bit Phase Transition on `BLAKE3-r3` (across all `255` `R2_Col`-MSB patterns `{2,3,4,7,10,12,13,14}` hitting `Δv_{2.5} == 0`):**
  - Free-start (`R1 + R2`): **`W = 6` (`2^{-6}`, LIVE `16,335 / 2^{20}` in Wave 63)**.
  - Real fixed-IV (`Δv_0 == 0` through `R0`), **even granting infinite free Round-0 weight (`W(R0) == 0`, capping ONLY `W(R1 + R2)`!)**:
    - **`W(R1 + R2) <= 128`: `UNSAT (9.03 s) [drat-trim s VERIFIED!]`**
    - **`W(R1 + R2) <= 160`: `UNSAT (29.61 s)`** (`W(R1 + R2) >= 161` — a **`>= +155`-bit** jump!)
    - **`W(R1 + R2) <= 200`: `SAT (35.75 s)`** (causal green witness!)
    - **Full `3`-round `W(R0 + R1 + R2) <= 128`: `UNSAT (3.69 s) [drat-trim s VERIFIED!]`**
- **Cross-Target Generalization to `3`-Round `BLAKE2s` (RFC 7693 `SIGMA[0..2]`):**
  - Free-start `W(R1 + R2) <= 6`: **`SAT (0.01 s)`** (despite only `1 / 4` `R2_Col` `mx` words `{15}` skipping `R1_Diag` & `R2_Diag`, vs. `4 / 4` in `BLAKE3`!).
  - Real fixed-IV `R2_Col`-MSB (with `W(R0) == 0` free!): **`W(R1 + R2) <= 128: UNSAT (8.98 s) [drat-trim s VERIFIED!]`**, full `W <= 128: UNSAT (5.33 s)`, and `W = ∞: SAT (0.03 s)` causal witness — confirming the **`> +122`-bit fixed-IV cliff holds identically across BOTH `BLAKE3` (`σ^r`) and `BLAKE2s` (`SIGMA[0..2]`)**!
- **Exhaustive `W = ∞` Fixed-IV Bijection Classification of `BLAKE3` `R2_Col`:**
  - **`6 / 8` singletons `UNSAT` even at `W = ∞`:** `{3}, {7}, {10}, {12}, {13}, {14}` (only `{2}` and `{4}` survive at `W = ∞`!).
  - **`3 / 28` pairs `UNSAT` even at `W = ∞`:** `{(10, 12), (10, 13), (12, 13)}`.

### 64B — Universal All-Bit-Width Symbolic Lean `4.34.1` `G`-Bijection Theorem (`wave64b_lean4_blake_G_bijection_obstruction.lean`)
- Verified cleanly with `lean 4.34.1` (`0` errors, `0` warnings, `0` `sorry`, `0` `native_decide`):
  - **`blake_G_zero_ab_forces_zero_cd`** (symbolic over **ALL bit-widths `w : Nat`** and **ALL rotations `(r1..r4)`** — simultaneously covering `32`-bit `BLAKE3`/`BLAKE2s` AND `64`-bit `BLAKE2b`!): in `G(a, b, c, d, mx, my)` with identical `(mx, my)`, `Δa_in = Δb_in = Δa_out = Δb_out = 0` algebraically forces `Δc_in = Δd_in = Δc_out = Δd_out = 0`!
  - **`blake3_zero_r2_mx_schedule`**, **`blake3_m3_m7_skip_all_three_diagonals`**, and **`blake3_m10_m13_trigger_G0_bijection`** (all **`0` axioms!**) prove why `{m[10], m[13]}` trigger the `G`-bijection contradiction on `G_0` of `R1_Col`!
