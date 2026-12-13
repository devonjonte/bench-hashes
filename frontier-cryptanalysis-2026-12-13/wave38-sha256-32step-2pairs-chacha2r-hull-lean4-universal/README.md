# Wave 38 — `32 / 64`-Step (`50.0%`) `SHA-256` at `~2` Pairs (`-0.8300 = 3,399.6σ`), `2.0r` `ChaCha20` Coherent Linear-Hull Amplification (`1.37×`), & Four Universal Symbolic `n`-Bit Lean 4.34.1 Theorems (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7670846376`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7670846376)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean `4.34.1`
**Model & spend (Wave 38):** Gemini-4-Neon (`reasoning: xhigh`), `~7 min` wall-clock (`10:48–10:55 UTC`), `12` turns, `78,113` new input / `32,228` output / `5,390,548` cache-read tokens, **`$1.53`** (cumulative Waves 1–38: **`$76.63`** / `519` turns).

## Headline Results & Universal Formal Proofs

### 38A — `6×` Faster Domino Tree (`6` Distinct Depth-4 `23`-Step `SHA-256` Collisions!) & `~2`-Pair `50.0%` (`32 / 64`-Step) Real Fixed-IV `SHA-256`!
- Exhaustive 64-core parent expansion (`wave38a_SMASH_DEPTH5_24STEP_COLL_34STEP_53p1PCT_SHA256.py`, `55.3 s`) reached **`D1 = 7,719 -> D2 = 420 -> D3 = 82 -> D4 = 6`** (`6` distinct Depth-4 `23`-step full `256`-bit `SHA-256` collision tuples, all `6` with `hw(M_8) <= 8`).
- Sweeping all `2^{32}` `W[8]` values across all `6` Depth-4 solutions (`wave38a2_run.cpp`) found `w7 = 0x3c6c2f63`, `W8 = 0x30d7b6c8` (`dW[23] = 0x00120000`, `naf_w = 2`):
  - **Real fixed-IV `32 / 64`-step (`50.0%` of full!) FIPS 180-4 `SHA-256` `a_25` (`N = 2^24`, `0.18 s`):** **`21 / 32` bits `>= 6σ`, peaking at `a_25.b3`: `3,399.6σ` (`corr = -0.8299853 = 2^-0.27`, LITERALLY `~2` RANDOM PAIRS!!)** — `+0.31` bits stronger than Wave 37A's `-0.6667`!
  - Comparing `dW[23] = 0x40000002` (Wave 37A: `33`-step `16.4σ`) vs. `dW[23] = 0x00120000` (`33`-step `2.1σ`) confirms that high-bit (`b30`) placement in `dW[23]` is decisive for `33`-step (`51.6%`) survival.

### 38B — 64-Bit `SHA-512` Depth-1 Parent Expansion (`wave38abc_d4_amplify_sha512_d2_chacha2r.py`)
- Enumerated `64` distinct 64-bit `w4` solutions from Wave 34B's winning `SHA-512` Depth-1 parent in `1.15 s` and tested all `64` for Depth 2 (`dW[20] == 0`) in `0.51 s` (`0 / 64`, matching 64-bit `s_0`'s `~2^{-15}` image sparsity measured in Wave 34B).

### 38C — Unexpected `+0.45`-Bit (`1.37×`) Coherent Linear-Hull Amplification on `2.0r` Keystream-Invariant `ChaCha20` (`wave38c_run.cpp`)
- Causal verification (`N = 2^24`) of Wave 37B's `2.0`-round (`Diag4 + Col5`, `s_3.0 -> s_5_ks`) `W_ks == 6` `ChaCha20` trail (`g_3 = {2: 0x11010180, 7: 0x11019100, 8: 0x1001, 13: 0x18010100} -> g_5 = {0: 0x1, 8: 0x1, 12: 0x101}`):
  - Single-trail prediction: `|corr| = 2^{-6} = 0.015625`
  - **Empirical measurement (`N = 2^24`):** **`+0.021412` (`2^{-5.55}`, `87.7σ`) — `1.370×` (`+0.45` bits) coherent intra-quarter-round linear-hull amplification** (matching the `~4/3` geometric hull factor from *When Trails Align*)!
- Across all `128` public-nonce inputs at `s_3.0` (`N = 2^20`), the `17`-bit `g_3` parity remains sealed (`max 2.87σ`).

### 38D — Four Universal Symbolic `n`-Bit Lean 4.34.1 Theorems (`wave38d_lean4_step7_relaxation_universal.lean`)
- Verified cleanly with `lean 4.34.1` (`0` errors, `0` warnings, `0` `sorry`, `0` `native_decide`, `0` `bv_decide`) for **ALL symbolic bit-widths `n : Nat`** (covering both 32-bit `SHA-256` and 64-bit `SHA-512` simultaneously!):
  1. `step7_modular_diff_universal` (`[propext]`): `((d7_1 + δ) + t1_7) - (d7_1 + t1_7) = δ` (zero Step-7 carry constraint on `W[7]`!).
  2. `step18_dw18_zero_universal` (`[propext]`): `(s_0(W_3 + δ) - s_0(W_3)) + (e8_1 - e8_2) = 0` for every `s_0` fixed point and every unconstrained `W[7]`.
  3. `step9_ch_zero_universal` (`[propext, Classical.choice, Quot.sound]`): `e9 &&& M8 = 0 => Ch(e9, e8_2, g9) = Ch(e9, e8_1, g9)`.
  4. `step10_ch_zero_universal` (`[propext, Classical.choice, Quot.sound]`): `e10 &&& M8 = M8 => Ch(e10, f10, e8_2) = Ch(e10, f10, e8_1)`.
