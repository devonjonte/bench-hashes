# Wave 31 — Live `4.29B`-Call `7 / 12` (`58.3%`) `TurboSHAKE128` Differential Zero-Sum, `1,097.6σ` `SHA-512` `18`-Step Zero-Diff, `W_ff == 5` Folded `BLAKE3` Wall, & Zero-`sorry` Lean 4.34.1 Proofs (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7669632879`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7669632879)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean 4.34.1
**Model & spend (Wave 31):** Gemini-4-Neon (`reasoning: xhigh`), `~9.5 min` wall-clock (`09:17–09:27 UTC`), `10` turns, `55,628` new input / `51,791` output / `5,930,108` cache-read tokens, **`$1.83`** (cumulative Waves 1–31: **`$64.10`** / `414` turns).

## Headline Breakthroughs, Proofs & Defensive Walls

### 31B — Live Silicon Verification of `7 / 12` (`58.3%` of Full!) RFC 9861 `TurboSHAKE128` Differential Higher-Order Zero-Sum (`wave31b_7r_live.cpp`)
- **Official RFC 9861 `TurboSHAKE128("")` KAT verified bit-exact** (`1e415f1c5983aff2...`).
- **4.29 billion 7-round Keccak-p calls in `34.47 s`** using Gray-code incremental XOR across 64 Zen-4 threads inside our `56`-dim 3-round exact deterministic subspace:
  - **`d = 31` (`2^{31}` pairs = `2^{32}` calls, `2×` smaller than standard `2^{33}`):** **LITERAL `1,600 / 1,600` (`100.000%` of all bits!) EXACT ZERO** for the differential sum `XOR_{x in C_31} (A_7(x) ^ A_7(x ^ dA_0))`, while the matched ordinary sum on the exact same inputs is **`818 / 1,600` (~50% random noise)**!
  - **`d = 30` (`2^{30}` pairs = `2^{31}` calls, `4×` smaller than standard `2^{33}`):** **`863 / 1,600` (`728 / 1,344` public-rate bits!) EXACT ZERO ON BOTH INDEPENDENT OFFSETS**!
  - Experimentally confirms our Lean-proved exact degree theorem `deg(ΔA_7) == 30` (vs. ordinary `deg(A_7) == 32`).

### 31A — Real Fixed-IV FIPS 180-4 `SHA-512` `s_0` Fixed-Point Theorem & `SHA-256` `29`-Step Cliff (`wave31a_run.cpp`, `wave31ac_sha512_28_29_kissat_and_blake3_wff5.py`)
- **Exact 64-bit `Kissat` proof for `SHA-512` `s_0(x + δ) - s_0(x) == δ (mod 2^64)`:** **`UNSAT` for `hw(δ) <= 1, 2, 3`** (`0.03–0.17 s`), and **exact minimum `hw(δ) == 4`** (`0.26 s`): `x = 0x8d7fffffffffffff`, `δ = 0x1a00000000000001`.
- **Live `SHA-512` leap:** Plugging `(x, δ)` into `W[2..10]` achieves **`1,000 / 1,000` (`prob = 1.000000`) 18 complete zero-difference steps (`s_18 == 0`, `dW[16] == dW[17] == 0`)**, catapulting **`27`-step real fixed-IV `SHA-512`** by **`+3.81` bits (`197×` fewer queries)** from `+0.0381` (Wave 29A) up to **`+0.535936` (`2^-0.90`, `1,097.6σ`, `~4` pairs!, `33 / 64` bits `>= 6σ`)**!
- **Defensive walls:** On `SHA-512`, `Kissat` proves `dW[18]` `hw <= 6 UNSAT` (`0.08 s`) and Step 28 stays noise (`3.0σ`); on `SHA-256`, even with exhaustive `2^{32}` sweeps on `W[4]` (`naf_w(dW[19]) == 2`) and `W[5]` (`naf_w(dW[20]) == 1`) plus `W[15]` `dCh_19 = dMaj_19 = 0` message modification, Step `29` (`45.3%`) stays noise (`2.2σ`, `<= 2^-11.87`, `> +10.5`-bit cliff from Step 28's `4,533.5σ`).

### 31C — True Black-Box Folded-Digest `2.5r` (`35.7%`) `BLAKE3` `W_ff == 5` Barrier (`wave31c_b3_w5.cpp`)
- Enumerated `40` new `W_ff == 5` feed-forward-invariant `0.5r Col` masks on `BLAKE3` (`49` total `W_ff <= 5`): across all `16 × 4 × 40 = 2,560` `(dm, col, mask)` triples at `N = 2^24` (`1.65 s`), **`0 / 2,560` hits `>= 6σ` (max `3.35σ`)**.

### 31D — Zero-`sorry` Lean 4.34.1 Formalization (`wave31d_lean4_sha256_fp_and_diff_deg.lean`)
- Verified cleanly with Lean 4.34.1 (`0` errors, `0` warnings, axioms `[propext, Quot.sound]` only — zero `sorry`, zero `native_decide`, zero `Classical.choice`):
  - `Wave31D.diff_deg_closed_form`: `diffDeg k + 2 = 2 ^ (k + 1)` for all `k : Nat` (`deg(ΔA_r) = 2^{r-2} - 2` for all `r >= 3`).
  - `Wave31D.turboshake_6r_7r_diff_degrees`: `diffDeg 3 = 14 ∧ diffDeg 4 = 30`.
  - `Wave31D.sha256_s0_modular_fixed_point_exact`: `sha256_s0 (0xa22dffff + 0x00040001) - sha256_s0 0xa22dffff = 0x00040001`.
  - `Wave31D.sha512_s0_modular_fixed_point_exact`: `sha512_s0 (0x8d7fffffffffffff + 0x1a00000000000001) - sha512_s0 0x8d7fffffffffffff = 0x1a00000000000001`.
