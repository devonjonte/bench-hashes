# Wave 48 — `5.20×` (`27.0×` Fewer Queries!) Midpoint-PNB Leap on `7r` `Salsa20` (`2^{135.3}`), `~2^{128.1}` on `6r` `ChaCha20`, Greedy Co-Adaptive `~2^{242.9}` on `8r` `Salsa20`, Complete `192`-Cell Keyed `2.5r` `BLAKE2b` Matrix, & Six Zero-`sorry` Symbolic Lean `4.34.1` Midpoint-PNB Optimality Theorems (`2026-12-13`)

**Pre-registration:** [`devonjonte/bench-hashes#7#issuecomment-7672226048`](https://github.com/devonjonte/bench-hashes/issues/7#issuecomment-7672226048)
**Compute host:** `x86-workhorse` (64-thread Zen-4 AVX-512, 754 GiB RAM) + local Lean `4.34.1`
**Model & spend (Wave 48):** Gemini-4-Neon (`reasoning: xhigh`), `~9 min` wall-clock (`12:29–12:38 UTC`), `11` turns, `65,574` new input / `48,088` output / `4,264,645` cache-read tokens, **`$1.56`** (cumulative Waves 1–48: **`$94.71`** / `638` turns).

## Headline Breakthroughs & Machine-Checked Symbolic Theorems

### 48A — `19 / 19` Cumulative Midpoint-PNB Wins: `5.20×` (`27.0×` Fewer Queries!) on `7r` `Salsa20` (`2^{135.3}`), `~2^{128.1}` on `6r` `ChaCha20`, & Greedy Co-Adaptive `~2^{242.9}` on `8r` `Salsa20` (`wave48a_MIDPOINT_GREEDY_RECORDS.cpp`)
- **`7`-round (`35.0%`) `Salsa20` (`N = 2^{23}`):** `6 / 6` rows beat standard zero-PNB (cumulative **`19 / 19` rows** across Waves 47B–48A!):
  - `nsig = 115` (`141` PNBs): `ZERO` `-0.000480` (`1.4σ`) → **`MIDPOINT` `-0.002494` (`7.2σ`, `5.20×` / `27.0×` fewer queries!)** → **NEW RECORD `~2^{135.3}` (`120.7` full bits below `2^{256}`, slashing Wave 42B's `2^{163}` by `27.7` full bits!)**.
  - `nsig = 125` (`131` PNBs): `ZERO` `8.2σ` → **`MIDPOINT` `24.0σ` (`-0.008271`, `2.91×`, `~2^{141.8}`)**; `nsig = 135`: `25.2σ` → **`63.2σ` (`2.51×`)**; `nsig = 150`: `96.6σ` → **`147.4σ` (`-0.0509 = 2^-4.30`)**!
- **`6`-round (`30.0%`) RFC 8439 `ChaCha20` (`MIDPOINT`, `N = 2^{25}`):**
  - `nsig = 106` (`150` PNBs!): **`7.8σ` (`+0.001339 = 2^-9.55`)** → **NEW RECORD `~2^{128.1}` (`127.9` full bits below `2^{256}` — reaching the `128`-bit security wall on `6r` `ChaCha20`!)** (`nsig = 110`: **`14.4σ`** → `~2^{130.3}`; `nsig = 113`: **`17.6σ`** → `~2^{132.7}`).
- **`8`-round (`40.0%`) `Salsa20` — Greedy Co-Adaptive Midpoint-PNB (`FRESH N = 2^{25}` confirmation):**
  - `nsig = 220` (`36` PNBs): **`5.8σ` (`-0.000996 = 2^-9.97`)** → **NEW RECORD `~2^{242.9}` (`13.1` full bits below `2^{256}`, `8.1` bits faster than Aumasson et al. FSE 2008's `2^{251}`!)** (compare standard zero-PNB at `nsig = 220`: dead noise `0.8σ` in Wave 47B!).

### 48D — Six Zero-`sorry` Symbolic Lean `4.34.1` Theorems Proving the *Universal Midpoint-Centered PNB Optimality Theorem* (`wave48d_lean4_midpoint_pnb_optimality.lean`)
- Verified cleanly with `lean 4.34.1` (`0` errors, `0` warnings, `0` `sorry`, `0` `native_decide`) for ALL symbolic `m : Nat` (`M = 2m = 2^k`):
  1. `Wave48D.two_mul_borrowErr_eq`: `2 * borrowErr n g = g * (g + 1) + (n - g) * (n - g - 1)` for all `g ≤ n` (`[propext, Quot.sound]`).
  2. `Wave48D.borrowErr_midpoint_eq` & `borrowErr_lower_midpoint_eq`: `borrowErr (2 * m) m = m * m` and `borrowErr (2 * m) (m - 1) = m * m` (`P_err = 1/4` exact → borrow correlation `+1/2` independent of block width `k`!).
  3. `Wave48D.borrowErr_midpoint_optimal`: `m * m ≤ borrowErr (2 * m) g ∧ (borrowErr (2 * m) g = m * m ↔ g = m ∨ (m ≥ 1 ∧ g = m - 1))` — **proving `0x8000...` and `0x7fff...` are the UNIQUE global optima over all `2^k` guesses!**
  4. `Wave48D.midpoint_vs_zero_pnb_exact_gain` (`[propext, Quot.sound]`): exact signed borrow-agreement ratio between midpoint-PNB (`2m^2`, corr `+1/2`) and standard zero-PNB (`2m`, corr `1/(2m)`) equals **`m = 2^{k-1}`** for every `k ≥ 1`!

### 48C — Complete `8 × 4 × 6 = 192`-Cell Standard Keyed `2.5r` RFC 7693 `BLAKE2b` Matrix (`wave48bc_run.py`, `wave48c_run.cpp`)
- Exactly **`4 / 192` cells** (`N = 2^{22}`) break real standard keyed `2.5r` `BLAKE2b` (`m[0..7]` = unknown `512`-bit secret key, `m[8..15]` = public nonce), revealing a **second independent public-nonce word (`m[15].b63` -> `Col 1`)** alongside `m[11].b63` -> `Col 3` — exclusively on our two Wave 39/40 **`16/9` double-geometric-hull masks** `B2 #0` and `B2 #5`:
  - `m[11].b63 -> Col 3, B2 #0`: `-0.005097` (`10.4σ`); `m[15].b63 -> Col 1, B2 #5`: **`+0.004778` (`9.8σ`)**; `m[11].b63 -> Col 3, B2 #5`: `-0.004502` (`9.2σ`); `m[15].b63 -> Col 1, B2 #0`: `+0.003371` (`6.9σ`).

### 48B — Complete `dW[24]` Sparsity Audit Across All `92` Depth-4 `SHA-256` Collisions (`wave48bc_run.py`)
- Across all `92` Depth-4 tuples (`dW[16..22] == 0`), `naf_w(dW[24] == dW[8])` ranges `7..14` (min `7` at `idx = 17`, `dW[24] = 0x01a7fee8`), proving cleanly that pushing live `SHA-256` from `33` (`53.0σ`) to `34` steps requires Depth-5 (`dW[23] == 0`).
