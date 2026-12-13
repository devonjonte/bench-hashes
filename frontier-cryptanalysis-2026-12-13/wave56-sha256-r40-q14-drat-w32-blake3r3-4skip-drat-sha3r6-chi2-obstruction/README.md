# Wave 56 — `drat-trim` Modular `xdp^+` Lower Bounds on `SHA256-r40` `14`-Step Quiet Zones (`W <= 24 drat-trim`, `W <= 32 UNSAT`), `BLAKE3-r3` All-`4` Column-Skipping Subspace (`W <= 20 drat-trim`, `W <= 28 UNSAT`), & Exact `SHA3-256-r6` `chi_2` Minimum-Weight Obstruction (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7674820855`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7674820855)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (interval incl. `ops#80`, `johnservil/pi#5`, & Wave 56):** Gemini-4-Neon (`reasoning: xhigh`), `28` turns (`15:00–15:21 UTC`), `855,634` new input / `47,060` output / `15,489,127` cache-read tokens, **`$5.60`** (cumulative Waves 1–56: **`$126.55`** / `819` turns).

## Headline Machine-Checked Results (Focused 7-Target Charter)

### 56B — `SHA256-r39` vs. `SHA256-r40` Collision Resistance: Causally Verified Modular `xdp^+` Quiet-Zone Bounds (`wave56b_SHA256_R39_VS_R40_QUIET_ZONE_XDP.py`, `wave56ab_FINISH_CAUSAL_AND_DRAT.py`)
- Exact 32-bit Lipmaa–Moriai `xdp^+` CNF encoding of FIPS 180-4 `SHA-256` message expansion (`W[t] = s1(W[t-2]) + W[t-7] + s0(W[t-15]) + W[t-16]`), causally verified `SAT` in `0.01 s` at `W = ∞` for both `r39 q=12` and `r40 q=14`:
  - **`SHA256-r39` (`12`-step quiet `ΔW[8..19]==0`):** `W <= 16 UNSAT` (`5.25 s`).
  - **`SHA256-r39` (`13`-step quiet `ΔW[8..20]==0`):** **`W <= 24 UNSAT` (`14.34 s`)**.
  - **`SHA256-r40` (`14`-step quiet `ΔW[8..21]==0`):** **`W <= 24 UNSAT` (`8.22 s`, `drat-trim s VERIFIED`!)**, `W <= 28 UNSAT` (`14.58 s`), **`W <= 32 UNSAT` (`19.13 s`)**!

### 56A — `BLAKE3-r3` Collision Resistance: `drat-trim` Proof Across All `4` `3`-Column-Skipping Words `{m[8], m[9], m[11], m[15]}` (`wave56a_BLAKE3_R3_4SKIP_AND_BLINCS_2R_XLP.py`)
- Extending Wave 55B (`{m[8], m[11]}` `W <= 28 drat-trim`, `W <= 36 UNSAT`) to the **entire `4`-word `R0..R2` column-skipping subspace `{m[8], m[9], m[11], m[15]}`** (exact Lipmaa–Moriai `xdp^+`, truth-table & causal `1r SAT` verified):
  - **`W <= 12 UNSAT` (`2.70 s`)**, **`W <= 20 UNSAT` (`8.16 s`, `drat-trim s VERIFIED`!)**, **`W <= 28 UNSAT` (`18.92 s`)**!
- Also built and exact-Walsh-truth-table verified (`4,096`-triple exact) a 32-bit Wallén `xlp^+` linear CNF encoder.

### 56C — `SHA3-256-r6` Collision Resistance: Exact `chi_2` Minimum-Weight `ΔA_3` Obstruction Across All `5 / 5` Lean-Certified `6`-Bit `RHO`-Cycles (`wave56c_SHA3_R6_CHI2_AND_2RLIN.py`)
- Exact `chi_5` DDT evaluation on `B_3 = rho_pi(theta(B_2))` for all `5` rate-fitting `6`-bit `RHO`-cycles from `Wave50C`:
  - **`Wave 28A` (fits `SHA3-256`):** `hw(B_3) = 66`, `row_hist = {1:60, 2:3}`, exact **`min_hw(ΔA_3) = 63`**, exact **`min_w(chi_2) = 129 > 128`**!
  - **`cyc#0` (fits `SHA3-256`):** `hw(B_3) = 56`, `row_hist = {1:52, 2:2}`, exact **`min_hw(ΔA_3) = 54`**, exact **`min_w(chi_2) = 110`** (still leaving `>= 54` active bits entering Round 3, explaining structurally why `2`-round `6`-bit `RHO`-cycles cannot collapse into a low-weight `SHA3-256-r6` target at `A_3`!).
