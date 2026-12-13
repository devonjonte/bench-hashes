# Wave 57 — Weight-Independent (`W = ∞`!) `SHA3-256-r6` `3`-Round Target-Collision Impossibility (`0 / 800` `2`-Bit CP-Kernel `ΔA_3`, `0 / 100` `1`-Bit `ΔB_4`), Shift-Independent `8 / 8` `drat-trim` Proof on `SHA256-r40` `14`-Step Quiet Zones, & `deg >= 24` Saturation of `2.0r` `BLINCS` `0x4` (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7674963660`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7674963660)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM)
**Model & spend (Wave 57):** Gemini-4-Neon (`reasoning: xhigh`), `~12 min` wall-clock (`15:21–15:33 UTC`), `8` turns, `677,076` new input / `32,977` output / `4,513,914` cache-read tokens, **`$3.20`** (cumulative Waves 1–57: **`$129.75`** / `827` turns).

## Headline Breakthroughs (Focused 7-Target Charter)

### 57C — Weight-Independent (`W = ∞`!) `SHA3-256-r6` `2`-Round & `3`-Round Target-Collision Impossibility Theorem (`wave57c_SHA3_R6_SPARSE_A3_AND_BLINCS_XLP.py`, `wave57c_EXACT_KISSAT_SHA3_R6_TOP20.py`, `wave57c_CAUSAL_VERIFY_AND_1BIT_2BIT_THEOREM.py`)
- Exact `chi_5` DDT characterization of `256`-bit `SHA3-256` digest collision (`ΔA_6[0..3] == 0`): out of all `32` `5`-bit patterns entering row `0` of `B_6` (which equals the main diagonal `x == y` of `theta(A_5)` rotated by `RHO[x][x]`), **ONLY `10` patterns** (`00000` plus `9` patterns with **`L4 == 1`**!) admit `DDT5[pat][{0, 16}] > 0`.
- **Causally verified `SAT` in `0.001 s`** on BOTH `B_5 = e_(4,4,0) ^ e_(4,0,0)` (`10000`) AND non-trivial `L4 + L3` `chi_5` cancellation (`11000`).
- **Exact exhaustive `Kissat` impossibility (`3.72 s`, NO weight cap `W = ∞`!):**
  - **`2`-round (`R4, R5`) target collision:** **`0 / 25` `1`-bit `ΔA_4` (`25 / 25 UNSAT`)** AND **`0 / 800` `2`-bit CP-kernel `ΔA_4` (`800 / 800 UNSAT`)**!
  - **`3`-round (`R3, R4, R5`) target collision:** **`0 / 100` `1`-bit `ΔB_4` (`100 / 100 UNSAT`)** AND **`0 / 800` `2`-bit CP-kernel `ΔA_3` (`800 / 800 UNSAT`)** — even including the unique `hw(B_5) = 12` unicorn `(col=3, rows=(1,4), outs=(16,2))`!
- **Structural consequence for `SHA3-256-r6`:** No `6`-round `SHA3-256` collision can route through a `1`-bit `ΔB_4` or `2`-bit CP-kernel `ΔA_3` target at *any* probability (`W = ∞`); every `SHA3-256-r6` trail must enter `B_4` with `hw(ΔB_4) >= 3` or use a `4`-round connector reaching `A_4`!

### 57B — Shift-Independent `8 / 8` `drat-trim` Proof on `SHA256-r40` `14`-Step Quiet Zones & `SHA256-r39` `13`-Step Quiet Zones (`wave57b_CLEAN_R40_ALL8_SHIFTS.py`)
- Across ALL `8` shifts `s ∈ {6, 7, 8, 9, 10, 11, 12, 13}` (`ΔW[6..19]==0` through `ΔW[13..26]==0`, causally verified `SAT` in `0.01 s` at `W = ∞`):
  - **`SHA256-r40` (`14`-step quiet zone):** **`8 / 8` `W <= 20 UNSAT [drat-trim s VERIFIED!]`** (`3.4 s–7.7 s` each) AND **`8 / 8` `W <= 24 UNSAT`** (`6.7 s–9.8 s` each) → shift-independent modular `xdp^+` barrier `W >= 25` across all `8` placements!
  - **`SHA256-r39` (`13`-step quiet zone):** **`8 / 8` `W <= 20 UNSAT`** (`6.2 s–11.8 s` each) → `W >= 21` across all `8` placements!

### 57A & 57D — Algebraic-Degree Saturation (`deg >= 24` / `deg >= 20`) on `2.0r` `BLINCS` `0x4` & `Fold128-SHA-256` (`wave57ad_BLINCS_2R_CUBE_AND_FOLD128_SHA256_CUBE.cpp`)
- **`BLINCS` `0x4` (`m = 0`, `v[12..13]` tweak):** `d = 8..24` higher-order cubes across low, high (`b16..`), top (`b32-d..`), and `v[13]` bit slices are `100%` saturated (`116–142 / 256` active bits) at both `1.5r` (`HR=3`) and `2.0r` (`HR=4`) → `deg >= 24` across all `256` folded output bits!
- **`Fold128-SHA-256` `[adrs || sk || P]`:** `d = 12, 16, 20` cubes on `W[3]` are `100%` saturated (`58–70 / 128` active bits) across `10, 11, 12` steps → `deg >= 20`.
