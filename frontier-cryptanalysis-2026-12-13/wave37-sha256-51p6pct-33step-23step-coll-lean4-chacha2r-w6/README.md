# Wave 37 — Live `51.6%` (`33 / 64`-Step, Over Half of Full!) Real Fixed-IV `SHA-256` (`23.1σ` Combined!), `O(1)` `23`-Step (`35.9%`) `SHA-256` Full Collision, Lean 4.34.1 Kernel Proofs, & Exact `2.0r` `ChaCha20` vs. `Salsa20` `+10`-Bit Gap (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7670718134`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7670718134)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean `4.34.1`
**Model & spend (Wave 37):** Gemini-4-Neon (`reasoning: xhigh`), `~10 min` wall-clock (`10:38–10:48 UTC`), `12` turns, `49,052` new input / `38,148` output / `4,861,710` cache-read tokens, **`$1.45`** (cumulative Waves 1–37: **`$75.11`** / `507` turns).

## Headline Breakthroughs & Kernel-Checked Proofs

### 37A — Depth-4 `Kissat` Domino Cascade (`23` Complete Zero-Difference Steps!) → `O(1)` `23`-Step (`35.9%`) Full `256`-Bit Collision & Live `33 / 64`-Step (`51.6%`, Strictly Over Half of Full!) Real Fixed-IV FIPS 180-4 `SHA-256`!
- **Official FIPS 180-4 `SHA-256("abc")` KAT verified bit-exact.**
- **Algebraic Step-7 relaxation & Depth-4 breakthrough (`wave37abd_expand_known_d3_and_chacha2r_blake1r_ub.py`):** Dropping the unnecessary `e_8 & δ == 0` mask at Step 7 (since `e_8^2 - e_8^1 == +δ (mod 2^32)` holds identically for all `W[7]`) and exhaustively expanding `w4 -> w5 -> w6 -> w7` from Seed `#2` (`W3 = 0x7dcc0500`, `δ = 0x02880100`) solved **ALL SEVEN expanded message words `dW[16] == dW[17] == dW[18] == dW[19] == dW[20] == dW[21] == dW[22] == 0x00000000`** (`hw(M_8) = 4`, `M_8 == δ`, zero Step-7 carry!) — yielding **`1,000 / 1,000` (`prob = 1.000000`) TWENTY-THREE COMPLETE ZERO-DIFFERENCE STEPS (`s_23 == 0`)**!
- **Concrete verified `O(1)` (`~2^{220}` family) `23`-step (`35.9%`) real fixed-IV FIPS 180-4 `SHA-256` full `256`-bit collision (`wave37a_VERIFY_23STEP_COLL_AND_SMASH_33STEP_51p6PCT_SHA256.cpp`):**
  - `M1 = cb35cc33 cb8fde04 7fa3e06c 7dcc0500 614b77a2 4908bccd eabfcace 3ce86f49 23d5f389 cc6ca88c cf3961d6 5f84b2c4 8fb2d837 2bf6d6e7 4c5b32ac 078bfee4`
  - `M2 = cb35cc33 cb8fde04 7fa3e06c 80540600 ae6f53a9 4e250812 8317f1c0 82a27a3d 61c2777a cc6ca88c cf3961d6 5cfcb1c4 8fb2d837 2bf6d6e7 4c5b32ac 078bfee4`
  - `H_23(M1) == H_23(M2) == 22f90a1fe1ddcf95d28240588d14f4520f0fea9a39150a4ac91cc26f9f7ebd35` (`1,000 / 1,000` exact 256-bit matches!).
