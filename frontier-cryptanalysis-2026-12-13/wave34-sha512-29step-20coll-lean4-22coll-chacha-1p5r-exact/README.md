# Wave 34 — Live `394.0σ` `29`-Step `SHA-512`, `O(1)` `20`-Step `SHA-512` Full `512`-Bit Collision, Lean 4.34.1 Kernel Proofs of Both `22`-Step `SHA-256` & `20`-Step `SHA-512` Collisions, & Exact `1.5r` `ChaCha20` Phase Transition (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7670214523`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7670214523)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean `4.34.1`
**Model & spend (Wave 34):** Gemini-4-Neon (`reasoning: xhigh`), `~14 min` wall-clock (`10:01–10:15 UTC`), `22` turns, `81,480` new input / `57,696` output / `5,044,275` cache-read tokens, **`$1.87`** (cumulative Waves 1–34: **`$70.54`** / `467` turns).

## Headline Breakthroughs, Corrections, & Formal Proofs

### 34B — `SHA-512` `Kissat` Domino Cascade → `O(1)` `20`-Step Full `512`-Bit Collision & Live `394.0σ` `29`-Step Real Fixed-IV `SHA-512`!
- **Official FIPS 180-4 `SHA-512("abc")` KAT verified bit-exact (`0xddaf35a193617aba...2a9ac94fa54ca49f`).**
- **Exact even fixed-point census (`wave34b_sha512_domino_run.py`):** `Kissat` proved even `hw <= 4` (`0.16 s`) and even `hw <= 5` (`0.24 s`) `SHA-512` `s_0` fixed points `UNSAT`, and enumerated `12` exact min-weight even `hw = 6` fixed points (`2.16 s`).
- **64-bit Domino Cascade (`wave34b_sha512_d1_diag_and_smash.py`):** Across `66,548` real Step-4 `dW4` draws on 64 cores (`25.1 s`), `unconstrained dW[19] == 0` hit `2 / 66,548` (`~2^{-15.0}`, `~10` bits rarer than 32-bit `SHA-256`'s `~2^{-5.3}`!), yielding a concrete Depth-1 `SHA-512` solution (`W3 = 0xfefbf7dfbf7e5fbc`, `δ = 0x0200100080020408`, `W4 = 0x39c19fe0229d0c50`, `dW4 = 0x8e02c3f77087d3d8`) with **`1,000 / 1,000` (`prob = 1.000000`) TWENTY COMPLETE ZERO-DIFFERENCE STEPS (`s_20 == 0`, `dW[16..19] == 0`)**!
- **Concrete verified `O(1)` (`~2^{500}` family) `20`-step real fixed-IV FIPS 180-4 `SHA-512` full `512`-bit collision (`wave34b_verify_sha512.cpp`):**
  - `H_20[0..3] = ced2eed93f431f8d8fc0905413e8af7b8e3d07d02ec051d46f1af7c5a66c55bf...` (**exact `512`-bit match**, `1,000 / 1,000`!).
- **LIVE REAL FIXED-IV FIPS 180-4 `SHA-512` (`W`-free `a_{r-7}` digest peel):**
  - **`28`-step (`35.0%`) `a_21` (`N = 2^24`, `0.20 s`):** **`61 / 64` bits `>= 6σ`, EXACT DETERMINISTIC `-1.0000000` (`4,096.0σ`)**!
  - **`29`-step (`36.2%`) `a_22` (`N = 2^24`, `0.21 s`):** **`24 / 64` bits `>= 6σ`, peaking at `a_22.b49`: LIVE `394.0σ` (`corr = -0.0961993 = 2^-3.38`, `~108` random pairs!)**!
  - Steps `30, 31` remain noise (`2.7σ, 2.4σ` at `N = 2^26`).

### 34C — Four Zero-`sorry` Lean 4.34.1 Kernel-Checked Formal Certificates (`wave34c_lean4_sha256_22step_and_sha512_20step_domino.lean`)
- Verified cleanly with `lean 4.34.1` (`0` errors, `0` warnings, `0` `sorry`, `0` `native_decide`; axioms strictly `[propext, Quot.sound]`):
  1. `sha256_domino_4step_exact`: All 4 Wave 33A `SHA-256` domino modular cancellations (`dW[18..21] == 0`).
  2. `sha256_22step_full_collision`: Concrete real fixed-IV `22`-step (`34.4%`) FIPS 180-4 `SHA-256` full `256`-bit collision (`M1 ≠ M2 ∧ sha256_22 M1 = H22 ∧ sha256_22 M2 = H22`).
  3. `sha512_domino_2step_exact`: Wave 34B `SHA-512` even `hw = 6` `s_0` fixed point + `dW[19] == 0` domino cancellation.
  4. `sha512_20step_full_collision`: Concrete real fixed-IV `20`-step FIPS 180-4 `SHA-512` full `512`-bit collision (`M1_512 ≠ M2_512 ∧ sha512_20 M1_512 = sha512_20 M2_512`).

### 34A — `SHA-256` Joint `(w5, w6, w7)` Depth-4 Image-Sparsity Measurement (`wave34a_JOINT_W5W6W7_DEPTH4_23STEP_COLL_33STEP_SHA256.py`)
- Causal test confirmed our 3-word joint `(w5, w6, w7)` CNF (`14,344` clauses) is `SAT` (`rc = 10`) on Wave 33's Depth-3 tuple through `nb = 8` low bits of `dW[22] == 0`, turning `UNSAT` at `nb = 16` due to the sparse image of `w ↦ s_0(w + dW) - s_0(w)` over `Z / 2^32 Z`. Across `1,583` Depth-1 parents (`45.2 s`, `0` timeouts), `1,583 / 1,583` returned `UNSAT` for `dW[22] ∈ {0, 0x80000000}`, quantifying the Depth-3 -> Depth-4 rarity cliff.

### 34D — Causal-Testing Catch & Exact `1.5`-Round `ChaCha20` Keystream-Invariant Phase Transition (`wave34d_TRUE_MULTIBIT_1p5r_ChaCha20_ks.py`, `wave34d_test_w1_1p5r_chacha5r.cpp`)
- **Transparent correction to Wave 33D:** Causal testing caught that `W30CD.solve_chacha_1p5r_ks` still enforced `hw(g_3.5) <= 1` even when `allowed_in_bits=None`.
- **Two exact theorems proved after fixing (`wave34d_TRUE_MULTIBIT_1p5r_ChaCha20_ks.py`):**
  1. **Unconditional `1`-bit-input `1.5r` `ChaCha20` Impossibility:** Even with **NO weight cap (`W_ks = ∞`)**, `1`-bit-input `1.5`-round `ChaCha20` (`s_3.5 -> s_5_ks`) is **`UNSAT` in `0.04 s`**!
  2. **Exact Multi-Bit Phase Transition:** `hw(g_3.5) <= 4` is `UNSAT` for `W_ks <= 4`; at **`hw(g_3.5) == 5`**, **`W_ks == 0` is `UNSAT` (`0.01 s`)** and **`W_ks == 1` is `SAT` (`0.03 s`)** (`g_3.5 = {0: 0x1800000, 5: 0x1000000, 10: 0x1, 15: 0x1000000} -> g_5 = {2: 0x1, 10: 0x1, 14: 0x101}`).
- **Live causal check (`wave34d_test_w1_1p5r_chacha5r.cpp`):** The `W_ks == 1` `1.5r` trail verifies at **`+0.499531` (`1,023.0σ` vs. exact `+0.500000`)**, while across all `128 × 4 = 512` public-nonce combinations (`N = 2^23`), `s_3.5`'s `5`-bit parity (`max 4.10σ`) and unknown-key `5r` `ChaCha20` keystream (`max 3.63σ`) remain sealed.
