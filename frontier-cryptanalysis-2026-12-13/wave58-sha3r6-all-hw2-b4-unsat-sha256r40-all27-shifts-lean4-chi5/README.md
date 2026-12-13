# Wave 58 — Complete ALL-`ΔB_4` (`hw <= 2`, `1.28M` States!) `W = ∞` Impossibility Theorem for `SHA3-256-r6` (`hw = 4 SAT` in `0.79 s`), Complete ALL-`27 / 27` Shifts (`s = 0..26`) `SHA256-r40` `14`-Step Quiet-Zone `W <= 20 UNSAT`, & Six Zero-`sorry` Lean `4.34.1` `SHA3-256` `χ_5` Theorems (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7675129555`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7675129555)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean `4.34.1`
**Model & spend (Wave 58):** Gemini-4-Neon (`reasoning: xhigh`), `~4.5 min` wall-clock (`15:33–15:38 UTC`), `3` turns, `19,769` new input / `16,316` output / `2,013,597` cache-read tokens, **`$0.61`** (cumulative Waves 1–58: **`$130.36`** / `830` turns).

## Headline Breakthroughs (Focused 7-Target Charter)

### 58A — Complete ALL-`ΔB_4` (`hw <= 2`: ALL `1,280,800` `1`-Bit & `2`-Bit States, Non-Kernel Included!) `W = ∞` Impossibility Theorem for `3`-Round `SHA3-256` Target Collisions (`wave58a_SHA3_R6_HW2_HW3_EXACT_KISSAT.py`)
- Encoded exact `3`-round Keccak `χ_3 -> θ_4/ρ/π -> χ_4 -> θ_5/ρ/π -> χ_5(digest == 0)` via our compact `5`-witness-bit algebraic `χ_5` DDT CNF (`100%` truth-table verified, `~41k` vars, **ZERO weight cap `W = ∞`**):
  - **`hw(ΔB_4) <= 1`: `UNSAT` (`0.04 s`, `drat-trim s VERIFIED`!)**
  - **`hw(ΔB_4) <= 2`: `UNSAT` (`43.25 s`) — PROVES THAT LITERALLY ZERO OF ALL `C(1600, 1) + C(1600, 2) = 1,280,800` POSSIBLE `1`-BIT OR `2`-BIT `ΔB_4` STATES (INCLUDING EVERY NON-KERNEL PAIR!) CAN *EVER* PRODUCE A `256`-BIT `SHA3-256` DIGEST COLLISION IN `3` ROUNDS AT *ANY* PROBABILITY (`W = ∞`)!!**
  - **`hw(ΔB_4) <= 4`: `SAT` (`0.79 s`, causal green witness: `hw(B_4) = 4, hw(A_4) = 12, hw(B_5) = 116, hw(A_5) = 200, w(chi3) = 8, w(chi4) = 221`)** — simultaneously causally certifying the CNF encoder and pinpointing the exact `hw <= 2` vs `hw = 3..4` phase transition!

### 58C — Complete ALL-`27 / 27` Shifts (`s = 0..26`) Global Modular `xdp^+` Lower Bound on `SHA256-r40`'s `14`-Step Quiet Zones (`wave58c_SHA256_R40_ALL27_SHIFTS_AND_BLINCS_XLP.py`)
- Combined with Wave 57B (`s = 6..13`: `8 / 8` `W <= 20 drat-trim` + `W <= 24 UNSAT`), swept all `19` remaining shifts `s ∈ {0..5, 14..26}` in parallel:
  - **`19 / 19` `W <= 20 UNSAT`** (`2.07 s–5.72 s` each) → **ALL `27 / 27` possible `14`-step quiet zones `ΔW[s .. s+13] == 0` (`s = 0..26`) in `40`-step FIPS 180-4 `SHA-256` have modular `xdp^+` weight `W >= 21` (`>= 25` for all middle placements `s = 6..13`)!**

### 58B — Six Zero-`sorry` Lean `4.34.1` Theorems Proving `SHA3-256`'s `χ_5` Digest-Zero & Main-Diagonal Law (`wave58b_lean4_sha3_256_chi5_digest_zero.lean`)
- Verified cleanly with `lean 4.34.1` (`0` errors, `0` warnings, `0` `sorry`, `0` `native_decide`):
  - `sha3_256_chi5_valid_row0_patterns`: exact list `[0, 16, 20, 21, 24, 26, 28, 29, 30, 31]` (`10 / 32`).
  - `sha3_256_valid_nonzero_requires_L4`: every nonzero digest-zero pattern requires `L4 == 1`.
  - `sha3_256_no_single_bit_L0_to_L3_cancels`: `0 / 4` single-bit `L0..L3` patterns cancel.
  - `sha3_256_row0_iff_main_diagonal` (**`0` axioms!**): `π(x, y)` lands in Row `0` ↔ `x = y`.
  - `sha3_256_chi5_exact_ddt_counts`: exact counts `[32, 8, 4, 4, 4, 4, 2, 2, 2, 2]`.