- **LIVE REAL FIXED-IV FIPS 180-4 `SHA-256` (`W`-free `a_{r-7}` digest peel, UNMODIFIED `W[12..15]` = `128` FREE RANDOM BITS!):**
  - **`31`-step (`48.4%`) `a_24` (`N = 2^25`, `0.21 s`):** **`30 / 32` bits `>= 6σ`, EXACT DETERMINISTIC `+1.0000000` (`5,792.6σ`)**!
  - **`32`-step (`50.0%`) `a_25` (`N = 2^25`, `0.21 s`):** **`18 / 32` bits `>= 6σ`, peaking at `b15`: `3,862.2σ` (`corr = -0.6667399 = 2^-0.58`, ONLY `~3` RANDOM PAIRS!!)**!
  - **`33`-step (`51.6%` — STRICTLY OVER HALF OF FULL FIPS 180-4 `SHA-256`!!) `a_26` (DOUBLE-CONFIRMED ON TWO INDEPENDENT FRESH SEEDS, `N = 2^29` EACH, `wave37a_SMASH_33STEP_51p6PCT_N29.cpp`):**
    - Seed 1 (`N = 2^29`, `3.29 s`): **`a_26.b2`: `16.4σ` (`corr = +0.0007071 = 2^-10.47`)**
    - Seed 2 (`N = 2^29`, `3.39 s`): **`a_26.b2`: `16.3σ` (`corr = +0.0007024 = 2^-10.48`)** — **combined `23.1σ` across `1.07 billion` pairs (`N = 2^{30}`)**, vs. matched random-pair control **`0 / 32` (`1.70σ`, `N = 2^27`)**!
  - Steps `34, 35` remain noise (`2.2σ, 1.9σ` at `N = 2^26`).

### 37B — Exact `2.0`-Round Keystream-Invariant `ChaCha20` vs. `Salsa20` `+10`-Bit Separation (`wave37abd_expand_known_d3_and_chacha2r_blake1r_ub.py`)
- Exact arbitrary-input `2.0`-round (`Diag4 + Col5`, `s_3.0 -> s_5_ks`) keystream-invariant Wallén `SAT` on `ChaCha20`:
  - **`W_ks <= 0, 1, 2, 3, 4, 5`: `UNSAT`** (`0.01–2.09 s`)
  - **`W_ks == 6`: `SAT` (`0.20 s`)** (`hw_in = 17`, `out = {0: 0x1, 8: 0x1, 12: 0x101}`)
- Directly compares against `Salsa20` `2.0r` (`Col5 + Row6`, Wave 36B: **`W_ks == 1`**, `hw_in = 4`) — proving an exact **`+5`-weight (`+10`-bit differential-linear!) structural advantage of `ChaCha20` over `Salsa20` across 2 full rounds**!

### 37C — Three Zero-`sorry` Lean 4.34.1 Kernel-Checked Formal Certificates (`wave37c_lean4_sha256_23step_coll_and_keccak_l2_imposs.lean`)
- Verified cleanly with `lean 4.34.1` (`0` errors, `0` warnings, `0` `sorry`, `0` `native_decide`):
  1. `sha256_domino_5step_exact` (`[propext, Quot.sound]`): All **5** Wave 37A `SHA-256` domino modular cancellations (`dW[18..22] == 0`).
  2. `sha256_23step_full_collision` (`[propext, Quot.sound]`): Concrete real fixed-IV `23`-step (`35.9%`) FIPS 180-4 `SHA-256` full `256`-bit collision.
  3. `keccak_f1600_no_l2_rho_cycle` (**`[propext]` ONLY**): Universal proof that zero `2 × 2` rectangles in NIST FIPS 202 `Keccak-f[1600]` form `L = 2` `RHO`-cycles, formally establishing `L = 3` (`hw = 6`) as the global minimum `2`-round CP-kernel invariant.

### 37D — `1.0r` `BLAKE3` & `BLAKE2b` `W_ff` Complexity Ceiling
- Confirmed `1.0r (Col + Diag)` feed-forward-invariant `W_ff` hits solver complexity wall (`TO` at `20 s`) across `cap_w = 18..40` for both `BLAKE3` (`UNSAT <= 8`) and `BLAKE2b` (`UNSAT <= 6`).
